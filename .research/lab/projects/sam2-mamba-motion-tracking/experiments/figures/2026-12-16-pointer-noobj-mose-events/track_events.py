"""Per-frame object-score logits and IoUs of SAM2.1 small (P0, no adapter) on MOSE videos with
disappearance events (2026-12-16 brief; read-only use of the SAM2 repo).

The loop is a line-by-line copy of training/eval_mose_fulltrack.evaluate_track (the J&F evaluator used
by training/mose_adapter_eval.py): no augmentation (but load_frame's per-frame jitter, same as the
evaluator), box prompt (sample_box_points with noise, seeded) from the GT mask on the object's first
visible frame only, then pure tracking to the end of the video; memory pruning identical.
Differences: precision is selectable (default fp32 without autocast, TF32 disabled), and every frame
logs the object-score logit, IoU with the own GT, prediction area and the best IoU with any other
GT object of the same frame.

Run from the SAM2 repo root with PYTHONPATH=. (imports training.* / sam2.*).
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from training.mose_fulltrack import (DEFAULT_BASE_CKPT, DEFAULT_DATA_ROOT, build_model, index_trajectories,
                                     load_frame, sample_box_points, assert_finite_tree)
from training.eval_mose_fulltrack import file_sha256


def iou(a: np.ndarray, b: np.ndarray) -> float:
    ea, eb = not a.any(), not b.any()
    if ea and eb:
        return 1.0
    if ea or eb:
        return 0.0
    return float(np.logical_and(a, b).sum() / np.logical_or(a, b).sum())


def track(model, tr, resolution, device, seed, precision):
    aug = {"flip": False, "angle": 0.0, "shear": [0.0, 0.0], "brightness": 1.0,
           "contrast": 1.0, "saturation": 1.0, "grayscale": False, "seed": seed}
    n = tr.length
    output = {"cond_frame_outputs": {}, "non_cond_frame_outputs": {}}
    rows = {"logit": [], "J": [], "pred_area": [], "gt_area": [], "other_max_iou": [], "other_max_id": []}
    prompt = None
    model.reset_motion_states()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    for idx in range(n):
        image_cpu, gt_cpu = load_frame(tr, idx, resolution, aug)
        with Image.open(tr.mask_paths[idx]) as mask_file:
            label = np.asarray(mask_file.convert("P"))
        gt = label == tr.object_id
        if idx == 0 and not bool(gt.any()):
            raise RuntimeError(f"empty first visible mask: {tr.video}/{tr.object_id}")
        image = image_cpu[None].to(device)
        if idx == 0:
            pts, labels = sample_box_points(gt_cpu[None, None].bool().to(device))
            prompt = {"point_coords": pts[0].detach().float().cpu().tolist(),
                      "point_labels": labels[0].detach().cpu().tolist()}
            prompts = {"point_coords": pts, "point_labels": labels}
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16, enabled=(precision == "bf16")):
            backbone = model.forward_image(image)
            _, vf, vp, fs = model._prepare_backbone_features(backbone)
            out = model.track_step(
                frame_idx=idx, is_init_cond_frame=(idx == 0),
                current_vision_feats=vf, current_vision_pos_embeds=vp,
                feat_sizes=fs, point_inputs=prompts if idx == 0 else None,
                mask_inputs=None, output_dict=output, num_frames=n,
                track_in_reverse=False, obj_id=tr.object_id,
            )
        assert_finite_tree(out, f"{tr.video}/{tr.object_id}/frame={tr.frame_ids[idx]}")
        rows["logit"].append(float(out["multistep_object_score_logits"][-1].float().reshape(-1)[0]))
        key = "cond_frame_outputs" if idx == 0 else "non_cond_frame_outputs"
        output[key][idx] = out
        pred_logits = F.interpolate(out["pred_masks_high_res"].float(), size=gt.shape, mode="bilinear",
                                    align_corners=False)
        pred = (pred_logits[0, 0] > 0).cpu().numpy()
        rows["J"].append(iou(gt, pred))
        rows["pred_area"].append(int(pred.sum()))
        rows["gt_area"].append(int(gt.sum()))
        best, best_id = 0.0, None
        if pred.any():
            for oid in np.unique(label):
                if oid == 0 or oid == tr.object_id:
                    continue
                v = iou(label == oid, pred)
                if v > best:
                    best, best_id = v, int(oid)
        rows["other_max_iou"].append(best)
        rows["other_max_id"].append(best_id)
        floor = idx - max(model.num_maskmem, model.max_obj_ptrs_in_encoder) - 1
        for old in [t for t in output["non_cond_frame_outputs"] if t < floor]:
            del output["non_cond_frame_outputs"][old]
    return {"video": tr.video, "object_id": tr.object_id, "first_frame": tr.first_frame,
            "video_start_frame": tr.video_start_frame, "frame_ids": list(tr.frame_ids), "prompt_seed": seed,
            "prompt": prompt, **rows}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--events", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--precision", choices=["fp32", "bf16"], default="fp32")
    p.add_argument("--limit-videos", type=int, default=0)
    p.add_argument("--min-obj-score-logits", type=float, default=0.0)
    p.add_argument("--checkpoint", type=Path, default=DEFAULT_BASE_CKPT)
    p.add_argument("--resolution", type=int, default=1024)
    p.add_argument("--event-objects-only", action="store_true",
                   help="track only objects with an event; prompt seeds keep their index in the all-object list")
    args = p.parse_args()

    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    device = torch.device("cuda:0")
    name = torch.cuda.get_device_name(device)
    print(f"CUDA_DEVICE_ORDER={os.environ.get('CUDA_DEVICE_ORDER')} "
          f"CUDA_VISIBLE_DEVICES={os.environ.get('CUDA_VISIBLE_DEVICES')} device={name}", flush=True)
    if "RTX A4000" not in name:
        raise SystemExit(f"unexpected device {name}")

    ev = json.loads(args.events.read_text())
    videos = [v["video"] for v in ev["event_videos"]]
    if args.limit_videos:
        videos = videos[: args.limit_videos]
    trajectories = index_trajectories(DEFAULT_DATA_ROOT, "fit", videos)
    seeds = [1000003 + i for i in range(len(trajectories))]  # index in the all-object list (eval convention)
    if args.event_objects_only:
        keep = {(e["video"], e["object_id"]) for e in ev["events"]}
        pairs = [(t, s) for t, s in zip(trajectories, seeds) if (t.video, t.object_id) in keep]
        trajectories, seeds = [t for t, _ in pairs], [s for _, s in pairs]

    model, _ = build_model(args.checkpoint, args.resolution, device, with_adapter=False)
    model.min_obj_score_logits = args.min_obj_score_logits
    model.eval()
    model.set_eval_memory_restriction(None, False)
    assert model.temporal_mamba_adapter is None and not model.samurai_mode
    meta = {"checkpoint": str(args.checkpoint), "checkpoint_sha256": file_sha256(args.checkpoint),
            "min_obj_score_logits": float(model.min_obj_score_logits), "precision": args.precision,
            "tf32": [torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32],
            "device": name, "videos": len(videos), "trajectories": len(trajectories),
            "frames": sum(t.length for t in trajectories), "num_maskmem": model.num_maskmem,
            "max_obj_ptrs_in_encoder": model.max_obj_ptrs_in_encoder, "samurai_mode": model.samurai_mode,
            "prompt_seed_base": 1000003, "event_objects_only": args.event_objects_only, "resolution": args.resolution}
    print(json.dumps(meta), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    (args.out.with_suffix(".meta.json")).write_text(json.dumps(meta, indent=1))
    t0 = time.time()
    frames_done = 0
    done_videos = set()
    with args.out.open("w") as f:
        for i, tr in enumerate(trajectories):
            row = track(model, tr, args.resolution, device, seeds[i], args.precision)
            f.write(json.dumps(row) + "\n")
            f.flush()
            frames_done += tr.length
            done_videos.add(tr.video)
            el = time.time() - t0
            print(f"[{i + 1}/{len(trajectories)}] {tr.video}/{tr.object_id} len={tr.length} "
                  f"videos={len(done_videos)} elapsed={el:.0f}s s/frame={el / frames_done:.3f}", flush=True)
    meta["elapsed_seconds"] = time.time() - t0
    meta["seconds_per_frame"] = meta["elapsed_seconds"] / max(1, frames_done)
    (args.out.with_suffix(".meta.json")).write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
