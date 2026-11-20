"""Re-appearance slice on MOSE tuning: J&F drop after GT-absent runs, and model - F0 right after re-appearance.

absence = consecutive frames where the object's GT mask is empty, followed by a visible frame.
pre = last 5 visible frames before the absence; post = first 5 visible frames from re-appearance.
Cluster bootstrap over videos (5,000, seed 123), per-event means.
Usage: python -I reappear_slice.py <gt_root> name=path/objects.jsonl ...
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np
from PIL import Image

GT = sys.argv[1]
CONDS = dict(a.split("=", 1) for a in sys.argv[2:])
BINS = [(1, 2), (3, 6), (7, 15), (16, 10**9)]
K = 5


def load(path):
    out = {}
    for line in open(path):
        r = json.loads(line)
        fm = {m["frame_id"]: (m["J"] + m["F"]) / 2 for m in r["frame_metrics"]}
        out[(r["video"], r["object_id"])] = (r["prompt_seed"], r["first_frame"], fm)
    return out


data = {c: load(p) for c, p in CONDS.items()}
keys = sorted(set.intersection(*(set(d) for d in data.values())))
for c in data:
    for k in keys:
        assert data[c][k][0] == data["F0"][k][0], (c, k)

vis_cache = {}


def visibility(video):
    if video not in vis_cache:
        d = os.path.join(GT, video)
        files = sorted(f for f in os.listdir(d) if f.endswith(".png") and not f.startswith("._"))
        arrs = [np.array(Image.open(os.path.join(d, f))) for f in files]
        vis_cache[video] = arrs
    return vis_cache[video]


events = []  # (video, bin, {cond: (pre, post)})
for video, obj in keys:
    arrs = visibility(video)
    v = np.array([(a == obj).any() for a in arrs])
    first = data["F0"][(video, obj)][1]
    t = first + 1
    n = len(v)
    while t < n:
        if v[t]:
            t += 1
            continue
        s = t
        while t < n and not v[t]:
            t += 1
        if t >= n:
            break  # never re-appears
        L = t - s
        b = next(i for i, (lo, hi) in enumerate(BINS) if lo <= L <= hi)
        pre_f = [f for f in range(s - 1, first, -1) if v[f]][:K]
        post_f = [f for f in range(t, n) if v[f]][:K]
        vals = {}
        for c in data:
            fm = data[c][(video, obj)][2]
            pr = [fm[f] for f in pre_f if f in fm]
            po = [fm[f] for f in post_f if f in fm]
            if not pr or not po:
                vals = None
                break
            vals[c] = (np.mean(pr), np.mean(po))
        if vals:
            events.append((video, b, vals))

rng = np.random.default_rng(123)


def cboot(ev, fn, n=5000):
    by_v = defaultdict(list)
    for e in ev:
        by_v[e[0]].append(fn(e[2]))
    vids = list(by_v)
    m = np.mean([x for v in vids for x in by_v[v]])
    bs = []
    for _ in range(n):
        pick = rng.integers(0, len(vids), len(vids))
        xs = [x for i in pick for x in by_v[vids[i]]]
        bs.append(np.mean(xs))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return f"{m*100:+.1f} [{lo*100:+.1f}, {hi*100:+.1f}]"


for i, (lo, hi) in enumerate(BINS):
    ev = [e for e in events if e[1] == i]
    nv = len({e[0] for e in ev})
    print(f"\n## absence {lo}-{hi if hi < 10**9 else '∞'} frames: events {len(ev)}, videos {nv}")
    print("  F0 post - pre:", cboot(ev, lambda d: d["F0"][1] - d["F0"][0]))
    for c in data:
        if c == "F0":
            continue
        print(f"  post {c} - F0:", cboot(ev, lambda d, c=c: d[c][1] - d["F0"][1]))
    for a_, b_ in (("A16", "A16-reset1"), ("A8", "A8-reset1")):
        if a_ in data and b_ in data:
            print(f"  post {a_} - {b_}:", cboot(ev, lambda d: d[a_][1] - d[b_][1]))
