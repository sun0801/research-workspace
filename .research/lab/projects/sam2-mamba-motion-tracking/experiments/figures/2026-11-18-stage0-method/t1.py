"""Stage 0-method, T1 (real videos) and T3 (candidate rank) of the 2026-11-17 spec, on the MOSE selection videos.

No training, SAM2 repo read-only. Per video of the split (data/splits.json), 12 evenly spaced consecutive pairs
(t-1 -> t, as 11/12 compute.py); a row is (object, pair) when the object has >= 1 cell (cell_labels) at t and is
visible at t-1.

Methods (all give W [K, 64, 64]; u = expected displacement of W):
  identity, softmax (tau 0.02), argmax, base{k}_{bilinear,nearest} (k in 1 3 5 9 15 64, blockshift.py),
  raft / dis (A-a: whole-cell flow mean / 16 -> weights_from_u bilinear). RAFT large 12 updates, DIS medium,
  both 1024x1024, flow frame t -> t-1.
Reference motion (spec glossary): RAFT t -> t-1 averaged over the object's own pixels of each cell / 16.
Per (row, method):
  edge_gt1, fold      inside the object's cells at t (compute.py coherence)
  epe                 mean ||u - u_ref|| over the object's cells at t ("RAFT との差")
  epe_{trans,affine,rest,unknown}  the same on the cells of each motion type (motion_diag.py cls05: residual of
                      the object-median translation <= 0.5 -> trans, else residual of the affine fit <= 0.5 -> affine,
                      else rest; "unknown" = cells whose object pixels are < 50% consistent at slack 16 px^2)
  epe_bnd, epe_int    cells within 1 cell of the object boundary (8-neighbour or image border) / the rest
  iou_all             t-1 coverage transported by W (>= 0.5) vs the object's cells at t
  iou_valid           the same on cells whose pixels are >= 50% consistent (fair_iou.py test, slack 0.5)
  iou_disagree        the same on "flow が食い違うマス" (whole map: >= 50% of the cell's pixels inconsistent at slack 16)
  dup                 share of the object's t-1 cells (coverage >= 0.5) with column sum > 1.5
  sim_gap             mean over the object's cells of max_d C(p, d) - sum_d W(p, d) C(p, d) (similarity lost by
                      the chosen destination; 0 for argmax)
T3: rank (1 = best) of the RAFT destination round(u_ref(p)) among the in-image window candidates, by C (k = 1) and
by the block scores S_k; cells whose RAFT destination falls outside the window are left out.

Run from the SAM2 repo root:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD:<dir> .venv-sam2/bin/python <dir>/t1.py \
      --split S1 --out <dir>/data/t1_S1
"""
import argparse
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision.models.optical_flow import Raft_Large_Weights, raft_large

import blockshift as bs
from sam2.modeling.latent_correspondence import column_sums, local_similarity, transport_reference
from training.measure_correspondence import (CELL, CELLS, RES, Tracker, boundary_mask, cell_labels, image_feature,
                                             image_tensor, label_map, video_frames)

HERE = Path(__file__).resolve().parent
KS = bs.KS
BASES = [f"base{k}_{t}" for k in KS for t in ("bilinear", "nearest")]
METHODS = ["identity", "softmax", "argmax"] + BASES + ["raft", "dis"]
CUTS = (0.25, 0.62, 1.23)


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB").resize((RES, RES), Image.Resampling.BILINEAR)).copy()


def raft_in(rgb, dev):
    return torch.from_numpy(rgb).to(dev).permute(2, 0, 1)[None].float() / 255.0 * 2 - 1


