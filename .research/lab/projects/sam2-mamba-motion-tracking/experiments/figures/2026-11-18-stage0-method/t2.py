"""T2 of the 2026-11-17 spec: synthetic pairs with a known motion (stage 0-method, no training).

Samples: the same 200 (video, object, frame) as stage 0b of the 11/04 spec (training.measure_correspondence
cmd_translate): candidates = for each of the 100 T2 videos (sorted), each object id (sorted), each frame t where
the object has a cell inside the 8-cell border; random.Random(123).sample(candidates, 200). The candidate list is
rebuilt from the GT masks (the 0b cache is on another host) and saved to data/t2_samples.json.

For each sample, the previous frame is the original frame t and the current frame is a transformed copy:
  (1) translation by d in {0.25, 0.5, 1, 2, 4} cells (4..64 px), horizontal / vertical / diagonal, zero fill
      (training.measure_correspondence.translate, as 0b);
  (2) only the object's region: rotation about the object's centroid by 2.5, 5, 10 deg; scaling about it by
      +-4, +-8, +-16 %;
  (3) only the object's region: smooth warp, source = x + A (sin(2 pi y / L), sin(2 pi x / L)) with A = 1 cell,
      L = 8 cells (dx depends on y, dy on x).
  In (2)(3) the current frame is the original outside the moved object; the part of the original object that the
  moved object no longer covers is zero filled (no duplicated object), as the translation fill.
True displacement u*(p) (target -> source, cells) = mean over the cell's pixels of (source - x) / 16.
Target cells: the object's cells in the current frame (cell_labels), not on the object's boundary
(boundary_mask), at least 8 cells from the image border (0b). A row without such cells is left out (counted).
Methods: identity, softmax (tau 0.02), argmax, baseline k in {1,3,5,9,15,64} x {bilinear, nearest}
(blockshift.py). u = expected displacement of W. Row value = median over the target cells of |u - u*| (cells).
Aggregation (agg.py): row = (sample, transform); object mean -> video mean -> mean over videos; bootstrap over
videos (10,000, seed 123).

Run from the SAM2 repo root:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD .venv-sam2/bin/python <dir>/t2.py
"""
import argparse
import hashlib
import json
import math
import platform
import random
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agg  # noqa: E402
import blockshift as bs  # noqa: E402
from sam2.modeling.latent_correspondence import local_similarity  # noqa: E402
from training.measure_correspondence import (  # noqa: E402
    CELL, CELLS, RES, Tracker, boundary_mask, cell_labels, image_feature, image_tensor, label_map, translate,
    video_frames,
)

SHIFTS = (0.25, 0.5, 1, 2, 4)
DIRS = {"h": (0, 1), "v": (1, 0), "d": (1, 1)}
ROTS = (2.5, 5.0, 10.0)
SCALES = (-0.16, -0.08, -0.04, 0.04, 0.08, 0.16)
WARP_A, WARP_L = 1.0, 8.0
METHODS = ["identity", "softmax", "argmax"] + [f"k{k}_{t}" for k in bs.KS for t in ("bilinear", "nearest")]


def candidates(videos):
    cand = []
    for video in sorted(videos):
        fids, _, mpaths = video_frames(video)
        bigs = [label_map(p)[0] for p in mpaths]
        lab = torch.stack([cell_labels(b) for b in bigs])
        objects = sorted({int(i) for b in bigs for i in b.unique().tolist() if i != 0})
        for oid in objects:
            for t in range(lab.shape[0]):
                if bool((lab[t, 8:-8, 8:-8] == oid).any()):
                    cand.append((video, oid, t))
    return cand


