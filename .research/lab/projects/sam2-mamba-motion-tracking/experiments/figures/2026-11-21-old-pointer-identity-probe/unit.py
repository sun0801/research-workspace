"""Unit checks 1-4 (main code) and the dump for check 5. Usage: unit.py main | official"""
import json, os, shutil, sys, tempfile
import numpy as np
import common as c
import torch
import torch.nn.functional as F

mode = sys.argv[1]
SEQ = f"{c.DT}/val/val/dancetrack0004"
FRAMES = [1, 250, 500, 750]
SET = f"{c.RUNS}/unit_set.npz"
OUT = f"{c.RUNS}/unit_{mode}.npz"
m = c.build()
cfg = c.effective_config(m)
print(json.dumps(cfg, default=str))
gt = c.read_gt(f"{SEQ}/gt/gt.txt")


def img_path(f):
    return f"{SEQ}/img1/{f:08d}.jpg"


def to_xyxy(b):
    _, x, y, w, h = b
    return [x, y, x + w, y + h]


if mode == "main":
    rng = np.random.default_rng(123)
    sel = {"normal": [], "band": []}
    bands = {-1.0: [], -0.5: [], 0.0: []}
    for f in FRAMES:
        img, H, W = c.load_image(img_path(f))
        enc = c.encode(m, img)
        g = [to_xyxy(b) for b in gt[f]]
        for b in g[:6]:
            sel["normal"].append((f, b))
        cand = []
        for b in g:
            for _ in range(60):
                x1, y1, x2, y2 = b
                w, h = x2 - x1, y2 - y1
                s = rng.uniform(0.4, 1.4)
                cx, cy = (x1 + x2) / 2 + rng.uniform(-1, 1) * w, (y1 + y2) / 2 + rng.uniform(-0.6, 0.6) * h
                cand.append([max(0, cx - w * s / 2), max(0, cy - h * s / 2), min(W - 1, cx + w * s / 2), min(H - 1, cy + h * s / 2)])
        cand = np.array(cand)
        for i in range(0, len(cand), 64):
            o = c.run_boxes(m, enc, cand[i:i + 64], H, W)
            for b, l in zip(cand[i:i + 64], o["logit"].tolist()):
                for t in bands:
                    if abs(l - t) < 0.25 and len(bands[t]) < 8 * len(FRAMES) // 2:
                        bands[t].append((f, b.tolist(), l))
    boxes = [(f, b) for f, b in sel["normal"]] + [(f, b) for t in bands for f, b, _ in bands[t]]
    print("set sizes: normal", len(sel["normal"]), {t: len(v) for t, v in bands.items()})
    np.savez(SET, frames=np.array([f for f, _ in boxes]), boxes=np.array([b for _, b in boxes], np.float32),
             n_normal=len(sel["normal"]))
d = np.load(SET)
frames, boxes = d["frames"], d["boxes"]

res = dict(ptr=[], logit=[], low=[])
mask_none = True
counter = {"n": 0}
if mode == "main":
    m.memory_attention.register_forward_hook(lambda *a: counter.__setitem__("n", counter["n"] + 1))
for f in sorted(set(frames.tolist())):
    img, H, W = c.load_image(img_path(f))
    enc = c.encode(m, img)
    idx = np.where(frames == f)[0]
    o = c.run_boxes(m, enc, boxes[idx], H, W)
    mask_none &= o["maskmem_none"]
    if mode == "main":
        # check 2: single vs batch
        for j, k in enumerate(idx[:12]):
            s = c.run_boxes(m, enc, boxes[k:k + 1], H, W)
            dp = (s["ptr"][0] - o["ptr"][j]).abs().max().item()
            cos = F.cosine_similarity(s["ptr"][0], o["ptr"][j], dim=0).item()
            dl = abs(s["logit"][0] - o["logit"][j]).item()
            iou = None
            res.setdefault("chk2", []).append((int(k), dp, cos, dl, float(o["logit"][j])))
    for j, k in enumerate(idx):
        res["ptr"].append((k, o["ptr"][j].numpy()))
        res["logit"].append((k, o["logit"][j].item()))
        res["low"].append((k, o["low"][j].numpy()))
order = lambda L: np.stack([v for _, v in sorted(L, key=lambda t: t[0])])
np.savez(OUT, ptr=order(res["ptr"]), logit=np.array([v for _, v in sorted(res["logit"])]), low=order(res["low"]))
print("maskmem None:", mask_none, "memory_attention hook calls:", counter["n"])
if mode != "main":
    sys.exit()

TOL_P, TOL_COS, TOL_L, TOL_IOU = 1e-3, 0.9999, 1e-3, 0.999
def mask_iou(a, b, H, W):
    A = F.interpolate(torch.from_numpy(a)[None, None], size=(H, W), mode="bilinear", align_corners=False)[0, 0] > 0
    B = F.interpolate(torch.from_numpy(b)[None, None], size=(H, W), mode="bilinear", align_corners=False)[0, 0] > 0
    u = (A | B).sum().item()
    return 1.0 if u == 0 else (A & B).sum().item() / u

