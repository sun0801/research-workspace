"""Oracle upper bound of the object-pointer path (2026-12-16 brief, inference only, no training).

SAM2.1 small (P0, no adapter). For each MOSE disappearance event (events.json of
2026-12-16-pointer-noobj-mose-events), track exactly as track_events.py (copy of
training/eval_mose_fulltrack.evaluate_track: same prompt, seed, fp32, TF32 off, 1024, min_obj_score_logits=0),
and right before tracking the reappearance frame r, branch the state and run r..r+7 under:

  Bc : no intervention on the branched state (check that branching reproduces the baseline)
  O1 : the r-1 pointer slot is replaced by p* only for the step of frame r, then restored
  O2 : at r, every slot among r-15..r-1 whose pointer is no_obj_ptr (logit <= 0) is replaced by p* (kept afterwards)
  O3 : from r on, p* is appended after the pointer tokens of the memory (4 tokens), with the temporal position
       sine-embedded from the signed frame difference (frame_idx - t*) through the model's obj_ptr_tpos_proj,
       and RoPE excluded for the 4 extra tokens (num_obj_ptr_tokens + 4)

p* = obj_ptr of the last frame t* <= gap_start-1 with GT visible and P0 logit > 0 (frame gap_start-1 itself if its
logit > 0). The baseline (B) continues untouched after the branches; all baseline frames are logged for the
comparison with main_fp32.jsonl.

The SAM2 repo is not edited: the memory attention is wrapped on the instance (MemHook) and pointer slots are
replaced on shallow copies of the per-frame output dicts. Run from the SAM2 repo root with PYTHONPATH=.
"""
from __future__ import annotations
import argparse, json, os, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from training.mose_fulltrack import (DEFAULT_BASE_CKPT, DEFAULT_DATA_ROOT, build_model, index_trajectories,
                                     load_frame, sample_box_points, assert_finite_tree)
from training.eval_mose_fulltrack import file_sha256
from sam2.modeling.sam2_utils import get_1d_sine_pe

CONDS = ["Bc", "O1", "O2", "O3"]
WIN = 8  # r..r+7


def iou(a: np.ndarray, b: np.ndarray) -> float:
    ea, eb = not a.any(), not b.any()
    if ea and eb:
        return 1.0
    if ea or eb:
        return 0.0
    return float(np.logical_and(a, b).sum() / np.logical_or(a, b).sum())


class MemHook:
    """Instance-level wrapper of model.memory_attention.forward: optional extra pointer tokens (O3) appended at
    the end of the memory (RoPE-excluded part) and capture of the pointer tokens actually attended."""

    def __init__(self, model):
        self.orig = model.memory_attention.forward
        self.extra = None
        self.capture = None
        model.memory_attention.forward = self.forward

    def forward(self, curr, memory, curr_pos=None, memory_pos=None, num_obj_ptr_tokens=0):
        if self.extra is not None:
            tok, pos = self.extra
            memory = torch.cat([memory, tok], dim=0)
            memory_pos = torch.cat([memory_pos, pos], dim=0)
            num_obj_ptr_tokens = num_obj_ptr_tokens + tok.shape[0]
        if self.capture is not None:
            self.capture["num_obj_ptr_tokens"] = int(num_obj_ptr_tokens)
            self.capture["memory_len"] = int(memory.shape[0])
            self.capture["ptr_tokens"] = memory[memory.shape[0] - num_obj_ptr_tokens:].clone()
        return self.orig(curr=curr, memory=memory, curr_pos=curr_pos, memory_pos=memory_pos,
                         num_obj_ptr_tokens=num_obj_ptr_tokens)


