"""Spec 2026-11-17 (12/09 revision) 7.2: secondary metrics of one MOSE tuning evaluation
(``training/mose_adapter_eval.py`` output dir with ``predictions/`` and ``obj_scores.jsonl``).

追跡結果の内訳分析 — every (frame, object) after the object's prompt frame (the frames J&F scores), by whether
the object's GT is present and which GT the output mask matches (mask IoU >= 0.5, own GT first):

    GT present: ok (own) / swap (another object) / bad (no object) / miss (empty output)
    GT absent : ghost_other (another object) / ghost (no object) / silent (empty output)

"another object" = another annotated object of the same video in the same frame (palette ids of the GT PNG).
swap / ghost_other are split by the partner's own output in that frame (from the partner's own tracking run):
dup (partner output matches partner GT), hijack (it does not), partner_no_output (no partner output at that
frame: at or before the partner's prompt frame, or the partner was not evaluated).
"no output" = the saved mask has no pixel (includes masks emptied by the object-score threshold).

Object-score logits (same frames): fraction in <= -1, (-1, 0], (0, 1], > 1, overall and by GT presence.

Usage (SAM2 repo venv, any cwd):
  python breakdown.py EVAL_DIR [--index runs/mose_temporal_mamba_20260930/tuning_trajectories.json] [--workers 8]
Writes EVAL_DIR/breakdown_videos.json (per video counts) and EVAL_DIR/breakdown_summary.json.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

CATS = ["ok", "swap", "bad", "miss", "ghost_other", "ghost", "silent"]
SUB = ["swap_dup", "swap_hijack", "swap_partner_no_output",
       "ghost_other_dup", "ghost_other_hijack", "ghost_other_partner_no_output"]
BINS = ["le_-1", "-1_0", "0_1", "gt_1"]
IOU_TH = 0.5


def iou(a: np.ndarray, b: np.ndarray) -> float:
    union = np.logical_or(a, b).sum()
    return 0.0 if union == 0 else float(np.logical_and(a, b).sum() / union)


def logit_bin(x: float) -> str:
    return "le_-1" if x <= -1 else "-1_0" if x <= 0 else "0_1" if x <= 1 else "gt_1"


def load_pred(pred_root: Path, video: str, obj: int, frame: int):
    path = pred_root / video / f"obj_{obj}" / f"{frame:08d}.png"
    if not path.exists():
        return None
    return np.asarray(Image.open(path)) > 0


def one_video(args) -> dict:
    video, tracks, pred_root, scores = args
    # frame -> mask path (every track of a video uses the same annotation files)
    mask_path = {}
    for t in tracks:
        mask_path.update(zip(t["frame_ids"], t["mask_paths"]))
    evaluated = {t["object_id"] for t in tracks}
    counts, logits = Counter(), Counter()
    cache = {}
    for t in tracks:
        obj = t["object_id"]
        sc = scores.get(obj)
        for i, frame in enumerate(t["frame_ids"]):
            if i == 0:
                continue  # prompt frame, not scored by J&F
            gt_all = np.asarray(Image.open(mask_path[frame]).convert("P"))
            pred = load_pred(pred_root, video, obj, frame)
            if pred is None:
                raise FileNotFoundError(f"no prediction for {video}/{obj}/{frame}")
            own = gt_all == obj
            present = bool(own.any())
            if sc is not None:
                logits[f"{'present' if present else 'absent'}:{logit_bin(sc[i])}"] += 1
            if not pred.any():
                counts["miss" if present else "silent"] += 1
                continue
            if present and iou(pred, own) >= IOU_TH:
                counts["ok"] += 1
                continue
            partner = None
            for other in np.unique(gt_all):
                other = int(other)
                if other in (0, obj, 255):
                    continue
                if iou(pred, gt_all == other) >= IOU_TH:
                    partner = other
                    break
            if partner is None:
                counts["bad" if present else "ghost"] += 1
                continue
            cat = "swap" if present else "ghost_other"
            counts[cat] += 1
            key = (partner, frame)
            if key not in cache:
                cache[key] = load_pred(pred_root, video, partner, frame) if partner in evaluated else None
            ppred = cache[key]
            if ppred is None:
                counts[f"{cat}_partner_no_output"] += 1
            elif iou(ppred, gt_all == partner) >= IOU_TH:
                counts[f"{cat}_dup"] += 1
            else:
                counts[f"{cat}_hijack"] += 1
    return {"video": video, **{k: counts.get(k, 0) for k in CATS + SUB},
            "logits": {k: logits.get(k, 0) for k in sorted(logits)}}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("eval_dir", type=Path)
    p.add_argument("--index", type=Path,
                   default=Path("/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/mose_temporal_mamba_20260930/tuning_trajectories.json"))
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    objects = [json.loads(l) for l in (args.eval_dir / "objects.jsonl").read_text().splitlines()]
    evaluated = {(o["video"], o["object_id"]) for o in objects}
    index = json.loads(args.index.read_text())["trajectories"]
    tracks = [t for t in index if (t["video"], t["object_id"]) in evaluated]
    if len(tracks) != len(evaluated):
        raise RuntimeError("objects.jsonl and the index disagree")
    scores = {}
    score_file = args.eval_dir / "obj_scores.jsonl"
    if score_file.exists():
        for l in score_file.read_text().splitlines():
            r = json.loads(l)
            scores[(r["video"], r["object_id"])] = r["object_score_logits"]
    for t in tracks:  # the logits must line up with the trajectory's frames
        s = scores.get((t["video"], t["object_id"]))
        if s is not None and len(s) != len(t["frame_ids"]):
            raise RuntimeError(f"{t['video']}/{t['object_id']}: {len(s)} logits for {len(t['frame_ids'])} frames")
    by_video: dict[str, list] = {}
    for t in tracks:
        by_video.setdefault(t["video"], []).append(t)
    jobs = [(v, ts, args.eval_dir / "predictions",
             {t["object_id"]: scores.get((v, t["object_id"])) for t in ts}) for v, ts in by_video.items()]
    with ProcessPoolExecutor(args.workers) as ex:
        rows = list(ex.map(one_video, jobs))
    rows.sort(key=lambda r: r["video"])
    total = Counter()
    logit_total = Counter()
    for r in rows:
        total.update({k: r[k] for k in CATS + SUB})
        logit_total.update(r["logits"])
    n = sum(total[k] for k in CATS)
    frac_video_mean = {k: float(np.mean([r[k] / max(1, sum(r[c] for c in CATS)) for r in rows])) for k in CATS}
    logit_frac = {}
    for group in ("present", "absent", "all"):
        keys = [f"{g}:{b}" for g in (("present", "absent") if group == "all" else (group,)) for b in BINS]
        m = sum(logit_total[k] for k in keys)
        logit_frac[group] = {"n": m, **{b: (sum(logit_total[k] for k in keys if k.endswith(":" + b)) / m if m else None)
                                         for b in BINS}}
    summary = {"eval_dir": str(args.eval_dir.resolve()), "videos": len(rows), "objects": len(tracks),
               "frame_objects": n, "iou_threshold": IOU_TH, "counts": {k: total[k] for k in CATS + SUB},
               "fraction_total": {k: total[k] / n for k in CATS}, "fraction_video_mean": frac_video_mean,
               "object_score_logit_fraction": logit_frac if scores else None}
    (args.eval_dir / "breakdown_videos.json").write_text(json.dumps(rows, indent=1) + "\n")
    (args.eval_dir / "breakdown_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
