"""Paired bootstrap of spec 2026-12-11-method1-plus-method2-small-eval-spec.md: mean per-sequence difference with a 95%
interval, resampling the 25 sequences with replacement, 10,000 times, seed 123, the SAME draws for every comparison and
metric (draws made as in results/m2_small_20261210_fill/paired_boot3.py). Also the TrackEval COMBINED values.
Reads <trackeval_dir>/<row>/pedestrian_detailed.csv.

  python boot_m1m2.py <trackeval_dir>
"""
import csv
import random
import sys

import numpy as np

T = sys.argv[1]
ROWS = ["P-SAM2", "P-KF", "P-M1", "P-M2", "P-KFM2", "P-M12"]
METRICS = [("HOTA___AUC", 100, "HOTA"), ("DetA___AUC", 100, "DetA"), ("AssA___AUC", 100, "AssA"),
           ("IDF1", 100, "IDF1"), ("IDSW", 1, "IDSW")]
AUX = [("CLR_TP", "TP"), ("CLR_FP", "FP"), ("CLR_FN", "FN")]
# comparisons: name -> {row: coefficient}
COMP = {
    "main  P-M12 - P-M1": {"P-M12": 1, "P-M1": -1},
    "main  P-M12 - P-M2": {"P-M12": 1, "P-M2": -1},
    "sub   P-M12 - P-KFM2": {"P-M12": 1, "P-KFM2": -1},
    "sub   P-M1 - P-KF": {"P-M1": 1, "P-KF": -1},
    "sub   P-KFM2 - P-KF": {"P-KFM2": 1, "P-KF": -1},
    "sub   P-M2 - P-SAM2": {"P-M2": 1, "P-SAM2": -1},
    "sub   P-KF - P-SAM2": {"P-KF": 1, "P-SAM2": -1},
    "sub   P-M1 - P-SAM2": {"P-M1": 1, "P-SAM2": -1},
    "sub   P-M12 - P-SAM2": {"P-M12": 1, "P-SAM2": -1},
    "int   (P-M12 - P-KFM2) - (P-M1 - P-KF)": {"P-M12": 1, "P-KFM2": -1, "P-M1": -1, "P-KF": 1},
    "int   P-M12 - P-M1 - P-M2 + P-SAM2": {"P-M12": 1, "P-M1": -1, "P-M2": -1, "P-SAM2": 1},
}


def load(row):
    return {r["seq"]: r for r in csv.DictReader(open(f"{T}/{row}/pedestrian_detailed.csv"))}


data = {r: load(r) for r in ROWS}
seqs = sorted(s for s in data[ROWS[0]] if s != "COMBINED")
assert len(seqs) == 25 and all(sorted(s for s in d if s != "COMBINED") == seqs for d in data.values())
rng = random.Random(123)
idx = np.array([[rng.randrange(len(seqs)) for _ in seqs] for _ in range(10000)])

print("== TrackEval COMBINED (and the mean over sequences)")
print(f"{'row':7} " + " ".join(f"{n:>15}" for _, _, n in METRICS) + " " + " ".join(f"{n:>7}" for _, n in AUX))
for r in ROWS:
    c = data[r]["COMBINED"]
    cells = [f"{float(c[m]) * s:7.2f}/{np.mean([float(data[r][q][m]) * s for q in seqs]):7.2f}" for m, s, _ in METRICS]
    print(f"{r:7} " + " ".join(cells) + " " + " ".join(f"{int(float(c[m])):7d}" for m, _ in AUX))
print("   (each cell: COMBINED / mean over the 25 sequences)")

for name, coef in COMP.items():
    print(f"\n== {name}  (mean over sequences, paired bootstrap 10,000, seed 123; COMBINED diff in braces)")
    for m, s, n in METRICS:
        d = np.array([sum(k * float(data[r][q][m]) for r, k in coef.items()) * s for q in seqs])
        comb = sum(k * float(data[r]["COMBINED"][m]) for r, k in coef.items()) * s
        bm = d[idx].mean(axis=1)
        lo, hi = np.percentile(bm, [2.5, 97.5])
        verdict = "above 0" if lo > 0 else "below 0" if hi < 0 else "includes 0"
        print(f"{n:5}: {d.mean():+7.2f} [{lo:+6.2f}, {hi:+6.2f}] {verdict:10}  {{COMBINED {comb:+.2f}}}  "
              f"up {int((d > 0).sum())}/25 down {int((d < 0).sum())}/25  "
              f"min {d.min():+.2f} ({seqs[d.argmin()]}) max {d.max():+.2f} ({seqs[d.argmax()]})")
