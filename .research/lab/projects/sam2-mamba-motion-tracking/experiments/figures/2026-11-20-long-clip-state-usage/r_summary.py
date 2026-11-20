"""spec 2026-11-20 の主指標：R = J&F(持ち越し) − J&F(reset1)、ΔR = R(A16) − R(A8)。
動画単位の paired bootstrap（10,000回、seed 123。agg.py と同じ乱数の取り方）。
使い方: python -I r_summary.py <runs/short_clip>
"""
import glob, json, sys
import numpy as np
root = sys.argv[1]
def load(c):
    p = glob.glob(f"{root}/*/*/eval/tuning/{c}/videos.json")[0]
    return {v["video"]: v["J&F"] for v in json.load(open(p))}
M = {c: load(c) for c in ["A16", "A16-reset1", "A8", "A8-reset1"]}
vids = sorted(M["A16"]); assert all(sorted(M[c]) == vids for c in M)
X = {c: np.array([M[c][v] for v in vids]) for c in M}
R16, R8 = X["A16"] - X["A16-reset1"], X["A8"] - X["A8-reset1"]
qs = {"R(A16)": R16, "R(A8)": R8, "ΔR": R16 - R8, "A16-A8": X["A16"] - X["A8"], "A16r-A8r": X["A16-reset1"] - X["A8-reset1"]}
rng = np.random.default_rng(123); n = len(vids); idx = rng.integers(0, n, size=(10000, n))
for k, x in qs.items():
    lo, hi = np.percentile(x[idx].mean(1), [2.5, 97.5])
    print(f"{k:10s} {x.mean()*100:+.2f}pp  95%CI [{lo*100:+.2f}, {hi*100:+.2f}]  n={n}")
