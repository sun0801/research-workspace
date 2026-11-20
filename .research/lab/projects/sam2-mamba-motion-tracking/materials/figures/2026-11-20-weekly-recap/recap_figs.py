"""11/20 MTG の議事録「今週やったこと」用の振り返りの図（3枚）。

数値はすべて既存の実験ログ・データから読む（新しい計算はしない）。
  01: experiments/figures/2026-11-17-mamba-state-time-constants/data/dt_probe_A.json
  02: experiments/figures/2026-11-18-stage0-method/data/c1_summary.md の表の値
  03: experiments/2026-11-19-clip-length-grad-probe.md の表の値
実行: python3 recap_figs.py （このフォルダに PNG を書き出す）
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
EXP = HERE.parents[2] / "experiments"

plt.rcParams.update({
    "font.family": "Noto Sans CJK JP",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#8a8a85",
    "axes.labelcolor": "#3d3d3a",
    "xtick.color": "#3d3d3a",
    "ytick.color": "#3d3d3a",
    "axes.grid": True,
    "grid.color": "#e6e5e0",
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "figure.facecolor": "white",
    "savefig.dpi": 160,
})
BLUE, ORANGE, INK, MUTED = "#2a78d6", "#eb6834", "#1f1f1d", "#6b6a64"


def fig01_state_contribution():
    d = json.loads((EXP / "figures/2026-11-17-mamba-state-time-constants/data/dt_probe_A.json").read_text())
    bins = ["1", "2-3", "4-7", "8-15", "16-31", "32-63", "64+"]
    labels = ["1", "2〜3", "4〜7", "8〜15", "16〜31", "32〜63", "64以上"]
    series = {}
    for r in d["rows"]:
        if r["frames_carried"] in bins:
            series.setdefault(r["level"], {})[r["frames_carried"]] = 100 * r["out_share_carry"]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    x = list(range(len(bins)))
    ax.axvspan(-0.5, 2.5, color="#eeeeea", zorder=0)
    ax.text(1.0, 37, "学習（8フレームの区間）で\n見ている範囲", ha="center", va="top", color=MUTED, fontsize=10)
    ax.text(5.0, 37, "推論（長い動画）でだけ\n起きる範囲", ha="center", va="top", color=MUTED, fontsize=10)
    for level, color in (("64段", BLUE), ("128段", ORANGE)):
        y = [series[level][b] for b in bins]
        ax.plot(x, y, color=color, lw=2, marker="o", ms=6, mec="white", mew=1.5)
        ax.text(x[-1] + 0.12, y[-1], f"{level}（{level[:-1]}×{level[:-1]}）\n{y[-1]:.1f}%", color=INK, va="center", fontsize=10)
        ax.annotate(f"{y[2]:.1f}%", (x[2], y[2]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, color=INK)
    ax.set_xticks(x, labels)
    ax.set_xlim(-0.5, len(bins) + 0.9)
    ax.set_ylim(0, 38)
    ax.set_xlabel("stateを持ち越したフレーム数")
    ax.set_ylabel("Mambaの出力のうち、持ち越したstateから来る分（%）")
    ax.set_title("持ち越したstateの効き方は、学習では見えない長さで大きくなる", loc="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(HERE / "01-state-contribution.png")
    plt.close(fig)


def fig02_c1_swap():
    # c1_summary.md：条件 − identity（pp）[95% 区間]
    rows = [
        ("今のA-b（見た目の類似度）", 0.56, -0.07, 1.40),
        ("基準案（9×9ブロックの平行移動）", 0.24, -0.28, 1.03),
        ("DIS（optical flow）", 0.07, -0.44, 0.63),
        ("RAFT（optical flow）", 0.03, -0.48, 0.57),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    for i, (name, m, lo, hi) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([lo, hi], [y, y], color=BLUE, lw=2, solid_capstyle="round")
        ax.plot(m, y, "o", color=BLUE, ms=8, mec="white", mew=1.5)
        ax.text(hi + 0.06, y, f"{m:+.2f}pp", va="center", fontsize=10, color=INK)
    ax.axvline(0, color=MUTED, lw=1.2, ls="--")
    ax.text(0.02, len(rows) - 0.45, "動かさない場合（0）", color=MUTED, fontsize=9)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1])
    ax.set_xlim(-0.8, 1.9)
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("J&F の差（動かさない場合との差、pp）。線は95%区間")
    ax.set_title("推論のときだけ対応付けを差し替えた（学習済みのA-bの重み、125動画）", loc="left", fontsize=11, color=INK, x=-0.55)
    fig.tight_layout()
    fig.savefig(HERE / "02-correspondence-swap.png")
    plt.close(fig)


def fig03_grad_ratio():
    # 11/19 ログの表：区間ごとの ‖A_log の勾配‖ / ‖in_proj の勾配‖ の中央値 [bootstrap 95%]
    frames = [4, 8, 16]
    data = {
        "64段": [(1.2e-4, 0.9e-4, 1.6e-4), (3.5e-4, 2.5e-4, 4.2e-4), (8.3e-4, 6.8e-4, 10.1e-4)],
        "128段": [(1.2e-4, 1.0e-4, 1.6e-4), (4.5e-4, 3.7e-4, 5.3e-4), (1.2e-3, 1.0e-3, 1.4e-3)],
    }
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    for (level, vals), color, dx in zip(data.items(), (BLUE, ORANGE), (-0.12, 0.12)):
        xs = [i + dx for i in range(3)]
        m = [v[0] for v in vals]
        ax.vlines(xs, [v[1] for v in vals], [v[2] for v in vals], color=color, lw=2)
        ax.plot(xs, m, color=color, lw=2, marker="o", ms=6, mec="white", mew=1.5)
        ax.text(xs[-1] + 0.12, m[-1], level, color=INK, va="center", fontsize=10)
    ax.set_yscale("log")
    ax.set_xticks(range(3), [f"{f}フレーム" for f in frames])
    ax.set_xlim(-0.4, 2.6)
    ax.set_xlabel("学習の区間の長さ（勾配を測っただけ。重みは更新していない）")
    ax.set_ylabel("stateの残り方（A_log）への勾配\n÷ 入力の射影（in_proj）への勾配")
    ax.set_title("区間を延ばすほど、stateの残り方を学ぶ信号が相対的に強くなる", loc="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(HERE / "03-grad-ratio-by-clip-length.png")
    plt.close(fig)


if __name__ == "__main__":
    fig01_state_contribution()
    fig02_c1_swap()
    fig03_grad_ratio()
