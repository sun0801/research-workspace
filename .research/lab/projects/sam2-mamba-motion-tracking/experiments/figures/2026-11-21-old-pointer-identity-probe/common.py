"""Shared helpers for the old-pointer identity probe (spec 2026-11-21).

REPO env var selects the SAM2 code: main (2025_03_aburatani_sam2) or the official clone.
Run with the main repo's .venv-sam2 python, CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0.
"""
import os
import sys

MAIN = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2"
OFFICIAL = "/mnt/HDD10TB-2/aburatani/sam2_official"
RUNS = f"{MAIN}/runs/2026-11-21-old-pointer-probe"
DT = "/mnt/HDD10TB-2/aburatani/dataset/DanceTrack"
MOT17 = "/mnt/HDD10TB-2/aburatani/dataset/MOT17/train"
CFG = "configs/sam2.1/sam2.1_hiera_b+.yaml"
CKPT = f"{MAIN}/checkpoints/sam2.1_hiera_base_plus.pt"
REPO = os.environ.get("REPO", MAIN)
if REPO != MAIN:
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True
    sys.path.insert(0, REPO)
os.chdir(REPO)

import numpy as np
import torch
from PIL import Image

torch.backends.cuda.matmul.allow_tf32 = False
torch.backends.cudnn.allow_tf32 = False

import sam2
from sam2.build_sam import build_sam2_video_predictor

MEAN = torch.tensor([0.485, 0.456, 0.406])[:, None, None]
STD = torch.tensor([0.229, 0.224, 0.225])[:, None, None]


def build(min_obj=0.0):
    extra = [f"++model.min_obj_score_logits={min_obj}"] if REPO == MAIN else []
    # official code has no samurai min_obj_score_logits option (hard-coded > 0)
    m = build_sam2_video_predictor(CFG, CKPT, device="cuda", mode="eval",
                                   hydra_overrides_extra=extra, apply_postprocessing=True)
    return m


def effective_config(m):
    return dict(
        sam2_file=sam2.__file__, training=m.training, samurai_mode=getattr(m, "samurai_mode", None),
        adapter=repr(getattr(m, "temporal_mamba_adapter", None)),
        min_obj_score_logits=getattr(m, "min_obj_score_logits", "n/a (hard-coded >0 in official)"),
        fill_hole_area=m.fill_hole_area, non_overlap_masks=m.non_overlap_masks,
        binarize_mask_from_pts_for_mem_enc=m.binarize_mask_from_pts_for_mem_enc,
        pred_obj_scores=m.pred_obj_scores, fixed_no_obj_ptr=m.fixed_no_obj_ptr,
        multimask_output_in_sam=m.multimask_output_in_sam, num_maskmem=m.num_maskmem,
        dynamic_multimask_via_stability=m.sam_mask_decoder.dynamic_multimask_via_stability,
        image_size=m.image_size, tf32=(torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32),
    )


def load_image(path):
    im = Image.open(path)
    W, H = im.size
    a = np.array(im.convert("RGB").resize((1024, 1024))) / 255.0
    t = torch.from_numpy(a).permute(2, 0, 1).float()
    return ((t - MEAN) / STD), H, W


@torch.inference_mode()
def encode(m, img):
    """img: [3,1024,1024] normalized -> (vision_feats, pos_embeds, feat_sizes) for batch 1."""
    bo = m.forward_image(img.cuda().unsqueeze(0))
    _, feats, pos, sizes = m._prepare_backbone_features(bo)
    return feats, pos, sizes


def expand(feats, pos, B):
    return [f.expand(-1, B, -1) for f in feats], [p.expand(-1, B, -1) for p in pos]


@torch.inference_mode()
def run_boxes(m, enc, boxes_xyxy, H, W, hook_counter=None):
    """boxes_xyxy: [B,4] original px. Returns dict of cpu tensors: ptr [B,256], logit [B], low [B,256,256], maskmem_none."""
    B = len(boxes_xyxy)
    feats, pos, sizes = enc
    f, p = expand(feats, pos, B)
    b = torch.as_tensor(np.asarray(boxes_xyxy, np.float32)).reshape(B, 2, 2)
    b = b / torch.tensor([W, H], dtype=torch.float32) * m.image_size
    coords = b.cuda()
    labels = torch.tensor([2, 3], dtype=torch.int32).repeat(B, 1).cuda()
    out = m.track_step(frame_idx=0, is_init_cond_frame=True, current_vision_feats=f,
                       current_vision_pos_embeds=p, feat_sizes=sizes,
                       point_inputs={"point_coords": coords, "point_labels": labels},
                       mask_inputs=None, output_dict={"cond_frame_outputs": {}, "non_cond_frame_outputs": {}},
                       num_frames=1, run_mem_encoder=False)
    return dict(ptr=out["obj_ptr"].float().cpu(), logit=out["object_score_logits"].float().reshape(B).cpu(),
                low=out["pred_masks"].float().reshape(B, 256, 256).cpu(),
                maskmem_none=out["maskmem_features"] is None)


def read_gt(path):
    """frame -> list of (id, x, y, w, h, vis_or_None)"""
    from collections import defaultdict
    d = defaultdict(list)
    for line in open(path):
        p = line.strip().split(",")
        if len(p) < 6:
            continue
        d[int(float(p[0]))].append((int(float(p[1])), *map(float, p[2:6])))
    return d


def check_code_unchanged():
    """Stop condition: main code HEAD / status must equal the step-0 record."""
    import json, subprocess
    r = json.load(open(f"{RUNS}/step0.json"))
    head = subprocess.check_output(["git", "-C", MAIN, "rev-parse", "HEAD"], text=True).strip()
    st = subprocess.check_output(["git", "-C", MAIN, "status", "--porcelain"], text=True)
    if head != r["head"] or st != r["status"]:
        raise SystemExit(f"STOP: main code changed (HEAD {head} vs {r['head']}; status differs: {st != r['status']})")


def list_sequences():
    """[(dataset, seq, img_dir, gt_path, ext)] for train1/train2/val DanceTrack and MOT17 FRCNN."""
    out = []
    for split, sub in (("train", "train1/train1"), ("train", "train2/train2"), ("val", "val/val")):
        for s in sorted(x for x in os.listdir(f"{DT}/{sub}") if x.startswith("dancetrack")):
            out.append((f"dancetrack-{split}", s, f"{DT}/{sub}/{s}/img1", f"{DT}/{sub}/{s}/gt/gt.txt"))
    for s in sorted(os.listdir(MOT17)):
        if s.endswith("FRCNN"):
            out.append(("mot17", s, f"{MOT17}/{s}/img1", f"{MOT17}/{s}/gt/gt.txt"))
    return out


def read_gt_rows(path, mot17):
    """rows: frame,id,x,y,w,h,vis (vis=nan for DanceTrack). MOT17: class==1 and flag==1 only."""
    rows = []
    for line in open(path):
        p = line.strip().split(",")
        if len(p) < 6:
            continue
        if mot17 and (int(float(p[6])) != 1 or int(float(p[7])) != 1):
            continue
        rows.append((int(float(p[0])), int(float(p[1])), *map(float, p[2:6]), float(p[8]) if mot17 else float("nan")))
    return np.array(rows, np.float64)
