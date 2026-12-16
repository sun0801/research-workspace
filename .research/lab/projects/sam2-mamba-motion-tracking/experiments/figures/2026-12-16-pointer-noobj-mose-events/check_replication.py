"""Check that track_events.track (precision=bf16) reproduces training/eval_mose_fulltrack.evaluate_track
(object-score logits and per-frame J) on the first N trajectories of the event videos; then report how far
the fp32 run moves the logits on the same trajectories. Run from the SAM2 repo root with PYTHONPATH=.
"""
import json, sys
from pathlib import Path
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from track_events import track
from training.eval_mose_fulltrack import evaluate_track
from training.mose_fulltrack import DEFAULT_BASE_CKPT, DEFAULT_DATA_ROOT, build_model, index_trajectories

events, n_traj = Path(sys.argv[1]), int(sys.argv[2])
torch.backends.cuda.matmul.allow_tf32 = False
torch.backends.cudnn.allow_tf32 = False
device = torch.device("cuda:0")
print("device", torch.cuda.get_device_name(device))
ev = json.loads(events.read_text())
trs = index_trajectories(DEFAULT_DATA_ROOT, "fit", [ev["event_videos"][0]["video"]])[:n_traj]
model, _ = build_model(DEFAULT_BASE_CKPT, 1024, device, with_adapter=False)
model.min_obj_score_logits = 0.0
model.eval()
model.set_eval_memory_restriction(None, False)
for i, tr in enumerate(trs):
    seed = 1000003 + i
    log = []
    ref = evaluate_track(model, tr, 1024, device, "P0", seed, None, obj_score_log=log)
    mine = track(model, tr, 1024, device, seed, "bf16")
    fp32 = track(model, tr, 1024, device, seed, "fp32")
    jref = np.array([x["J"] for x in ref["frame_metrics"]])
    jmine = np.array(mine["J"][1:])
    lref, lmine, l32 = np.array(log), np.array(mine["logit"]), np.array(fp32["logit"])
    print(json.dumps({
        "traj": f"{tr.video}/{tr.object_id}", "frames": tr.length,
        "prompt_equal": ref["prompt_point_coords"] == mine["prompt"]["point_coords"],
        "bf16_logit_max_abs_diff": float(np.abs(lref - lmine).max()),
        "bf16_J_max_abs_diff": float(np.abs(jref - jmine).max()),
        "fp32_vs_bf16_logit_max_abs_diff": float(np.abs(lref - l32).max()),
        "sign_flips_fp32_vs_bf16": int(((lref > 0) != (l32 > 0)).sum()),
        "meanJ_bf16": float(jref.mean()), "meanJ_fp32": float(np.mean(fp32["J"][1:])),
    }), flush=True)