def consistent(b, f, slack):
    """b, f [2, H, W] (dx, dy) px; fair_iou.py / motion_diag.py forward-backward test."""
    ys, xs = torch.meshgrid(torch.arange(RES, device=b.device), torch.arange(RES, device=b.device), indexing="ij")
    gx, gy = (xs + 0.5 + b[0]) / RES * 2 - 1, (ys + 0.5 + b[1]) / RES * 2 - 1
    fw = F.grid_sample(f[None], torch.stack([gx, gy], -1)[None], mode="bilinear", padding_mode="border",
                       align_corners=False)[0]
    lhs = ((b + fw) ** 2).sum(0)
    rel = 0.01 * ((b ** 2).sum(0) + (fw ** 2).sum(0))
    inside = (gx.abs() <= 1) & (gy.abs() <= 1)
    return [(lhs < rel + a) & inside for a in slack]


def coherence(u, tgt):
    discs = []
    for dy, dx in ((0, 1), (1, 0)):
        a = tgt[: CELLS - dy, : CELLS - dx] & tgt[dy:, dx:]
        d = (u[:, : CELLS - dy, : CELLS - dx] - u[:, dy:, dx:]).norm(dim=0)
        discs.append(d[a])
    disc = torch.cat(discs)
    core = tgt[:-1, :-1] & tgt[:-1, 1:] & tgt[1:, :-1]
    det = ((1 + u[0, 1:, :-1] - u[0, :-1, :-1]) * (1 + u[1, :-1, 1:] - u[1, :-1, :-1])
           - (u[0, :-1, 1:] - u[0, :-1, :-1]) * (u[1, 1:, :-1] - u[1, :-1, :-1]))
    return (float((disc > 1).float().mean()) if disc.numel() else None,
            float((det[core] <= 0).float().mean()) if core.any() else None)


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u > 0 else None


def mean_on(x, m):
    return float(x[m].mean()) if bool(m.any()) else None


YS, XS = torch.meshgrid(torch.arange(CELLS), torch.arange(CELLS), indexing="ij")


def affine_resid(u, m, iters=3):
    """motion_diag.py affine_fit (CPU)."""
    ys, xs = YS[m].float(), XS[m].float()
    a = torch.stack([ys - ys.mean(), xs - xs.mean(), torch.ones_like(ys)], 1)
    b = torch.stack([u[0][m], u[1][m]], 1)
    keep, sol = torch.ones(len(ys), dtype=torch.bool), None
    for _ in range(iters):
        if int(keep.sum()) < 6:
            break
        sol = torch.linalg.lstsq(a[keep], b[keep]).solution
        res = (a @ sol - b).norm(dim=1)
        keep = res <= max(1.0, float(res.median()))
    return None if sol is None else (a @ sol - b).norm(dim=1)


def motion_types(u_ref, known):
    """cell type map (CPU long): 0 unknown/outside, 1 trans, 2 affine, 3 rest (cls05 of motion_diag.py),
    4 known but not classified (object with < 20 known cells or no affine fit)."""
    typ = torch.zeros(CELLS, CELLS, dtype=torch.long)
    n = int(known.sum())
    if n < 3:
        return typ, None
    d = torch.stack([u_ref[0][known].median(), u_ref[1][known].median()])
    rt = (u_ref - d.view(2, 1, 1)).norm(dim=0)[known]
    mag = float(d.norm())
    if n < 20:
        typ[known] = 4  # known but not classified: motion_diag classifies only objects with >= 20 known cells
        return typ, mag
    ra = affine_resid(u_ref, known)
    if ra is None:
        typ[known] = 4
        return typ, mag
    cls = torch.where(rt <= 0.5, 1, torch.where(ra <= 0.5, 2, 3))
    typ[known] = cls
    return typ, mag


