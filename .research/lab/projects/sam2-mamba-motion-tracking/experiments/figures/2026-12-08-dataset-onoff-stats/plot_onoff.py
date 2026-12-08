"""Plot survival curves from onoff_records.json (written by onoff_stats.py).
Usage: python3 -I plot_onoff.py <dir with onoff_records.json>
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.family"] = "Noto Sans CJK JP"
D = sys.argv[1]
R = json.load(open(os.path.join(D, "onoff_records.json")))
COL = {"DanceTrack": "#257de0", "MOT17": "#f47230", "MOT20": "#00b894", "SportsMOT": "#f2a600"}
TXT, GRID = "#191919", "#dddddd"


def collect(ds, lvl, key, edge=None):
    out = []
    for r in R[ds].values():
        for x in r["levels"][lvl]:
            if key == "gaps" and edge is not None:
                out += [g for g, e in zip(x["gaps"], x["gap_edge"]) if e == edge]
            elif key == "ngaps":
                out.append(len(x["gaps"]))
            else:
                out += x[key]
    return np.array(out)


def surv(ax, v, color, label, ls="-"):
    v = np.sort(v)
    xs = np.unique(v)
    ys = [100 * np.mean(v >= t) for t in xs]
    ax.step(xs, ys, where="post", color=color, lw=2, ls=ls, label=f"{label}（n={len(v)}）")


def refs(ax):
    for t, s, y in ((7, "L≥7：マスク記憶（直近6）の外", 97), (16, "L≥16：object pointer（直近15）の外", 90)):
        ax.axvline(t, color="#999999", lw=1, ls=":")
        ax.text(t * 1.06, y, s, fontsize=7.5, color="#666666", va="top")


def style(ax, title, xl, yl="割合 (%)"):
    ax.set_xscale("log")
    ax.set_ylim(0, 100)
    ax.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title(title, fontsize=10, color=TXT, loc="left")
    ax.set_xlabel(xl, fontsize=9)
    ax.set_ylabel(yl, fontsize=9)
    ax.tick_params(labelsize=8)


fig, axs = plt.subplots(2, 2, figsize=(11, 8.2))
ax = axs[0, 0]
for ds in ("DanceTrack", "MOT17", "MOT20"):
    surv(ax, collect(ds, "full", "gaps", edge=False), COL[ds], ds)
surv(ax, collect("SportsMOT", "full", "gaps", edge=True), COL["SportsMOT"], "SportsMOT（画面外→再入場）", ls="--")
refs(ax)
style(ax, "(a) 完全に見えない区間の長さ（画面内で隠れて戻る）", "見えなかったフレーム数 L", "L 以上の割合 (%)")
ax.legend(fontsize=7.5, frameon=False, loc="lower left")

ax = axs[0, 1]
for ds in COL:
    surv(ax, collect(ds, "half", "gaps"), COL[ds], ds)
refs(ax)
style(ax, "(b) 半分以上隠れる区間の長さ", "隠れていたフレーム数 L", "L 以上の割合 (%)")
ax.legend(fontsize=7.5, frameon=False, loc="lower left")

ax = axs[1, 0]
for ds in COL:
    surv(ax, collect(ds, "full", "on"), COL[ds], ds)
ax.axvline(8, color="#999999", lw=1, ls=":")
ax.text(8 * 1.06, 55, "8 フレーム", fontsize=7.5, color="#666666")
style(ax, "(c) 映り続ける長さ（完全に見えない区間で区切る）", "連続して見えているフレーム数 T", "T 以上の割合 (%)")
ax.legend(fontsize=7.5, frameon=False, loc="lower left")

ax = axs[1, 1]
for ds in COL:
    v = collect(ds, "half", "ngaps")
    xs = np.arange(0, 41)
    ax.step(xs, [100 * np.mean(v >= k) for k in xs], where="post", color=COL[ds], lw=2, label=f"{ds}（ID {len(v)}）")
ax.set_ylim(0, 100)
ax.grid(True, color=GRID, lw=0.6)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.set_title("(d) ID ごとの on/off の回数（半分以上隠れる区間の数）", fontsize=10, color=TXT, loc="left")
ax.set_xlabel("1つの ID が隠れて戻った回数 k（40 で打ち切り表示）", fontsize=9)
ax.set_ylabel("k 回以上の ID の割合 (%)", fontsize=9)
ax.tick_params(labelsize=8)
ax.legend(fontsize=7.5, frameon=False, loc="upper right")

fig.text(0.01, 0.005, "DanceTrack train+val 65系列（20 fps）／MOT17 train 7系列（14〜30 fps）／MOT20 train 4系列（25 fps）／SportsMOT train+val 90系列（25 fps）。\n"
         "「半分以上隠れる」は DanceTrack・SportsMOT では他の GT 枠との重なり（自分の面積の50%以上）による代用、MOT17/20 は visibility < 0.5。",
         fontsize=7, color="#666666")
fig.tight_layout(rect=(0, 0.035, 1, 1))
fig.savefig(os.path.join(D, "onoff_survival.png"), dpi=150)
print("saved", os.path.join(D, "onoff_survival.png"))
