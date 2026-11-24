"""'Hidden' definitions (A, C, A&C, MOT17 visibility), events, histories. Pure numpy on the step-2 cache."""
import os
import numpy as np

CACHE = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe/cache"
IMG_SIZE = {}  # seq -> (H, W), filled from seqinfo


def img_hw(dataset, seq):
    import common
    if dataset == "mot17":
        p = f"{common.MOT17}/{seq}/seqinfo.ini"
    else:
        sub = {"dancetrack-train": None, "dancetrack-val": "val/val"}[dataset]
        for s in ("train1/train1", "train2/train2", "val/val"):
            q = f"{common.DT}/{s}/{seq}/seqinfo.ini"
            if os.path.exists(q):
                p = q
    kv = dict(l.strip().split("=") for l in open(p) if "=" in l)
    return int(kv["imHeight"]), int(kv["imWidth"])


def load(dataset, seq):
    d = dict(np.load(f"{CACHE}/{dataset}/{seq}.npz"))
    d["frame"] = d["frame"].astype(int); d["id"] = d["id"].astype(int)
    return d


def _union_cover(box, others):
    """area of (union of others) ∩ box. boxes xywh. Coordinate-compression exact."""
    x1, y1, x2, y2 = box[0], box[1], box[0] + box[2], box[1] + box[3]
    segs = []
    for o in others:
        a, b, cc, dd = max(x1, o[0]), max(y1, o[1]), min(x2, o[0] + o[2]), min(y2, o[1] + o[3])
        if cc > a and dd > b:
            segs.append((a, b, cc, dd))
    if not segs:
        return 0.0
    xs = sorted({s[0] for s in segs} | {s[2] for s in segs})
    area = 0.0
    for xa, xb in zip(xs[:-1], xs[1:]):
        iv = sorted((s[1], s[3]) for s in segs if s[0] <= xa and s[2] >= xb)
        cur = None; tot = 0.0
        for lo, hi in iv:
            if cur is None or lo > cur:
                tot += hi - lo; cur = hi
            elif hi > cur:
                tot += hi - cur; cur = hi
        area += tot * (xb - xa)
    return area


def per_row_overlap(d, H):
    """For every cached row: A-cover ratio (front persons only), plain overlap ratio (all others)."""
    n = len(d["frame"]); A = np.zeros(n); OV = np.zeros(n)
    box = d["box"]; fr = d["frame"]
    order = np.argsort(fr, kind="stable"); fs = fr[order]
    starts = np.r_[0, np.where(np.diff(fs))[0] + 1]; ends = np.r_[starts[1:], n]
    for s, e in zip(starts, ends):
        idx = order[s:e]
        for i in idx:
            b = box[i]; area = b[2] * b[3]
            others = [j for j in idx if j != i]
            if not others or area <= 0:
                continue
            bo = box[others]
            OV[i] = _union_cover(b, bo) / area
            front = [j for j in others if (box[j][1] + box[j][3]) - (b[1] + b[3]) >= 0.01 * H]
            A[i] = _union_cover(b, box[front]) / area if front else 0.0
    return A, OV


def build_flags(dataset, seq):
    """Returns dict with per-row arrays and per-id lifespans.
    hidden_X[row] only for present rows; missing frames inside lifespan are added by `timeline`."""
    d = load(dataset, seq)
    H, W = img_hw(dataset, seq)
    n = len(d["frame"])
    out = dict(d=d, H=H, W=W)
    if dataset == "mot17":
        out["hid"] = {"VIS": d["vis"] < 0.5}
        return out
    A, OV = per_row_overlap(d, H)
    hidA = A >= 0.5
    area = d["box"][:, 2] * d["box"][:, 3]
    ratio = d["fg"] / np.maximum(area, 1e-9)
    undeterminable = set()
    r_of = {}
    for pid in np.unique(d["id"]):
        rows = np.where(d["id"] == pid)[0]
        rows = rows[np.argsort(d["frame"][rows])]
        elig = rows[OV[rows] < 0.10]
        if len(elig) == 0:
            undeterminable.add(int(pid)); continue
        pick = elig[np.unique(np.round(np.linspace(0, len(elig) - 1, min(10, len(elig)))).astype(int))]
        r = float(np.median(ratio[pick]))
        if r <= 0:
            undeterminable.add(int(pid)); continue
        r_of[int(pid)] = r
    hidC = np.zeros(n, bool); detC = np.ones(n, bool)
    for i in range(n):
        pid = int(d["id"][i])
        if pid not in r_of:
            detC[i] = False; continue
        if OV[i] < 0.10:
            continue
        vis_frac = d["excl"][i] / (r_of[pid] * max(area[i], 1e-9))
        hidC[i] = vis_frac < 0.5
    out.update(A=A, OV=OV, hid={"A": hidA, "C": hidC, "AC": hidA & hidC}, detC=detC, undet_ids=undeterminable)
    return out


def timeline(flags, name):
    """per id: dict(first, last, vis: dict frame->bool, present: set) -- missing frames in lifespan hidden.
    For C/AC rows of undeterminable ids -> id dropped (returned in `dropped`)."""
    d = flags["d"]; hid = flags["hid"][name]
    res = {}; dropped = set()
    for pid in np.unique(d["id"]):
        rows = np.where(d["id"] == pid)[0]
        if name in ("C", "AC") and not flags["detC"][rows[0]]:
            dropped.add(int(pid)); continue
        fr = d["frame"][rows]; o = np.argsort(fr); rows, fr = rows[o], fr[o]
        visible = {}
        for f in range(int(fr[0]), int(fr[-1]) + 1):
            visible[f] = False
        for r, f in zip(rows, fr):
            visible[int(f)] = not bool(hid[r])
        res[int(pid)] = dict(first=int(fr[0]), last=int(fr[-1]), vis=visible, row={int(f): int(r) for r, f in zip(rows, fr)})
    return res, dropped


def events(tl):
    """Maximal hidden runs [s,t) with visible s-1 and t. b = first visible frame. Returns list of dict(id,s,t,b)."""
    ev = []
    for pid, t in tl.items():
        vf = [f for f in range(t["first"], t["last"] + 1) if t["vis"][f]]
        if not vf:
            continue
        b = vf[0]
        f = b + 1
        while f <= t["last"]:
            if not t["vis"][f] and t["vis"][f - 1]:
                s = f
                while f <= t["last"] and not t["vis"][f]:
                    f += 1
                if f <= t["last"]:
                    ev.append(dict(id=pid, s=s, t=f, b=b))
            else:
                f += 1
    return ev
