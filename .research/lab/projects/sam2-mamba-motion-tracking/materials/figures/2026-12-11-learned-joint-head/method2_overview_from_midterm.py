"""12/11 MTG資料用：中間発表の「提案手法2」のスライドの図（SAM2 の中を拡大した図）を切り出し，位置合わせの箱を足した図．
元の図：papers/2026-midterm/figures/2026-10-13-midterm-diagrams/png/11-method2.png（ユーザーの中間発表の自作図．LibreOffice で書き出したもの）．
足したもの：上の青い箱（位置合わせ），前フレームの state の箱，画像の特徴からの破線．左上の「SAM2 の中（拡大）」を「SAM2（固定）」に，
「追加（手法2）」を Temporal Mamba の下に移した．
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from PIL import Image
import numpy as np

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
SRC = Path(__file__).resolve().parents[3] / "papers/2026-midterm/figures/2026-10-13-midterm-diagrams/png/11-method2.png"
RED, BLUE, BLUF, GRAYF, GRAYE, TEXT2 = "#c00000", "#2f6fe0", "#eaf1fd", "#f3f5f7", "#8a96a3", "#4a5560"

crop = np.array(Image.open(SRC).convert("RGB").crop((95, 820, 2575, 1437)))
crop[0:13, 240:290] = 255                 # 手法1の図から来る矢印の先
crop[25:80, 30:400] = 255                 # 「SAM2 の中（拡大）」
crop[55:112, 1295:1565] = 255             # 「追加（手法2）」
H0, W = crop.shape[:2]
PAD = 400
canvas = np.full((H0 + PAD, W, 3), 255, np.uint8); canvas[PAD:] = crop
H = canvas.shape[0]

fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(canvas); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
ax.text(40, PAD + 52, "SAM2（Mamba 以外は固定）", fontsize=24, color=RED, fontweight="bold", va="center")
ax.text(1437, PAD + 335, "追加（手法2）", fontsize=24, color=RED, fontweight="bold", ha="center", va="center")


def box(x, y, w, h, fc, ec, lw=4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=28", fc=fc, ec=ec, lw=lw))


def arrow(p1, p2, ls="-", color="black", lw=4):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=40, lw=lw, color=color, ls=ls, shrinkA=0, shrinkB=0))


# 位置合わせ（今回）
box(1050, 40, 780, 190, BLUF, BLUE)
ax.text(1440, 100, "位置合わせ：前フレームの state を運ぶ", fontsize=26, fontweight="bold", ha="center", va="center")
ax.text(1440, 175, "今の各パッチが，前フレームのどこから state を引くか", fontsize=19, color=TEXT2, ha="center", va="center")
arrow((1437, 232), (1437, PAD + 124))
ax.text(1460, 300, "運んだ state で1歩進める", fontsize=18, color=TEXT2, va="center")
# 前フレームの state
box(1950, 70, 470, 130, GRAYF, GRAYE, lw=3)
ax.text(2185, 135, "前フレームの\nMamba の state（パッチごと）", fontsize=19, ha="center", va="center", linespacing=1.3)
arrow((1948, 135), (1832, 135))
# 画像の特徴（類似度に使う）
ax.plot([650, 650], [PAD + 108, 135], color=TEXT2, lw=4, ls="--")
arrow((650, 135), (1048, 135), ls="--", color=TEXT2)
ax.text(675, 165, "今・前フレームの画像の特徴\n（類似度に使う）", fontsize=18, color=TEXT2, va="top", linespacing=1.3)

fig.savefig("00-method2-alignment-overview.png", dpi=100, facecolor="white")
