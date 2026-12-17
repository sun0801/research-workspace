"""Time estimate of one main run from a pilot (pointer-mamba spec 8.): per-update wall-clock seconds (data wait and
optimizer step included) of the pilot's samples.jsonl, a least-squares line over the run-up length h0
(sec = a + b * h0), and the sampler's mean run-up length (68.4 frames; reappear 92.4, normal 40.5, short occlusion
64.7, disappear 46.6 with the 45/25/15/15 ratios), plus val-25 (6 times) and the misfire monitor (17 times).
Usage: python pilot_estimate.py RUN_DIR [RUN_DIR ...]"""
import json
import sys

import numpy as np

MEAN_H0, UPDATES, VAL_RUNS, MISFIRE_RUNS = 68.4, 7740, 6, 17
for run in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f"{run}/samples.jsonl")]
    h = np.array([r["h0"] for r in rows], float)
    w = np.array([r["wall_seconds"] for r in rows], float)
    steady = rows[2:]  # the first updates include worker start-up
    hs, ws = h[2:], w[2:]
    b, a = np.polyfit(hs, ws, 1)
    per_update = a + b * MEAN_H0
    vals = [json.loads(l) for l in open(f"{run}/val_history.jsonl")]
    val_s = np.mean([v["val_seconds"] for v in vals]) if vals else 1308.0
    mis = [json.loads(l) for l in open(f"{run}/misfire_history.jsonl") if not json.loads(l)["p0"]]
    mis_s = np.mean([m["seconds"] for m in mis]) if mis else 0.0
    total = UPDATES * per_update + VAL_RUNS * val_s + MISFIRE_RUNS * mis_s
    ph = {k: np.mean([r["phase_seconds"][k] for r in steady if r.get("phase_seconds") and k in r["phase_seconds"]])
          for k in ("run_up", "replay", "second_half_forward", "backward")}
    mem = max(max((r.get("max_memory_reserved") or {0: 0}).values()) for r in rows) / 2 ** 30
    print(f"{run}\n  updates {len(rows)} (steady {len(steady)}), h0 mean {hs.mean():.1f} (sampler {MEAN_H0}), "
          f"wall mean {ws.mean():.2f}s, data wait mean {np.mean([r['data_wait_seconds'] for r in steady]):.2f}s\n"
          f"  fit sec = {a:.2f} + {b * 1000:.1f} ms x h0 -> {per_update:.2f} s/update at the sampler's mean\n"
          f"  phases (steady mean, s): {', '.join(f'{k} {v:.2f}' for k, v in ph.items())}\n"
          f"  val-25 {val_s:.0f}s x {VAL_RUNS}, misfire {mis_s:.0f}s x {MISFIRE_RUNS}\n"
          f"  ESTIMATE one main run: {total / 3600:.1f} h ({UPDATES} x {per_update:.2f}s = {UPDATES * per_update / 3600:.1f} h"
          f" + val {VAL_RUNS * val_s / 3600:.1f} h + misfire {MISFIRE_RUNS * mis_s / 3600:.1f} h); max reserved {mem:.2f} GiB")
