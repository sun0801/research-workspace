"""本番版: DeiT-Tiny の活性の「各チャネルの max|x| ÷ 中央値（倍）」を左右同じ縦軸で描く。CPUのみ。
使い方: cd quantization_handson && CUDA_VISIBLE_DEVICES= .venv/bin/python <this> <out.png> <out.json>
"""
import json
import sys

sys.path.insert(0, "/mnt/HDD10TB-2/aburatani/quantization_handson")
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from plot_act_dist import channel_absmax  # noqa: E402
from quant.experiment import load_fp32  # noqa: E402

plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["font.size"] = 18
vit = load_fp32("deit_tiny", "cpu")
items = [("左: blocks.11.attn.qkv の入力", "blocks.11.attn.qkv"), ("右: blocks.0.mlp.fc2 の入力（GELU後）", "blocks.0.mlp.fc2")]
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2), sharey=True)
out = {}
for ax, (t, n) in zip(axes, items):
    v = channel_absmax(vit, n, "deit_tiny", "cpu", -1)
    med = v.median()
    r = (v / med).sort(descending=True).values.numpy()
    ax.bar(range(len(r)), r, width=1.0, color="#2c6fbb")
    ax.axhline(20, color="#c0392b", lw=2.5, ls="--")
    ax.set_title(t, fontsize=19)
    ax.set_xlabel("チャネル（大きい順）")
    ax.set_ylim(0, 24)
    ax.text(len(r) * 0.98, 20.6, "LLM の外れ値 約20倍", color="#c0392b", fontsize=17, ha="right", va="bottom")
    ax.text(len(r) * 0.98, r[0] + 0.8, f"最大 {r[0]:.2f} 倍", fontsize=17, ha="right", va="bottom")
    out[n] = dict(max=float(v.max()), median=float(med), ratio=float(v.max() / med), channels=len(r))
    print(n, out[n])
axes[0].set_ylabel("各チャネルの max|x| ÷ 中央値（倍）")
plt.tight_layout()
plt.savefig(sys.argv[1], dpi=150, facecolor="white")
json.dump(out, open(sys.argv[2], "w"), indent=1)
