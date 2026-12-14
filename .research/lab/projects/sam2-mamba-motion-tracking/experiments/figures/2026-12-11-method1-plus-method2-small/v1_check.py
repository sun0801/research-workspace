"""V1 (assembly check) of spec 2026-12-11-method1-plus-method2-small-eval-spec.md, on CPU. Run THROUGH the wrapper so
that its patches (threshold, FP32 motion predictor) are active, exactly as in the real runs:

  cd $W && PYTHONPATH=$W $PY run_m1m2.py 0 <stats.json> -- v1_check.py <out.json>

For each of the 6 rows: build the predictor from the row's config (as main_inference_mot.py does), load the trainer
checkpoint for the method-2 rows with main_inference_mot.load_extra_weights, and record the spec's V1 items.
The FP32 check of the motion predictor runs the model's forward under a bf16 autocast on CPU (the wrapper disables
autocast for the device of the input); if mamba_ssm cannot run on CPU this is recorded and left to V2 (GPU).
"""
import hashlib
import json
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from sam2.build_sam import build_sam2_video_predictor  # noqa: E402
from main_inference_mot import load_extra_weights  # noqa: E402

M = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2"
CKPT = f"{M}/runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/checkpoints/checkpoint_10.pt"
P0 = "checkpoints/sam2.1_hiera_small.pt"
ROWS = {  # name: (mode, trainer checkpoint?)
    "P-SAM2": ("sam2", False), "P-KF": ("samurai", False), "P-M1": ("samurai_mamba_stateful", False),
    "P-M2": ("sam2", True), "P-KFM2": ("samurai", True), "P-M12": ("samurai_mamba_stateful", True),
}
CFG_DIR = {"sam2": "configs/sam2.1", "samurai": "configs/samurai", "samurai_mamba_stateful": "configs/samurai_mamba_stateful"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


p0_sd = torch.load(P0, map_location="cpu", weights_only=True)["model"]
res = {"p0_sha256": sha(os.path.realpath(P0)), "trainer_ckpt_sha256": sha(CKPT), "rows": {}}
for name, (mode, with_ckpt) in ROWS.items():
    cfg = f"{CFG_DIR[mode]}/sam2.1_hiera_s.yaml"
    pred = build_sam2_video_predictor(cfg, P0, device="cpu")
    r = {"mode": mode, "config": cfg, "samurai_mode": bool(pred.samurai_mode),
         "motion_model_type": pred.motion_model_type,
         "motion_filter": type(pred.motion_filter).__name__ if pred.motion_filter is not None else None,
         "kf_score_weight": getattr(pred, "kf_score_weight", None),
         "fill_hole_area": getattr(pred, "fill_hole_area", None),
         "adapter_before_load": type(pred.temporal_mamba_adapter).__name__ if getattr(pred, "temporal_mamba_adapter", None) is not None else None}
    if pred.motion_filter is not None and pred.motion_model_type == "mamba_stateful":
        mf = pred.motion_filter
        r["motion_model_loaded"] = bool(mf.model_loaded)
        r["motion_ckpt"] = mf._ckpt_path
        r["motion_ckpt_sha256"] = sha(mf._ckpt_path)
        # FP32 check: forward hook on the motion model, called under a bf16 autocast (as the real run, on CPU here)
        seen = []
        h = mf.model.register_forward_hook(lambda m, i, o: seen.append(str(o.dtype)))
        try:
            st = mf.empty_state()
            boxes = [np.array([100 + 3 * k, 200 + 2 * k, 80, 160], np.float32) for k in range(8)]
            with torch.inference_mode(), torch.autocast("cpu", dtype=torch.bfloat16):
                st["history_xywh"] = boxes
                st = mf._rebuild_state_from_history(st, img_h=1080.0, img_w=1920.0)
                st["history_xywh"] = boxes + [boxes[-1] + 3]
                st = mf._advance_state(st, boxes[-1] + 3, img_h=1080.0, img_w=1920.0)
            r["motion_forward_out_dtypes_cpu"] = seen
        except Exception as e:  # noqa: BLE001
            r["motion_forward_out_dtypes_cpu"] = f"not runnable on CPU: {type(e).__name__}: {str(e)[:200]}"
        finally:
            h.remove()
    if with_ckpt:
        info = load_extra_weights(pred, "", CKPT)
        ad = pred.temporal_mamba_adapter
        r["load_info"] = info
        r["adapter"] = {"class": type(ad).__name__, "levels": list(ad.levels), "per_object_state": ad.per_object_state,
                        **{k: getattr(ad, k, None) for k in ("corr_method", "corr_feature", "corr_window",
                                                             "corr_block_k", "corr_block_transport")},
                        "alphas": {k: float(v.detach()) for k, v in ad.alphas.items()}}
        sd = pred.state_dict()
        sam2_keys = [k for k in sd if not k.startswith("temporal_mamba_adapter.")]
        same = [k for k in sam2_keys if k in p0_sd and torch.equal(sd[k].cpu(), p0_sd[k])]
        r["sam2_part"] = {"n_keys": len(sam2_keys), "n_equal_to_p0": len(same), "p0_keys": len(p0_sd),
                          "missing_in_p0": [k for k in sam2_keys if k not in p0_sd][:5]}
    else:
        r["adapter_after"] = type(pred.temporal_mamba_adapter).__name__ if getattr(pred, "temporal_mamba_adapter", None) is not None else None
    res["rows"][name] = r
    print(name, json.dumps(r, default=str)[:600], flush=True)
    del pred

json.dump(res, open(sys.argv[1], "w"), indent=2, default=str)
