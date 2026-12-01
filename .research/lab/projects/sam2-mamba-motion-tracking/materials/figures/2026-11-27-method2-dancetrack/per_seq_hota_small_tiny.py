"""11/27 MTG資料用：手法2と Mamba なしの，DanceTrack val 25系列の系列ごとの HOTA の差を，small（MOSE で追加学習した SAM2）と tiny（追加学習なし）で並べる．
値は TrackEval の系列ごとの出力（HOTA___AUC）から取る．平均と95%区間は実験ログの値（paired bootstrap 10,000回・seed 123）．
使い方: python3 -I per_seq_hota_small_tiny.py <small の trackeval25> <tiny の trackeval25>
"""
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e0e0e0"
BLUE, ORANGE = "#257de0", "#f47230"


def diffs(root, base, meth):
    load = lambda c: {r["seq"]: float(r["HOTA___AUC"]) * 100 for r in csv.DictReader(open(f"{root}/{c}/pedestrian_detailed.csv"))}
    F, A = load(base), load(meth)
    seqs = [s for s in F if s != "COMBINED"]
    assert sorted(seqs) == sorted(s for s in A if s != "COMBINED") and len(seqs) == 25
    return sorted(((A[s] - F[s]), s) for s in seqs), F["COMBINED"], A["COMBINED"]


panels = [
    ("small（MOSE で追加学習した SAM2）", *diffs(sys.argv[1], "m2_F0", "m2_Ab"), (0.18, 3.81)),
    ("tiny（追加学習なしの SAM2）", *diffs(sys.argv[2], "tiny_T0", "tiny_TAb"), (-2.44, 1.81)),
]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True, gridspec_kw={"wspace": 0.06})
for ax, (title, d, base, meth, (lo, hi)) in zip(axes, panels):
    mean = sum(x for x, _ in d) / len(d)
    up = sum(x > 0 for x, _ in d)
    print(f"{title}: HOTA {base:.2f} -> {meth:.2f}, mean {mean:+.2f}, up {up}/25, min {d[0][0]:+.2f}, max {d[-1][0]:+.2f}")
    xs = range(len(d))
    ax.bar(xs, [x for x, _ in d], width=0.72, color=[BLUE if x > 0 else ORANGE for x, _ in d], zorder=3)
    ax.axhline(0, color=TEXT2, lw=1, zorder=2)
    ax.axhspan(lo, hi, color=BLUE, alpha=0.12, lw=0, zorder=1)
    ax.axhline(mean, color=BLUE, lw=1.5, ls="--", zorder=4)
    ax.text(-0.4, 10.5, f"HOTA {base:.2f} → {meth:.2f}\n系列ごとの差の平均 {mean:+.2f}（帯は95%区間 [{lo:+.2f}, {hi:+.2f}]）\n上がった系列 {up}/25",
            ha="left", va="top", fontsize=9.5, color=TEXT)
    ax.set_xticks(list(xs), [s.replace("dancetrack", "") for _, s in d], rotation=90, fontsize=7.5, color=TEXT2)
    ax.set_title(title, loc="left", fontsize=12, color=TEXT)
    ax.set_xlabel("DanceTrack val の系列番号（差の小さい順）", color=TEXT2)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT2)
    ax.set_xlim(-0.8, len(d) - 0.2)
axes[0].set_ylabel("HOTA の差（手法2 − Mamba なし）", color=TEXT2)
axes[0].set_ylim(-12, 15)
fig.savefig("02-per-seq-hota-diff-small-tiny.png", dpi=200, bbox_inches="tight", facecolor="white")
