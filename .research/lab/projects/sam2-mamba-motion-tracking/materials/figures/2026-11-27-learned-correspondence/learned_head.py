"""11/27 MTG資料用：学習ベースの対応ヘッド（spec 2026-11-17 の段階2，11/24 改訂案）の説明用の概念図．データは使っていない．
(a) 構成：どこが固定で，どこを学習するか．(b) 1つのマスの移動の直し方（基準案の移動 u0 ＋ 直し Δu → 双線形で W）．
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
TEXT, TEXT2 = "#191919", "#666666"
GRAYF, GRAYE = "#eeeeee", "#9a9a9a"      # 固定・学習なし
ORF, ORE = "#fde3d3", "#f47230"          # 学習する部品
BLUE = "#257de0"

fig = plt.figure(figsize=(9.5, 6.0))
ax = fig.add_axes([0.0, 0.0, 1.0, 1.0]); ax.set_xlim(0, 100); ax.set_ylim(0, 62); ax.axis("off")
figb = plt.figure(figsize=(5.6, 6.0))
bx = figb.add_axes([0.02, 0.06, 0.96, 0.86]); bx.axis("off")


def box(x, y, w, h, text, fc, ec, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=ec, lw=1.5))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=TEXT,
            fontweight="bold" if bold else "normal", linespacing=1.35)


def arrow(x1, y1, x2, y2, color=TEXT2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13, lw=1.4, color=color))


ax.text(1, 59, "構成（灰色＝固定・学習なし，オレンジ＝学習する部品）", fontsize=12, color=TEXT)
# 上の行：今の A-b と同じ部分＋基準案
box(2, 44, 19, 9, "前フレームと今フレームの\n画像の特徴（SAM2，固定）", GRAYF, GRAYE)
box(27, 44, 19, 9, "類似度の表（窓 ±7マス）\n今の A-b と同じ", GRAYF, GRAYE)
box(52, 44, 21, 9, "基準案の移動 $u_0$\n（9×9 ブロックの平行移動）", GRAYF, GRAYE)
arrow(21.8, 48.5, 26.2, 48.5); arrow(46.8, 48.5, 51.2, 48.5)
# ヘッド
box(2, 22, 30, 15, "ヘッドへの入力\n・$u_0$ の周り 5×5 の類似度\n・今フレームの見た目の特徴\n・$u_0$，類似度の1位と2位の差", GRAYF, GRAYE, fs=9.5)
box(38, 24, 21, 11, "3×3 畳み込み ×4\n（約12万パラメータ）", ORF, ORE, bold=True)
box(65, 24, 20, 11, "直し Δu（±1マスまで）\n信頼度 c（記録だけ）", ORF, ORE)
arrow(62.5, 43.2, 17, 37.6)              # u0 → 入力
arrow(32.6, 29.5, 37.2, 29.5)
arrow(59.8, 29.5, 64.2, 29.5)
# 下の行：合成して W，運ぶ
box(38, 4, 21, 11, "移動 u ＝ $u_0$ ＋ Δu\n→ 双線形で W を作る", GRAYF, GRAYE)
box(65, 4, 20, 11, "W に沿って Mamba の\nstate を運ぶ（今と同じ）", GRAYF, GRAYE)
arrow(75, 23.2, 52, 15.8)                # Δu → u
arrow(59.8, 9.5, 64.2, 9.5)
ax.text(88.5, 29.5, "学習前は\nΔu ＝ 0\n（基準案と\n同じ）", fontsize=9, color=TEXT2, va="center")

# (b) 1マスの移動
bx.set_title("1つのマス p の移動の直し方（前フレームの上）", loc="left", fontsize=12, color=TEXT)
N = 6
for i in range(N):
    for j in range(N):
        bx.add_patch(Rectangle((j, i), 1, 1, fc="#e8f1fc", ec="#b9c9dc", lw=0.8))
p = (1.5, 1.5)                       # マス p（今フレームの同じ位置）
u0 = (2.0, 2.0)                      # 基準案の移動（ブロック単位で選んだ値の例）
du = (0.6, -0.35)                     # 学習で足す直し（例）
tip0 = (p[0] + u0[0], p[1] + u0[1])
tip = (tip0[0] + du[0], tip0[1] + du[1])
bx.add_patch(Rectangle((1, 1), 1, 1, fc="none", ec=TEXT, lw=1.6, ls="--"))
bx.text(1.5, 0.75, "マス p の位置", ha="center", va="top", fontsize=9, color=TEXT)
# 双線形の4マス
import math
cx0, cy0 = math.floor(tip0[0] + du[0] - 0.5), math.floor(tip0[1] + du[1] - 0.5)  # 移動先を囲む4つのマスの中心
for (cx, cy) in [(cx0, cy0), (cx0 + 1, cy0), (cx0, cy0 + 1), (cx0 + 1, cy0 + 1)]:
    bx.add_patch(Rectangle((cx, cy), 1, 1, fc="#cfe2f8", ec=BLUE, lw=1.4))
bx.add_patch(FancyArrowPatch(p, tip0, arrowstyle="-|>", mutation_scale=12, lw=1.6, color=GRAYE, ls="--"))
bx.add_patch(FancyArrowPatch(tip0, tip, arrowstyle="-|>", mutation_scale=12, lw=2.2, color=ORE))
bx.add_patch(FancyArrowPatch(p, tip, arrowstyle="-|>", mutation_scale=12, lw=1.8, color=BLUE))
bx.plot(*tip, "o", ms=7, color=BLUE, mec="white", mew=1.5, zorder=5)
bx.text(2.35, 3.25, "$u_0$（基準案）", fontsize=9.5, color=TEXT2, ha="right")
bx.text(tip0[0] + 0.15, tip0[1] + 0.2, "Δu（学習）", fontsize=9.5, color=ORE, ha="left", va="bottom")
bx.text(4.2, 2.8, "u ＝ $u_0$ ＋ Δu", fontsize=9.5, color=BLUE, ha="left", va="top")
bx.text(5.15, 5.6, "移動先の周り4マスから\n距離に応じた重みで引く（W）", fontsize=9, color=TEXT, ha="right", va="top")
bx.set_xlim(-0.2, N + 0.2); bx.set_ylim(-0.6, N + 0.2); bx.set_aspect("equal")
bx.text(-0.1, -0.5, "マスは 64×64 の特徴のマス（6×6 に切り出した例）．移動の値は説明用の例", fontsize=8.5, color=TEXT2)

fig.savefig("01a-learned-head-structure.png", dpi=200, bbox_inches="tight", facecolor="white")
figb.savefig("01b-learned-head-cell.png", dpi=200, bbox_inches="tight", facecolor="white")
