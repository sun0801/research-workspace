"""実践編の追加スライド用の図 -> figures/final/（f-prac-*）。既存の図は変えない。
使い方: pptvenv/bin/python make_figs_practical.py"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False
P = "/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/lab-study-quantization"
FIG = f"{P}/papers/2026-11-20-study-session/figures/final"
BLUE, RED, GRAY, GREEN, ORANGE = "#2c6fbb", "#c0392b", "#888888", "#2e8b57", "#e08a1e"


def save(fig, name):
    fig.savefig(f"{FIG}/{name}", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def rbox(ax, x, y, w, h, fc, ec, lw=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=lw))


# ---- 追加①: 全体の流れ（目的 → モデル分析 → 対象・方式 → 実装 → 評価・改善） ----
steps = [
    ("1 目的", "何のために？", "GPUメモリ・速度\nサイズ・エッジ", "導入の困りごと", "#dfe9f6", BLUE),
    ("2 モデル分析", "どこを？", "構造・パラメータ数\n処理時間\n敏感な層", "次の枚", "#dfe9f6", BLUE),
    ("3 対象・方式", "どの方式で？", "Weight-only / W+A\nINT8/INT4\n粒度・PTQ/QAT", "その次の枚", "#dfe9f6", BLUE),
    ("4 実装", "コードのどこに？", "PyTorch\nLightning\nHugging Face", "コード3枚", "#fbe9d0", ORANGE),
    ("5 評価・改善", "満たしたか？", "精度・サイズ\nメモリ・実機の速度", "既存の評価の枚へ戻る", "#dcefe3", GREEN),
]
fig, ax = plt.subplots(figsize=(13.2, 4.7))
ax.set_xlim(-0.1, 13.3)
ax.set_ylim(-1.6, 3.7)
ax.axis("off")
w, g = 2.3, 0.42
for i, (t, q, body, where, fc, ec) in enumerate(steps):
    x = i * (w + g)
    rbox(ax, x, 1.55, w, 1.55, fc, ec)
    ax.text(x + w / 2, 2.72, t, ha="center", va="center", fontsize=19, fontweight="bold")
    ax.text(x + w / 2, 2.2, q, ha="center", va="center", fontsize=16, color=ec, fontweight="bold")
    ax.text(x + w / 2, 0.88, body, ha="center", va="center", fontsize=14, linespacing=1.35)
    ax.text(x + w / 2, 0.05, where, ha="center", va="center", fontsize=13, color=GRAY)
    if i:
        ax.add_patch(FancyArrowPatch((x - g + 0.04, 2.32), (x - 0.04, 2.32), arrowstyle="-|>", mutation_scale=22, lw=2.5, color="k"))
# 戻り矢印（5 -> 2）
x5 = 4 * (w + g) + w / 2
x2 = 1 * (w + g) + w / 2
ax.add_patch(FancyArrowPatch((x5, -0.5), (x2, -0.5), connectionstyle="arc3,rad=0", arrowstyle="-|>", mutation_scale=22, lw=2.5, color=RED))
ax.plot([x5, x5], [-0.5, -0.2], color=RED, lw=2.5)
ax.plot([x2, x2], [-0.5, -0.2], color=RED, lw=2.5)
ax.text((x5 + x2) / 2, -1.05, "問題があれば戻る: 敏感な層を高精度に戻す，方式・粒度を変える，QAT を足す", ha="center", va="center", fontsize=15, color=RED)
save(fig, "f-prac-flow.png")
print("ok")


# ---- 追加②: 調査して候補を決める流れ（CNN と Transformer の架空の出力例）----
cols = ["2 パラメータ数\n（メモリの目安）", "3 処理時間\n（速度の目安）", "4 精度への影響\n（敏感な層）", "候補"]
CNN = [("架空", "最後の方の Conv が\n全体の約 7 割"), None, ("架空", "最初の Conv だけ\n精度が落ちる"), ("架空", "後ろの Conv を量子化\n最初の Conv は残す")]
TRF = [("架空", "ブロック内 Linear が\n全体の約 9 割"), None, ("架空", "埋め込み層だけ\n精度が落ちる"), ("架空", "Linear を量子化\n埋め込み・head は残す")]
fig, ax = plt.subplots(figsize=(12.8, 3.5))
ax.set_xlim(0, 12.8)
ax.set_ylim(0, 3.5)
ax.axis("off")
x0, rw = 2.75, 2.45
xs = [x0 + i * (rw + 0.08) for i in range(4)]
RH = 1.1
for i, c in enumerate(cols):
    rbox(ax, xs[i], 2.65, rw, 0.8, "#2c6fbb" if i < 3 else "#2e8b57", "none")
    ax.text(xs[i] + rw / 2, 3.05, c, ha="center", va="center", fontsize=15, color="white", fontweight="bold", linespacing=1.2)
for r, (name, row) in enumerate((("自分の CNN\n（Conv の積み重ね）", CNN), ("自分の Transformer\n（ブロックに qkv・\nproj・fc1・fc2）", TRF))):
    y = 1.45 - r * 1.2
    ax.text(1.35, y + RH / 2, name, ha="center", va="center", fontsize=13, fontweight="bold", linespacing=1.25)
    for i, cell in enumerate(row):
        if cell is None:
            continue
        fc = "#f4f6f9" if i < 3 else "#e4f2ea"
        rbox(ax, xs[i], y, rw, RH, fc, "#c9d3e0", lw=1.5)
        tag, txt = cell
        ax.text(xs[i] + 0.08, y + RH - 0.15, tag, ha="left", va="center", fontsize=11, color="white", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.18", fc=ORANGE, ec="none"))
        ax.text(xs[i] + rw / 2, y + 0.42, txt, ha="center", va="center", fontsize=15, linespacing=1.25)
rbox(ax, xs[1], 0.25, rw, 2.3, "#fdf3e3", "#e6c590", lw=1.5)
ax.text(xs[1] + 0.08, 2.4, "想定", ha="left", va="center", fontsize=11, color="white", fontweight="bold", bbox=dict(boxstyle="round,pad=0.18", fc=ORANGE, ec="none"))
ax.text(xs[1] + rw / 2, 1.2, "パラメータ数と時間の\n順位は一致するとは\n限らない\n→ profiler で測る\n目的で列を選ぶ", ha="center", va="center", fontsize=15, linespacing=1.3)
save(fig, "f-prac-where.png")
print("ok2")


# ---- 追加④⑤⑥: 実装の手順の帯（5 段） ----
def strip(name, labels, hi):
    fig, ax = plt.subplots(figsize=(14.2, 1.0))
    ax.set_xlim(0, 14.2)
    ax.set_ylim(0, 1)
    ax.axis("off")
    w, g = 2.5, 0.42
    for i, t in enumerate(labels):
        x = i * (w + g)
        fc, ec = ("#fbe9d0", ORANGE) if i in hi else ("#dfe9f6", BLUE)
        rbox(ax, x, 0.08, w, 0.84, fc, ec)
        ax.text(x + w / 2, 0.5, t, ha="center", va="center", fontsize=13, fontweight="bold", linespacing=1.25)
        if i:
            ax.add_patch(FancyArrowPatch((x - g + 0.05, 0.5), (x - 0.05, 0.5), arrowstyle="-|>", mutation_scale=18, lw=2.2, color="k"))
    save(fig, name)


strip("f-prac-strip-torchao.png", ["学習済みの\nモデル", "対象を選ぶ\n(named_modules)", "方式を指定\n(Int8 Weight-only)", "適用\n(quantize_)", "推論・評価"], {1, 2, 3})
strip("f-prac-strip-lightning.png", ["Trainer を\n用意", "量子化用の\nplugin を選ぶ", "mode を指定\n(nf4 / int8 など)", "除外する層を\n指定", "fit / predict"], {1, 2, 3})
strip("f-prac-strip-hf.png", ["通常の読み込み\n(from_pretrained)", "4bit 設定を作る\n(BitsAndBytesConfig)", "読み込みに渡す\n(quantization_config)", "量子化されて\nGPU に載る", "生成・評価"], {1, 2})
print("ok3")
