"""12/11 MTG資料用の説明用の概念図（データは使っていない）．spec 2026-11-17 の 12/09 版（3.2・3.3・5章）に合わせる．
（00 は method2_overview_from_midterm.py で，中間発表の図から作る）
01：学習ベース（簡易版）の中身（基準案＝緑，学習するヘッド＝紫，運ぶ移動＝青）．
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Polygon, Ellipse, Rectangle

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
TEXT, TEXT2 = "#191919", "#5f6b76"
GRAYF, GRAYE = "#f3f5f7", "#8a96a3"
TEALF, TEALE, TEAL = "#e8f5f2", "#138a7a", "#0f7a6b"
PURF, PURE, PUR = "#efe8fd", "#8b5cf6", "#7c4ddb"
BLUF, BLUE = "#eaf1fd", "#2f6fe0"
ORF, ORE = "#fde3d3", "#f47230"
SAMF, SAME = "#eaf6f1", "#3aa58a"


def mkbox(ax, x, y, w, h, fc, ec, lw=1.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fc, ec=ec, lw=lw))


def txt(ax, x, y, s, fs=11, color=TEXT, bold=False, **kw):
    ax.text(x, y, s, fontsize=fs, color=color, fontweight="bold" if bold else "normal", ha=kw.pop("ha", "center"),
            va=kw.pop("va", "center"), linespacing=1.35, **kw)


def line(ax, pts, color=TEXT2, lw=1.6, arrow=True, ls="-"):
    xs, ys = zip(*pts)
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, solid_capstyle="round")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>" if arrow else "-", mutation_scale=14, lw=lw,
                                 color=color, ls=ls, shrinkA=0, shrinkB=0))


# ---------------- 01：学習ベース（簡易版）の中身 ----------------
fig = plt.figure(figsize=(7.6, 8.4))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 76); ax.set_ylim(0, 84); ax.axis("off")

mkbox(ax, 10, 74, 56, 6, GRAYF, GRAYE); txt(ax, 38, 77, "今フレームと前フレームの画像の特徴（SAM2，固定）")
mkbox(ax, 10, 61, 56, 8, GRAYF, GRAYE)
txt(ax, 38, 66.3, "局所の類似度 C（cos）"); txt(ax, 38, 63.2, "窓 15×15 パッチの 225 候補 × 64×64 パッチ", fs=9.5, color=TEXT2)
line(ax, [(38, 73.6), (38, 69.4)])

mkbox(ax, 2, 44, 27, 10, TEALF, TEALE)
txt(ax, 15.5, 50.6, "基準案（学習なし）", bold=True); txt(ax, 15.5, 47.0, "9×9 パッチで類似度を平均し，\n最大になる平行移動", fs=9, color=TEXT2)
mkbox(ax, 41, 44, 33, 10, GRAYF, GRAYE)
txt(ax, 57.5, 51.2, "ヘッドへの入力（29 × 64×64）"); txt(ax, 57.5, 47.0, "$u_0$ の周り 5×5 の類似度（25）\n$u_0$（2），$u_0$ と整数の移動のずれ（2）", fs=8.8, color=TEXT2)
line(ax, [(22, 60.6), (22, 54.4)]); line(ax, [(54, 60.6), (54, 54.4)])
line(ax, [(29.4, 49), (40.6, 49)])                     # u0 → 入力
mkbox(ax, 41, 28, 33, 10, PURF, PURE, lw=1.8)
txt(ax, 57.5, 34.6, "位置の直しのヘッド", bold=True); txt(ax, 57.5, 31.0, "学習する CNN（3×3 conv ×4，約9.2万）\n最後の層は 0 から → 学習前は Δu＝0", fs=8.8, color=PUR)
line(ax, [(57.5, 43.6), (57.5, 38.4)])

ax.add_patch(Circle((38, 19), 2.6, fc="white", ec=TEXT2, lw=1.6)); txt(ax, 38, 19, "＋", fs=15)
line(ax, [(15.5, 43.6), (15.5, 19), (35.3, 19)])     # u0 → ＋
txt(ax, 13.2, 31, "$u_0$", fs=15, color=TEAL, bold=True)
line(ax, [(57.5, 27.6), (57.5, 19), (40.7, 19)])     # Δu → ＋
txt(ax, 61.5, 23, "Δu（±1パッチまで）", fs=12, color=PUR, bold=True, ha="left")
mkbox(ax, 10, 2, 56, 10, BLUF, BLUE, lw=1.8)
txt(ax, 38, 8.6, "u ＝ $u_0$ ＋ Δu", fs=14, bold=True); txt(ax, 38, 4.8, "前フレームの state を u の位置から引いて（双線形），temporal Mamba へ", fs=9.5, color=TEXT2)
line(ax, [(38, 16.2), (38, 12.4)])
fig.savefig("01-learned-joint-structure.png", dpi=200, bbox_inches="tight", facecolor="white")
