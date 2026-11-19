"""C1 of the 2026-11-17 spec: swap the correspondence weights W at inference only (no training).

Model: A-b 22 epoch (trainer checkpoint), tuning 125 videos / 313 objects, exactly the flow of
training/mose_adapter_eval.py (this script calls its main()). Only the 64-level W used to transport the state
changes:
  softmax  the trained A-b W (no patch)
  identity --corr-override identity (no transport; the same as W = identity)
  raft     torchvision raft_large, 12 updates, 1024x1024 (raw frames resized bilinear, as compute.py of 11/12),
           flow frame t -> previous update's frame, blockshift.flow_to_u -> weights_from_u (bilinear)
  dis      OpenCV DIS medium preset, 1024x1024 gray, same direction and mapping
  base3 / base9  blockshift.baseline_weights(local_similarity(cur, prev, 15), k, "bilinear")
The patched _corr_weights checks that `prev` is the corr feature of the update just before (same tensor), and
uses the image paths recorded for those two updates; flows are cached per (current, previous) path pair within
a video. W statistics are logged as for softmax (corr_stats.jsonl).

Run from the SAM2 repo root:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD:<this dir> .venv-sam2/bin/python \
      <this dir>/c1_eval.py --wswap raft --out-dir runs/latent_corr/c1/20261118/raft [--limit-videos N]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

import blockshift as bs

CKPT = "runs/short_clip/A_corr_ckpt/20261105T123304+0900_354e415/checkpoints/checkpoint_22.pt"
CONDS = ("softmax", "identity", "raft", "dis", "base3", "base9")


class Ctx:
    frame = None      # image path of the frame being processed (set by load_frame)
    last_path = None  # image path of the previous adapter update
    last_feat = None  # corr feature of the previous adapter update
    cache = {}
    cache_video = None
    checks = {"updates": 0, "transports": 0, "prev_mismatch": 0, "same_frame": 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wswap", choices=CONDS, required=True)
    args, rest = ap.parse_known_args()
    import training.eval_mose_fulltrack as emf
    import training.mose_adapter_eval as mae
    from sam2.modeling import latent_correspondence as lc
    from sam2.modeling.temporal_adapters import CorrespondencePyramidAdapter as CPA

    orig_load = emf.load_frame

    def load_frame(tr, idx, *a, **k):
        Ctx.frame = str(tr.image_paths[idx])
        if Ctx.cache_video != tr.video:
            Ctx.cache, Ctx.cache_video = {}, tr.video
        return orig_load(tr, idx, *a, **k)

    emf.load_frame = load_frame

    orig_fwd = CPA._forward_impl

    def fwd(self, pix_feat, high_res_features, state, corr_feat=None):
        if state.get("corr_prev") is None:
            Ctx.last_path = Ctx.last_feat = None
        Ctx.cur_path, Ctx.cur_feat = Ctx.frame, corr_feat.detach()
        out = orig_fwd(self, pix_feat, high_res_features, state, corr_feat)
        Ctx.last_path, Ctx.last_feat = Ctx.cur_path, Ctx.cur_feat
        Ctx.checks["updates"] += 1
        return out

    CPA._forward_impl = fwd

    dev = torch.device("cuda")
    raft = dis = None
    if args.wswap == "raft":
        from torchvision.models.optical_flow import Raft_Large_Weights, raft_large
        raft = raft_large(weights=Raft_Large_Weights.DEFAULT, progress=False).eval().to(dev)
    if args.wswap == "dis":
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)

    def rgb(path):
        return np.asarray(Image.open(path).convert("RGB").resize((1024, 1024), Image.Resampling.BILINEAR))

    def flow_u(cur_path, prev_path):
        key = (cur_path, prev_path)
        if key not in Ctx.cache:
            if raft is not None:
                f = lambda p: torch.from_numpy(rgb(p).copy()).to(dev).permute(2, 0, 1)[None].float() / 127.5 - 1
                with torch.inference_mode(), torch.autocast("cuda", enabled=False):
                    flow = raft(f(cur_path), f(prev_path), num_flow_updates=12)[-1]
            else:
                g = lambda p: cv2.cvtColor(rgb(p), cv2.COLOR_RGB2GRAY)
                flow = torch.from_numpy(dis.calc(g(cur_path), g(prev_path), None)).permute(2, 0, 1)[None].to(dev)
            Ctx.cache[key] = bs.flow_to_u(flow)
        return Ctx.cache[key]

    def corr_weights(self, cur, prev):
        Ctx.checks["transports"] += 1
        if Ctx.last_feat is None or prev is not Ctx.last_feat and not torch.equal(prev, Ctx.last_feat):
            Ctx.checks["prev_mismatch"] += 1
            raise RuntimeError("prev is not the corr feature of the previous update")
        if Ctx.last_path == Ctx.cur_path:
            Ctx.checks["same_frame"] += 1
        with torch.no_grad(), torch.autocast(device_type=cur.device.type, enabled=False):
            if args.wswap in ("raft", "dis"):
                w = bs.weights_from_u(flow_u(Ctx.cur_path, Ctx.last_path), self.corr_window, "bilinear")
            else:
                s = lc.local_similarity(cur, prev, self.corr_window)
                w = bs.baseline_weights(s, int(args.wswap[4:]), "bilinear", self.corr_window)
            w = w.expand(cur.shape[0], -1, -1, -1).contiguous()
            if self.log_corr:
                self.corr_log.append(lc.weight_stats(w, self.corr_window))
        return w

    if args.wswap in ("raft", "dis", "base3", "base9"):
        CPA._corr_weights = corr_weights
    argv = ["--condition", f"C1-{args.wswap}", "--trainer-checkpoint", CKPT, *rest]
    if args.wswap == "identity":
        argv += ["--corr-override", "identity"]
    sys.argv = [mae.__file__, *argv]
    mae.main()
    out = Path(rest[rest.index("--out-dir") + 1])
    meta = {"wswap": args.wswap, "argv": sys.argv, "checks": Ctx.checks,
            "c1_eval_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "blockshift_sha256": hashlib.sha256(Path(bs.__file__).read_bytes()).hexdigest()}
    (out / "c1_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
