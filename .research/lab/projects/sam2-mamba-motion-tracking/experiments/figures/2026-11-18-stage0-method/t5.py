"""T5 of the 2026-11-17 spec: sub-cell motion kept for 100 frames (stage 0-method, no training).

Synthetic sequences: a camera pan over a real frame. Images: frame 0 of the first 10 T2 videos (sorted; fit
videos, never tuning). The normalized 1024x1024 frame is stretched to 1024 x (1024 + 816) px and a 1024-wide
window slides left by v * 16 px per frame (bilinear sampling), so the whole content moves right by v cells per
frame, v in {0.1, 0.2, 0.3, 0.5}, frames 0..100. True displacement u* = (0, -v) for every cell (target -> source).

Transported quantity: an object coverage of 6x6 cells (rows 29-34, columns 3-8, centroid (31.5, 5.5)) at frame 0,
carried 100 times. Its true position at frame 100 is (31.5, 5.5 + 100 v).
Motion: "true" (u*), or "est" = the baseline estimated from the similarity table of each consecutive pair
(F0 image-encoder features, window 15; blockshift.block_shift with each k in {1,3,5,9,15,64}).
Transport:
  bilinear  W = blockshift.weights_from_u(u, "bilinear") with the sub-cell u
  nearest   W = weights_from_u(d, "nearest") with the integer d (true: round half away from zero of u*;
            est: d* of the baseline)
  carry     the spec's carry-over: s(p) = u(p) + r(p + [u(p)]), destination p + [s(p)], r'(p) = s(p) - [s(p)],
            r carried with the state, r = 0 at frame 0; [.] rounds half away from zero; indices clamped to the window
            and the image like weights_from_u. u = the sub-cell u (true or est).
Metrics at frame 100: offset = |coverage-weighted centroid - true position| (cells); spread = coverage-weighted
standard deviation along x (motion axis) and y (cells; 1.708 at frame 0); mass = sum / 36.
Rows = (video, v, motion, k, transport); aggregation agg.py (videos as units; object = 0).

Run from the SAM2 repo root:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD .venv-sam2/bin/python <dir>/t5.py
"""
import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agg  # noqa: E402
import blockshift as bs  # noqa: E402
from sam2.modeling.latent_correspondence import local_similarity, transport_reference  # noqa: E402
from training.measure_correspondence import CELL, CELLS, RES, Tracker, image_feature, image_tensor, video_frames  # noqa: E402

VS = (0.1, 0.2, 0.3, 0.5)
STEPS = 100
EXTRA = 816
N_VIDEOS = 10
TRANSPORTS = ("bilinear", "nearest", "carry")


def rnd(x):
    return torch.sign(x) * torch.floor(x.abs() + 0.5)


def frames(x, v, dev):
    """x [3, 1024, 1024] -> generator of 101 frames, content moving right by v cells per frame."""
    canvas = F.interpolate(x[None].to(dev), size=(RES, RES + EXTRA), mode="bilinear", align_corners=False)
    wc = RES + EXTRA
    ys, xs = torch.meshgrid(torch.arange(RES, device=dev, dtype=torch.float32),
                            torch.arange(RES, device=dev, dtype=torch.float32), indexing="ij")
    for j in range(STEPS + 1):
        off = EXTRA - j * v * CELL
        grid = torch.stack([(xs + off + 0.5) / wc * 2 - 1, (ys + 0.5) / RES * 2 - 1], -1)[None]
        yield F.grid_sample(canvas, grid, mode="bilinear", padding_mode="border", align_corners=False)[0]


def carry_step(c, r, u):
    """c [H, W] coverage, r [2, H, W] remainder, u [2, H, W] sub-cell motion -> c', r'."""
    h, w = c.shape
    R = bs.WINDOW // 2
    ys = torch.arange(h, device=c.device).view(h, 1).expand(h, w)
    xs = torch.arange(w, device=c.device).view(1, w).expand(h, w)

    def dest(d):
        dy = d[0].clamp(-R, R)
        dx = d[1].clamp(-R, R)
        return (ys + dy.long()).clamp(0, h - 1), (xs + dx.long()).clamp(0, w - 1)

    qy, qx = dest(rnd(u))
    s = u + r[:, qy, qx]
    dy, dx = dest(rnd(s))
    return c[dy, dx], s - rnd(s)


