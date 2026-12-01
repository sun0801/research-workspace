"""11/27 MTG資料用：SAM2MOT 再現（S4，DanceTrack val 25系列）で，隠れていた長さ別に「別の ID に付いた」割合．
値は experiments/figures/2026-11-21-dancetrack-occlusion-id-keep/mot_occlusion_idkeep_out.txt の S4 をそのまま読む（新しい計算なし）．
使い方: python3 -I occlusion_switch.py <mot_occlusion_idkeep_out.txt>
"""
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
TEXT, TEXT2, GRID, BLUE = "#191919", "#666666", "#e0e0e0", "#257de0"

txt = open(sys.argv[1]).read()
s4 = txt.split("## S4")[1]
pat = re.compile(r"^\s*(\S+)\s+n=\s*(\d+).*switched\s+([\d.]+) \[\s*([\d.]+),\s*([\d.]+)\]", re.M)
rows = [(m.group(1), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5))) for m in pat.finditer(s4)]
names = {"control(0)": "隠れて\nいない", "1-2": "1〜2", "3-6": "3〜6", "7-15": "7〜15", "16-40": "16〜40", "41-∞": "41以上\n（2秒以上）"}
assert [r[0] for r in rows] == list(names), rows
for r in rows:
    print(r)

fig, ax = plt.subplots(figsize=(8.5, 4.4))
xs = list(range(len(rows)))
vals = [r[2] for r in rows]
ax.bar(xs, vals, width=0.62, color=BLUE, zorder=3)
ax.errorbar(xs, vals, yerr=[[r[2] - r[3] for r in rows], [r[4] - r[2] for r in rows]],
            fmt="none", ecolor=TEXT, elinewidth=1.2, capsize=4, zorder=4)
for x, r in zip(xs, rows):
    ax.text(x, r[4] + 0.5, f"{r[2]:.1f}%", va="bottom", ha="center", fontsize=9.5, color=TEXT)
ax.axvline(3.5, color=TEXT2, ls="--", lw=1)
ax.text(3.45, 33, "物体ごとのベクトル（object pointer）が\n残るのは15フレームまで →", fontsize=9, color=TEXT2, va="top", ha="right")
ax.set_xticks(xs, [names[r[0]] for r in rows], fontsize=10)
ax.set_xlabel("隠れていた長さ（フレーム，20 fps）", color=TEXT2)
ax.set_ylabel("再び見えたとき別の ID に付いた割合（%）", color=TEXT2)
ax.set_ylim(0, 35)
ax.set_title("隠れていた長さ別の ID の取り違え（SAM2MOT 再現，DanceTrack val 25系列）", loc="left", fontsize=12, color=TEXT)
ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(colors=TEXT2)
fig.savefig("01-occlusion-id-switch.png", dpi=200, bbox_inches="tight", facecolor="white")
