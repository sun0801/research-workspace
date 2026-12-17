"""Paired bootstrap of the pointer-mamba spec (4th ed.), "成功/失敗の判断基準": mean per-sequence difference with a
95% interval, resampling the 25 DanceTrack val sequences with replacement, 10,000 times, seed 123, the SAME draws for
every comparison and metric (draws made as boot_m1m2.py of 12/11). Also the TrackEval COMBINED values.
Comparisons whose rows are not (yet) evaluated are skipped. Reads <trackeval_dir>/<row>/pedestrian_detailed.csv.

  python boot_ptr.py <trackeval_dir> ROW [ROW ...]

Rows: P0 (A4000 re-run of 12/11's P-SAM2), lastvis ("no Mamba"), token ((1)), token_hist15 ((1)-hist15),
resid_all ((2)), last1 ((3)).
Comparison 1 (main, H1) is decided: lower bound > 0 "上がった", upper bound < 0 "下がった", else "判定できなかった";
its interval is also reported against the minimum meaningful difference +1.0 HOTA point (provisional). The other
comparisons are secondary estimates without correction (comparison 2, 3) or descriptive (reference).
"""
import csv
import random
import sys

import numpy as np

T = sys.argv[1]
ROWS = sys.argv[2:]
METRICS = [("HOTA___AUC", 100, "HOTA"), ("DetA___AUC", 100, "DetA"), ("AssA___AUC", 100, "AssA"),
           ("IDF1", 100, "IDF1"), ("IDSW", 1, "IDSW")]
AUX = [("CLR_TP", "TP"), ("CLR_FP", "FP"), ("CLR_FN", "FN")]
COMP = {
    "1 (main, H1)  token - P0": {"token": 1, "P0": -1},
    "2 (H2)        token - token_hist15": {"token": 1, "token_hist15": -1},
    "2 (H2)        token - lastvis": {"token": 1, "lastvis": -1},
    "3 (H3)        resid_all - P0": {"resid_all": 1, "P0": -1},
    "3 (H3)        last1 - P0": {"last1": 1, "P0": -1},
    "ref           token - resid_all": {"token": 1, "resid_all": -1},
    "ref           lastvis - P0": {"lastvis": 1, "P0": -1},
}
MIN_DIFF = 1.0


def load(row):
    return {r["seq"]: r for r in csv.DictReader(open(f"{T}/{row}/pedestrian_detailed.csv"))}


data = {r: load(r) for r in ROWS}
seqs = sorted(s for s in data[ROWS[0]] if s != "COMBINED")
assert len(seqs) == 25 and all(sorted(s for s in d if s != "COMBINED") == seqs for d in data.values())
rng = random.Random(123)
idx = np.array([[rng.randrange(len(seqs)) for _ in seqs] for _ in range(10000)])

print("== TrackEval COMBINED (and the mean over sequences)")
print(f"{'row':13} " + " ".join(f"{n:>15}" for _, _, n in METRICS) + " " + " ".join(f"{n:>7}" for _, n in AUX))
for r in ROWS:
    c = data[r]["COMBINED"]
    cells = [f"{float(c[m]) * s:7.2f}/{np.mean([float(data[r][q][m]) * s for q in seqs]):7.2f}" for m, s, _ in METRICS]
    print(f"{r:13} " + " ".join(cells) + " " + " ".join(f"{int(float(c[m])):7d}" for m, _ in AUX))
print("   (each cell: COMBINED / mean over the 25 sequences)")

for name, coef in COMP.items():
    if not all(r in data for r in coef):
        continue
    print(f"\n== {name}  (mean over sequences, paired bootstrap 10,000, seed 123; COMBINED diff in braces)")
    for m, s, n in METRICS:
        d = np.array([sum(k * float(data[r][q][m]) for r, k in coef.items()) * s for q in seqs])
        comb = sum(k * float(data[r]["COMBINED"][m]) for r, k in coef.items()) * s
        bm = d[idx].mean(axis=1)
        lo, hi = np.percentile(bm, [2.5, 97.5])
        verdict = "above 0" if lo > 0 else "below 0" if hi < 0 else "includes 0"
        extra = ""
        if name.startswith("1 ") and n == "HOTA":
            word = "上がった" if lo > 0 else "下がった" if hi < 0 else "判定できなかった"
            extra = f"  -> {word}; upper bound {'<' if hi < MIN_DIFF else '>='} +{MIN_DIFF}"
        print(f"{n:5}: {d.mean():+7.2f} [{lo:+6.2f}, {hi:+6.2f}] {verdict:10}  {{COMBINED {comb:+.2f}}}  "
              f"up {int((d > 0).sum())}/25 down {int((d < 0).sum())}/25  "
              f"min {d.min():+.2f} ({seqs[d.argmin()]}) max {d.max():+.2f} ({seqs[d.argmax()]}){extra}")
