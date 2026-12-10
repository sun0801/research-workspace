"""Where does T-BS's DanceTrack gain over T-0 / T-Ab come from? (2026-12-02, read-only analysis)

Tracker IDs equal GT IDs (each object is prompted with its GT box at its first appearance), so every
(frame, id) from the id's first GT frame onward can be classified directly:
  visible & output : ok (IoU with own GT >= 0.5) / swap (own < 0.5, some other GT >= 0.5) / bad (both < 0.5)
  visible & none   : miss
  absent  & output : ghost_other (IoU with some other GT >= 0.5) / ghost (no GT >= 0.5)
  absent  & none   : silent
Also per-sequence motion stats for H3 (GT box centre speed normalised by box height; overlap between GT boxes).

  python decompose_fill.py > decompose_fill.txt  (same as decompose.py; threshold 0 runs with the fill_hole post-processing, 12/09-10)
"""
import collections
import csv
import os

import numpy as np
from scipy.stats import spearmanr

W = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt"
TE = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_tiny_20261209_fill/trackeval_fill25"  # tiny_T0/TAb/TBS -> trackeval_all/*_fill
GT = f"{W}/data/DanceTrack/val/val"
CONDS = ["T0", "TAb", "TBS"]
CATS = ["ok", "swap", "bad", "miss", "ghost_other", "ghost", "silent"]


def load(path):
    d = collections.defaultdict(dict)  # frame -> id -> box xywh
    for r in np.loadtxt(path, delimiter=",", ndmin=2):
        d[int(r[0])][int(r[1])] = r[2:6]
    return d


def iou(a, b):
    ax2, ay2, bx2, by2 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw = max(0.0, min(ax2, bx2) - max(a[0], b[0]))
    ih = max(0.0, min(ay2, by2) - max(a[1], b[1]))
    inter = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


def hota(c, s):
    return {r["seq"]: r for r in csv.DictReader(open(f"{TE}/tiny_{c}/pedestrian_detailed.csv"))}[s]


seqs = sorted(f[:-4] for f in os.listdir(f"{TE}/tiny_T0/data"))
tot = {c: collections.Counter() for c in CONDS}
per = {}
# per-(frame,id) speed bucket: ok rate by own-motion speed (visible frames only)
speed_ok = {c: collections.defaultdict(lambda: [0, 0]) for c in CONDS}
BINS = [0, 0.01, 0.02, 0.04, 0.08, 1e9]
motion = {}
for s in seqs:
    g = load(f"{GT}/{s}/gt/gt.txt")
    nf = max(g)
    first = {}
    for f in sorted(g):
        for k in g[f]:
            first.setdefault(k, f)
    # GT motion: centre displacement between consecutive visible frames / box height
    spd, ov = [], []
    sp_of = {}
    for f in sorted(g):
        for k, b in g[f].items():
            if f - 1 in g and k in g[f - 1]:
                p = g[f - 1][k]
                v = np.hypot(b[0] + b[2] / 2 - p[0] - p[2] / 2, b[1] + b[3] / 2 - p[1] - p[3] / 2) / max(b[3], 1)
                spd.append(v)
                sp_of[(f, k)] = v
        bs = list(g[f].values())
        for i in range(len(bs)):
            ov.append(max([iou(bs[i], bs[j]) for j in range(len(bs)) if j != i] or [0.0]))
    nvis = sum(len(g[f]) for f in g)
    nslots = sum(nf - first[k] + 1 for k in first)
    motion[s] = dict(speed_mean=np.mean(spd), speed_p90=np.percentile(spd, 90), overlap_mean=np.mean(ov),
                     crowd_frac=np.mean(np.array(ov) > 0.3), absent_frac=1 - nvis / nslots, n_ids=len(first))
    per[s] = {}
    for c in CONDS:
        p = load(f"{TE}/tiny_{c}/data/{s}.txt")
        cnt = collections.Counter()
        for k, f0 in first.items():
            for f in range(f0, nf + 1):
                gk = g.get(f, {}).get(k)
                pk = p.get(f, {}).get(k)
                others = [b for j, b in g.get(f, {}).items() if j != k]
                if gk is not None:
                    if pk is None:
                        cat = "miss"
                    else:
                        io = iou(pk, gk)
                        oo = max([iou(pk, b) for b in others] or [0.0])
                        cat = "ok" if io >= 0.5 else ("swap" if oo >= 0.5 else "bad")
                    if (f, k) in sp_of:
                        bi = np.searchsorted(BINS, sp_of[(f, k)], side="right") - 1
                        speed_ok[c][bi][0] += cat == "ok"
                        speed_ok[c][bi][1] += 1
                else:
                    if pk is None:
                        cat = "silent"
                    else:
                        oo = max([iou(pk, b) for b in others] or [0.0])
                        cat = "ghost_other" if oo >= 0.5 else "ghost"
                cnt[cat] += 1
        per[s][c] = cnt
        tot[c] += cnt

