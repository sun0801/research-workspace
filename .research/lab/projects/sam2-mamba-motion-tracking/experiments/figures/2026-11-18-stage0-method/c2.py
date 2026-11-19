"""C2 of the 2026-11-17 spec: the floor of the flow's false "does not fit" (stage 0-method, before T1).

Frames of S1 (2 per video: round(n/3) and round(2n/3)) are translated by a known amount d in {1.5, 3, 5} cells
(24, 48, 80 px), horizontally / vertically / diagonally (content moves by +d; zero fill). The pair (translated
frame = t, original frame = t - 1) is measured exactly as the stage 0-data diagnosis
(2026-11-16-dataset-motion-diagnosis/motion_diag.py, object_metrics: RAFT large 12 updates and DIS medium at
1024x1024, forward-backward consistency with 4 px slack, cells "unknown" removed, object cells averaged over the
object's own pixels, block-median fits). The true motion is one translation, so every "does not fit" is flow error.

Entering from outside the image: the translated frame has a zero (black) band where the content came from outside
the original frame. The band belongs to no object (the label map is translated with zero fill too), so it never
enters a fit; object pixels next to the band are kept (their flow error is part of the floor). Objects pushed
partly out of the frame are cropped. Rows with fewer than 3 object cells are left out (as motion_diag summarize).

Run from the SAM2 repo root:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD .venv-sam2/bin/python <dir>/c2.py
"""
import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.models.optical_flow import Raft_Large_Weights, raft_large

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "2026-11-16-dataset-motion-diagnosis"))
import agg  # noqa: E402
import motion_diag as md  # noqa: E402

MOSE_ROOT = md.MOSE_ROOT
SHIFTS = (1.5, 3, 5)
DIRS = {"h": (0, 1), "v": (1, 0), "d": (1, 1)}
KEYS = ["blk9_gt05", "dis_blk9_gt05", "blk3_gt05", "blk5_gt05", "blk15_gt05", "blk3_gt1", "blk9_gt1", "blk15_gt1",
        "trans_gt05", "trans_gt1", "trans_gt025", "dis_trans_gt05", "dis_trans_gt1", "unknown_cells", "mag"]


def shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[dy:, dx:] = a[: h - dy, : w - dx]
    return out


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
    videos = json.loads((args.out / "splits.json").read_text())["S1"][: args.limit]
    meta = {"started": datetime.now().isoformat(timespec="seconds"), "host": platform.node(),
            "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "argv": sys.argv, "videos": len(videos)}
    raft = raft_large(weights=Raft_Large_Weights.DEFAULT, progress=False).eval().to(dev)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    rows, t0 = [], time.time()
    for vi, video in enumerate(videos):
        ip = {int(p.stem): p for p in (MOSE_ROOT / "JPEGImages" / video).glob("*.jpg") if p.stem.isdigit()}
        mp = {int(p.stem): p for p in (MOSE_ROOT / "Annotations" / video).glob("*.png") if p.stem.isdigit()}
        fids = sorted(ip)
        n = len(fids)
        for t in sorted({int(round(n / 3)), int(round(2 * n / 3))} & set(range(n))):
            rgb = md.load_rgb(ip[fids[t]])
            lab = md.mose_label(mp[fids[t]]).numpy()
            gray_s = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            xs_ = md.raft_in(rgb, dev)
            for dname, (uy, ux) in DIRS.items():
                for d in SHIFTS:
                    dy, dx = int(round(uy * d * md.CELL)), int(round(ux * d * md.CELL))
                    rgb_t, lab_t = shift(rgb, dy, dx), torch.from_numpy(shift(lab, dy, dx))
                    with torch.inference_mode():
                        xt = md.raft_in(rgb_t, dev)
                        b = raft(xt, xs_, num_flow_updates=12)[-1][0].float()
                        f = raft(xs_, xt, num_flow_updates=12)[-1][0].float()
                        strict, valid = (x.cpu() for x in md.consistent(b, f))
                        b = b.cpu()
                    dflow = torch.from_numpy(dis.calc(cv2.cvtColor(rgb_t, cv2.COLOR_RGB2GRAY), gray_s, None)).permute(2, 0, 1).float()
                    for oid in [int(i) for i in np.unique(lab_t.numpy()) if i != 0]:
                        row, _ = md.object_metrics(lab_t == oid, b, valid, dflow, strict)
                        if row.get("cells", 0) < 3:
                            continue
                        row.update({"video": video, "object": oid, "t": t, "d": d, "dir": dname})
                        rows.append(row)
        print(json.dumps({"i": vi, "video": video, "rows": len(rows), "elapsed_s": round(time.time() - t0, 1)}), flush=True)
    with (args.out / "c2_rows.jsonl").open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    meta.update(finished=datetime.now().isoformat(timespec="seconds"), rows=len(rows), seconds=round(time.time() - t0, 1))
    (args.out / "c2_meta.json").write_text(json.dumps(meta, indent=1))
    summarize(args.out)


def summarize(out):
    rows = [json.loads(l) for l in (out / "c2_rows.jsonl").read_text().splitlines()]
    meta = json.loads((out / "c2_meta.json").read_text())
    g = lambda k: (lambda r: r.get(k))
    L = ["# C2 summary（flow の誤判定の床）", "",
         f"- 実行：{meta['started']}〜{meta.get('finished')}、{meta['host']}、{meta['gpu']}、torch {meta['torch']}",
         f"- S1 の {meta['videos']} 動画 × 2 フレーム（n/3・2n/3）× 平行移動 9 通り（1.5・3・5 マス × 横・縦・斜め）。行（物体×組）{len(rows)}、"
         f"動画 {len({r['video'] for r in rows})}、物体 {len({(r['video'], r['object']) for r in rows})}",
         "- 当てはめは段階0-データ（motion_diag.py の object_metrics）と同じ。真の動きは一様なので「合わない」はすべて flow の誤差",
         "- 値：行 → 物体平均 → 動画平均 → 動画の平均 [動画単位の bootstrap 95% 区間、10,000回、seed 123]", "",
         "## 床と Q1 の値（L3 の層、9×9 ブロックの平行移動から 0.5 マスより離れるマスの割合）", "",
         "| | RAFT | DIS |", "|---|---|---|",
         f"| C2 の床（全移動をまとめる） | {agg.fmt(agg.summary(rows, g('blk9_gt05')))} | {agg.fmt(agg.summary(rows, g('dis_blk9_gt05')))} |",
         "| Q1：MOSE（段階0-データ、物体平均） | 9.3% | 27.9% |", "| Q1：DanceTrack（同） | 12.3% | 26.8% |", "",
         "Q1 はすでに境界上として扱うので、判定は変えない（spec）。Q1 の値は物体平均・系列単位の区間、床は spec の集計規則（動画平均）。", "",
         "## 移動量・方向別（9×9、0.5 マス）", "", "| d | 方向 | 行 | RAFT | DIS | 分からないマス |", "|---|---|---|---|---|---|"]
    for d in SHIFTS:
        for dn in DIRS:
            sub = [r for r in rows if r["d"] == d and r["dir"] == dn]
            L.append(f"| {d} | {dn} | {len(sub)} | {agg.fmt(agg.summary(sub, g('blk9_gt05')))} | "
                     f"{agg.fmt(agg.summary(sub, g('dis_blk9_gt05')))} | {agg.summary(sub, g('unknown_cells'))[0]:.3f} |")
    L += ["", "## そのほかの当てはめ（全移動をまとめる。段階0-データと同じ範囲）", "", "| 指標 | 値 |", "|---|---|"]
    for k in KEYS:
        L.append(f"| {k} | {agg.fmt(agg.summary(rows, g(k)))} |")
    sha = hashlib.sha256((out / "c2_rows.jsonl").read_bytes()).hexdigest()
    L += ["", "dis_ の付いた指標は DIS（物体のマスすべて、分からないマスは除かない。段階0-データと同じ）。付かない指標は RAFT。",
          f"- sha256 c2_rows.jsonl: {sha}", ""]
    (out / "c2_summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:20]))


if __name__ == "__main__":
    main()
