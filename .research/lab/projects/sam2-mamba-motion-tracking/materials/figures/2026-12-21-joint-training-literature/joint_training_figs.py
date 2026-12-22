"""12/23 MTG 用の説明用の概念図（データは使っていない）．
中身の根拠：brainstorm メモ 2026-12-21-joint-training-literature.md と，12/19 の検討メモ・spec 案．
01：今の構成と，つないで学習するときの問題（データ・損失が別，argmax で勾配が切れる，入力のずれ）
02：交互更新の仕方の比較（GAN・WGAN・TTUR・Faster R-CNN・先生の案）
03：手法1を実際の出力で学び直す案（DAgger / DaD の考え方）（左：ループ，右：正解の付け方3通り）
04：選択（argmax）の扱い3通り
05：進め方の案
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
TEALF, TEALE, TEAL = "#e8f5f2", "#138a7a", "#0f7a6b"     # 手法1
PURF, PURE, PUR = "#efe8fd", "#8b5cf6", "#7c4ddb"        # 手法2
BLUF, BLUE = "#eaf1fd", "#2f6fe0"
ORF, ORE = "#fde3d3", "#f47230"
REDE = "#d93a3a"
OUT = "/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/materials/figures/2026-12-21-joint-training-literature/"


def canvas(w, h, W=100, H=None):
    H = H if H is not None else W * h / w
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    return fig, ax


def mkbox(ax, x, y, w, h, fc, ec, lw=1.6, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.0", fc=fc, ec=ec, lw=lw, ls=ls))


def txt(ax, x, y, s, fs=11, color=TEXT, bold=False, **kw):
    ax.text(x, y, s, fontsize=fs, color=color, fontweight="bold" if bold else "normal", ha=kw.pop("ha", "center"),
            va=kw.pop("va", "center"), linespacing=1.35, **kw)


def arrow(ax, p, q, color=TEXT2, lw=1.6, ls="-", rad=0.0, ms=14):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, lw=lw, color=color, ls=ls,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))


def save(fig, name):
    fig.savefig(OUT + name, dpi=200)
    plt.close(fig)


# ---------------- 01：今の構成と，つないで学習するときの問題 ----------------
fig, ax = canvas(11, 6.2, 110, 62)
# 推論の流れ（上段）
mkbox(ax, 3, 36, 26, 14, PURF, PURE, lw=1.8)
txt(ax, 16, 46, "SAM2 ＋ 手法2", bold=True)
txt(ax, 16, 41, "時間方向の Mamba（memory attention\nと mask decoder の間に入れる）", fs=9, color=PUR)
mkbox(ax, 37, 38, 20, 10, GRAYF, GRAYE)
txt(ax, 47, 44.6, "候補マスク 3つ")
txt(ax, 47, 40.8, "＋ 予測 IoU", fs=9, color=TEXT2)
arrow(ax, (29.4, 43), (36.6, 43))
mkbox(ax, 65, 36, 22, 14, GRAYF, GRAYE)
txt(ax, 76, 46.3, "選択（argmax）", bold=True)
txt(ax, 76, 40.6, "w × IoU（予測 box，候補の box）\n＋（1−w）× 予測 IoU", fs=8.6, color=TEXT2)
arrow(ax, (57.4, 43), (64.6, 43))
mkbox(ax, 65, 54, 22, 6.5, TEALF, TEALE, lw=1.8)
txt(ax, 76, 57.3, "手法1：Mamba の動き予測", fs=10, bold=True, color=TEAL)
arrow(ax, (76, 53.6), (76, 50.4), color=TEAL)
txt(ax, 78, 52, "次の box", fs=8.5, color=TEAL, ha="left")
mkbox(ax, 94, 38, 13, 10, GRAYF, GRAYE)
txt(ax, 100.5, 43, "選んだ\nマスク")
arrow(ax, (87.4, 43), (93.6, 43))
# 選んだマスク → 記憶（SAM2 へ戻る），外接矩形 → 手法1
ax.plot([100.5, 100.5, 16, 16], [37.6, 31, 31, 35.6], color=PURE, lw=1.6)
arrow(ax, (16, 33), (16, 35.6), color=PURE)
txt(ax, 58, 29.2, "記憶に入れて次のフレームへ", fs=9, color=PUR)
ax.plot([107.4, 108.6, 108.6, 87.4], [43, 43, 57.3, 57.3], color=ORE, lw=1.6)
arrow(ax, (90, 57.3), (87.4, 57.3), color=ORE)
txt(ax, 100, 60.3, "外接矩形を入力に", fs=8.8, color=ORE)
# argmax で勾配が切れる
txt(ax, 76, 34.2, "× ここで勾配は通らない", fs=9.5, color=REDE, bold=True)
# 学習（下段）
ax.plot([2, 108], [24.5, 24.5], color=GRAYE, lw=1, ls=(0, (4, 3)))
txt(ax, 3, 22.3, "学習（今）：別々のデータ・損失で，別々に学習", fs=10, bold=True, ha="left", color=TEXT2)
mkbox(ax, 3, 3, 48, 15, PURF, PURE)
txt(ax, 27, 14.2, "手法2の学習", bold=True, color=PUR)
txt(ax, 27, 8.2, "MOSE のマスク（8 フレームの区間）\nfocal ＋ dice ＋ IoU の損失\n手法1なし，候補は予測 IoU 最大で選ぶ", fs=9, color=TEXT)
mkbox(ax, 58, 3, 49, 15, TEALF, TEALE)
txt(ax, 82.5, 14.2, "手法1の学習", bold=True, color=TEAL)
txt(ax, 82.5, 8.2, "DanceTrack の GT の box 列（窓 12）\n次の box との差分を smooth L1\n入力も GT（推論では選んだ候補の box）", fs=9, color=TEXT)
save(fig, "01-current-structure.png")


# ---------------- 02：交互更新の仕方の比較 ----------------
fig, ax = canvas(11, 7.0, 110, 70)
rows = [
    ("GAN\n（Goodfellow 2014）", "D を k 回 → G を 1 回（論文の実験は k＝1）", "目的は1つ（minimax）．\n収束の命題は「各回 D が最適に届く」を仮定"),
    ("WGAN\n（Arjovsky 2017）", "critic を 5 回 → G を 1 回", "目的は1つ．証明なし"),
    ("TTUR\n（Heusel 2017）", "交互ではなく同時．学習率だけ分ける", "学習率の比 → 0 などの条件で\n局所的な均衡に収束"),
    ("Faster R-CNN\n（Ren 2015）", "各段を最後まで学習して4段で交互", "保証なし．\n交互を増やしても改善はわずか"),
    ("先生の案", "片方を固定し，約10ステップずつ交互", "目的は和として立てられるが，argmax で\n勾配を切るので各更新はその勾配でない"),
]
x0, x1 = 22, 70
txt(ax, (x0 + x1) / 2, 61.5, "更新ステップ →", fs=9.5, color=TEXT2)
txt(ax, 89, 61.5, "収束の扱い", fs=9.5, color=TEXT2)
y = 55
for i, (name, desc, conv) in enumerate(rows):
    txt(ax, 11, y, name, fs=9.5, bold=(i == 4))
    if i == 0:      # D, G 交互（k=1）
        segs = [(TEAL if j % 2 == 0 else PURE, 2.6) for j in range(16)]
    elif i == 1:    # critic 5 : G 1
        segs = []
        for _ in range(8):
            segs += [(TEAL, 1.0)] * 5 + [(PURE, 1.0)]
        segs = segs[:46]
    elif i == 3:    # 4-step
        segs = [(TEAL, 14), (PURE, 14), (TEAL, 10), (PURE, 10)]
    elif i == 4:    # 10 step ずつ
        segs = [(TEAL if j % 2 == 0 else PURE, 6) for j in range(8)]
    if i == 2:
        ax.add_patch(Rectangle((x0, y + 0.6), x1 - x0, 2.2, fc=TEAL, ec="white", lw=0.5, alpha=0.95))
        ax.add_patch(Rectangle((x0, y - 2.8), x1 - x0, 2.2, fc=PURE, ec="white", lw=0.5, alpha=0.55))
        txt(ax, x1 + 0.6, y + 1.7, "速い", fs=7.5, color=TEAL, ha="left")
        txt(ax, x1 + 0.6, y - 1.7, "遅い", fs=7.5, color=PUR, ha="left")
    else:
        xx = x0
        for c, wseg in segs:
            if xx >= x1:
                break
            wseg = min(wseg, x1 - xx)
            ax.add_patch(Rectangle((xx, y - 2.2), wseg, 4.4, fc=c, ec="white", lw=0.8))
            xx += wseg
    txt(ax, (x0 + x1) / 2, y - 5.2, desc, fs=8.6, color=TEXT2)
    txt(ax, 75, y, conv, fs=8.6, ha="left", color=REDE if i == 4 else TEXT)
    if i < 4:
        ax.plot([2, 108], [y - 7.6, y - 7.6], color="#e3e7eb", lw=0.8)
    y -= 12
if True:
    ax.add_patch(Rectangle((3, 66.4), 3, 2.2, fc=TEAL, ec="white")); txt(ax, 7, 67.5, "片方（D・RPN・手法1 など）", fs=8.5, ha="left")
    ax.add_patch(Rectangle((40, 66.4), 3, 2.2, fc=PURE, ec="white")); txt(ax, 44, 67.5, "もう片方（G・検出器・手法2 など）", fs=8.5, ha="left")
save(fig, "02-alternating-schemes.png")


# ---------------- 03：実際の出力で学び直す＝DAgger / DaD の1周目 ----------------
fig, ax = canvas(12.8, 6.4, 128, 64)
txt(ax, 31, 61, "(左) 学び直しのループ（DAgger・DaD の考え方）", fs=10.5, bold=True)
steps = [
    (31, 52, "① 今の手法1＋手法2で\nDanceTrack train を回す", GRAYF, GRAYE),
    (50, 37, "② 選んだ候補の box 列を集める\n（＝推論での手法1の入力）", GRAYF, GRAYE),
    (31, 22, "③ 正解を付ける\n（右の (a)〜(c) を比べる）", GRAYF, GRAYE),
    (13, 37, "④ 元の GT の box 列と混ぜて\n手法1を学び直す", TEALF, TEALE),
]
for (cx, cy, s, fc, ec) in steps:
    mkbox(ax, cx - 12, cy - 5, 24, 10, fc, ec)
    txt(ax, cx, cy, s, fs=8.4)
arrow(ax, (43.4, 52), (50, 42.4), rad=-0.3)
arrow(ax, (50, 31.6), (43.4, 22), rad=-0.3)
arrow(ax, (18.6, 22), (13, 31.6), rad=-0.3)
arrow(ax, (13, 42.4), (18.6, 52), rad=-0.3)
txt(ax, 31, 37, "spec 案は\n1周だけ", fs=9, color=ORE, bold=True)
txt(ax, 31, 10.5, "DAgger は，訪れた状態に正しいラベルを付けて\n全周ぶん集めて学び直す（実験では 5〜15 周）．\n今回は間に候補の選択が入るので，保証はそのまま移らない", fs=8.6, color=TEXT2)

ax.plot([64, 64], [4, 62], color="#e3e7eb", lw=1)
txt(ax, 96, 61, "(右) 正解の付け方3通り（x 座標だけの説明用の例）", fs=10.5, bold=True)


def X(v):
    return 70 + (v - 6) * 5.6


for yl, lab in [(46, "時刻 t"), (24, "時刻 t＋1")]:
    ax.plot([X(6), X(15)], [yl, yl], color=GRAYE, lw=1.2)
    for v in range(6, 16):
        ax.plot([X(v), X(v)], [yl - 0.6, yl + 0.6], color=GRAYE, lw=0.8)
    txt(ax, X(6), yl + 3.2, lab, fs=9, color=TEXT2, ha="left")
# 時刻 t
ax.plot([X(8)], [46], marker="o", ms=9, color=ORE)
ax.plot([X(10)], [46], marker="o", ms=9, mfc="white", mec=TEXT, mew=2)
txt(ax, X(8), 50.6, "入力（推定）\n8", fs=8.4, color=ORE)
txt(ax, X(10), 50.6, "GT\n10", fs=8.4)
# 時刻 t+1
ax.plot([X(12)], [24], marker="s", ms=9, mfc="white", mec=TEAL, mew=2)
ax.plot([X(13)], [24], marker="o", ms=9, mfc="white", mec=TEXT, mew=2)
txt(ax, X(12) - 1.5, 15.2, "最良候補 12", fs=8.4, color=TEAL, ha="right")
txt(ax, X(13) + 1.5, 15.2, "GT 13", fs=8.4, ha="left")
# 予測の矢印
arrow(ax, (X(8), 45.2), (X(11), 24.8), color=GRAYE, lw=1.6, ls="--")
arrow(ax, (X(8), 45.2), (X(12), 24.8), color=TEAL, lw=1.6)
arrow(ax, (X(8), 45.2), (X(13), 24.8), color=BLUE, lw=1.6)
txt(ax, X(11), 21, "(a)", fs=9, color=GRAYE, bold=True)
txt(ax, X(12), 21, "(c)", fs=9, color=TEAL, bold=True)
txt(ax, X(13), 21, "(b)", fs=9, color=BLUE, bold=True)
txt(ax, 68, 8.5, "(a) GT の動き 13 − 10 ＝ 3 → 8 ＋ 3 ＝ 11：動きは合うが，今のずれ（−2）が残る\n"
    "(b) 次の GT − 入力 13 − 8 ＝ 5 → 8 ＋ 5 ＝ 13：ずれも直して GT に届く\n"
    "(c) 最良候補 − 入力 12 − 8 ＝ 4 → 8 ＋ 4 ＝ 12：SAM2 が出せる候補に合わせる", fs=8.4, ha="left")
save(fig, "03-dagger-retrain.png")


# ---------------- 04：選択（argmax）の扱い3通り ----------------
fig, ax = canvas(12, 5.6, 120, 56)
cols = [
    (20, "選択を定数として扱う", "今の計画・Faster R-CNN・SAM2 自身", GRAYF, GRAYE, "小（今のまま）"),
    (60, "選択の損失で学習する（期待損失）", "MCL（SAM の最小損失）・ListNet に近い考え", TEALF, TEALE, "小〜中（候補を前もって計算）"),
    (100, "選択に勾配を通す（Gumbel・ST）", "Gumbel-Softmax・straight-through", ORF, ORE, "大（記憶を通した逆伝播）"),
]
for cx, title, sub, fc, ec, cost in cols:
    mkbox(ax, cx - 18, 3, 36, 50, "white", ec, lw=1.6)
    txt(ax, cx, 49.5, title, fs=10, bold=True)
    txt(ax, cx, 45.6, sub, fs=8.2, color=TEXT2)
    # 3候補
    for j in range(3):
        mkbox(ax, cx - 14 + j * 10, 34, 8, 6, GRAYF, GRAYE, lw=1.2)
        txt(ax, cx - 10 + j * 10, 37, f"候補{j + 1}", fs=8.2)
    txt(ax, cx - 17.5, 6.5, f"実装量：{cost}", fs=8.6, ha="left", color=TEXT)

# 列1：argmax
cx = 20
arrow(ax, (cx, 33.4), (cx, 28.6))
mkbox(ax, cx - 8, 23, 16, 5.2, GRAYF, GRAYE); txt(ax, cx, 25.6, "argmax", fs=9)
arrow(ax, (cx, 22.4), (cx, 18.6))
txt(ax, cx, 16, "選んだ1つ", fs=9)
txt(ax, cx, 11.5, "手法1は box の損失，手法2は\n選ばれたマスクの損失で，それぞれ学習", fs=8, color=TEXT2)
# 列2：CE
cx = 60
for j, s in enumerate(["0.2", "0.7", "0.1"]):
    txt(ax, cx - 10 + j * 10, 31.2, s, fs=8.4, color=TEAL)
txt(ax, cx + 17, 31.2, "p_i", fs=8, color=TEAL, ha="right", va="center")
mkbox(ax, cx - 14, 21, 28, 6.4, TEALF, TEALE, lw=1.2)
txt(ax, cx, 24.2, "Σ p_i（1 − q_i）\nq_i：候補 i と GT の box の IoU", fs=8.4)
arrow(ax, (cx, 29.6), (cx, 27.8), color=TEAL)
txt(ax, cx, 15.5, "勾配：手法1（または w）へ", fs=8.6, color=TEAL)
txt(ax, cx, 11.5, "手法1の役割が「box を当てる」から\n「候補に点を付ける」に変わる", fs=8, color=TEXT2)
# 列3：soft な混合
cx = 100
for j in range(3):
    arrow(ax, (cx - 10 + j * 10, 33.4), (cx, 28.6), color=ORE, lw=1.2)
mkbox(ax, cx - 10, 23, 20, 5.2, ORF, ORE, lw=1.2); txt(ax, cx, 25.6, "重みを付けて混ぜる", fs=8.6)
arrow(ax, (cx, 22.4), (cx, 18.6), color=ORE)
txt(ax, cx, 16, "記憶 → 後のフレームのマスク損失", fs=8.4)
txt(ax, cx, 11.5, "学習は soft，推論は hard でずれる．\n温度の調整が要る", fs=8, color=TEXT2)
save(fig, "04-selection-gradient.png")


# ---------------- 05：進め方の案 ----------------
fig, ax = canvas(13.2, 6.4, 132, 64)
CX = [15, 49, 83, 117]
heads = ["分析（12/22 に済み）", "交互学習 ①：手法1を更新", "交互学習 ②：手法2を更新", "交互学習 ③：間隔を縮める"]
for cx, h in zip(CX, heads):
    txt(ax, cx, 59, h, fs=9.6, bold=True, color=TEXT2)
cards = [
    (0, "top", GRAYF, GRAYE, "-", TEXT, "案0c：今の式で選べるかを数えた",
     "崩れた瞬間の選び損ね 1,036 回のうち\n予測＝GT なら救える 51%\nどこに置いても選べない 30%"),
    (0, "bot", GRAYF, GRAYE, "--", TEXT, "案0d：選択と記憶の選び方を分ける",
     "選択（SAM2／Mamba）×記憶の選び方\n（SAM2／SAMURAI）で低下の原因を分ける\nval 1行 約3時間．切り替えは未確認"),
    (1, "top", TEALF, TEALE, "-", TEAL, "案A：手法2を固定し，手法1を学び直す",
     "つないで追跡した出力（train）を入力に\n元の GT の box 列と混ぜる\nGPU 約9時間＋実装半日"),
    (1, "bot", GRAYF, GRAYE, "-", TEXT, "案N：GT にノイズ・欠損を入れる",
     "案A の対照．推論なし．\n幅の縮み・揺れ・欠損を案0a に合わせる\nGPU 約4時間"),
    (2, "top", PURF, PURE, "-", PUR, "案B：手法1を固定し，手法2を学び直す",
     "選択は定数として扱う\n記憶に入れる候補を手法1で選ぶ\n実装 1〜2日"),
    (2, "bot", TEALF, TEALE, "--", TEAL, "案D（別の手）：信じる重みを状況ごとに",
     "崩れた瞬間の約3割は今の式で選べない\n＝交互学習では直らない部分\nMamba は固定し MLP だけ学習．軽い"),
    (3, "top", PURF, PURE, "-", PUR, "案C：MOSE の同じ動画で短い間隔の交互",
     "手法1の教師は GT マスクの外接矩形\n学習の中でつないだ出力を作る\n実装 数日以上"),
    (3, "bot", TEALF, TEALE, "--", TEAL, "案E：選択の損失を足す",
     "期待損失 Σ p（1 − q）で学習\n手法1の役割が変わる（要相談）\n交互学習とは分けて評価"),
]
for col, row, fc, ec, ls, tc, title, body in cards:
    cx = CX[col]; y0 = 36 if row == "top" else 13
    mkbox(ax, cx - 13.5, y0, 27, 14, fc, ec, lw=1.7, ls=ls)
    txt(ax, cx, y0 + 10.6, title, fs=8.9, bold=True, color=tc)
    txt(ax, cx, y0 + 4.6, body, fs=7.9)
arrow(ax, (28.9, 43), (35.1, 43))
arrow(ax, (62.9, 43), (69.1, 43))
arrow(ax, (96.9, 43), (103.1, 43))
txt(ax, 66, 46, "交代", fs=7.6, color=TEXT2)
txt(ax, 100, 46, "効けば", fs=7.6, color=TEXT2)
ax.add_patch(FancyArrowPatch((49, 35.4), (49, 27.6), arrowstyle="<|-|>", mutation_scale=12, lw=1.4, color=TEXT2, ls="--"))
txt(ax, 50.5, 31.5, "比べる", fs=7.8, color=TEXT2, ha="left")
txt(ax, 66, 6.2, "上の段が本線：先生の案（片方を固定して交互に更新）を，大きな間隔の1往復（案A → 案B）から始め，効けば間隔を縮める（案C）．\n"
    "下の段は比較と別の手．破線＝相談しだい．GPU 時間は 12/11 の評価の実績からの見積もり（未確認）", fs=8.2, color=TEXT2)
save(fig, "05-plan-roadmap.png")
print("done")