print("== totals over 25 sequences ((frame,id) slots from each id's first GT frame)")
print("cond " + " ".join(f"{k:>11}" for k in CATS))
for c in CONDS:
    print(f"{c:4} " + " ".join(f"{tot[c][k]:>11d}" for k in CATS))
for a, b in [("T0", "TBS"), ("TAb", "TBS"), ("T0", "TAb")]:
    print(f"{b}-{a} " + " ".join(f"{tot[b][k] - tot[a][k]:>+11d}" for k in CATS))

print("\n== per sequence, T-BS - T-0: dHOTA and category deltas; outputs = ok+swap+bad+ghost_other+ghost")
print("seq   dHOTA   d_ok d_swap  d_bad d_miss d_ghO d_ghost absent_frac speed crowd")
rows = []
for s in seqs:
    dh = (float(hota("TBS", s)["HOTA___AUC"]) - float(hota("T0", s)["HOTA___AUC"])) * 100
    d = {k: per[s]["TBS"][k] - per[s]["T0"][k] for k in CATS}
    rows.append((dh, s, d))
for dh, s, d in sorted(rows):
    m = motion[s]
    print(f"{s[-4:]} {dh:+6.2f} " + " ".join(f"{d[k]:+6d}" for k in ["ok", "swap", "bad", "miss", "ghost_other", "ghost"])
          + f"   {m['absent_frac']:.3f}     {m['speed_mean']:.4f} {m['crowd_frac']:.3f}")

print("\n== H3: Spearman over 25 sequences (motion stat vs dHOTA)")
for a in ["T0", "TAb"]:
    dh = [(float(hota("TBS", s)["HOTA___AUC"]) - float(hota(a, s)["HOTA___AUC"])) * 100 for s in seqs]
    for key in ["speed_mean", "speed_p90", "overlap_mean", "crowd_frac", "absent_frac", "n_ids"]:
        r, pv = spearmanr([motion[s][key] for s in seqs], dh)
        print(f"TBS-{a:3} vs {key:12}: rho={r:+.2f} p={pv:.3f}")
    base = [float(hota(a, s)["HOTA___AUC"]) * 100 for s in seqs]
    r, pv = spearmanr(base, dh)
    print(f"TBS-{a:3} vs base HOTA   : rho={r:+.2f} p={pv:.3f}")

print("\n== H3 frame level: ok rate on visible (frame,id) by own GT speed (centre shift / box height per frame)")
print("speed bin        n      T0     TAb     TBS  TBS-T0  TBS-TAb")
for bi in range(len(BINS) - 1):
    n = speed_ok["T0"][bi][1]
    r = {c: speed_ok[c][bi][0] / max(speed_ok[c][bi][1], 1) * 100 for c in CONDS}
    print(f"[{BINS[bi]:.2f},{min(BINS[bi + 1], 9):.2f}) {n:8d} {r['T0']:7.2f} {r['TAb']:7.2f} {r['TBS']:7.2f} {r['TBS'] - r['T0']:+7.2f} {r['TBS'] - r['TAb']:+7.2f}")
