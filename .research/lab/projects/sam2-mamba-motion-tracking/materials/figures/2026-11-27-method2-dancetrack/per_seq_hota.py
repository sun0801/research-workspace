"""11/27 MTG資料用：手法2（A-b，Hiera-small）と同じ SAM2（Mamba なし）の，DanceTrack val 25系列の系列ごとの HOTA の差．
値は TrackEval の系列ごとの出力（HOTA___AUC）から取る．平均と95%区間は実験ログの値（paired bootstrap 10,000回・seed 123）．
使い方: python3 -I per_seq_hota.py <results/m2_dancetrack_20261125/trackeval25>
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

root = sys.argv[1]
load = lambda c: {r["seq"]: float(r["HOTA___AUC"]) * 100 for r in csv.DictReader(open(f"{root}/{c}/pedestrian_detailed.csv"))}
F, A = load("m2_F0"), load("m2_Ab")
seqs = [s for s in F if s != "COMBINED"]
assert sorted(seqs) == sorted(s for s in A if s != "COMBINED") and len(seqs) == 25
d = sorted(((A[s] - F[s]), s) for s in seqs)
mean = sum(x for x, _ in d) / len(d)
LO, HI = 0.18, 3.81  # 実験ログの95%区間
print(f"mean {mean:+.2f}  up {sum(x > 0 for x, _ in d)}/25  min {d[0]}  max {d[-1]}")

fig, ax = plt.subplots(figsize=(11, 4.2))
xs = range(len(d))
ax.bar(xs, [x for x, _ in d], width=0.72, color=[BLUE if x > 0 else ORANGE for x, _ in d], zorder=3)
ax.axhline(0, color=TEXT2, lw=1, zorder=2)
ax.axhspan(LO, HI, color=BLUE, alpha=0.12, lw=0, zorder=1)
ax.axhline(mean, color=BLUE, lw=1.5, ls="--", zorder=4)
ax.text(-0.4, HI + 0.4, f"平均 {mean:+.2f}（帯は95%区間 [{LO:+.2f}, {HI:+.2f}]）",
        ha="left", va="bottom", fontsize=10, color=TEXT)
ax.set_xticks(list(xs), [s.replace("dancetrack", "") for _, s in d], rotation=90, fontsize=8.5, color=TEXT2)
ax.set_xlabel("DanceTrack val の系列番号（差の小さい順）", color=TEXT2)
ax.set_ylabel("HOTA の差（手法2 − Mamba なし）", color=TEXT2)
ax.set_title("系列ごとの HOTA の差（青＝手法2で上がった17系列，オレンジ＝下がった8系列）",
             loc="left", fontsize=12, color=TEXT)
ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(colors=TEXT2)
ax.set_xlim(-0.8, len(d) - 0.2)
fig.savefig("01-per-seq-hota-diff.png", dpi=200, bbox_inches="tight", facecolor="white")
