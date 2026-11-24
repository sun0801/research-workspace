"""Check 5: compare main (min_obj_score_logits=0) vs official direct-path dumps."""
import numpy as np, torch, torch.nn.functional as F, json, sys
R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe"
a, b = np.load(f"{R}/unit_main.npz"), np.load(f"{R}/unit_official.npz")
H, W = 720, 1280
def iou(x, y):
    A = F.interpolate(torch.from_numpy(x)[None, None], size=(H, W), mode="bilinear", align_corners=False)[0, 0] > 0
    B = F.interpolate(torch.from_numpy(y)[None, None], size=(H, W), mode="bilinear", align_corners=False)[0, 0] > 0
    u = (A | B).sum().item(); return 1.0 if u == 0 else (A & B).sum().item() / u
n = len(a["logit"]); fails = 0; excl = 0; dps, coss, dls, ious = [], [], [], []
for k in range(n):
    dl = abs(a["logit"][k] - b["logit"][k]); dls.append(dl)
    i = iou(a["low"][k], b["low"][k]); ious.append(i)
    if dl > 1e-3 or i < 0.999: fails += 1
    if abs(a["logit"][k]) < 1e-3 or abs(b["logit"][k]) < 1e-3: excl += 1; continue
    dp = np.abs(a["ptr"][k] - b["ptr"][k]).max(); cs = F.cosine_similarity(torch.from_numpy(a["ptr"][k]), torch.from_numpy(b["ptr"][k]), dim=0).item()
    dps.append(dp); coss.append(cs)
    if dp > 1e-3 or cs < 0.9999: fails += 1
print("CHECK5 n=%d excl=%d maxdp=%.2e mincos=%.7f maxdlogit=%.2e minIoU=%.6f fails=%d -> %s" % (
    n, excl, max(dps), min(coss), max(dls), min(ious), fails, "MATCH" if fails == 0 else "MISMATCH"))