def warp_object(x, big, oid, src):
    """src [H, W, 2] (x, y) px source of each target pixel. Returns current image, label map, u* [2, 64, 64]."""
    dev = x.device
    grid = torch.stack([(src[..., 0] + 0.5) / RES * 2 - 1, (src[..., 1] + 0.5) / RES * 2 - 1], -1)[None]
    obj = (big == oid).float().to(dev)
    moved_mask = F.grid_sample(obj[None, None], grid, mode="nearest", padding_mode="zeros", align_corners=False)[0, 0] > 0.5
    moved_img = F.grid_sample(x[None], grid, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
    cur = torch.where(obj.bool()[None], torch.zeros_like(x), x)
    cur = torch.where(moved_mask[None], moved_img, cur)
    big_cur = big.clone()
    big_cur[big == oid] = 0
    big_cur[moved_mask.cpu()] = oid
    ys, xs = torch.meshgrid(torch.arange(RES, device=dev, dtype=torch.float32),
                            torch.arange(RES, device=dev, dtype=torch.float32), indexing="ij")
    disp = torch.stack([src[..., 1] - ys, src[..., 0] - xs])  # (dy, dx) px
    u = F.avg_pool2d(disp[None], CELL)[0] / CELL
    return cur, big_cur, u


def affine_src(c, rot_deg, scale, dev):
    ys, xs = torch.meshgrid(torch.arange(RES, device=dev, dtype=torch.float32),
                            torch.arange(RES, device=dev, dtype=torch.float32), indexing="ij")
    th = math.radians(rot_deg)
    dx, dy = xs + 0.5 - c[0], ys + 0.5 - c[1]
    # content rotated by +th and scaled by s: source = c + R(-th) (x - c) / s
    sx = (math.cos(th) * dx + math.sin(th) * dy) / scale + c[0] - 0.5
    sy = (-math.sin(th) * dx + math.cos(th) * dy) / scale + c[1] - 0.5
    return torch.stack([sx, sy], -1)


def warp_src(dev):
    ys, xs = torch.meshgrid(torch.arange(RES, device=dev, dtype=torch.float32),
                            torch.arange(RES, device=dev, dtype=torch.float32), indexing="ij")
    a, lam = WARP_A * CELL, WARP_L * CELL
    return torch.stack([xs + a * torch.sin(2 * math.pi * (ys + 0.5) / lam),
                        ys + a * torch.sin(2 * math.pi * (xs + 0.5) / lam)], -1)


def all_u(s):
    out = {"identity": bs.identity_weights(s), "softmax": bs.softmax_weights(s), "argmax": bs.argmax_weights(s)}
    for k in bs.KS:
        for t in ("bilinear", "nearest"):
            out[f"k{k}_{t}"] = bs.baseline_weights(s, k, t)
    return {m: bs.expected_u(w)[0] for m, w in out.items()}


def transforms(x, big, oid, dev):
    for dname, (uy, ux) in DIRS.items():
        for d in SHIFTS:
            dy, dx = int(round(uy * d * CELL)), int(round(ux * d * CELL))
            u = torch.zeros(2, CELLS, CELLS, device=dev)
            u[0], u[1] = -dy / CELL, -dx / CELL
            yield ("trans", f"{d}", dname), translate(x, dy, dx), translate(big[None], dy, dx)[0], u
    m = (big == oid)
    ys, xs = torch.nonzero(m, as_tuple=True)
    c = (xs.float().mean().item() + 0.5, ys.float().mean().item() + 0.5)
    for r in ROTS:
        yield ("rot", f"{r}", "-"), *warp_object(x, big, oid, affine_src(c, r, 1.0, dev))
    for sc in SCALES:
        yield ("scale", f"{sc:+.2f}", "-"), *warp_object(x, big, oid, affine_src(c, 0.0, 1 + sc, dev))
    yield ("warp", f"A{WARP_A}_L{WARP_L}", "-"), *warp_object(x, big, oid, warp_src(dev))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "data")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()
    if args.summary_only:
        return summarize(args.out)
    dev = torch.device("cuda")
    if "RTX A4000" not in torch.cuda.get_device_name(0):
        sys.exit("set CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0")
    splits = json.loads((args.out / "splits.json").read_text())
    sfile = args.out / "t2_samples.json"
    if not sfile.exists():
        cand = candidates(splits["T2"])
        sfile.write_text(json.dumps({"candidates": len(cand), "samples": random.Random(123).sample(cand, 200)}))
    samples = [tuple(x) for x in json.loads(sfile.read_text())["samples"]]
    samples = samples[: args.limit]
    meta = {"started": datetime.now().isoformat(timespec="seconds"), "host": platform.node(),
            "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "argv": sys.argv, "samples": len(samples)}
    tracker = Tracker(dev)
    rows, skipped, t0 = [], 0, time.time()
    inner = torch.zeros(CELLS, CELLS, dtype=torch.bool, device=dev)
    inner[8:-8, 8:-8] = True
    for si, (video, oid, t) in enumerate(samples):
        _, ipaths, mpaths = video_frames(video)
        x = image_tensor(ipaths[t]).to(dev)
        big, _ = label_map(mpaths[t])
        vf, _, _ = tracker.backbone(x)
        f_prev = image_feature(vf)
        for (fam, par, dname), xc, bigc, ustar in transforms(x, big, oid, dev):
            tgt = (cell_labels(bigc.cpu()) == oid).to(dev)
            tgt = tgt & ~boundary_mask(tgt) & inner
            if not tgt.any():
                skipped += 1
                continue
            vfc, _, _ = tracker.backbone(xc)
            s = local_similarity(image_feature(vfc)[None], f_prev[None], bs.WINDOW)
            us = all_u(s)
            err = {m: float((u - ustar).norm(dim=0)[tgt].median()) for m, u in us.items()}
            rows.append({"video": video, "object": oid, "t": t, "family": fam, "param": par, "dir": dname,
                         "cells": int(tgt.sum()), "true_mag_med": float(ustar.norm(dim=0)[tgt].median()), "err": err})
        if si % 10 == 0:
            print(json.dumps({"i": si, "video": video, "rows": len(rows), "skipped": skipped,
                              "elapsed_s": round(time.time() - t0, 1)}), flush=True)
    with (args.out / "t2_rows.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    meta.update(finished=datetime.now().isoformat(timespec="seconds"), rows=len(rows), skipped=skipped,
                seconds=round(time.time() - t0, 1))
    (args.out / "t2_meta.json").write_text(json.dumps(meta, indent=1))
    summarize(args.out)


def summarize(out):
    rows = [json.loads(l) for l in (out / "t2_rows.jsonl").read_text().splitlines()]
    meta = json.loads((out / "t2_meta.json").read_text())
    e = lambda m: (lambda r: r["err"][m])
    L = ["# T2 summary（正解が分かる合成）", "",
         f"- 実行：{meta['started']}〜{meta.get('finished')}、{meta['host']}、{meta['gpu']}、torch {meta['torch']}",
         f"- 標本：{meta['samples']}（段階0b と同じ選び方、data/t2_samples.json）。行 {len(rows)}、内側のマスがなく除いた行 {meta['skipped']}。"
         f"動画 {len({r['video'] for r in rows})}・物体 {len({(r['video'], r['object']) for r in rows})}",
         "- 値：位置の誤差（物体の内側のマスの |u − u*| の中央値、マス）。行 → 物体平均 → 動画平均 → 動画の平均。[ ] は動画単位の bootstrap 95% 区間（10,000回、seed 123）",
         ""]
    # gate (a)
    L += ["## 関門 (a) の判定（基準案、全 k）", "",
          "前半：d＝1・2・4 で誤差（動画の平均）≤ 0.5。後半：d＝0.25・0.5 で（基準案 − identity）の区間の上限 < ＋0.05。方向（横・縦・斜め）はまとめて1つの集計。", "",
          "| 方式 | d=1 | d=2 | d=4 | d=0.25 差 | d=0.5 差 | 前半 | 後半 | (a) |", "|---|---|---|---|---|---|---|---|---|"]
    tr = lambda d: [r for r in rows if r["family"] == "trans" and float(r["param"]) == d]
    for t in ("bilinear", "nearest"):
        for k in bs.KS:
            m = f"k{k}_{t}"
            pts = [agg.summary(tr(d), e(m)) for d in (1, 2, 4)]
            dif = [agg.paired(tr(d), e(m), e("identity")) for d in (0.25, 0.5)]
            a1 = all(p[0] <= 0.5 for p in pts)
            a2 = all(x[2] < 0.05 for x in dif)
            L.append(f"| {m} | " + " | ".join(f"{p[0]:.3f}" for p in pts) + " | " +
                     " | ".join(agg.fmt(x, sign=True) for x in dif) +
                     f" | {'○' if a1 else '×'} | {'○' if a2 else '×'} | {'通る' if a1 and a2 else '落ちる'} |")
    L += ["", "関門 (a) は bilinear の行で判定する（spec の基準案の運び方）。nearest は参考。", ""]
    # full tables
    for fam, title in (("trans", "① 平行移動"), ("rot", "② 回転"), ("scale", "② 拡大縮小"), ("warp", "③ 滑らかなゆがみ")):
        params = sorted({r["param"] for r in rows if r["family"] == fam}, key=float if fam in ("trans", "rot", "scale") else str)
        L += [f"## {title}：位置の誤差（マス）", "", "| 方式 | " + " | ".join(params) + " |", "|---|" + "---|" * len(params)]
        for m in METHODS:
            L.append(f"| {m} | " + " | ".join(agg.fmt(agg.summary([r for r in rows if r["family"] == fam and r["param"] == p], e(m)))
                                             for p in params) + " |")
        L.append("")
    L += ["## ① 平行移動の方向別（bilinear の基準案と identity・softmax、点推定）", "",
          "| 方式 | " + " | ".join(f"{d}{dn}" for d in SHIFTS for dn in DIRS) + " |", "|---|" + "---|" * (len(SHIFTS) * len(DIRS))]
    for m in ["identity", "softmax"] + [f"k{k}_bilinear" for k in bs.KS]:
        L.append(f"| {m} | " + " | ".join(
            f"{agg.summary([r for r in rows if r['family'] == 'trans' and float(r['param']) == d and r['dir'] == dn], e(m))[0]:.2f}"
            for d in SHIFTS for dn in DIRS) + " |")
    sha = hashlib.sha256((out / "t2_rows.jsonl").read_bytes()).hexdigest()
    L += ["", f"- sha256 t2_rows.jsonl: {sha}", ""]
    (out / "t2_summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:30]))


if __name__ == "__main__":
    main()
