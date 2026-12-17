"""Branch diagnosis at reappearance (pointer-mamba spec 4th ed., 9. "再出現の分岐の診断" and check 12).

For each MOSE reappearance event (>= 16 empty GT frames, then visible again at r) of a trained (1) (token) run:
run the trajectory with (1) from its first frame (box prompt, the evaluator's seed) to r-1, copy the state (SAM2's
outputs, t_v, the Mamba state h_{r-1}), then run r..r+7 three times:
- "as_is"     : no substitution (check: equal to the plain (1) run up to r+7),
- "rebuilt15" : at r only, s_{r-1} replaced by the output of a zero state (conv and SSM) passed over the inputs of
                r-15..r-1 (fewer from the first frame on);
- both branches advance the Mamba from the ORIGINAL h_{r-1} with their own p^raw / logit of r (only s at the one
  read of r differs).
Recorded per event and branch: J at r (the immediate effect), "recovered" (mean J over the frames of r..r+7 with a
visible GT >= 0.5, as 12/16), J per frame, whether (1) read a token at r (no t_v: nothing read). Check 12: as_is ==
plain (1) bitwise to r+7; events with r - f0 <= 15 have identical branches.

Usage (SAM2 repo venv, cwd/PYTHONPATH = the _ptr worktree, CUDA_DEVICE_ORDER=PCI_BUS_ID):
  python branch_diag.py --trainer-checkpoint CKPT --split tuning|fit --out OUT_JSONL [--limit N]
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

HERE = Path(__file__).resolve().parent
ROWS = HERE.parent / "2026-12-17-pointer-mamba-counts" / "mose_rows.jsonl"
MOSE_TRAIN = Path("/mnt/HDD10TB-2/aburatani/dataset/MOSE-v1-data/MOSE_release/train")


def events(split):
    return [json.loads(l) for l in open(ROWS) if json.loads(l)["split"] == split and json.loads(l)["kind"] == "reappear"]


def trajectories(split, evs):
    """Trajectory (and the evaluator's prompt seed) of each event: tuning from the index (seed 1000003 + position),
    fit built from the annotation list (seed 2000003 + event number)."""
    from training.mose_adapter_train import OLD_RUN, load_index
    from training.mose_fulltrack import DEFAULT_DATA_ROOT, Trajectory

    out = []
    if split == "tuning":
        trs = load_index(OLD_RUN / "tuning_trajectories.json", DEFAULT_DATA_ROOT)
        pos = {(t.video, t.object_id): i for i, t in enumerate(trs)}
        for e in evs:
            i = pos[(e["video"], e["obj"])]
            out.append((trs[i], 1000003 + i))
    else:
        for j, e in enumerate(evs):
            fids = sorted(p.stem for p in (MOSE_TRAIN / "Annotations" / e["video"]).glob("*.png")
                          if not p.name.startswith("."))
            sub = fids[e["f0"]:]
            out.append((Trajectory(split="fit", video=e["video"], object_id=e["obj"], first_frame=int(sub[0]),
                                   video_start_frame=int(fids[0]), frame_ids=tuple(int(f) for f in sub),
                                   image_paths=tuple(str(MOSE_TRAIN / "JPEGImages" / e["video"] / f"{f}.jpg")
                                                     for f in sub),
                                   mask_paths=tuple(str(MOSE_TRAIN / "Annotations" / e["video"] / f"{f}.png")
                                                    for f in sub)), 2000003 + j))
    return out


def run_frames(model, tr, frames, state, prompt, n, resolution, device, out_rows, aug):
    """evaluate_track's loop over `frames`, continuing `state` = (output_dict, obj_id)."""
    from sam2.modeling.sam2_utils import sample_box_points  # noqa: F401
    from training.eval_mose_fulltrack import jf
    from training.mose_fulltrack import load_frame

    output = state
    for idx in frames:
        image_cpu, _ = load_frame(tr, idx, resolution, aug)
        with Image.open(tr.mask_paths[idx]) as m:
            gt = np.asarray(m.convert("P")) == tr.object_id
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            backbone = model.forward_image(image_cpu[None].to(device))
            _, vf, vp, fs = model._prepare_backbone_features(backbone)
            out = model.track_step(frame_idx=idx, is_init_cond_frame=(idx == 0), current_vision_feats=vf,
                                   current_vision_pos_embeds=vp, feat_sizes=fs,
                                   point_inputs=prompt if idx == 0 else None, mask_inputs=None, output_dict=output,
                                   num_frames=n, track_in_reverse=False, obj_id=tr.object_id)
        output["cond_frame_outputs" if idx == 0 else "non_cond_frame_outputs"][idx] = out
        st = model.ptr_states[tr.object_id]
        pred = F.interpolate(out["pred_masks_high_res"].float(), size=gt.shape, mode="bilinear",
                             align_corners=False)[0, 0] > 0
        j, _ = jf(gt, pred.cpu().numpy()) if gt.any() else (None, None)
        out_rows.append({"frame": idx, "J": j, "gt_visible": bool(gt.any()),
                         "logit": float(out["multistep_object_score_logits"][-1].float().reshape(-1)[0]),
                         "read": int(st.read_now), "masks": out["pred_masks_high_res"].float().clone()})
        floor = idx - max(model.num_maskmem, model.max_obj_ptrs_in_encoder) - 1
        for old in [t for t in output["non_cond_frame_outputs"] if t < floor]:
            del output["non_cond_frame_outputs"][old]
    return output


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trainer-checkpoint", type=Path, required=True)
    ap.add_argument("--split", choices=["tuning", "fit"], required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resolution", type=int, default=1024)
    args = ap.parse_args()
    from sam2.modeling import pointer_mamba as pm
    from sam2.modeling.sam2_utils import sample_box_points
    from training.mose_adapter_eval import load_trainer_checkpoint, run_base_and_threshold
    from training.mose_fulltrack import build_model, load_frame

    device = torch.device("cuda:0")
    info = run_base_and_threshold(args.trainer_checkpoint)
    model, _ = build_model(info["base"], args.resolution, device, with_adapter=False)
    model.min_obj_score_logits = info["threshold"]
    ck = load_trainer_checkpoint(model, args.trainer_checkpoint, device)
    assert ck["ptr_mamba_mode"] == "token", ck
    model.eval()
    evs = events(args.split)
    if args.limit:
        evs = evs[: args.limit]
    trs = trajectories(args.split, evs)
    rows_out = []
    for e, (tr, seed) in zip(evs, trs):
        r = e["a"] - e["f0"]  # relative to the trajectory's first frame
        n = tr.length
        end = min(r + 7, n - 1)
        aug = {"flip": False, "angle": 0.0, "shear": [0.0, 0.0], "brightness": 1.0, "contrast": 1.0,
               "saturation": 1.0, "grayscale": False, "seed": seed}
        model.reset_motion_states()
        model.ptr_states[tr.object_id] = pm.PtrState(record_inputs=True)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        _, gt0 = load_frame(tr, 0, args.resolution, aug)
        pts, labels = sample_box_points(gt0[None, None].bool().to(device))
        prompt = {"point_coords": pts, "point_labels": labels}
        # plain (1) to r+7
        plain = []
        run_frames(model, tr, range(0, end + 1), {"cond_frame_outputs": {}, "non_cond_frame_outputs": {}}, prompt,
                   n, args.resolution, device, plain, aug)
        # again to r-1, then copy
        model.reset_motion_states()
        model.ptr_states[tr.object_id] = pm.PtrState(record_inputs=True)
        pre = []
        state = run_frames(model, tr, range(0, r), {"cond_frame_outputs": {}, "non_cond_frame_outputs": {}},
                           prompt, n, args.resolution, device, pre, aug)
        st0 = model.ptr_states[tr.object_id]
        snap = (copy.copy(state["cond_frame_outputs"]), copy.copy(state["non_cond_frame_outputs"]))
        res = {"split": args.split, "video": e["video"], "obj": e["obj"], "f0": e["f0"], "r_rel": r,
               "gap_len": e["L"], "t_v_at_r": st0.t_v, "within_15_of_first": r <= 15}
        for branch in ("as_is", "rebuilt15"):
            st = copy.copy(st0)
            st.inputs, st.hist, st.resid_pre = list(st0.inputs), list(st0.hist), dict(st0.resid_pre)
            st.record_inputs = False
            if branch == "rebuilt15":
                with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
                    xs = [model.pointer_mamba.embed(p, l) for p, l in st0.inputs[max(0, r - pm.HIST): r]]
                    st.s_prev = pm.hist15_output(model.pointer_mamba, xs)
            model.ptr_states[tr.object_id] = st
            out = {"cond_frame_outputs": dict(snap[0]), "non_cond_frame_outputs": dict(snap[1])}
            rows = []
            run_frames(model, tr, range(r, end + 1), out, prompt, n, args.resolution, device, rows, aug)
            vis = [x["J"] for x in rows if x["gt_visible"]]
            res[branch] = {"J_r": rows[0]["J"], "read_at_r": rows[0]["read"], "logit_r": rows[0]["logit"],
                           "recovered": bool(vis and np.mean(vis) >= 0.5), "mean_J_window": float(np.mean(vis)) if vis else None,
                           "J": [x["J"] for x in rows]}
            if branch == "as_is":
                res["check_as_is_equals_plain"] = all(torch.equal(a["masks"], b["masks"])
                                                      for a, b in zip(rows, plain[r:]))
                as_is_rows = rows
        res["branches_identical"] = all(torch.equal(a["masks"], b["masks"]) for a, b in zip(as_is_rows, rows))
        if res["within_15_of_first"] and not res["branches_identical"]:
            res["check_within15_FAIL"] = True
        rows_out.append(res)
        print(json.dumps({k: v for k, v in res.items() if k not in ("as_is", "rebuilt15")}), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as f:
        for x in rows_out:
            f.write(json.dumps(x) + "\n")
    bad = [x for x in rows_out if not x["check_as_is_equals_plain"] or x.get("check_within15_FAIL")]
    print(f"{len(rows_out)} events; check-12 failures {len(bad)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