H, W = 720, 1280
# check 2
bad = [(k, dp, cos, dl) for k, dp, cos, dl, l in res["chk2"] if abs(l) >= 1e-3 and (dp > TOL_P or cos < TOL_COS)] + \
      [(k, dp, cos, dl) for k, dp, cos, dl, l in res["chk2"] if dl > TOL_L]
print("CHECK2 single-vs-batch: n=%d maxdp=%.2e mincos=%.6f maxdlogit=%.2e fails=%d" % (
    len(res["chk2"]), max(r[1] for r in res["chk2"]), min(r[2] for r in res["chk2"]), max(r[3] for r in res["chk2"]), len(bad)))
# check 1: video predictor path
from sam2.utils.misc import fill_holes_in_mask_scores
mp = m
tmp = tempfile.mkdtemp(prefix="vp_", dir=c.RUNS)
fails1, n1, excl1, maxdp, mincos, maxdl, miniou = 0, 0, 0, 0, 1, 0, 1
mine = np.load(OUT)
for f in sorted(set(frames.tolist())):
    for fn in os.listdir(tmp):
        os.remove(f"{tmp}/{fn}")
    shutil.copy(img_path(f), f"{tmp}/0.jpg")
    with torch.inference_mode():
        st = mp.init_state(tmp)
        for k in np.where(frames == f)[0]:
            oid = int(k)
            mp.add_new_points_or_box(st, 0, oid, box=boxes[k].tolist())
            e = st["temp_output_dict_per_obj"][st["obj_id_to_idx"][oid]]["cond_frame_outputs"][0]
            ptr = e["obj_ptr"][0].float().cpu(); lg = e["object_score_logits"].float().reshape(-1)[0].cpu().item()
            vp_low = e["pred_masks"].float().cpu()[0, 0].numpy()
            my_low = fill_holes_in_mask_scores(torch.from_numpy(mine["low"][k])[None, None].cuda(), 8).cpu()[0, 0].numpy()
            n1 += 1
            dl = abs(lg - mine["logit"][k]); maxdl = max(maxdl, dl)
            if abs(lg) < 1e-3 or abs(mine["logit"][k]) < 1e-3:
                excl1 += 1
            else:
                dp = (ptr - torch.from_numpy(mine["ptr"][k])).abs().max().item()
                cs = F.cosine_similarity(ptr, torch.from_numpy(mine["ptr"][k]), dim=0).item()
                maxdp = max(maxdp, dp); mincos = min(mincos, cs)
                if dp > TOL_P or cs < TOL_COS: fails1 += 1
            iou = mask_iou(vp_low, my_low, H, W); miniou = min(miniou, iou)
            if dl > TOL_L or iou < TOL_IOU: fails1 += 1
shutil.rmtree(tmp)
print("CHECK1 video-predictor vs direct (mask compared after fill_holes, since the predictor stores post-fill masks): "
      "n=%d excl=%d maxdp=%.2e mincos=%.6f maxdlogit=%.2e minIoU=%.5f fails=%d" % (n1, excl1, maxdp, mincos, maxdl, miniou, fails1))
# check 3
print("CHECK3 hook calls=%d maskmem None=%s -> %s" % (counter["n"], mask_none, "PASS" if counter["n"] == 0 and mask_none else "FAIL"))
print("logit range of set:", float(mine["logit"].min()), float(mine["logit"].max()),
      "near -1/-0.5/0 counts:", [int((abs(mine["logit"] - t) < 0.25).sum()) for t in (-1, -0.5, 0)])
# check 4: observation
fr = list(range(100, 130))
P = {}
for f in fr:
    img, H, W = c.load_image(img_path(f)); enc = c.encode(m, img)
    ids = [b[0] for b in gt[f]]
    o = c.run_boxes(m, enc, [to_xyxy(b) for b in gt[f]], H, W)
    for i, p, l in zip(ids, o["ptr"], o["logit"].tolist()):
        P[(f, i)] = (p, l)
same, other = [], []
for f in fr[:-1]:
    for (ff, i), (p, l) in P.items():
        if ff != f: continue
        if (f + 1, i) in P: same.append(F.cosine_similarity(p, P[(f + 1, i)][0], dim=0).item())
        for (f2, j), (q, _) in P.items():
            if f2 == f and j > i: other.append(F.cosine_similarity(p, q, dim=0).item())
q = lambda x: [round(float(v), 3) for v in np.percentile(x, [5, 25, 50, 75, 95])]
print("CHECK4 (observation) dancetrack0004 frames 100-129: same-ID consecutive cos pct[5,25,50,75,95]=", q(same), "n=", len(same),
      "| different-ID same-frame cos=", q(other), "n=", len(other))
