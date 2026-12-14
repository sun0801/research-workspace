"""E0: classify ID failures after occlusion in a SAM2MOT output (DanceTrack val), by where the ORIGINAL track went.

Events and matching are the same as 2026-11-21 mot_occlusion_idkeep.py (occlusion proxy: IoA>=0.5 by another GT box
or missing GT inside the lifespan; K=5 visible frames before/after; per-frame Hungarian IoU>=0.5).
For each failed event (switched or lost) of GT g with original pred ID b (before) we look at reappearance frame r
(first visible frame after the hidden run):
  hijack     : b is in the output at r and matched to another GT j != g  (original track rides another person)
  drift      : b is in the output at r but matched to no GT
  absent_back: b is not output at r, but appears again later (suppressed / lost state in S4)
  gone       : b never appears at or after r (deleted, e.g. lost_tolerance)
Also: hijack_in_occ = b was matched to another GT at some frame inside the hidden run.
For absent_back/gone: IoU between b's last output box before r and g's GT box at r (stationary proxy for whether
a kept-alive propagated mask would still overlap the reappearing person; SAM3 assoc_iou_thresh=0.1),
and the same with constant-velocity extrapolation from b's last 5 output boxes (motion proxy).
Usage: python -I e0_failure_types.py <gt_root> <track_dir> <out_json>
"""
import json, os, sys
from collections import defaultdict, Counter
import numpy as np
from scipy.optimize import linear_sum_assignment

GT, TR, OUT = sys.argv[1:4]
OCC, K, IOU = 0.5, 5, 0.5
BINS = [(1, 15), (16, 40), (41, 10**9)]

def read(path):
    by_f = defaultdict(list)
    for line in open(path):
        p = line.strip().split(",")
        if len(p) < 6: continue
        by_f[int(float(p[0]))].append((int(float(p[1])),) + tuple(map(float, p[2:6])))
    return by_f

def iou_mat(a, b):
    a = np.asarray(a, float)[:, 1:]; b = np.asarray(b, float)[:, 1:]
    ax2, ay2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3]; bx2, by2 = b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    inter = iw * ih; aa, bb = a[:, 2] * a[:, 3], b[:, 2] * b[:, 3]
    return inter / (aa[:, None] + bb[None] - inter + 1e-9), inter / (aa[:, None] + 1e-9)

def iou1(x, y):
    return float(iou_mat([(0,) + tuple(x)], [(0,) + tuple(y)])[0][0, 0])

rows = []
for s in sorted(os.listdir(GT)):
    g = read(os.path.join(GT, s, "gt", "gt.txt")); p = read(os.path.join(TR, s + ".txt"))
    occ, life = {}, defaultdict(list)
    for f, boxes in g.items():
        if len(boxes) > 1:
            _, ioa = iou_mat(boxes, boxes); np.fill_diagonal(ioa, 0); m = ioa.max(1)
        else: m = np.zeros(1)
        for (i, *_), o in zip(boxes, m): occ[(f, i)] = o; life[i].append(f)
    M, Minv = {}, {}  # (f,gt)->pred, (f,pred)->gt
    for f, gb in g.items():
        pb = p.get(f, [])
        if not pb: continue
        iou, _ = iou_mat(gb, pb); r, c = linear_sum_assignment(-iou)
        for a, b in zip(r, c):
            if iou[a, b] >= IOU: M[(f, gb[a][0])] = pb[b][0]; Minv[(f, pb[b][0])] = gb[a][0]
    pbox = defaultdict(dict)  # pred id -> {f: box}
    for f, bs in p.items():
        for (i, *bx) in bs: pbox[i][f] = bx
    gbox = {(f, i): bx for f, bs in g.items() for (i, *bx) in bs}
    for i, fs in life.items():
        f0, f1 = min(fs), max(fs); present = set(fs)
        vis = [(f in present and occ[(f, i)] < OCC) for f in range(f0, f1 + 1)]
        T = len(vis); t = 0
        while t < T:
            if vis[t]: t += 1; continue
            s0 = t
            while t < T and not vis[t]: t += 1
            if t >= T or s0 == 0: continue
            L = t - s0
            pre = [f0 + k for k in range(s0 - 1, -1, -1) if vis[k]][:K]
            post = [f0 + k for k in range(t, T) if vis[k]][:K]
            b = next((M[(f, i)] for f in pre if (f, i) in M), None)
            a = next((M[(f, i)] for f in post if (f, i) in M), None)
            if b is None or a == b: continue
            r = f0 + t; hs, he = f0 + s0, f0 + t
            tb = pbox[b]
            if r in tb:
                j = Minv.get((r, b)); state = "hijack" if (j is not None and j != i) else ("drift" if j is None else "on_g")
            else:
                state = "absent_back" if any(f > r for f in tb) else "gone"
            hij_occ = any(Minv.get((f, b)) not in (None, i) for f in range(hs, he))
            rec = dict(seq=s, gt=int(i), L=int(L), r=int(r), outcome="lost" if a is None else "switched", b=int(b),
                       a=None if a is None else int(a), state=state, hijack_in_occ=bool(hij_occ),
                       a_born_after_occ_start=(a is not None and min(pbox[a]) >= hs))
            if state in ("absent_back", "gone") and (r, i) in gbox:
                last = [f for f in tb if f < r]
                if last:
                    fl = max(last); rec["gap"] = int(r - fl)
                    rec["iou_static"] = iou1(tb[fl], gbox[(r, i)])
                    hist = sorted(f for f in last if f > fl - 10)[-5:]
                    if len(hist) >= 2:
                        c = np.array([[tb[f][0] + tb[f][2] / 2, tb[f][1] + tb[f][3] / 2] for f in hist])
                        v = (c[-1] - c[0]) / max(hist[-1] - hist[0], 1)
                        x, y, w, h = tb[fl]; d = v * (r - fl)
                        rec["iou_cv"] = iou1((x + d[0], y + d[1], w, h), gbox[(r, i)])
            if state in ("drift", "hijack") and (r, i) in gbox: rec["iou_b_g_at_r"] = iou1(tb[r], gbox[(r, i)])
            rows.append(rec)

summ = {}
for lo, hi in BINS:
    sel = [x for x in rows if lo <= x["L"] <= hi]; n = len(sel)
    st = Counter(x["state"] for x in sel)
    ab = [x for x in sel if x["state"] in ("absent_back", "gone") and "iou_static" in x]
    summ[f"{lo}-{hi if hi < 10**9 else 'inf'}"] = dict(
        n_fail=n, outcome=Counter(x["outcome"] for x in sel), state=st,
        hijack_in_occ=sum(x["hijack_in_occ"] for x in sel),
        absent_n=len(ab), absent_static_iou_gt0_1=sum(x["iou_static"] > 0.1 for x in ab),
        absent_cv_iou_gt0_1=sum(x.get("iou_cv", 0) > 0.1 for x in ab),
        absent_gap_gt25=sum(x["gap"] > 25 for x in ab),
        drift_near_g=sum(x.get("iou_b_g_at_r", 0) > 0.1 for x in sel if x["state"] == "drift"),
        a_born_after=sum(x["a_born_after_occ_start"] for x in sel if x["a"] is not None))
json.dump(dict(summary=summ, events=rows), open(OUT, "w"), indent=1, default=int)
for k, v in summ.items(): print(k, json.dumps(v, default=int, ensure_ascii=False))
