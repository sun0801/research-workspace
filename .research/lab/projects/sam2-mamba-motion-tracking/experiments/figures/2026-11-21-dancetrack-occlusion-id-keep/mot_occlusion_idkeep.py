"""DanceTrack val: does a SAM2-based MOT tracker keep the same ID across a hidden run of length L?

hidden(g, t) = GT box g is heavily overlapped (max_j area(g∩j)/area(g) >= OCC) or g is missing inside its lifespan.
Event = maximal hidden run [s, t) of a GT id with visible frames on both sides.
before = pred ID matched to g at the last matched visible frame among the K visible frames before s,
after  = pred ID matched at the first matched visible frame among the K visible frames from t.
kept = before == after; switched = both matched, different; lost = no match after.
Control (L=0): pairs of visible frames 5 apart with no hidden frame between.
Matching per frame: Hungarian on IoU >= 0.5. Cluster bootstrap over sequences (5,000, seed 123).
Usage: python -I mot_occlusion_idkeep.py <gt_root> name=track_dir ...
"""
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment

GT = sys.argv[1]
RUNS = dict(a.split("=", 1) for a in sys.argv[2:])
OCC, K, IOU = 0.5, 5, 0.5
BINS = [(0, 0), (1, 2), (3, 6), (7, 15), (16, 40), (41, 10**9)]


def read(path):
    by_f = defaultdict(list)
    for line in open(path):
        p = line.strip().split(",")
        if len(p) < 6:
            continue
        f, i = int(float(p[0])), int(float(p[1]))
        x, y, w, h = map(float, p[2:6])
        by_f[f].append((i, x, y, w, h))
    return by_f


def iou_mat(a, b):
    a = np.asarray(a, float)[:, 1:]
    b = np.asarray(b, float)[:, 1:]
    ax2, ay2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3]
    bx2, by2 = b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    inter = iw * ih
    aa, bb = a[:, 2] * a[:, 3], b[:, 2] * b[:, 3]
    return inter / (aa[:, None] + bb[None] - inter + 1e-9), inter / (aa[:, None] + 1e-9)


seqs = sorted(os.listdir(GT))
gt_cache = {}
for s in seqs:
    g = read(os.path.join(GT, s, "gt", "gt.txt"))
    occ = {}
    life = defaultdict(list)
    for f, boxes in g.items():
        if len(boxes) > 1:
            _, ioa = iou_mat(boxes, boxes)
            np.fill_diagonal(ioa, 0)
            m = ioa.max(1)
        else:
            m = np.zeros(1)
        for (i, *_), o in zip(boxes, m):
            occ[(f, i)] = o
            life[i].append(f)
    gt_cache[s] = (g, occ, life)


def matches(g, p):
    out = {}
    for f, gb in g.items():
        pb = p.get(f, [])
        if not pb:
            continue
        iou, _ = iou_mat(gb, pb)
        r, c = linear_sum_assignment(-iou)
        for a, b in zip(r, c):
            if iou[a, b] >= IOU:
                out[(f, gb[a][0])] = pb[b][0]
    return out


def events_for(s, M):
    g, occ, life = gt_cache[s]
    ev = []
    for i, fs in life.items():
        f0, f1 = min(fs), max(fs)
        present = set(fs)
        vis = [(f in present and occ[(f, i)] < OCC) for f in range(f0, f1 + 1)]
        T = len(vis)
        t = 0
        while t < T:
            if vis[t]:
                t += 1
                continue
            s0 = t
            while t < T and not vis[t]:
                t += 1
            if t >= T or s0 == 0:
                continue
            L = t - s0
            pre = [f0 + k for k in range(s0 - 1, -1, -1) if vis[k]][:K]
            post = [f0 + k for k in range(t, T) if vis[k]][:K]
            b = next((M[(f, i)] for f in pre if (f, i) in M), None)
            a = next((M[(f, i)] for f in post if (f, i) in M), None)
            if b is None:
                continue
            ev.append((L, "lost" if a is None else ("kept" if a == b else "switched")))
        # control: visible pairs 5 apart, all visible between
        for k in range(0, T - 5, 5):
            if all(vis[k:k + 6]):
                b, a = M.get((f0 + k, i)), M.get((f0 + k + 5, i))
                if b is not None:
                    ev.append((0, "lost" if a is None else ("kept" if a == b else "switched")))
    return ev


rng = np.random.default_rng(123)


def cboot(per_seq, key, n=5000):
    seqs_ = [s for s in per_seq if per_seq[s]]
    tot = sum(len(per_seq[s]) for s in seqs_)
    m = sum(sum(e == key for e in per_seq[s]) for s in seqs_) / max(tot, 1)
    bs = []
    for _ in range(n):
        pick = rng.integers(0, len(seqs_), len(seqs_))
        xs = [e for j in pick for e in per_seq[seqs_[j]]]
        bs.append(np.mean([e == key for e in xs]) if xs else np.nan)
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    return m, lo, hi


for name, d in RUNS.items():
    allev = {s: events_for(s, matches(gt_cache[s][0], read(os.path.join(d, s + ".txt")))) for s in seqs}
    print(f"\n## {name}")
    for lo_, hi_ in BINS:
        per = {s: [e for L, e in allev[s] if lo_ <= L <= hi_] for s in seqs}
        n = sum(len(v) for v in per.values())
        ns = sum(1 for v in per.values() if v)
        lab = "control(0)" if hi_ == 0 else f"{lo_}-{hi_ if hi_ < 10**9 else '∞'}"
        k = cboot(per, "kept"); sw = cboot(per, "switched"); ls = cboot(per, "lost")
        print(f"  {lab:10s} n={n:5d} seqs={ns:2d}  kept {k[0]*100:5.1f} [{k[1]*100:5.1f},{k[2]*100:5.1f}]"
              f"  switched {sw[0]*100:5.1f} [{sw[1]*100:5.1f},{sw[2]*100:5.1f}]  lost {ls[0]*100:5.1f}")
