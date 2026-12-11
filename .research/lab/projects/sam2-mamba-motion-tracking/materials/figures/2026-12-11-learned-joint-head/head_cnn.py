"""12/11 MTG資料用の説明用の概念図（データは使っていない）．spec 2026-11-17 の 12/09 版 5章のヘッド f_θ に合わせる．
02：位置の直しのヘッド（3×3 conv ×4）の層ごとの中身と受容野．入力 29ch，91,778 パラメータ．
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
TEXT, TEXT2 = "#191919", "#5f6b76"
GRAYF, GRAYE = "#f3f5f7", "#8a96a3"
PURF, PURE, PUR = "#efe8fd", "#8b5cf6", "#7c4ddb"
BLUF, BLUE = "#eaf1fd", "#2f6fe0"
GRID = "#b8c4d0"


def mkbox(ax, x, y, w, h, fc, ec, lw=1.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.0", fc=fc, ec=ec, lw=lw))


def txt(ax, x, y, s, fs=11, color=TEXT, bold=False, **kw):
    ax.text(x, y, s, fontsize=fs, color=color, fontweight="bold" if bold else "normal", ha=kw.pop("ha", "center"),
            va=kw.pop("va", "center"), linespacing=1.35, **kw)


def arrow(ax, x, y0, y1):
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle="-|>", mutation_scale=13, lw=1.5, color=TEXT2,
                                 shrinkA=0, shrinkB=0))


def rf_icon(ax, x, y, size, k, n=9):
    """n×n パッチの格子に，中心の k×k（受容野）を塗る．(x, y) は左下．"""
    c = size / n
    o = (n - k) // 2
    ax.add_patch(Rectangle((x + o * c, y + o * c), k * c, k * c, fc="#c9b6f7", ec="none"))
    for i in range(n + 1):
        ax.plot([x + i * c, x + i * c], [y, y + size], color=GRID, lw=0.6)
        ax.plot([x, x + size], [y + i * c, y + i * c], color=GRID, lw=0.6)
    ax.add_patch(Rectangle((x + o * c, y + o * c), k * c, k * c, fc="none", ec=PURE, lw=1.0))


fig = plt.figure(figsize=(7.6, 9.1))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 76); ax.set_ylim(5, 96); ax.axis("off")

BX, BW = 16, 58           # 箱の左端と幅（左に受容野の図）
H, STEP = 7.0, 10.6       # 箱の高さと間隔
tops = [92 - i * STEP for i in range(7)]

# 入力
y = tops[0] - H
mkbox(ax, BX, y, BW, H, GRAYF, GRAYE)
txt(ax, BX + BW / 2, y + 4.7, "入力：29 × 64×64（どれも勾配なし）", bold=True)
txt(ax, BX + BW / 2, y + 1.9, "$u_0$ の周り 5×5 の類似度 25ch・$u_0$ 2ch・$u_0$ と整数の移動のずれ 2ch", fs=8.8, color=TEXT2)

convs = [
    ("conv1（3×3）", "29 → 64 ch，GELU，padding 1", "16,768", 3, False),
    ("conv2（3×3）", "64 → 64 ch，GELU，padding 1", "36,928", 5, False),
    ("conv3（3×3）", "64 → 64 ch，GELU，padding 1", "36,928", 7, False),
    ("conv4（3×3）", "64 → 2 ch．重み・バイアスとも 0 から（学習前は Δu＝0）", "1,154", 9, True),
]
for i, (name, sub, prm, k, last) in enumerate(convs):
    y = tops[i + 1] - H
    arrow(ax, BX + BW / 2, tops[i] - H - 0.5, tops[i + 1] + 0.5)
    mkbox(ax, BX, y, BW, H, PURF, PURE, lw=1.8 if last else 1.4)
    txt(ax, BX + 2, y + 4.7, name, bold=True, ha="left")
    txt(ax, BX + 2, y + 1.9, sub, fs=9, color=PUR, ha="left")
    txt(ax, BX + BW - 1.5, y + 4.7, prm, fs=10.5, color=TEXT, ha="right")
    txt(ax, BX + BW - 1.5, y + 1.9, "パラメータ", fs=8, color=TEXT2, ha="right")
    rf_icon(ax, 3.2, y + 1.6, 5.4, k)
    txt(ax, 5.9, y + 0.3, f"受容野 {k}×{k}", fs=8, color=TEXT2)

# tanh
y = tops[5] - H
arrow(ax, BX + BW / 2, tops[4] - H - 0.5, tops[5] + 0.5)
mkbox(ax, BX, y, BW, H, GRAYF, GRAYE)
txt(ax, BX + BW / 2, y + 4.7, "1.0 × tanh", bold=True)
txt(ax, BX + BW / 2, y + 1.9, "直しを ±1パッチに収める", fs=9, color=TEXT2)

# 出力
y = tops[6] - H
arrow(ax, BX + BW / 2, tops[5] - H - 0.5, tops[6] + 0.5)
mkbox(ax, BX, y, BW, H, BLUF, BLUE, lw=1.8)
txt(ax, BX + BW / 2, y + 4.7, "出力 Δu：2 × 64×64", bold=True)
txt(ax, BX + BW / 2, y + 1.9, "パッチごとの縦・横の直し（u ＝ $u_0$ ＋ Δu で state を引く）", fs=9, color=TEXT2)

# 合計
ax.plot([BX - 14, BX + BW + 0.3], [17.5, 17.5], color=GRAYE, lw=0.8)
txt(ax, 3, 13.9, "パラメータ数（bias 込み）", fs=9, color=TEXT2, ha="left")
txt(ax, 3, 9.9, "91,778", fs=19, bold=True, ha="left")
txt(ax, 42, 13.9, "最後の層の受容野", fs=9, color=TEXT2, ha="left")
txt(ax, 42, 9.9, "9×9 パッチ", fs=19, bold=True, ha="left")

fig.savefig("02-head-cnn.png", dpi=200, bbox_inches="tight", facecolor="white")
