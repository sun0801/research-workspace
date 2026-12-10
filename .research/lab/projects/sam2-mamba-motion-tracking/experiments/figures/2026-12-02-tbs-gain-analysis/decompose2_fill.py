"""Follow-up to decompose.py (2026-12-02, same slot definitions):
(1) split outputs sitting on another person (swap: own GT visible; ghost_other: own GT absent) into
    dup  = that other person j is at the same frame correctly covered by track j itself (a duplicate; CLEAR FP)
    steal= track j is not on j at that frame
(2) per own-speed bin (visible slots), share of ok / swap / bad / miss.
  python decompose2_fill.py > decompose2_fill.txt  (same as decompose2.py; threshold 0 runs with the fill_hole post-processing, 12/09-10)
"""
import collections
import os

import numpy as np

W = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt"
TE = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_tiny_20261209_fill/trackeval_fill25"  # tiny_T0/TAb/TBS -> trackeval_all/*_fill
GT = f"{W}/data/DanceTrack/val/val"
CONDS = ["T0", "TAb", "TBS"]
BINS = [0, 0.01, 0.02, 0.04, 0.08, 1e9]


def load(path):
    d = collections.defaultdict(dict)
    for r in np.loadtxt(path, delimiter=",", ndmin=2):
        d[int(r[0])][int(r[1])] = r[2:6]
    return d


def iou(a, b):
    iw = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    i = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - i
    return i / u if u > 0 else 0.0


seqs = sorted(f[:-4] for f in os.listdir(f"{TE}/tiny_T0/data"))
tot = {c: collections.Counter() for c in CONDS}
sp = {c: collections.defaultdict(collections.Counter) for c in CONDS}
for s in seqs:
    g = load(f"{GT}/{s}/gt/gt.txt")
    nf = max(g)
    first = {}
    for f in sorted(g):
        for k in g[f]:
            first.setdefault(k, f)
    for c in CONDS:
        p = load(f"{TE}/tiny_{c}/data/{s}.txt")
        for k, f0 in first.items():
            for f in range(f0, nf + 1):
                gk, pk = g.get(f, {}).get(k), p.get(f, {}).get(k)
                if pk is None:
                    if gk is not None and f - 1 in g and k in g[f - 1]:
                        pb = g[f - 1][k]
                        v = np.hypot(gk[0] + gk[2] / 2 - pb[0] - pb[2] / 2, gk[1] + gk[3] / 2 - pb[1] - pb[3] / 2) / max(gk[3], 1)
                        sp[c][np.searchsorted(BINS, v, side="right") - 1]["miss"] += 1
                    continue
                if gk is not None and iou(pk, gk) >= 0.5:
                    cat = "ok"
                else:
                    best, bj = 0.0, None
                    for j, b in g.get(f, {}).items():
                        if j != k and iou(pk, b) > best:
                            best, bj = iou(pk, b), j
                    if best >= 0.5:
                        pj = p.get(f, {}).get(bj)
                        dup = pj is not None and iou(pj, g[f][bj]) >= 0.5
                        cat = ("swap" if gk is not None else "ghost_other") + ("_dup" if dup else "_steal")
                    else:
                        cat = "bad" if gk is not None else "ghost"
                tot[c][cat] += 1
                if gk is not None and f - 1 in g and k in g[f - 1]:
                    pb = g[f - 1][k]
                    v = np.hypot(gk[0] + gk[2] / 2 - pb[0] - pb[2] / 2, gk[1] + gk[3] / 2 - pb[1] - pb[3] / 2) / max(gk[3], 1)
                    sp[c][np.searchsorted(BINS, v, side="right") - 1][cat.split("_")[0]] += 1

K = ["swap_dup", "swap_steal", "ghost_other_dup", "ghost_other_steal"]
print("== outputs on another person: dup (that person is also correctly covered by its own track) vs steal")
print("cond " + " ".join(f"{k:>18}" for k in K))
for c in CONDS:
    print(f"{c:4} " + " ".join(f"{tot[c][k]:>18d}" for k in K))
for a, b in [("T0", "TBS"), ("TAb", "TBS"), ("T0", "TAb")]:
    print(f"{b}-{a} " + " ".join(f"{tot[b][k] - tot[a][k]:>+18d}" for k in K))
print("\n== visible slots by own speed: % ok / swap / bad / miss")
for bi in range(len(BINS) - 1):
    line = f"[{BINS[bi]:.2f},{min(BINS[bi + 1], 9):.2f})"
    for c in CONDS:
        n = sum(sp[c][bi].values())
        line += f" | {c}: " + " ".join(f"{sp[c][bi][k] / n * 100:5.1f}" for k in ["ok", "swap", "bad", "miss"])
    print(line)
