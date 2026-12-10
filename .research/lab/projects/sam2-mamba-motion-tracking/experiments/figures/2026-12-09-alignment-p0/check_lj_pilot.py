"""Spec 2026-11-17 (12/09) 5.5 pilot checks of the learned correction (simple version) on a pilot run:

(a) samples.jsonl: the head's last-layer gradient norm (before clipping) per update; 0 at update 0 is expected,
    it must become nonzero at some update; every loss finite; du statistics present.
(b) the production evaluation entry's loader (``training.mose_adapter_eval.load_trainer_checkpoint`` on a P0-built
    model) restores corr_method learned_joint, corr_block_k 9, corr_block_transport bilinear and the head weights.
(c) one fixed input through the training path (``adapter.forward`` with an explicit state, train mode, grad on)
    and the evaluation path (``stream_step`` under inference_mode, eval mode), FP32 without autocast: u (= u0 + du)
    and the transported state must be identical (max |diff| == 0; any difference is reported).

  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=<gpu> PYTHONPATH=$PWD python check_lj_pilot.py RUN_DIR OUT.json
"""
import json
import math
import sys
from pathlib import Path

import torch

from sam2.modeling import latent_correspondence as lc
from training.mose_adapter_eval import load_trainer_checkpoint
from training.mose_fulltrack import build_model

run, out_path = Path(sys.argv[1]), Path(sys.argv[2])
res = {"run": str(run)}
rows = [json.loads(l) for l in (run / "samples.jsonl").read_text().splitlines()]
res["a_updates"] = len(rows)
res["a_head_last_grad_norm"] = [r.get("head_last_grad_norm") for r in rows]
res["a_du_abs_mean_y"] = [r.get("du_abs_mean_y") for r in rows]
res["a_du_transports"] = [r.get("du_transports") for r in rows]
res["a_loss_finite"] = all(r["loss"] is not None and math.isfinite(r["loss"]) for r in rows)
res["a_first_nonzero_update"] = next((r["step"] for r in rows if (r.get("head_last_grad_norm") or 0) > 0), None)
res["a_pass"] = res["a_loss_finite"] and res["a_first_nonzero_update"] is not None and len(rows) >= 5

device = torch.device("cuda:0")
ckpt = sorted((run / "checkpoints").glob("checkpoint*.pt"))[-1]
model, _ = build_model(Path("checkpoints/sam2.1_hiera_small.pt"), 1024, device, with_adapter=False)
info = load_trainer_checkpoint(model, ckpt, device)
ad = model.temporal_mamba_adapter
saved = torch.load(ckpt, map_location="cpu", weights_only=False)["model"]
head_equal = all(torch.equal(p.detach().cpu(), saved[f"temporal_mamba_adapter.corr_head.{n}"])
                 for n, p in ad.corr_head.named_parameters())
res["b_info"] = {k: v for k, v in info.items() if k != "trainer_checkpoint"}
res["b_pass"] = (ad.corr_method == "learned_joint" and ad.corr_block_k == 9 and ad.corr_block_transport == "bilinear"
                 and head_equal)
res["b_head_weights_equal_checkpoint"] = head_equal
res["b_head_last_layer_norm"] = float(ad.corr_head[-1].weight.norm())

# (c) fixed input: 3 frames of random features (drifting so u0 moves), real-size maps
g = torch.Generator().manual_seed(123)
base = torch.randn(1, 256, 64, 64, generator=g)
frames = []
for t in range(3):
    corr = torch.roll(base, (t, 2 * t), (2, 3)) + 0.3 * torch.randn(1, 256, 64, 64, generator=g)
    frames.append((torch.randn(1, 256, 64, 64, generator=g).to(device),
                   [torch.randn(1, 32, 256, 256, generator=g).to(device), torch.randn(1, 64, 128, 128, generator=g).to(device)],
                   corr.to(device)))
records = []
orig = lc.displacement_transport_tokens


def recording(tokens, u, window, h, w):
    out = orig(tokens, u, window, h, w)
    records.append((u.detach().clone(), out.detach().clone()))
    return out


lc.displacement_transport_tokens = recording
torch.backends.cuda.matmul.allow_tf32 = False
torch.backends.cudnn.allow_tf32 = False
try:
    ad.train()
    state = None
    for pix, hr, corr in frames:
        _, _, state = ad(pix, hr, state, corr_feat=corr)
    train_rec = list(records)
    records.clear()
    ad.eval()
    ad.reset_state()
    with torch.inference_mode():
        for t, (pix, hr, corr) in enumerate(frames):
            ad.stream_step(pix, hr, frame_idx=t, obj_id=1, corr_feat=corr)
    eval_rec = list(records)
finally:
    lc.displacement_transport_tokens = orig
res["c_transports"] = [len(train_rec), len(eval_rec)]
res["c_max_diff_u"] = max(float((a[0] - b[0]).abs().max()) for a, b in zip(train_rec, eval_rec))
res["c_max_diff_state"] = max(float((a[1] - b[1]).abs().max()) for a, b in zip(train_rec, eval_rec))
res["c_u_abs_mean"] = [float(r[0].abs().mean()) for r in eval_rec]
res["c_pass"] = len(train_rec) == len(eval_rec) == 2 and res["c_max_diff_u"] == 0 and res["c_max_diff_state"] == 0
res["device"] = torch.cuda.get_device_name(device)
res["pass"] = res["a_pass"] and res["b_pass"] and res["c_pass"]
out_path.write_text(json.dumps(res, indent=2) + "\n")
print(json.dumps({k: v for k, v in res.items() if not isinstance(v, list)}, indent=2))
print("head_last_grad_norm:", res["a_head_last_grad_norm"])
