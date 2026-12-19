"""中間発表（12/21）3枚目：DanceTrack の「完全に見えない区間」の長さの分布（棒グラフ）。
入力は 12/08 の集計 onoff_records.json（GT だけから数えたもの）。全区間（画面端を含む）を数える。
使い方: python3 plot_dancetrack_occlusion.py
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "../../../../experiments/figures/2026-12-08-dataset-onoff-stats/onoff_records.json")
for f in font_manager.findSystemFonts():
    if "NotoSansCJK-Regular" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"

d = json.load(open(SRC))["DanceTrack"]
gaps = [g for s in d.values() for r in s["levels"]["full"] for g in r["gaps"]]
bins = [("1〜2", 1, 2), ("3〜6", 3, 6), ("7〜15", 7, 15), ("16〜40", 16, 40), ("41以上", 41, 10**9)]
n = len(gaps)
share = [100 * sum(lo <= g <= hi for g in gaps) / n for _, lo, hi in bins]
ge16 = 100 * sum(g >= 16 for g in gaps) / n
print(f"区間 {n}、" + "、".join(f"{b[0]} {s:.1f}%" for b, s in zip(bins, share)) + f"、16以上 {ge16:.1f}%")

GRAY, BLUE, TXT, SUB = "#b8b8b8", "#257de0", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
cols = [GRAY, GRAY, GRAY, BLUE, BLUE]
x = range(len(bins))
ax.bar(x, share, width=0.62, color=cols, edgecolor="white", linewidth=2)
for i, s in zip(x, share):
    ax.text(i, s + 0.8, f"{s:.1f}%", ha="center", va="bottom", fontsize=13, color=TXT)
ax.axvline(2.5, color=SUB, linestyle="--", linewidth=1.2)
ax.text(2.55, max(share) * 0.98, "SAM2 の参照範囲の外\n（16フレーム＝0.8秒以上）", ha="left", va="top", fontsize=12, color=TXT)
ax.text(3.5, share[3] + 6.5, f"計 {ge16:.1f}%", ha="center", fontsize=15, color=BLUE, fontweight="bold")
ax.set_xticks(list(x), [b[0] for b in bins], fontsize=13, color=TXT)
ax.set_xlabel("見えない区間の長さ（フレーム、20fps）", fontsize=13, color=TXT)
ax.set_ylabel("区間の割合（%）", fontsize=13, color=TXT)
ax.set_ylim(0, max(share) * 1.25)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"):
    ax.spines[sp].set_color(SUB)
ax.tick_params(colors=SUB)
ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8); ax.set_axisbelow(True)
ax.set_title(f"DanceTrack：一度見えなくなってから再び現れるまでの長さ（train+val 65系列、{n:,}区間）", fontsize=12, color=TXT, loc="left")
fig.tight_layout()
out = os.path.join(HERE, "dancetrack_occlusion_length.png")
fig.savefig(out, facecolor="white"); print(out)