def ranks(scores, ref_k, valid_ref):
    """scores [K, H, W] (-inf outside), ref_k [H, W] long -> rank [H, W] (1 = best) of the reference candidate."""
    ref = scores.gather(0, ref_k.clamp(0, scores.shape[0] - 1)[None])[0]
    r = (scores > ref[None]).sum(0) + 1
    return torch.where(valid_ref & torch.isfinite(ref), r, torch.zeros_like(r))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["S1", "S2"], required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pairs", type=int, default=12)
    ap.add_argument("--limit-videos", type=int, default=None)
    ap.add_argument("--expect-gpu", default="RTX A4000")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    dev = torch.device("cuda")
    if args.expect_gpu not in torch.cuda.get_device_name(0):
        sys.exit(f"cuda:0 is {torch.cuda.get_device_name(0)!r}; set CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0")
    videos = json.loads((HERE / "data/splits.json").read_text())[args.split][: args.limit_videos]
    meta = {"started": datetime.now().isoformat(timespec="seconds"), "host": platform.node(),
            "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "argv": sys.argv, "split": args.split,
            "videos": len(videos), "pairs_per_video": args.pairs, "methods": METHODS}
    (args.out / "meta.json").write_text(json.dumps(meta, indent=1))
    tracker = Tracker(dev)
    raft = raft_large(weights=Raft_Large_Weights.DEFAULT, progress=False).eval().to(dev)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    win, r = bs.WINDOW, bs.WINDOW // 2
    rows, t0 = [], time.time()
    fo = (args.out / "rows.jsonl").open("w")
    for vi, video in enumerate(videos):
        fids, ipaths, mpaths = video_frames(video)
        n = len(fids)
        if n < 2:
            continue
        ts = sorted({int(round(x)) for x in np.linspace(1, n - 1, min(args.pairs, n - 1))})
        feats, bigs, labs = {}, {}, {}
        for t in sorted(set(ts) | {t - 1 for t in ts}):
            vf, _, _ = tracker.backbone(image_tensor(ipaths[t]))
            feats[t] = image_feature(vf)
            bigs[t] = label_map(mpaths[t])[0]
            labs[t] = cell_labels(bigs[t])
        for t in ts:
            s = local_similarity(feats[t][None], feats[t - 1][None], win)  # [1, K, 64, 64]
            rgb_t, rgb_s = load_rgb(ipaths[t]), load_rgb(ipaths[t - 1])
            with torch.inference_mode():
                xt, xs_ = raft_in(rgb_t, dev), raft_in(rgb_s, dev)
                bw = raft(xt, xs_, num_flow_updates=12)[-1][0].float()
                fw = raft(xs_, xt, num_flow_updates=12)[-1][0].float()
            strict, loose = consistent(bw, fw, (0.5, 16.0))
            valid = F.avg_pool2d(strict.float()[None, None], CELL)[0, 0] >= 0.5          # fair_iou cells
            disagree = F.avg_pool2d((~loose).float()[None, None], CELL)[0, 0] > 0.5      # flow が食い違うマス
            dflow = torch.from_numpy(dis.calc(cv2.cvtColor(rgb_t, cv2.COLOR_RGB2GRAY),
                                              cv2.cvtColor(rgb_s, cv2.COLOR_RGB2GRAY), None)).permute(2, 0, 1)
            W = {"identity": bs.identity_weights(s), "softmax": bs.softmax_weights(s), "argmax": bs.argmax_weights(s)}
            for k in KS:
                for tr in ("bilinear", "nearest"):
                    W[f"base{k}_{tr}"] = bs.baseline_weights(s, k, tr)
            W["raft"] = bs.weights_from_u(bs.flow_to_u(bw[None]), win, "bilinear")
            W["dis"] = bs.weights_from_u(bs.flow_to_u(dflow[None].to(dev)), win, "bilinear")
            U = {m: bs.expected_u(w)[0] for m, w in W.items()}
            cols = {m: column_sums(w, win)[0] for m, w in W.items()}
            smax = s[0].max(0).values
            sfin = torch.where(torch.isfinite(s[0]), s[0], torch.zeros_like(s[0]))
            simgap = {m: smax - (w[0] * sfin).sum(0) for m, w in W.items()}
            blocks = {k: bs.block_scores(s, k)[0] for k in KS}
            objs = [int(o) for o in labs[t].unique().tolist() if o != 0 and bool((bigs[t - 1] == o).any())]
            if not objs:
                continue
            covs = torch.stack([F.avg_pool2d((bigs[t - 1] == o).float()[None, None], CELL)[0, 0] for o in objs])[None].to(dev)
            moved = {m: transport_reference(covs, w, win)[0] >= 0.5 for m, w in W.items()}
            lab_t = labs[t].to(dev)
            for oi, oid in enumerate(objs):
                tgt = lab_t == oid
                mpix = (bigs[t] == oid).to(dev).float()
                cnt = F.avg_pool2d(mpix[None, None], CELL)[0, 0] * CELL * CELL
                ref = F.avg_pool2d((bw * mpix)[None], CELL)[0] * CELL * CELL / cnt.clamp(min=1)
                u_ref = torch.stack([ref[1], ref[0]]) / CELL  # (dy, dx) cells
                kcnt = F.avg_pool2d((mpix * loose.float())[None, None], CELL)[0, 0] * CELL * CELL
                known = tgt & (kcnt >= 0.5 * cnt)
                typ, mag = motion_types(u_ref.cpu(), known.cpu())
                typ = typ.to(dev)
                if mag is None:  # fewer than 3 known cells: median over all object cells
                    mag = float(torch.stack([u_ref[0][tgt].median(), u_ref[1][tgt].median()]).norm())
                layer = sum(mag >= c for c in CUTS)
                bnd = boundary_mask(tgt)
                src = covs[0, oi] >= 0.5
                row = {"video": video, "object": oid, "t": t, "frame": fids[t], "mag": mag, "layer": int(layer),
                       "cells": int(tgt.sum()), "known": int(known.sum()), "valid_cells": int((tgt & valid).sum()),
                       "disagree_cells": int((tgt & disagree).sum()),
                       "types": [int((tgt & (typ == i)).sum()) for i in range(5)]}
                # T3
                ref_int = u_ref.round().long()
                inwin = tgt & (ref_int.abs() <= r).all(0)
                ref_k = (ref_int[0] + r) * win + (ref_int[1] + r)
                for k in KS:
                    rk = ranks(blocks[k], ref_k, inwin)[inwin].float()
                    row[f"rank{k}"] = None if rk.numel() == 0 or (rk == 0).all() else {
                        "mean": float(rk[rk > 0].mean()), "top1": float((rk[rk > 0] == 1).float().mean()),
                        "top5": float((rk[rk > 0] <= 5).float().mean()), "n": int((rk > 0).sum())}
                for m in METHODS:
                    u = U[m]
                    e1, fold = coherence(u, tgt)
                    err = (u - u_ref).norm(dim=0)
                    mv = moved[m][oi]
                    row[m] = {"edge_gt1": e1, "fold": fold, "epe": mean_on(err, tgt),
                              "epe_bnd": mean_on(err, tgt & bnd), "epe_int": mean_on(err, tgt & ~bnd),
                              **{f"epe_{nm}": mean_on(err, tgt & (typ == i))
                                 for i, nm in enumerate(("unknown", "trans", "affine", "rest"))},
                              "iou_all": iou(mv, tgt), "iou_valid": iou(mv & valid, tgt & valid),
                              "iou_disagree": iou(mv & disagree, tgt & disagree),
                              "dup": float((cols[m][src] > 1.5).float().mean()) if src.any() else None,
                              "sim_gap": mean_on(simgap[m], tgt)}
                fo.write(json.dumps(row) + "\n")
                rows.append(1)
        fo.flush()
        print(json.dumps({"i": vi, "video": video, "frames": n, "rows": len(rows),
                          "elapsed_s": round(time.time() - t0, 1)}), flush=True)
    fo.close()
    meta.update(finished=datetime.now().isoformat(timespec="seconds"), rows=len(rows),
                seconds=round(time.time() - t0, 1))
    (args.out / "meta.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