def ptr_tokens(model, ptr):
    """[1, C] pointer -> [C // mem_dim, 1, mem_dim] tokens, same split as _prepare_memory_conditioned_features."""
    C, D = model.hidden_dim, model.mem_dim
    return ptr.reshape(-1, 1, C // D, D).permute(0, 2, 1, 3).flatten(0, 1)


def extra_tokens(model, p_star, t_star, frame_idx, num_frames):
    """O3: p* tokens and their temporal position (the model's own sine embedding + projection)."""
    C, D = model.hidden_dim, model.mem_dim
    device = p_star.device
    t_diff_max = min(num_frames, model.max_obj_ptrs_in_encoder) - 1
    dt = frame_idx - t_star if model.use_signed_tpos_enc_to_obj_ptrs else abs(frame_idx - t_star)
    tpos_dim = C if model.proj_tpos_enc_in_obj_ptrs else D
    pos = torch.tensor([dt]).to(device=device)
    pos = get_1d_sine_pe(pos / t_diff_max, dim=tpos_dim)
    pos = model.obj_ptr_tpos_proj(pos)
    pos = pos.unsqueeze(1).expand(-1, 1, D).repeat_interleave(C // D, dim=0)
    return ptr_tokens(model, p_star), pos


def out_logit(out):
    """object-score logit of a stored frame output (SAM2Train keeps it only as multistep_object_score_logits)."""
    return float(out["multistep_object_score_logits"][-1].float().reshape(-1)[0])


def get_frame(model, tr, idx, resolution, aug, device):
    image_cpu, gt_cpu = load_frame(tr, idx, resolution, aug)
    with Image.open(tr.mask_paths[idx]) as mask_file:
        label = np.asarray(mask_file.convert("P"))
    gt = label == tr.object_id
    image = image_cpu[None].to(device)
    with torch.inference_mode():
        backbone = model.forward_image(image)
        _, vf, vp, fs = model._prepare_backbone_features(backbone)
    return {"gt_cpu": gt_cpu, "label": label, "gt": gt, "vf": vf, "vp": vp, "fs": fs}


def step(model, tr, idx, fr, prompts, output, n):
    with torch.inference_mode():
        out = model.track_step(
            frame_idx=idx, is_init_cond_frame=(idx == 0),
            current_vision_feats=fr["vf"], current_vision_pos_embeds=fr["vp"],
            feat_sizes=fr["fs"], point_inputs=prompts if idx == 0 else None,
            mask_inputs=None, output_dict=output, num_frames=n,
            track_in_reverse=False, obj_id=tr.object_id,
        )
    assert_finite_tree(out, f"{tr.video}/{tr.object_id}/frame={tr.frame_ids[idx]}")
    logit = out_logit(out)
    key = "cond_frame_outputs" if idx == 0 else "non_cond_frame_outputs"
    output[key][idx] = out
    pred_logits = F.interpolate(out["pred_masks_high_res"].float(), size=fr["gt"].shape, mode="bilinear",
                                align_corners=False)
    pred = (pred_logits[0, 0] > 0).cpu().numpy()
    label, gt = fr["label"], fr["gt"]
    best, best_id = 0.0, None
    if pred.any():
        for oid in np.unique(label):
            if oid == 0 or oid == tr.object_id:
                continue
            v = iou(label == oid, pred)
            if v > best:
                best, best_id = v, int(oid)
    row = {"logit": logit, "J": iou(gt, pred), "pred_area": int(pred.sum()), "gt_area": int(gt.sum()),
           "other_max_iou": best, "other_max_id": best_id}
    floor = idx - max(model.num_maskmem, model.max_obj_ptrs_in_encoder) - 1
    for old in [t for t in output["non_cond_frame_outputs"] if t < floor]:
        del output["non_cond_frame_outputs"][old]
    return out, row


def copy_state(output):
    return {"cond_frame_outputs": {k: dict(v) for k, v in output["cond_frame_outputs"].items()},
            "non_cond_frame_outputs": {k: dict(v) for k, v in output["non_cond_frame_outputs"].items()}}


def branch(model, hook, tr, cond, r, p_star, t_star, output, cache, frame_getter, n):
    st = copy_state(output)
    end = min(r + WIN, n)
    rows, info = [], {}
    no_obj = model.no_obj_ptr.detach()
    pstar_tok = ptr_tokens(model, p_star)
    for idx in range(r, end):
        if idx not in cache:
            cache[idx] = frame_getter(idx)
        fr = cache[idx]
        restore = None
        if idx == r and cond == "O1":
            prev = st["non_cond_frame_outputs"][r - 1]
            info["r1_logit"] = out_logit(prev)
            info["r1_ptr_was_no_obj_ptr"] = bool(torch.equal(prev["obj_ptr"], no_obj.expand_as(prev["obj_ptr"])))
            restore = prev["obj_ptr"]
            prev["obj_ptr"] = p_star
        if idx == r and cond == "O2":
            replaced, mismatch, missing = [], 0, []
            for t in range(r - 15, r):
                d = st["non_cond_frame_outputs"].get(t)
                if d is None:
                    missing.append(t)
                    continue
                noobj_logit = out_logit(d) <= 0
                noobj_ptr = bool(torch.equal(d["obj_ptr"], no_obj.expand_as(d["obj_ptr"])))
                mismatch += int(noobj_logit != noobj_ptr)
                if noobj_logit:
                    d["obj_ptr"] = p_star
                    replaced.append(t)
            info.update({"replaced": replaced, "n_replaced": len(replaced), "logit_vs_ptr_mismatch": mismatch,
                         "missing_slots": missing})
        hook.extra = extra_tokens(model, p_star, t_star, idx, n) if cond == "O3" else None
        hook.capture = {} if idx == r else None
        _, row = step(model, tr, idx, fr, None, st, n)
        cap, hook.capture, hook.extra = hook.capture, None, None
        if restore is not None:
            st["non_cond_frame_outputs"][r - 1]["obj_ptr"] = restore
        if idx == r:
            pt = cap["ptr_tokens"]
            k = pstar_tok.shape[0]
            info["num_obj_ptr_tokens_at_r"] = cap["num_obj_ptr_tokens"]
            # pointer order: cond frame(s) first, then t_diff = 1, 2, ... (slot of r-1 right after the cond pointers)
            n_cond = len(st["cond_frame_outputs"])
            info["slot_r1_is_pstar"] = bool(torch.equal(pt[n_cond * k:(n_cond + 1) * k], pstar_tok))
            if cond == "O2":
                info["replaced_slots_are_pstar"] = all(
                    torch.equal(pt[(n_cond + r - t - 1) * k:(n_cond + r - t) * k], pstar_tok) for t in info["replaced"])
            if cond == "O3":
                info["last_tokens_are_pstar"] = bool(torch.equal(pt[-k:], pstar_tok))
        rows.append(row)
    return rows, info


def run_object(model, hook, tr, seed, evs, resolution, device, conds):
    aug = {"flip": False, "angle": 0.0, "shear": [0.0, 0.0], "brightness": 1.0,
           "contrast": 1.0, "saturation": 1.0, "grayscale": False, "seed": seed}
    n = tr.length
    off = evs[0]["first_visible_pos"]
    at_r = {}
    for e in evs:
        assert e["first_visible_pos"] == off
        r = e["reappear_pos"] - off
        assert tr.frame_ids[r] == e["reappear_frame_id"] and r not in at_r
        at_r[r] = e
    stop = min(n, max(at_r) + WIN)
    output = {"cond_frame_outputs": {}, "non_cond_frame_outputs": {}}
    base = {k: [] for k in ["logit", "J", "pred_area", "gt_area", "other_max_iou", "other_max_id"]}
    ptrs = {}
    cache = {}
    getter = lambda i: get_frame(model, tr, i, resolution, aug, device)
    ev_out = []
    prompts = None
    model.reset_motion_states()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    t_branch = 0.0
    for idx in range(stop):
        if idx in at_r:
            e = at_r[idx]
            r, g0 = idx, e["gap_start_pos"] - off
            assert r - g0 == e["L"]
            cand = [t for t in range(g0) if base["gt_area"][t] > 0 and base["logit"][t] > 0]
            rec = {**e, "r": r, "g0": g0, "n": n}
            if not cand:
                rec.update({"t_star": None, "p_star_source": "none"})
            else:
                t_star = cand[-1]
                p_star = ptrs[t_star]
                rec.update({"t_star": t_star, "p_star_source": "g0-1" if t_star == g0 - 1 else "earlier",
                            "t_star_is_cond_frame": t_star == 0, "branches": {}})
                tb = time.time()
                for c in conds:
                    rows, info = branch(model, hook, tr, c, r, p_star, t_star, output, cache, getter, n)
                    rec["branches"][c] = {"rows": {k: [x[k] for x in rows] for k in rows[0]}, "info": info}
                t_branch += time.time() - tb
            ev_out.append(rec)
        fr = cache.pop(idx) if idx in cache else getter(idx)
        if idx == 0:
            pts, labels = sample_box_points(fr["gt_cpu"][None, None].bool().to(device))
            prompts = {"point_coords": pts, "point_labels": labels}
        out, row = step(model, tr, idx, fr, prompts, output, n)
        ptrs[idx] = out["obj_ptr"].detach().clone()
        for k in base:
            base[k].append(row[k])
        for k in [k for k in cache if k <= idx]:
            del cache[k]
    for rec in ev_out:
        r = rec["r"]
        rec["B_rows"] = {k: base[k][r:min(r + WIN, n)] for k in base}
    return {"video": tr.video, "object_id": tr.object_id, "prompt_seed": seed, "n": n, "stop": stop,
            "frame_ids": list(tr.frame_ids[:stop]), "base": base, "events": ev_out, "branch_seconds": t_branch}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--events", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--only", default="", help="comma-separated video/object_id to run (pilot)")
    p.add_argument("--conds", default=",".join(CONDS))
    p.add_argument("--checkpoint", type=Path, default=DEFAULT_BASE_CKPT)
    p.add_argument("--resolution", type=int, default=1024)
    p.add_argument("--device", default="cuda:0")
    args = p.parse_args()
    conds = args.conds.split(",")

    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    device = torch.device(args.device)
    name = torch.cuda.get_device_name(device) if device.type == "cuda" else "cpu"
    print(f"CUDA_DEVICE_ORDER={os.environ.get('CUDA_DEVICE_ORDER')} "
          f"CUDA_VISIBLE_DEVICES={os.environ.get('CUDA_VISIBLE_DEVICES')} device={name}", flush=True)
    if device.type == "cuda" and "RTX A4000" not in name:
        raise SystemExit(f"unexpected device {name}")

    ev = json.loads(args.events.read_text())
    videos = [v["video"] for v in ev["event_videos"]]
    trajectories = index_trajectories(DEFAULT_DATA_ROOT, "fit", videos)
    seeds = [1000003 + i for i in range(len(trajectories))]  # same convention as track_events.py
    by_obj = {}
    for e in ev["events"]:
        by_obj.setdefault((e["video"], e["object_id"]), []).append(e)
    only = {tuple([s.split("/")[0], int(s.split("/")[1])]) for s in args.only.split(",") if s}
    jobs = [(t, s) for t, s in zip(trajectories, seeds) if (t.video, t.object_id) in by_obj
            and (not only or (t.video, t.object_id) in only)]

    model, _ = build_model(args.checkpoint, args.resolution, device, with_adapter=False)
    model.min_obj_score_logits = 0.0
    model.eval()
    model.set_eval_memory_restriction(None, False)
    assert model.temporal_mamba_adapter is None and not model.samurai_mode
    assert model.use_obj_ptrs_in_encoder and model.add_tpos_enc_to_obj_ptrs and model.fixed_no_obj_ptr
    assert not model.soft_no_obj_ptr and model.max_cond_frames_in_attn != 0
    hook = MemHook(model)
    meta = {"checkpoint": str(args.checkpoint), "checkpoint_sha256": file_sha256(args.checkpoint),
            "min_obj_score_logits": float(model.min_obj_score_logits), "precision": "fp32",
            "tf32": [torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32],
            "device": name, "objects": len(jobs), "events": sum(len(by_obj[(t.video, t.object_id)]) for t, _ in jobs),
            "conds": conds, "num_maskmem": model.num_maskmem, "max_obj_ptrs_in_encoder": model.max_obj_ptrs_in_encoder,
            "hidden_dim": model.hidden_dim, "mem_dim": model.mem_dim,
            "use_signed_tpos_enc_to_obj_ptrs": model.use_signed_tpos_enc_to_obj_ptrs,
            "proj_tpos_enc_in_obj_ptrs": model.proj_tpos_enc_in_obj_ptrs,
            "only_obj_ptrs_in_the_past_for_eval": model.only_obj_ptrs_in_the_past_for_eval,
            "memory_temporal_stride_for_eval": model.memory_temporal_stride_for_eval,
            "prompt_seed_base": 1000003, "resolution": args.resolution, "only": args.only}
    print(json.dumps(meta), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1))
    t0 = time.time()
    frames = 0
    with args.out.open("w") as f:
        for i, (tr, seed) in enumerate(jobs):
            res = run_object(model, hook, tr, seed, by_obj[(tr.video, tr.object_id)], args.resolution, device, conds)
            f.write(json.dumps(res) + "\n")
            f.flush()
            frames += res["stop"]
            el = time.time() - t0
            print(f"[{i + 1}/{len(jobs)}] {tr.video}/{tr.object_id} stop={res['stop']} events={len(res['events'])} "
                  f"branch={res['branch_seconds']:.0f}s elapsed={el:.0f}s base_frames={frames}", flush=True)
    meta["elapsed_seconds"] = time.time() - t0
    meta["base_frames"] = frames
    args.out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
