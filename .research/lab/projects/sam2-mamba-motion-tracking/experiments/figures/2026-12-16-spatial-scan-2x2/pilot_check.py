"""Pilot checks of spec 2026-12-16-spatial-scan-2x2-spec.md, 7 (run (1) scan / (2) v3scan against the
no-correspondence pilot). Reads only the run directories; prints one JSON report.

  python pilot_check.py <new pilot run dir> <none pilot run dir> <scan|v3_scan> [init_sha256.json]

- val-25 before training: val_J&F exactly 0.7885314438873465 and the 64 objects' J / F / prompts equal.
- 20 updates, loss and grad_norm_total finite; inputs (video, object, frames, image sum / abs sum, prompt kind,
  first prompt points, corrected frames) equal in all 20 updates; loss and correction-click coordinates are
  only reported.
- manifest: adapter class, trainable count, init checkpoint P0, resumed_at_step 0, commit without dirty,
  frozen hash equal to the none pilot's, every checkpointing flag true, init hashes (equal to check 2's if given).
- gradients reached both scan directions: in checkpoint_stopped.pt the weight-decay-exempt parameters of
  scan_dirs.fwd / .bwd (A_log, D, conv1d.bias, dt_proj.bias; they move only through gradients under AdamW)
  differ from their initial values (rebuilt with the recorded scan_seed); W_out of the scan is nonzero.
- memory and time from logs/log.txt ("Mem (GB)", "Batch Time") and val_seconds.
"""
import json
import math
import re
import sys
from pathlib import Path

NEW, OLD, KIND = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
INIT = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else None
EXPECTED = {"scan": ("SpatialScanAdapter", 941825), "v3_scan": ("SpatialScanPyramidAdapter", 1512388)}
VAL_JF = 0.7885314438873465


def jl(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


rep = {"run": str(NEW), "reference": str(OLD)}
# val-25 before training
vn, vo = jl(NEW / "val_history.jsonl"), jl(OLD / "val_history.jsonl")
rep["val_JF_step0"] = vn[0]["val_J&F"]
rep["val_JF_exact"] = vn[0]["val_J&F"] == VAL_JF == vo[0]["val_J&F"]
on, oo = jl(NEW / "val/step_000000.jsonl"), jl(OLD / "val/step_000000.jsonl")
keys = ("video", "object_id", "prompt_seed", "frames_scored", "J", "F", "J&F", "prompt_point_coords")
rep["val_objects"] = len(on)
rep["val_objects_equal"] = len(on) == len(oo) == 64 and all(all(a[k] == b[k] for k in keys) for a, b in zip(on, oo))
rep["val_seconds"] = vn[0]["val_seconds"]

# 20 updates
sn, so = jl(NEW / "samples.jsonl"), jl(OLD / "samples.jsonl")
rep["updates"] = len(sn)
rep["finite"] = all(math.isfinite(r["loss"]) and math.isfinite(r["grad_norm_total"]) for r in sn)
ik = ("video", "object_id", "frames", "img_sum", "img_abs_sum", "prompt", "corrected_frames")
diff = [(r["step"], k) for r, o in zip(sn, so) for k in ik if r[k] != o[k]]
first_prompt = [(r["step"]) for r, o in zip(sn, so) if r["prompt"] != "mask" and r["prompt_points"][:2 if r["prompt"] == "box" else 1]
                != o["prompt_points"][:2 if o["prompt"] == "box" else 1]]
rep["inputs_equal_all_updates"] = len(sn) == len(so) == 20 and not diff
rep["input_differences"] = diff
rep["first_prompt_points_differ_at"] = first_prompt
rep["click_points_differ_at"] = [r["step"] for r, o in zip(sn, so) if r["prompt_points"] != o["prompt_points"]]
rep["loss"] = [[r["loss"], o["loss"]] for r, o in zip(sn, so)]
rep["grad_norm_total"] = [r["grad_norm_total"] for r in sn]

# manifest
m, mo = json.loads((NEW / "manifest.json").read_text()), json.loads((OLD / "manifest.json").read_text())
ad = m["adapter"]
rep["manifest"] = {"adapter_type": ad["type"], "trainable_param_count": m["trainable_param_count"],
                   "init_checkpoint": m["init_checkpoint"], "init_checkpoint_sha256": m["init_checkpoint_sha256"],
                   "resumed_at_step": m.get("resumed_at_step"), "git": m["git"], "checkpointing": ad["checkpointing"],
                   "scan_seed": ad.get("scan_seed"), "init_param_sha256": ad.get("init_param_sha256"),
                   "frozen_hash_equal_none_pilot": m["frozen_params_sha256_at_start"] == mo["frozen_params_sha256_at_start"],
                   "device_name": m.get("device_name")}
cls, cnt = EXPECTED[KIND]
rep["manifest_ok"] = (ad["type"] == cls and m["trainable_param_count"] == cnt
                      and m["init_checkpoint"] == "checkpoints/sam2.1_hiera_small.pt"
                      and m["init_checkpoint_sha256"] == mo["init_checkpoint_sha256"]
                      and m.get("resumed_at_step") == 0 and m["git"]["dirty"] is False and m["git"]["commit"]
                      and m["frozen_params_sha256_at_start"] == mo["frozen_params_sha256_at_start"]
                      and all(ad["checkpointing"]) and ad.get("scan_seed") == 123)
if INIT is not None:
    rep["init_hash_equal_check2"] = ad.get("init_param_sha256") == INIT
    rep["manifest_ok"] = rep["manifest_ok"] and rep["init_hash_equal_check2"]

# gradients reached both directions (checkpoint_stopped.pt vs the rebuilt initial values)
try:
    import torch
    from sam2.modeling.temporal_adapters import build_temporal_adapter

    state = torch.load(NEW / "checkpoints/checkpoint_stopped.pt", map_location="cpu", weights_only=False)["model"]
    init = build_temporal_adapter(KIND, scan_seed=123).state_dict()
    pre = "temporal_mamba_adapter."
    moved = {}
    for d in ("fwd", "bwd"):
        for leaf in ("A_log", "D", "conv1d.bias", "dt_proj.bias"):
            k = f"scan_dirs.{d}.mamba.{leaf}"
            moved[k] = float((state[pre + k].float() - init[k].float()).abs().max())
    rep["exempt_param_max_change"] = moved
    rep["both_directions_moved"] = all(any(v > 0 for k, v in moved.items() if f".{d}." in k) for d in ("fwd", "bwd"))
    rep["scan_W_out_abs_max"] = float(state[pre + "outs.scan.weight"].abs().max())
except Exception as e:  # noqa: BLE001
    rep["checkpoint_check_error"] = repr(e)

# memory and time from the trainer log
log = (NEW / "logs/log.txt").read_text()
mem = [tuple(map(float, x)) for x in re.findall(r"Mem \(GB\): ([\d.]+) \(([\d.]+)/([\d.]+)\)", log)]
bt = [float(x) for x in re.findall(r"Batch Time: ([\d.]+) \(", log)]
rep["log_mem_gb_max"] = max((x[2] for x in mem), default=None)
rep["log_batch_time"] = bt
print(json.dumps(rep, indent=1))
