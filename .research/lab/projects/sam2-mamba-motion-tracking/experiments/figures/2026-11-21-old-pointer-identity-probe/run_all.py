"""Step 2: pointer / object-score logit / C foreground numbers for every GT box of every frame.
Usage: run_all.py [max_frames_per_seq (timing only)]   Output: runs/.../cache/<dataset>/<seq>.npz (resumable)."""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import common as c
import torch, torch.nn.functional as F

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None
CH = 24
m = c.build()
c.check_code_unchanged()
assert torch.cuda.get_device_name(0) == "NVIDIA RTX A4000"
seqs = c.list_sequences()
ex = ThreadPoolExecutor(3)
t0 = time.time(); nfr = 0


def boxes_overlap(b):
    x1, y1, x2, y2 = b[:, 0], b[:, 1], b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    ox = np.minimum(x2[:, None], x2[None]) - np.maximum(x1[:, None], x1[None])
    oy = np.minimum(y2[:, None], y2[None]) - np.maximum(y1[:, None], y1[None])
    return (ox > 0) & (oy > 0)


for ds, seq, imgdir, gtp in seqs:
    outp = f"{c.RUNS}/cache/{ds}/{seq}.npz" if LIMIT is None else f"{c.RUNS}/cache_timing/{ds}/{seq}.npz"
    if os.path.exists(outp):
        continue
    c.check_code_unchanged()
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    rows = c.read_gt_rows(gtp, ds == "mot17")
    frames = sorted(set(rows[:, 0].astype(int).tolist()))
    if LIMIT:
        frames = frames[:LIMIT]
    names = {int(os.path.splitext(f)[0]): f for f in os.listdir(imgdir)}
    futs = {f: ex.submit(c.load_image, f"{imgdir}/{names[f]}") for f in frames[:6]}
    R = dict(frame=[], id=[], box=[], vis=[], logit=[], fg=[], excl=[], ptr=[])
    for n, f in enumerate(frames):
        if n + 6 < len(frames):
            futs[frames[n + 6]] = ex.submit(c.load_image, f"{imgdir}/{names[frames[n + 6]]}")
        img, H, W = futs.pop(f).result()
        r = rows[rows[:, 0] == f]
        bx = r[:, 2:6]
        xyxy = np.stack([bx[:, 0], bx[:, 1], bx[:, 0] + bx[:, 2], bx[:, 1] + bx[:, 3]], 1)
        xyxy[:, [0, 2]] = xyxy[:, [0, 2]].clip(0, W - 1); xyxy[:, [1, 3]] = xyxy[:, [1, 3]].clip(0, H - 1)
        enc = c.encode(m, img)
        ptr, logit, lows = [], [], []
        for i in range(0, len(r), CH):
            o = c.run_boxes(m, enc, xyxy[i:i + CH], H, W)
            ptr.append(o["ptr"]); logit.append(o["logit"]); lows.append(o["low"])
        ptr = torch.cat(ptr); logit = torch.cat(logit); low = torch.cat(lows).cuda()
        with torch.inference_mode():
            up = F.interpolate(low[:, None], size=(H, W), mode="bilinear", align_corners=False)[:, 0]
            fg = (up > 0)
            fga = fg.flatten(1).sum(1).cpu().numpy()
            ov = boxes_overlap(bx)
            excl = np.zeros(len(r))
            for i in range(len(r)):
                g = np.where(ov[i])[0]
                if len(g) <= 1:
                    excl[i] = fga[i]; continue
                pos = int(np.where(g == i)[0][0])
                win = up[g].argmax(0)  # exactly one winner per pixel; ties -> first index
                excl[i] = (fg[i] & (win == pos)).sum().item()
        R["frame"].append(r[:, 0]); R["id"].append(r[:, 1]); R["box"].append(bx); R["vis"].append(r[:, 6])
        R["logit"].append(logit.numpy()); R["fg"].append(fga); R["excl"].append(excl); R["ptr"].append(ptr.numpy())
        nfr += 1
        if nfr % 100 == 0:
            print(f"{ds}/{seq} {n+1}/{len(frames)}  total {nfr} frames  {(time.time()-t0)/nfr:.3f}s/frame", flush=True)
    np.savez(outp, **{k: np.concatenate(v) for k, v in R.items()})
    print("saved", outp, flush=True)
print("ALL DONE", time.time() - t0, flush=True)
