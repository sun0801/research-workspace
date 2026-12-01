"""11/27 MTG資料用：16フレームの学習の結果と，物体スコアの閾値 −1 → 0 の影響．
値は実験ログ（2026-11-20-long-clip-state-usage.md，2026-11-24-objscore-threshold.md），
experiments/figures/2026-11-20-long-clip-state-usage/r_summary_out.txt，
SAM2 repo runs/2026-11-24-objscore-threshold/paired_out2.txt の値をそのまま描く（新しい計算なし）．
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"

TEXT, TEXT2, GRID = "#191919", "#666666", "#e0e0e0"
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#8a8a8a"


def style(ax, grid_axis):
    ax.grid(axis=grid_axis, color=GRID, lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT2)


def ci_row(ax, y, m, lo, hi, col, filled, label):
    ax.plot([lo, hi], [y, y], color=col, lw=2, solid_capstyle="round")
    ax.plot(m, y, "o", ms=8, color=col if filled else "white",
            markeredgecolor=col, markeredgewidth=2, zorder=3)
    ax.text(hi + 0.08, y, f"{label}  {m:+.2f} [{lo:+.2f}, {hi:+.2f}]",
            va="center", fontsize=9.5, color=TEXT)


# ---------- 図1：学習区間ごとの state の寄与（閾値 −1）
fig, ax = plt.subplots(figsize=(8, 2.8))
rows = [  # (表示名, 平均, 下限, 上限)
    ("8フレームで学習", -0.18, -0.89, 0.43),
    ("16フレームで学習", 0.95, -0.02, 2.16),
]
for i, (name, m, lo, hi) in enumerate(rows):
    y = len(rows) - 1 - i
    ci_row(ax, y, m, lo, hi, BLUE, True, "")
ax.set_yticks([1, 0], [r[0] for r in rows], fontsize=10.5)
ax.axvline(0, color=TEXT2, ls="--", lw=1)
ax.set_xlim(-1.3, 3.2)
ax.set_ylim(-0.6, 1.6)
ax.set_xticks([-1, 0, 1, 2])
ax.set_xlabel("stateの寄与（持ち越す − 毎フレーム0に戻す，J&F の差 pp）\n点が平均，線が95%区間", color=TEXT2)
ax.set_title("学習区間ごとの state の寄与（閾値 −1 で評価）", loc="left", fontsize=12, color=TEXT)
style(ax, "x")
ax.spines["left"].set_visible(False)
ax.tick_params(left=False)
fig.savefig("01-clip-length-state-contribution.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------- 図2：閾値 −1 → 0 での J&F の値
fig, ax = plt.subplots(figsize=(7, 4.4))
levels = [  # 動画平均 J&F（%）
    ("Mambaなし", GRAY, 77.01, 77.84, 77.74),
    ("16フレーム・stateを持ち越す", BLUE, 77.95, 77.95, 77.92),
    ("16フレーム・毎フレーム0に戻す", ORANGE, 77.00, 77.99, 78.14),
]
for name, c, a, b, ly in levels:
    ax.plot([0, 1], [a, b], color=c, lw=2, marker="o", ms=8,
            markeredgecolor="white", markeredgewidth=2, zorder=3)
    ax.annotate(f"{name}  {b:.2f}", xy=(1, b), xytext=(1.12, ly),
                va="center", fontsize=10, color=TEXT,
                arrowprops=dict(arrowstyle="-", color=c, lw=1))
ax.text(-0.08, 77.95, "77.95", ha="right", va="center", fontsize=9, color=TEXT2)
ax.text(0, 76.9, "Mambaなし 77.01・毎フレーム0に戻す 77.00\n（2点が重なっている）",
        ha="left", va="center", fontsize=9, color=TEXT2)
ax.set_xlim(-0.45, 2.3)
ax.set_ylim(76.8, 78.3)
ax.set_xticks([0, 1], ["閾値 −1\n（これまで）", "閾値 0\n（公式と同じ）"])
ax.set_ylabel("J&F（%，125動画の平均）", color=TEXT2)
ax.set_title("閾値を 0 に直したときの J&F", loc="left", fontsize=12, color=TEXT)
style(ax, "y")
ax.spines["bottom"].set_bounds(-0.45, 1.05)
fig.savefig("02-threshold-levels.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------- 図3：閾値 −1・0 での差
fig, ax = plt.subplots(figsize=(8, 4.2))
diffs = [
    ("Mambaを足した効果（16フレーム・持ち越す − Mambaなし）",
     (0.94, -0.06, 2.12), (0.11, -1.17, 1.45)),
    ("stateを持ち越す効果（持ち越す − 毎フレーム0に戻す）",
     (0.95, -0.01, 2.17), (-0.04, -1.32, 1.25)),
]
for i, (name, m1, m0) in enumerate(diffs):
    base = (len(diffs) - 1 - i) * 1.0
    ci_row(ax, base + 0.17, *m1, GRAY, False, "閾値 −1")
    ci_row(ax, base - 0.17, *m0, BLUE, True, "閾値 0")
    ax.text(-1.55, base + 0.42, name, fontsize=10.5, color=TEXT, va="bottom")
ax.axvline(0, color=TEXT2, ls="--", lw=1)
ax.set_yticks([])
ax.set_xlim(-1.6, 4.4)
ax.set_ylim(-0.45, 1.75)
ax.set_xticks([-1, 0, 1, 2])
ax.set_xlabel("J&F の差（pp，同じ125動画の対で比べた値）．点が平均，線が95%区間", color=TEXT2)
ax.set_title("閾値を 0 に直したときの差", loc="left", fontsize=12, color=TEXT)
style(ax, "x")
ax.spines["left"].set_visible(False)
fig.savefig("03-threshold-diffs.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)
