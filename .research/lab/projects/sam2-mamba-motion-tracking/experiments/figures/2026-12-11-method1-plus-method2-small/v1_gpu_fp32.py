"""V1, the FP32 item on GPU (mamba_ssm runs on CUDA only). Run THROUGH run_m1m2.py like the real jobs:
  cd $W && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=<g> PYTHONPATH=$W $PY run_m1m2.py 0 <stats> -- v1_gpu_fp32.py <out.json>
Builds P-M1 / P-M12 (the latter with the trainer checkpoint) on cuda:0 and calls the motion filter's
_rebuild_state_from_history / _advance_state inside the same bf16 autocast as main_inference_mot.py; a forward hook on
the motion model records the output dtype. For reference, the unwrapped forward (MambaStateful.forward before the
patch) is called once under the same autocast."""
import json, os, sys
import numpy as np
import torch
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from sam2.build_sam import build_sam2_video_predictor
from main_inference_mot import load_extra_weights
from sam2.utils import mamba_stateful_motion_filter as msmf

CKPT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/checkpoints/checkpoint_10.pt"
res = {"device": torch.cuda.get_device_name(0), "forward_is_patched": msmf.MambaStateful.forward.__name__}
for name, with_ckpt in (("P-M1", False), ("P-M12", True)):
    pred = build_sam2_video_predictor("configs/samurai_mamba_stateful/sam2.1_hiera_s.yaml", "checkpoints/sam2.1_hiera_small.pt", device="cuda:0")
    if with_ckpt:
        load_extra_weights(pred, "", CKPT)
    mf = pred.motion_filter
    seen = []
    h = mf.model.register_forward_hook(lambda m, i, o: seen.append(str(o.dtype)))
    boxes = [np.array([100 + 3 * k, 200 + 2 * k, 80, 160], np.float32) for k in range(8)]
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        st = mf.empty_state(); st["history_xywh"] = boxes
        st = mf._rebuild_state_from_history(st, img_h=1080.0, img_w=1920.0)
        st["history_xywh"] = boxes + [boxes[-1] + 3]
        st = mf._advance_state(st, boxes[-1] + 3, img_h=1080.0, img_w=1920.0)
        # reference: the original forward (not wrapped) under the same autocast
        import inspect
        orig = inspect.getclosurevars(msmf.MambaStateful.forward).globals.get("orig_motion_forward")
        x = torch.zeros(1, 8, 4, device="cuda:0")
        ref_dtype = str(orig(mf.model, x).dtype) if orig is not None else "n/a"
    h.remove()
    res[name] = {"hook_out_dtypes_wrapped": seen, "unwrapped_forward_out_dtype": ref_dtype,
                 "pending_delta_finite": bool(np.isfinite(st["pending_delta"]).all())}
    print(name, res[name], flush=True)
    del pred
json.dump(res, open(sys.argv[1], "w"), indent=2)
