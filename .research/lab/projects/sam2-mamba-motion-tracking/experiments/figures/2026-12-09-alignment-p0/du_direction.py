"""Read-only diagnostic of the trained learned-correction head (spec 2026-11-17, 5.6 "Δu の記録と副の指標を並べて読む"):
the signed du = u - u0 on real consecutive MOSE tuning frames (image-encoder stride-16 features of P0, the same
features the adapter uses), to see what the saturated |du| ~ 1 is made of (a constant shift? per-cell?).

  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=<gpu> PYTHONPATH=$PWD python du_direction.py CKPT OUT.json [--videos 10]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from sam2.modeling import latent_correspondence as lc
from training.mose_adapter_eval import load_trainer_checkpoint
from training.mose_adapter_train import OLD_RUN, load_index
from training.mose_fulltrack import DEFAULT_DATA_ROOT, build_model, load_frame

p = argparse.ArgumentParser()
p.add_argument("ckpt", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--videos", type=int, default=10)
p.add_argument("--frames", type=int, default=20)
args = p.parse_args()
device = torch.device("cuda:0")
model, _ = build_model(Path("checkpoints/sam2.1_hiera_small.pt"), 1024, device, with_adapter=False)
load_trainer_checkpoint(model, args.ckpt, device)
model.eval()
ad = model.temporal_mamba_adapter
trajs = load_index(OLD_RUN / "tuning_trajectories.json", DEFAULT_DATA_ROOT)
seen, tracks = set(), []
for t in trajs:
    if t.video not in seen:
        seen.add(t.video)
        tracks.append(t)
    if len(tracks) >= args.videos:
        break
aug = {"flip": False, "angle": 0.0, "shear": [0.0, 0.0], "brightness": 1.0, "contrast": 1.0, "saturation": 1.0,
       "grayscale": False, "seed": 0}
rows = []
with torch.inference_mode():
    for tr in tracks:
        prev = None
        for idx in range(min(args.frames, tr.length)):
            img, _ = load_frame(tr, idx, 1024, aug)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                bb = model.forward_image(img[None].to(device))
                _, vf, _, fs = model._prepare_backbone_features(bb)
            cur = vf[-1].permute(1, 2, 0).view(1, -1, *fs[-1]).float()
            if prev is not None:
                s = lc.local_similarity(cur, prev, ad.corr_window)
                x, u0 = lc.head_inputs(s, ad.corr_block_k)
                du = ad.corr_du_max * torch.tanh(ad.corr_head(x))
                d = du[0].flatten(1).cpu().numpy()  # [2, H*W]
                u = u0[0].flatten(1).cpu().numpy()
                rows.append({"video": tr.video, "frame": idx,
                             "du_mean": d.mean(1).tolist(), "du_abs_mean": np.abs(d).mean(1).tolist(),
                             "du_pos_frac": (d > 0).mean(1).tolist(), "du_std": d.std(1).tolist(),
                             "u0_abs_mean": np.abs(u).mean(1).tolist(),
                             "corr_du_u0": [float(np.corrcoef(d[c], u[c])[0, 1]) if u[c].std() > 0 else None for c in (0, 1)]})
            prev = cur
agg = {k: np.mean([r[k] for r in rows], axis=0).tolist() for k in ("du_mean", "du_abs_mean", "du_pos_frac", "du_std", "u0_abs_mean")}
out = {"ckpt": str(args.ckpt), "pairs": len(rows), "videos": [t.video for t in tracks], "mean_over_pairs (dy, dx)": agg,
       "rows": rows}
args.out.write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
