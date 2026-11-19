"""本番版の図（CPU・既存JSONのみ）。概念図 -> figures/final/，実験由来 -> experiments/figures/（2026-11-20-final-*）。
使い方: pptvenv/bin/python make_figs_final.py"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["font.size"] = 16
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["mathtext.fontset"] = "cm"
P = "/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/lab-study-quantization"
FIG = f"{P}/papers/2026-11-20-study-session/figures/final"
EXP = f"{P}/experiments/figures"
RES = "/mnt/HDD10TB-2/aburatani/quantization_handson/results"
BLUE, RED, GRAY, GREEN, ORANGE = "#2c6fbb", "#c0392b", "#888888", "#2e8b57", "#e08a1e"
M = json.load(open(f"{RES}/ptq_table.json"))["models"]


def save(fig, path):
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, text, fc="#eef3fa", ec=BLUE, fs=16, bold=False, color=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else None, color=color)


def arrow(ax, x0, y0, x1, y1, color="k", lw=2):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", lw=lw, color=color))


# ---- 共通の計算例: 範囲 [-1.0, 3.0]，4bit 非対称 ----
LO, HI, B = -1.0, 3.0, 4
S = (HI - LO) / (2 ** B - 1)
Z = int(round(-LO / S))
QMAX = 2 ** B - 1


def qdq(x):
    q = int(np.clip(round(x / S) + Z, 0, QMAX))
    return q, S * (q - Z)


GRID = [S * (k - Z) for k in range(QMAX + 1)]

# 1. 5段階評価のたとえ + 16 段階の番号と値
fig, axs = plt.subplots(2, 1, figsize=(12.5, 5.0), gridspec_kw=dict(height_ratios=[1, 1.25]))
ax = axs[0]
ax.set_xlim(0.4, 5.6); ax.set_ylim(-1, 1.6); ax.axis("off")
ax.hlines(0, 0.6, 5.4, color="k", lw=1)
for k in range(1, 6):
    ax.vlines(k, -0.12, 0.12, color=BLUE, lw=2.5)
    ax.text(k, -0.55, f"★{k}" if False else f"{k}", ha="center", fontsize=18, color=BLUE, fontweight="bold")
ax.plot([3.3], [0], "o", color=RED, ms=12)
ax.text(3.3, 0.55, "本当の満足度 3.3", ha="center", color=RED, fontsize=17)
ax.text(0.4, 1.35, "たとえ: 5 段階評価 ― 連続的な気持ちを「番号」に丸めて記録する（記録するのは 3）", fontsize=17, fontweight="bold")
ax = axs[1]
ax.set_xlim(-1.45, 3.3); ax.set_ylim(-1.5, 1.7); ax.axis("off")
ax.hlines(0, -1.3, 3.15, color="k", lw=1)
ax.vlines(GRID, -0.1, 0.1, color=BLUE, lw=2)
for k, g in enumerate(GRID):
    ax.text(g, -0.45, str(k), ha="center", fontsize=18, color=BLUE, fontweight="bold")
    ax.text(g, 0.28, f"{g:.2f}".replace("-", "−"), ha="center", fontsize=15, color="#333")
ax.text(0.5, -1.0, "青の 0〜15 は「段階の番号」（値ではない）", fontsize=16, color=BLUE)
ax.text(-1.45, 1.0, "各点の上は，その番号が表す実数", fontsize=16, color="#333")
ax.text(-1.45, 1.5, "4bit = 16 段階．範囲 −1.0〜3.0 を 16 個の番号で表す", fontsize=17, fontweight="bold")
ax.plot([0], [0], "v", color="k", ms=9)
ax.text(-0.1, -1.0, f"実数 0 = 番号 {Z}", ha="right", fontsize=16)
save(fig, f"{FIG}/f-steps-numbers.png")

# 2. 一様グリッド（x̂ 表記）
x0 = 0.5
q0, xh0 = qdq(x0)
fig, ax = plt.subplots(figsize=(14, 2.5))
ax.hlines(0, -1.3, 3.3, color="k", lw=1)
ax.vlines(GRID, -0.12, 0.12, color=BLUE, lw=2)
for k, g in enumerate(GRID):
    ax.text(g, -0.42, str(k), ha="center", fontsize=18, color=BLUE)
ax.plot([x0], [0], "o", color=RED, ms=11)
ax.plot([xh0], [0.0], "|", color=GREEN, ms=34, mew=3)
ax.text(x0 - 0.05, 0.4, "$x$ = 0.5", ha="right", color=RED, fontsize=21)
ax.text(xh0 + 0.05, 0.5, f"$\\hat{{x}}$ = {xh0:.3f}（$q$ = {q0}）", ha="left", color=GREEN, fontsize=21)
ax.plot([0], [0], "v", color="k", ms=10)
ax.text(0, -1.0, f"実数 0 ↔ 番号 $z$ = {Z}", ha="center", fontsize=20)
ax.set_xlim(-1.35, 3.35); ax.set_ylim(-1.35, 1.0); ax.axis("off")
save(fig, f"{FIG}/f-affine-grid.png")

# 3. 計算例: 丸め誤差とクリップ誤差（同じ範囲）
xa, xb = 0.5, 3.2
qa, xha = qdq(xa)
qb, xhb = qdq(xb)
fig, ax = plt.subplots(figsize=(11, 3.9))
ax.hlines(0, -1.3, 3.5, color="k", lw=1)
ax.vlines(GRID, -0.1, 0.1, color=BLUE, lw=2)
ax.axvspan(GRID[-1], 3.5, color=RED, alpha=0.08)
ax.text(3.2, -1.05, "範囲外（番号 15 を超える）", ha="center", fontsize=14, color=RED)
for x, xh, col, lab in ((xa, xha, GREEN, "丸め誤差"), (xb, xhb, RED, "クリップ誤差")):
    ax.plot([x], [0], "D", color=col, ms=10, zorder=5)
    ax.plot([xh], [0], "|", color=col, ms=30, mew=3)
    ax.annotate("", xy=(xh, 0.55), xytext=(x, 0.55), arrowprops=dict(arrowstyle="<->", color=col, lw=2))
    ax.text((x + xh) / 2, 0.7, f"{lab} {abs(x - xh):.3f}", ha="center", color=col, fontsize=16)
    ax.text(x, -0.4, f"$x$ = {x}", ha="center", color=col, fontsize=16)
ax.set_xlim(-1.35, 3.9); ax.set_ylim(-1.3, 1.3); ax.axis("off")
save(fig, f"{FIG}/f-round-clip-example.png")

# 4. 重みと活性
fig, ax = plt.subplots(figsize=(11, 4.4))
ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 4.4)
box(ax, 0.1, 2.9, 1.5, 0.9, "入力\n（画像）", fs=15)
box(ax, 2.6, 2.9, 2.0, 0.9, "層 1\n重み $W_1$", fc="#dfe9f6", fs=15)
box(ax, 5.6, 2.9, 2.0, 0.9, "層 2\n重み $W_2$", fc="#dfe9f6", fs=15)
box(ax, 8.6, 2.9, 2.0, 0.9, "出力", fs=15)
arrow(ax, 1.6, 3.35, 2.6, 3.35); arrow(ax, 4.6, 3.35, 5.6, 3.35); arrow(ax, 7.6, 3.35, 8.6, 3.35)
ax.text(4.1, 3.95, "活性 $a_1$", ha="center", color=ORANGE, fontsize=17, fontweight="bold")
ax.text(7.1, 3.95, "活性 $a_2$", ha="center", color=ORANGE, fontsize=17, fontweight="bold")
ax.text(0.1, 2.2, "重み（weight）: 学習で決まり，固定のパラメータ", fontsize=18, color=BLUE, fontweight="bold")
ax.text(0.1, 1.55, "活性（activation）: 入力ごとに変わる，層から層へ流れる値（中間出力・特徴マップ）", fontsize=18, color=ORANGE, fontweight="bold")
ax.text(0.1, 0.85, "活性化関数（ReLU・GELU）とは別物．論文の W8A8 の A，activation checkpointing と同じ語", fontsize=16)
ax.text(0.1, 0.25, "→ 活性は入力で変わるので，範囲を事前に知れない．較正が要る（後述）", fontsize=16, color=RED)
save(fig, f"{FIG}/f-weight-activation.png")

# 5. なぜ細かくするのか（原典の表 + たとえ）
mods = ["MobileNetV1", "MobileNetV2", "ResNet v1 50", "Inception v3"]
vals = {"per-layer（非対称）": [0.001, 0.001, 0.75, 0.78], "per-channel（対称）": [0.591, 0.698, 0.751, 0.78],
        "per-channel（非対称）": [0.704, 0.698, 0.752, 0.78], "FP（元のモデル）": [0.709, 0.719, 0.752, 0.78]}
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.4), gridspec_kw=dict(width_ratios=[1.5, 1]))
ax = axs[0]
w = 0.2
for k, ((lab, v), col) in enumerate(zip(vals.items(), (RED, "#7aa6d6", BLUE, GRAY))):
    ax.bar(np.arange(4) + (k - 1.5) * w, v, w, color=col, label=lab)
for x_ in (-0.3, 0.7):
    ax.annotate("0.001\n全滅", xy=(x_, 0.01), xytext=(x_ - 0.1, 0.9), ha="center", color=RED, fontsize=16, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED, lw=2))
ax.set_xticks(range(4)); ax.set_xticklabels(["Mobile\nNetV1", "Mobile\nNetV2", "ResNet\nv1 50", "Inception\nv3"], fontsize=16)
ax.set_ylabel("ImageNet top-1 精度（0〜1）", fontsize=16)
ax.set_ylim(0, 1.25)
ax.set_xlim(-0.8, 3.5)
ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
ax.legend(fontsize=14, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, framealpha=0.9)
ax = axs[1]
ax.axis("off"); ax.set_xlim(0, 6); ax.set_ylim(0, 6)
ax.text(0, 5.6, "たとえ: 1m 刻みの物差し 1 本", fontsize=20, fontweight="bold")
ax.hlines(3.5, 0.2, 5.8, color="k", lw=1.5)
for k in range(7):
    ax.vlines(0.2 + k * 0.9, 3.3, 3.7, color="k", lw=1.5)
ax.text(0.2, 4.85, "ビル 4m → 4m", ha="left", fontsize=17, color=BLUE)
ax.text(0.2, 4.15, "蟻 0.005m → 0m", ha="left", fontsize=17, color=RED)
ax.text(0, 3.0, "チャネル間で重みの範囲が\n100倍以上違うと，小さい\nチャネルは 0 に丸められる", fontsize=18, va="top")
ax.text(0, 0.8, "チャネルごとに物差しを\n替えれば戻る", fontsize=18, color=BLUE, fontweight="bold", va="top")
save(fig, f"{FIG}/f-why-fine.png")

# 6. S18: 全結合層（入力2・出力2）
fig, ax = plt.subplots(figsize=(14, 2.4))
ax.axis("off"); ax.set_xlim(0, 14); ax.set_ylim(0, 2.4)
for i, (yy, lab) in enumerate(((1.7, "$a_1$"), (0.6, "$a_2$"))):
    ax.plot([1.2], [yy], "o", ms=26, color="#dfe9f6", mec=BLUE, mew=2)
    ax.text(1.2, yy, lab, ha="center", va="center", fontsize=16)
for yy, lab in ((1.7, "$y_1$"), (0.6, "$y_2$")):
    ax.plot([4.2], [yy], "o", ms=26, color="#fbe4e0", mec=RED, mew=2)
    ax.text(4.2, yy, lab, ha="center", va="center", fontsize=16)
for a in (1.7, 0.6):
    for b in (1.7, 0.6):
        ax.plot([1.2, 4.2], [a, b], color=GRAY, lw=1.2, zorder=0)
ax.text(0.2, 2.25, "入力チャネル", fontsize=18, color=BLUE)
ax.text(3.4, 2.25, "出力チャネル", fontsize=18, color=RED)
ax.text(5.3, 1.45, "$y_1$ は $a_1 b_{11} + a_2 b_{12}$ と\n入力チャネルの向きに足し合わせる", fontsize=20, va="center")
ax.text(5.3, 0.45, "$a$: 活性（整数），$b$: 重み（整数）", fontsize=19, va="center", color="#333")
save(fig, f"{FIG}/f-fc-layer.png")

# 7. 較正のたとえ（身長と物差し）
rng = np.random.default_rng(0)
h = np.clip(rng.normal(165, 7, 60), 150, 180)
fig, axs = plt.subplots(2, 1, figsize=(15, 2.6), sharex=True)
for ax, (lo, hi, ttl, col) in zip(axs, ((150, 210, "minmax: 150〜210cm を 16 目盛り（4cm 刻み）", RED),
                                        (150, 180, "percentile: 150〜180cm を 16 目盛り（2cm 刻み），210cm の人は端に押し込む", ORANGE))):
    ax.plot(h, np.zeros_like(h) + 0.0, "o", color=BLUE, alpha=0.5, ms=7)
    ax.plot([210], [0], "o", color=RED, ms=10)
    ax.vlines(np.linspace(lo, hi, 16), -0.5, 0.5, color=col, lw=1.8)
    ax.set_yticks([]); ax.set_ylim(-0.7, 1.4)
    ax.set_title(ttl, fontsize=19, loc="left", color=col)
    for sp in ("left", "right", "top"):
        ax.spines[sp].set_visible(False)
axs[1].set_xlabel("身長 [cm]（青: ほとんどの人，赤: 1 人だけ 210cm）", fontsize=18)
for a_ in axs:
    a_.tick_params(labelsize=16)
fig.subplots_adjust(hspace=0.55)
save(fig, f"{FIG}/f-calib-ruler.png")

# 8. STE
fig, axs = plt.subplots(1, 2, figsize=(14, 4.0))
y = np.linspace(-3, 3, 600)
axs[0].plot(y, np.round(y), color=BLUE, lw=3, label="順伝播: round(y)（階段）")
axs[0].plot(y, y, color=GREEN, lw=2.5, ls=":", label="逆伝播で使う直線（傾き 1）")
axs[0].set_title("順伝播は階段，逆伝播は点線", fontsize=19)
axs[0].legend(fontsize=15, loc="upper left")
axs[1].plot(y, np.zeros_like(y), color=RED, lw=3, label="真の勾配（ほぼ至る所で 0）")
axs[1].plot(y, np.ones_like(y), color=GREEN, lw=3, ls="--", label="STE: 1 とみなす")
axs[1].set_ylim(-0.3, 1.9)
axs[1].legend(fontsize=15, loc="center right", bbox_to_anchor=(1.0, 0.35))
axs[1].set_title("逆伝播: ∂round(y)/∂y", fontsize=19)
for a in axs:
    a.grid(alpha=0.3)
    a.tick_params(labelsize=16)
save(fig, f"{FIG}/f-ste.png")

# 9. A4 の崩壊をどう読むか（流れ図）
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 4.6)
cols = [("実測", BLUE, "#eef3fa", ["DeiT-Tiny の A4 は\n較正法で 25〜71%", "1 層だけなら\n最大 −2.45 pp", "Linear 入力の外れ値\nチャネルは小さい"]),
        ("解釈（未検証）", ORANGE, "#fdf1d8", ["層をまたぐ誤差の\n累積か", "原典 PTQ4ViT:\npost-GELU は非対称", "（最も敏感な層は\nGELU 後の fc2）"]),
        ("対策の方向（効果は未測定）", GREEN, "#e4f3ea", ["較正法を複数比べる", "敏感な層だけ\n8bit に戻す", ""])]
for i, (t_, ec, fc, items) in enumerate(cols):
    x = 0.1 + i * 3.75
    ax.text(x + 1.6, 4.3, t_, ha="center", fontsize=17, fontweight="bold", color=ec)
    for j, it in enumerate(items):
        box(ax, x, 3.0 - j * 1.4, 3.2, 1.1, it or "—（今回は未検討）", fc=fc if it else "#f0f0f0", ec=ec if it else GRAY, fs=14)
        if i:
            arrow(ax, x - 0.5, 3.55 - j * 1.4, x - 0.05, 3.55 - j * 1.4, lw=3)
save(fig, f"{FIG}/f-a4-flow.png")

# 10. ④ の結果（遅延比とメモリ）
fig, axs = plt.subplots(1, 2, figsize=(13, 4.4), gridspec_kw=dict(width_ratios=[1.5, 1]))
ax = axs[0]
labs = ["ResNet18\nINT8 FX", "DeiT-Tiny\n重みのみ INT8", "DeiT-Tiny\n動的 INT8"]
rat = [0.69, 1.10, 16.0]
txt = ["約0.69倍\n（速い）", "約10%遅い", "約16倍遅い"]
ax.bar(range(3), rat, color=[GREEN, ORANGE, RED], width=0.55)
ax.axhline(1, color="k", lw=1.5, ls="--")
ax.set_yscale("log"); ax.set_ylim(0.4, 40)
ax.set_yticks([0.5, 1, 2, 5, 10, 20]); ax.set_yticklabels(["0.5", "1", "2", "5", "10", "20"])
for i, (r, t_) in enumerate(zip(rat, txt)):
    ax.text(i + (0.12 if i == 0 else 0), 1.25 if i == 0 else r * 1.12, t_.replace("\n", ""), ha="center", fontsize=16, va="bottom")
ax.set_xlim(-0.6, 2.6); ax.set_xticks(range(3)); ax.set_xticklabels(labs, fontsize=13)
ax.set_ylabel("遅延（FP32 = 1，対数軸）", fontsize=14)
ax.set_title("INT8 の速度（CPU 8 スレッド）", fontsize=15)
ax = axs[1]
ax.bar([0, 1], [165, 43], color=[GRAY, BLUE], width=0.55)
for i, v in enumerate([165, 43]):
    ax.text(i, v + 4, f"{v} MiB", ha="center", fontsize=14)
ax.set_xticks([0, 1]); ax.set_xticklabels(["FP16", "NF4"], fontsize=14)
ax.set_ylim(0, 200)
ax.set_title("NF4 のメモリ（ViT-Base，GPU）", fontsize=15)
ax.set_ylabel("パラメータ保持量 [MiB]", fontsize=14)
save(fig, f"{FIG}/f-ex4-chart.png")

# 11. 今日のまとめ（節のキーワードと結果）
fig, ax = plt.subplots(figsize=(11, 4.4))
ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 4.4)
items = [("一様量子化", "s・z・ビット数\n範囲は丸めと\nクリップの\n折り合い"), ("重み・粒度", "W8 ほぼ無劣化\nW4 は per-ch・\ngroup で回復"),
         ("活性・較正", "A8 ほぼ無劣化\nDeiT の A4 は\n較正法で大差"), ("QAT", "1 設定で効いた\n一般化は\nしない"),
         ("速度", "INT8 の速度は\nモデルと\nkernel 次第")]
for i, (k, t) in enumerate(items):
    x = 0.05 + i * 2.2
    box(ax, x, 2.9, 1.75, 0.9, k, fc="#dfe9f6", fs=16, bold=True)
    box(ax, x, 0.5, 1.75, 2.1, t, fc="#ffffff", fs=12)
    if i:
        ax.annotate("", xy=(x - 0.03, 3.35), xytext=(x - 0.42, 3.35), arrowprops=dict(arrowstyle="-|>", lw=3, color="k", mutation_scale=30))
save(fig, f"{FIG}/f-summary.png")


# ---- 実験由来の図（縦軸の表記を「精度（top-1 acc, %）」に）----
def runs(model, **kw):
    return [r for r in M[model]["runs"] if all(r.get(k) == v for k, v in kw.items())]


fig, axs = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
for ax, (m, ttl) in zip(axs, (("resnet18", "ResNet18"), ("deit_tiny", "DeiT-Tiny"))):
    for g, c, lab in (("per_tensor", RED, "per-tensor"), ("per_channel", BLUE, "per-channel"), ("per_group", GREEN, "per-group(64)")):
        rr = sorted(runs(m, table="weight_only", granularity=g), key=lambda r: -r["w_bits"])
        ax.plot([r["w_bits"] for r in rr], [r["acc"] for r in rr], "o-", color=c, lw=3, ms=8, label=lab)
    ax.axhline(M[m]["fp32"]["eval2000"], color=GRAY, ls="--")
    ax.set_title(ttl, fontsize=17)
    ax.set_xlabel("重みのビット数")
    ax.invert_xaxis()
    ax.grid(alpha=0.3)
axs[0].set_ylabel("精度（top-1 acc, %）")
axs[0].legend(fontsize=14, loc="lower left")
save(fig, f"{EXP}/2026-11-20-final-weight-only-granularity.png")

fig, axs = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
names = {"minmax": "minmax", "percentile": "percentile", "mse": "MSE"}
for ax, (m, ttl) in zip(axs, (("resnet18", "ResNet18"), ("deit_tiny", "DeiT-Tiny"))):
    xs = np.arange(3)
    for k, (cal, c) in enumerate((("minmax", RED), ("percentile", ORANGE), ("mse", GREEN))):
        vals_ = []
        for ab in (8, 6, 4):
            rr = [r for r in runs(m, table="w8_act", a_bits=ab) if r["calib"] == cal] or \
                 [r for r in M[m]["runs"] if r.get("w_bits") == 8 and r.get("a_bits") == ab and r.get("calib") == cal
                  and r.get("granularity") == "per_channel"]
            vals_.append(rr[0]["acc"])
        ax.bar(xs + (k - 1) * 0.27, vals_, 0.25, color=c, label=names[cal])
        for x0_, v in zip(xs + (k - 1) * 0.27, vals_):
            ax.text(x0_, v + 1.5, f"{v:.1f}", ha="center", va="bottom", rotation=90, fontsize=15)
    ax.set_xticks(xs)
    ax.set_xticklabels(["A8", "A6", "A4"])
    ax.set_title(f"{ttl}（W8 per-channel）", fontsize=16)
    ax.set_ylim(0, 125)
    ax.set_yticks([0, 25, 50, 75, 100])
axs[0].set_ylabel("精度（top-1 acc, %）")
h_, l_ = axs[0].get_legend_handles_labels()
fig.legend(h_, l_, fontsize=15, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.08))
save(fig, f"{EXP}/2026-11-20-final-act-calibration.png")

Q = {m: json.load(open(f"{RES}/qat_{m}.json"))["models"][m] for m in ("resnet18", "deit_tiny")}
fig, axs = plt.subplots(1, 2, figsize=(11, 4.6))
for ax, (m, ttl) in zip(axs, (("resnet18", "ResNet18"), ("deit_tiny", "DeiT-Tiny"))):
    q = Q[m]
    vals_ = [q["fp32"], q["ptq"], np.mean(q["finetune_then_ptq"]), np.mean(q["qat"])]
    ax.bar(range(4), vals_, color=[GRAY, RED, ORANGE, BLUE])
    tops = [vals_[0], vals_[1], max(q["finetune_then_ptq"]), max(q["qat"])]
    for i, v in enumerate(vals_):
        ax.text(i, tops[i] + 0.25, f"{v:.2f}", ha="center", fontsize=15)
    ax.scatter([2] * 3, q["finetune_then_ptq"], color="k", s=14, zorder=3)
    ax.scatter([3] * 3, q["qat"], color="k", s=14, zorder=3)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["FP32", "PTQ", "fine-tune\n→PTQ", "QAT"], fontsize=14)
    ax.set_ylim(88, 97)
    ax.set_title(f"{ttl}（W4 per-ch + A8 mse）", fontsize=15)
axs[0].set_ylabel("精度（top-1 acc, %）")
save(fig, f"{EXP}/2026-11-20-final-qat.png")
print("ok", S, Z, GRID[0], GRID[-1], qdq(0.5), qdq(3.2), qdq(3.0))

# fake-quant と実際の低精度実行（図中の x' を x̂ に）
fig, ax = plt.subplots(figsize=(11, 4.4))
ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 4.4)
ax.text(0.1, 4.0, "fake-quant（演習①②③）: 誤差の模擬", fontsize=18, fontweight="bold", color=BLUE)
for i, (t, fc) in enumerate([("FP32 の値 $x$", "#eef3fa"), ("量子化\nround・clamp", "#fdf1d8"), ("すぐ逆量子化\n$\\hat{x}$ = s(q−z)", "#fdf1d8"), ("FP32 で計算", "#eef3fa")]):
    box(ax, 0.1 + i * 2.7, 2.7, 2.2, 1.0, t, fc=fc, fs=15)
    if i:
        arrow(ax, 0.1 + i * 2.7 - 0.5, 3.2, 0.1 + i * 2.7, 3.2)
ax.text(0.1, 2.25, "精度の変化は分かる，速度・メモリは改善しない（むしろ遅くなりうる）", fontsize=16, color=BLUE)
ax.text(0.1, 1.75, "実際の低精度実行（演習④）: 低ビットで保存し，対応する kernel で計算", fontsize=18, fontweight="bold", color=RED)
for i, t in enumerate(["INT8 / INT4 で保存", "低精度 kernel\nで計算"]):
    box(ax, 0.1 + i * 3.6, 0.45, 3.0, 0.9, t, fc="#fbe4e0", ec=RED, fs=15)
    if i:
        arrow(ax, 0.1 + i * 3.6 - 0.6, 0.9, 0.1 + i * 3.6, 0.9)
ax.text(7.5, 0.9, "サイズ・速度・メモリが\n実際に変わるかを見る", fontsize=16, va="center")
save(fig, f"{FIG}/f-fakequant-vs-real.png")

# 実践編: 進め方（1 段ずつ）
fig, ax = plt.subplots(figsize=(11, 1.8))
ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 1.8)
for i, t in enumerate(["FP32 を測る\n（基準）", "重み 8bit", "W8A8", "必要なら 4bit"]):
    box(ax, 0.1 + i * 2.8, 0.3, 2.3, 1.2, t, fc="#dfe9f6", fs=17, bold=True)
    if i:
        arrow(ax, 0.1 + i * 2.8 - 0.5, 0.9, 0.1 + i * 2.8, 0.9, lw=3)
save(fig, f"{FIG}/f-practice-flow.png")


# 較正3方法（合成データ，凡例を左上へ）
D = json.load(open(os.environ.get("A_DATA", "/tmp/a_data.json")))
C = D["calib"]
xe = np.linspace(-25, 25, 121)
fig, ax = plt.subplots(figsize=(13, 4.6))
ax.bar(xe[:-1] + 25 / 120, np.where(np.array(C["hist"]) > 0, np.array(C["hist"]), np.nan), width=50 / 120, color="#b5c7e0", log=True)
for k, col, lab in (("minmax", RED, "minmax"), ("percentile", ORANGE, "percentile 99.99"), ("mse", GREEN, "MSE")):
    ax.axvline(C[k][0], color=col, lw=3)
    ax.axvline(C[k][1], color=col, lw=3, label=f"{lab}  MSE={C['err'][k]:.3f}")
ax.set_xlabel("活性の値（合成データ）", fontsize=17)
ax.set_ylabel("個数（対数）", fontsize=17)
ax.tick_params(labelsize=15)
ax.legend(fontsize=16, loc="upper left", framealpha=1)
save(fig, f"{FIG}/f-calib-ranges.png")
