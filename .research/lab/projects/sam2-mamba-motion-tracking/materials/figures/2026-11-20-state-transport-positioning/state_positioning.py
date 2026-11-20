"""Concept figure for the 11/20 MTG: where per-cell temporal memory goes when the object moves (explanatory, not data).

The 64x64 map is drawn as 4x4. The object moves one cell to the right between t-1 and t.
  python state_positioning.py   # writes 00-state-transport-positioning.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.patches import FancyArrowPatch, Patch, Rectangle

rcParams["font.family"] = "Noto Sans CJK JP"
HERE = Path(__file__).resolve().parent
N = 4
CELL_COL, OBJ_COL, GRID = "#cde2fb", "#7fa7d9", "#7a7a7a"
STATE_COL, RNN_COL, MIX_COL = "#eb6834", "#8e5bb5", "#555555"
OBJ_PREV = [(1, 0), (1, 1), (2, 0), (2, 1)]  # (row, col) at t-1
SHIFT = 1  # object moves one cell to the right


def fmap(ax, x0, obj, label):
    for r in range(N):
        for c in range(N):
            ax.add_patch(Rectangle((x0 + c, r), 1, 1, fc=OBJ_COL if (r, c) in obj else CELL_COL, ec=GRID, lw=0.8))
    ax.text(x0 + N / 2, N + 0.3, label, ha="center", va="bottom", fontsize=12)


def arrow(ax, a, b, color, lw=1.6, rad=0.0, style="-|>"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=12, color=color, lw=lw,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=3, shrinkB=3))


def panel(ax, title, mem_col, follow, mix):
    obj_t = [(r, c + SHIFT) for r, c in OBJ_PREV]
    fmap(ax, 0, OBJ_PREV, "フレーム t−1")
    fmap(ax, 7, obj_t, "フレーム t")
    for r, c in OBJ_PREV:
        ax.add_patch(Rectangle((c + 0.3, r + 0.3), 0.4, 0.4, fc=mem_col))
        dc = c + (SHIFT if follow else 0)
        ax.add_patch(Rectangle((7 + dc + 0.3, r + 0.3), 0.4, 0.4, fc=mem_col))
        arrow(ax, (c + 0.5, r + 0.5), (7 + dc + 0.5, r + 0.5), mem_col, rad=-0.18 if r == 2 else 0.18)
    if mix:  # spatial mixing inside frame t (attention)
        for r in (1, 2):
            arrow(ax, (7 + 1.15, r + 0.5), (7 + 1.85, r + 0.5), MIX_COL, lw=1.2, style="<|-|>")
    ax.set_title(title, fontsize=13.5, pad=10, linespacing=1.5)
    ax.set_xlim(-0.5, 11.5); ax.set_ylim(-0.6, 5.2); ax.set_aspect("equal"); ax.axis("off")


def main():
    fig, axes = plt.subplots(1, 3, figsize=(21, 5.8))
    panel(axes[0], "記憶は位置に貼り付けたまま\nAUSM・イベントカメラのSSM（Mamba系）", STATE_COL, follow=False, mix=True)
    panel(axes[1], "位置ごとの記憶をflowで運ぶ\nBasicVSR・STGRU・Memory Warps（RNN系）", RNN_COL, follow=True, mix=False)
    panel(axes[2], "Mambaのstateを対応で運ぶ\n本研究（A-b・位置合わせ）。先行例は見つからなかった", STATE_COL, follow=True, mix=False)
    fig.legend(handles=[Patch(fc=CELL_COL, ec=GRID, label="特徴のマス（実際は64×64）"),
                        Patch(fc=OBJ_COL, ec=GRID, label="物体（t−1 → t で右へ1マス動く）"),
                        Patch(fc=STATE_COL, label="Mamba の state"),
                        Patch(fc=RNN_COL, label="RNN の hidden state"),
                        Patch(fc=MIX_COL, label="空間方向に混ぜる部品（attention）")],
               loc="lower center", ncol=5, fontsize=11.5, frameon=False)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.12, wspace=0.08)
    fig.savefig(HERE / "00-state-transport-positioning.png", dpi=110)


if __name__ == "__main__":
    main()
