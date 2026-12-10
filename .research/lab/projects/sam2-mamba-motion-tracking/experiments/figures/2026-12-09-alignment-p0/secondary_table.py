"""Spec 2026-11-17 (12/09) 7.2: table of the secondary metrics (exploratory) of every model's carried-state evaluation
from ``breakdown_summary.json`` (breakdown.py) and, for the learned version, ``corr_stats.jsonl`` (du).

  python secondary_table.py models.json [--out secondary.json]
Prints markdown tables: counts and % of the 7 outcomes (+ dup / hijack), per-video means of the % , and the
object-score logit bins (all, GT present, GT absent).
"""
import argparse
import json
from pathlib import Path

CATS = ["ok", "swap", "bad", "miss", "ghost_other", "ghost", "silent"]
SUB = ["swap_dup", "swap_hijack", "ghost_other_dup", "ghost_other_hijack"]
BINS = ["le_-1", "-1_0", "0_1", "gt_1"]

p = argparse.ArgumentParser()
p.add_argument("models", type=Path)
p.add_argument("--out", type=Path, default=None)
args = p.parse_args()
models = json.loads(args.models.read_text())
data = {m: json.loads((Path(v["carry"]) / "breakdown_summary.json").read_text()) for m, v in models.items()}
out = {"models": {}}
print("| モデル | " + " | ".join(CATS + SUB) + " |")
print("|---" * (len(CATS) + len(SUB) + 1) + "|")
for m, d in data.items():
    n = d["frame_objects"]
    cells = [f"{d['counts'][k]}（{100 * d['counts'][k] / n:.2f}%）" for k in CATS] + [str(d["counts"][k]) for k in SUB]
    print(f"| {m} | " + " | ".join(cells) + " |")
    out["models"][m] = d
print()
print("| モデル（動画ごとの割合の平均、%） | " + " | ".join(CATS) + " |")
print("|---" * (len(CATS) + 1) + "|")
for m, d in data.items():
    print(f"| {m} | " + " | ".join(f"{100 * d['fraction_video_mean'][k]:.2f}" for k in CATS) + " |")
print()
print("| モデル | 範囲 | n | ≤−1 | (−1,0] | (0,1] | >1 |")
print("|---|---|---|---|---|---|---|")
for m, d in data.items():
    for g in ("all", "present", "absent"):
        f = d["object_score_logit_fraction"][g]
        print(f"| {m} | {g} | {f['n']} | " + " | ".join(f"{100 * f[b]:.2f}" for b in BINS) + " |")
for m, v in models.items():
    cs = Path(v["carry"]) / "corr_stats.jsonl"
    if cs.exists():
        rows = [json.loads(l) for l in cs.read_text().splitlines()]
        if rows and "du_abs_mean_y" in rows[0]:
            du = {k: sum(r[k] for r in rows) / len(rows) for k in ("du_abs_mean_y", "du_abs_mean_x", "du_gt05_y", "du_gt05_x")}
            out.setdefault("du", {})[m] = du
            print(f"\n{m} の Δu（評価、物体ごとの平均の平均）: " + ", ".join(f"{k} {v:.4f}" for k, v in du.items()))
if args.out:
    args.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