def run(us, mode):
    """us: list of 100 u fields [2, H, W] (or one, reused). Returns the final coverage [H, W]."""
    c = torch.zeros(CELLS, CELLS, device=us[0].device)
    c[29:35, 3:9] = 1
    r = torch.zeros(2, CELLS, CELLS, device=c.device)
    for j in range(STEPS):
        u = us[j % len(us)]
        if mode == "carry":
            c, r = carry_step(c, r, u)
        else:
            W = bs.weights_from_u(u[None], bs.WINDOW, mode)
            c = transport_reference(c[None, None], W, bs.WINDOW)[0, 0]
    return c


def metrics(c, v):
    ys, xs = torch.meshgrid(torch.arange(CELLS, device=c.device, dtype=torch.float32),
                            torch.arange(CELLS, device=c.device, dtype=torch.float32), indexing="ij")
    m = c.sum()
    cy, cx = (c * ys).sum() / m, (c * xs).sum() / m
    sy = ((c * (ys - cy) ** 2).sum() / m).sqrt()
    sx = ((c * (xs - cx) ** 2).sum() / m).sqrt()
    off = ((cy - 31.5) ** 2 + (cx - (5.5 + STEPS * v)) ** 2).sqrt()
    return {"offset": float(off), "lag_x": float(5.5 + STEPS * v - cx), "spread_x": float(sx), "spread_y": float(sy),
            "mass": float(m / 36)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "data")
    ap.add_argument("--limit", type=int, default=N_VIDEOS)
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()
    if args.summary_only:
        return summarize(args.out)
    dev = torch.device("cuda")
    if "RTX A4000" not in torch.cuda.get_device_name(0):
        sys.exit("set CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0")
    videos = sorted(json.loads((args.out / "splits.json").read_text())["T2"])[: args.limit]
    meta = {"started": datetime.now().isoformat(timespec="seconds"), "host": platform.node(),
            "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "argv": sys.argv, "videos": videos}
    tracker = Tracker(dev)
    rows, t0 = [], time.time()
    for v in VS:
        ut = torch.zeros(2, CELLS, CELLS, device=dev)
        ut[1] = -v
        for mode in TRANSPORTS:
            u_used = rnd(ut) if mode == "nearest" else ut
            res = metrics(run([u_used], mode), v)
            for video in videos:  # deterministic; one row per video keeps the table shape
                rows.append({"video": video, "object": 0, "v": v, "motion": "true", "k": None, "transport": mode, **res})
    for vi, video in enumerate(videos):
        _, ipaths, _ = video_frames(video)
        x = image_tensor(ipaths[0])
        for v in VS:
            feats = []
            for fr in frames(x, v, dev):
                vf, _, _ = tracker.backbone(fr)
                feats.append(image_feature(vf))
            ss = [local_similarity(feats[j + 1][None], feats[j][None], bs.WINDOW) for j in range(STEPS)]
            for k in bs.KS:
                ub = [bs.block_shift(s, k, "bilinear")[0] for s in ss]
                un = [bs.block_shift(s, k, "nearest")[0] for s in ss]
                tv = torch.tensor([0.0, -v], device=dev).view(2, 1, 1)
                est_err = float(torch.stack([(u - tv).norm(dim=0)[24:40, :].mean() for u in ub]).mean())
                for mode, us in (("bilinear", ub), ("nearest", un), ("carry", ub)):
                    rows.append({"video": video, "object": 0, "v": v, "motion": "est", "k": k, "transport": mode,
                                 "u_err_band": est_err, **metrics(run(us, mode), v)})
        print(json.dumps({"i": vi, "video": video, "rows": len(rows), "elapsed_s": round(time.time() - t0, 1)}), flush=True)
    with (args.out / "t5_rows.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    meta.update(finished=datetime.now().isoformat(timespec="seconds"), rows=len(rows), seconds=round(time.time() - t0, 1))
    (args.out / "t5_meta.json").write_text(json.dumps(meta, indent=1))
    summarize(args.out)


def summarize(out):
    rows = [json.loads(l) for l in (out / "t5_rows.jsonl").read_text().splitlines()]
    meta = json.loads((out / "t5_meta.json").read_text())
    g = lambda key: (lambda r: r[key])
    L = ["# T5 summary（1マス未満の動きを100フレーム続ける合成）", "",
         f"- 実行：{meta['started']}〜{meta.get('finished')}、{meta['host']}、{meta['gpu']}、torch {meta['torch']}",
         f"- 画像：T2 の動画（fit 由来、tuning は使わない）を名前順に並べた最初の {len(meta['videos'])} 本の、最初のフレーム。横方向のパン（全体が v マス/フレームで右へ動く）",
         "- 運ぶもの：6×6 マスの被覆（行 29〜34、列 3〜8）。最終フレーム（100 回運んだ後）で測る",
         "- ずれ：重心と真の位置の差（マス）。遅れ：動きの向きの不足分（正＝遅れ）。広がり：重みの標準偏差（マス、最初は 1.708）。質量：合計／36",
         "- 推定の行の値は、10 動画の平均 [動画単位の bootstrap 95% 区間]。真の移動の行は動画によらず同じ値", "",
         "## 真の移動で運ぶ場合", "", "| v | 運び方 | ずれ | 遅れ | 広がり x | 広がり y | 質量 |", "|---|---|---|---|---|---|---|"]
    for v in VS:
        for mode in TRANSPORTS:
            r = next(r for r in rows if r["motion"] == "true" and r["v"] == v and r["transport"] == mode)
            L.append(f"| {v} | {mode} | {r['offset']:.2f} | {r['lag_x']:+.2f} | {r['spread_x']:.2f} | {r['spread_y']:.2f} | {r['mass']:.3f} |")
    L += ["", "## 基準案で推定した移動で運ぶ場合", "",
          "| v | k | 運び方 | ずれ | 遅れ | 広がり x | 広がり y | 質量 | 推定の誤差（中央の帯） |", "|---|---|---|---|---|---|---|---|---|"]
    for v in VS:
        for k in bs.KS:
            for mode in TRANSPORTS:
                sub = [r for r in rows if r["motion"] == "est" and r["v"] == v and r["k"] == k and r["transport"] == mode]
                if not sub:
                    continue
                L.append(f"| {v} | {k} | {mode} | {agg.fmt(agg.summary(sub, g('offset')), nd=2)} | {agg.summary(sub, g('lag_x'))[0]:+.2f} | "
                         f"{agg.fmt(agg.summary(sub, g('spread_x')), nd=2)} | {agg.summary(sub, g('spread_y'))[0]:.2f} | "
                         f"{agg.summary(sub, g('mass'))[0]:.3f} | {agg.summary(sub, g('u_err_band'))[0]:.3f} |")
    sha = hashlib.sha256((out / "t5_rows.jsonl").read_bytes()).hexdigest()
    L += ["", "推定の誤差（中央の帯）：行 24〜39 の全マスで |u − u*| の平均（bilinear の u、100 組の平均）。", "",
          "nan：被覆がすべて画面の外へ出た（質量 0）。真の移動の nearest は四捨五入（0.5 は 1 に切り上げ）なので、v=0.5 では 1 マス/フレームで動き、64 マスの画面を出る。",
          "真の移動の bilinear の v=0.5 の遅れと質量の減少は、広がった裾が画面の右端に届いて切り詰められたため。",
          f"- sha256 t5_rows.jsonl: {sha}", ""]
    (out / "t5_summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:30]))


if __name__ == "__main__":
    main()
