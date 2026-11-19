"""T4: time per frame of each correspondence method (record only, not used for any decision).

Input per frame: the F0 image-encoder features of t-1 and t (already computed by the tracker, not timed) and the
1024x1024 RGB frames. Timed per method: local similarity (15x15) + the method's W, or for A-a the flow (RAFT large
12 updates on GPU / DIS medium on CPU incl. the copy to the GPU) + flow_to_u + weights_from_u. CUDA synchronized,
3 warm-up frames, then the median over the frames (first pair of each of the first --videos S1 videos).

  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD:<dir> .venv-sam2/bin/python <dir>/t4.py --out <dir>/data/t4.json
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.models.optical_flow import Raft_Large_Weights, raft_large

import blockshift as bs
from sam2.modeling.latent_correspondence import local_similarity
from t1 import load_rgb, raft_in
from training.measure_correspondence import Tracker, image_feature, image_tensor, video_frames

HERE = Path(__file__).resolve().parent


def timed(fn):
    torch.cuda.synchronize()
    t = time.perf_counter()
    fn()
    torch.cuda.synchronize()
    return time.perf_counter() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--videos", type=int, default=23)
    args = ap.parse_args()
    dev = torch.device("cuda")
    if "RTX A4000" not in torch.cuda.get_device_name(0):
        sys.exit("set CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0")
    smi = lambda: subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader", "-i", "0"],
                                 capture_output=True, text=True).stdout.strip()
    others_before = smi()
    tracker = Tracker(dev)
    raft = raft_large(weights=Raft_Large_Weights.DEFAULT, progress=False).eval().to(dev)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    frames = []
    for video in json.loads((HERE / "data/splits.json").read_text())["S1"][: args.videos]:
        _, ip, _ = video_frames(video)
        f = [image_feature(tracker.backbone(image_tensor(ip[i]))[0])[None] for i in (0, 1)]
        frames.append((f[1], f[0], load_rgb(ip[1]), load_rgb(ip[0])))
    win = bs.WINDOW
    methods = {"identity": lambda s: bs.identity_weights(s), "softmax": lambda s: bs.softmax_weights(s),
               "argmax": lambda s: bs.argmax_weights(s)}
    for k in bs.KS:
        for tr in ("bilinear", "nearest"):
            methods[f"base{k}_{tr}"] = lambda s, k=k, tr=tr: bs.baseline_weights(s, k, tr)
    times = {m: [] for m in ["similarity"] + list(methods) + ["raft", "dis"]}
    with torch.inference_mode():
        for cur, prev, rt, rs in frames:
            times["similarity"].append(timed(lambda: local_similarity(cur, prev, win)))
            s = local_similarity(cur, prev, win)
            for m, fn in methods.items():
                times[m].append(timed(lambda: (local_similarity(cur, prev, win), fn(s))))

            def a_raft():
                flow = raft(raft_in(rt, dev), raft_in(rs, dev), num_flow_updates=12)[-1]
                bs.weights_from_u(bs.flow_to_u(flow), win)

            def a_dis():
                flow = dis.calc(cv2.cvtColor(rt, cv2.COLOR_RGB2GRAY), cv2.cvtColor(rs, cv2.COLOR_RGB2GRAY), None)
                f = torch.from_numpy(flow).permute(2, 0, 1)[None].to(dev)
                bs.weights_from_u(bs.flow_to_u(f), win)
            times["raft"].append(timed(a_raft))
            times["dis"].append(timed(a_dis))
    out = {"gpu": torch.cuda.get_device_name(0), "frames_timed": len(frames) - 3, "warmup": 3,
           "other_gpu0_processes_before": others_before, "other_gpu0_processes_after": smi(),
           "median_ms": {m: round(1000 * float(np.median(t[3:])), 2) for m, t in times.items()},
           "note": "base*/softmax/argmax/identity include the local similarity; raft/dis include the flow"}
    args.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
