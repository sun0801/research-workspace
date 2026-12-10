"""Analyze the memory-oracle runs (spec 2026-12-10-memory-oracle-contamination-spec.md). CPU only.

Input: <root>/<variant>[_pro4500]/sam2_tiny/<seq>_oracle_log.csv.gz (one row per frame x tracked object; own/other
IoU of the output box against GT, GT state 0 absent / 1 visible / 2 covered (IoA >= 0.5)).
Usage: python3 -I analyze_oracle.py <root> <out_txt> [variants...]   (default variants: a d e de r c; missing ones skipped)

Events: per GT ID, a gap = maximal run of non-visible frames (state != 1) between two visible frames.
Outcome at reappearance (first 5 visible frames after the gap): kept (own IoU >= .5 in any), else switched (on another
person in any), else lost. 'pre_on' = own IoU >= .5 in >= 3 of the last 5 visible frames before the gap.
Primary: gaps >= 16 frames, pre_on events, rate of switched+lost; paired cluster bootstrap over sequences vs a.
Switch episodes: runs of >= 5 consecutive frames on another person; (i) count of onsets, (ii) frames spent on another person.
AUROC (variant a): visible, non-empty frames; positive = on another person; scores pred_iou, obj_score, ptr_cos_cond (low = suspicious).
"""
import csv, glob, gzip, os, sys
from collections import defaultdict
import numpy as np

ROOT, OUT = sys.argv[1], sys.argv[2]
VARS = sys.argv[3:] or ["a", "d", "e", "de", "r", "c"]
FPS = 20
K_RE, K_PRE, K_FOLLOW, K_SW = 5, 5, 20, 5
BINS_F = [(1, 2), (3, 6), (7, 15), (16, 40), (41, 10**9)]
BINS_S = [(0, 1), (1, 2), (2, 3), (3, 10**9)]
B, SEED = 5000, 123


T0_DIR = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_tiny_20261209_fill"
GT_DIR = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val"


def _iou(b, B_):
    ix1 = np.maximum(b[0], B_[:, 0]); iy1 = np.maximum(b[1], B_[:, 1])
    ix2 = np.minimum(b[2], B_[:, 2]); iy2 = np.minimum(b[3], B_[:, 3])
    inter = np.clip(ix2 - ix1, 0, None) * np.clip(iy2 - iy1, 0, None)
    ua = (b[2] - b[0]) * (b[3] - b[1]) + (B_[:, 2] - B_[:, 0]) * (B_[:, 3] - B_[:, 1]) - inter
    return inter / np.maximum(ua, 1e-9)


def load_t0():
    """variant 'T0': the a outputs (bit-identical to T0_fill) as pseudo logs: same own/other IoU and GT state as
    oracle_memory_mot.py computes (box = txt row; frames from the ID's first GT frame to the end)."""
    per_seq = {}
    for sub in ("T0_fill", "T0_fill_pro4500"):
        for p in sorted(glob.glob(f"{T0_DIR}/{sub}/sam2_tiny/dancetrack*[0-9].txt")):
            seq = os.path.basename(p)[:-4]
            gt = defaultdict(list)
            for l in open(f"{GT_DIR}/{seq}/gt/gt.txt"):
                v = l.split(",")
                fr, tid, x, y, w, h = int(float(v[0])) - 1, int(float(v[1])), *map(float, v[2:6])
                gt[fr].append((tid, x, y, x + w, y + h))
            gt = {fr: (np.array([r[0] for r in rows]), np.array([r[1:] for r in rows], float)) for fr, rows in gt.items()}
            pred = {}
            for l in open(p):
                v = l.split(",")
                fr, oid, x, y, w, h = int(float(v[0])) - 1, int(float(v[1])), *map(float, v[2:6])
                pred[(fr, oid)] = np.array([x, y, x + w, y + h])
            first = {}
            for fr in sorted(gt):
                for tid in gt[fr][0]:
                    first.setdefault(int(tid), fr)
            nf = len(os.listdir(f"{GT_DIR}/{seq}/img1"))
            tr = defaultdict(dict)
            for oid, f0 in first.items():
                for fr in range(f0, nf):
                    ids, boxes = gt.get(fr, (np.zeros(0, int), np.zeros((0, 4))))
                    own = np.where(ids == oid)[0]; oth = np.where(ids != oid)[0]
                    b = pred.get((fr, oid))
                    if len(own) == 0:
                        st, oi = 0, 0.0
                    else:
                        ob = boxes[own[0]]
                        if len(oth):
                            ix1 = np.maximum(ob[0], boxes[oth, 0]); iy1 = np.maximum(ob[1], boxes[oth, 1])
                            ix2 = np.minimum(ob[2], boxes[oth, 2]); iy2 = np.minimum(ob[3], boxes[oth, 3])
                            ioa = (np.clip(ix2 - ix1, 0, None) * np.clip(iy2 - iy1, 0, None)).max() / max((ob[2] - ob[0]) * (ob[3] - ob[1]), 1e-9)
                        else:
                            ioa = 0.0
                        st = 2 if ioa >= 0.5 else 1
                        oi = float(_iou(b, ob[None])[0]) if b is not None else 0.0
                    xi = float(_iou(b, boxes[oth]).max()) if (b is not None and len(oth)) else 0.0
                    tr[oid][fr] = {"gt_state": str(st), "own_iou": oi, "other_iou": xi, "excluded": "0",
                                   "empty": "1" if b is None else "0", "is_cond": "1" if fr == f0 else "0"}
            per_seq[seq] = tr
    return per_seq


def load(variant):
    if variant == "T0":
        return load_t0()
    per_seq = {}
    for sub in (variant, variant + "_pro4500"):
        for p in sorted(glob.glob(f"{ROOT}/{sub}/sam2_tiny/*_oracle_log.csv.gz")):
            seq = os.path.basename(p).split("_oracle_log")[0]
            tr = defaultdict(dict)
            with gzip.open(p, "rt") as f:
                for r in csv.DictReader(f):
                    tr[int(r["obj_id"])][int(r["frame"])] = r
            per_seq[seq] = tr
    return per_seq


def f_(x):
    return float(x) if x not in ("", None) else float("nan")


def analyze_seq(tr):
    events, sw_onsets, sw_frames, frames_tot, excl = [], 0, 0, 0, 0
    for oid, fr in tr.items():
        ts = sorted(fr)
        st = {t: int(fr[t]["gt_state"]) for t in ts}
        own = {t: f_(fr[t]["own_iou"]) >= 0.5 for t in ts}
        oth = {t: (f_(fr[t]["own_iou"]) < 0.5 and f_(fr[t]["other_iou"]) >= 0.5) for t in ts}
        excl += sum(int(fr[t]["excluded"]) for t in ts)
        frames_tot += len(ts)
        vis = [t for t in ts if st[t] == 1]
        # gaps between visible frames
        for a_, b_ in zip(vis[:-1], vis[1:]):
            L = b_ - a_ - 1
            if L <= 0:
                continue
            after = [t for t in vis if t >= b_][:K_RE]
            follow = [t for t in vis if t >= b_][:K_FOLLOW]
            before = [t for t in vis if t <= a_][-K_PRE:]
            kept = any(own[t] for t in after)
            switched = (not kept) and any(oth[t] for t in after)
            outcome = "kept" if kept else ("switched" if switched else "lost")
            pre_on = sum(own[t] for t in before) >= 3
            events.append({"oid": oid, "start": a_ + 1, "L": L, "outcome": outcome, "pre_on": pre_on,
                           "follow_on": float(np.mean([own[t] for t in follow])) if follow else float("nan")})
        # switch episodes
        run = 0
        for i, t in enumerate(ts):
            if not oth[t]:
                run = 0
            elif i > 0 and ts[i - 1] == t - 1:
                run += 1
            else:
                run = 1
            if run == K_SW:
                sw_onsets += 1
                sw_frames += K_SW
            elif run > K_SW:
                sw_frames += 1
    return events, sw_onsets, sw_frames, frames_tot, excl


def rate(evs, cond):
    sel = [e for e in evs if cond(e)]
    n = len(sel)
    f = sum(e["outcome"] != "kept" for e in sel)
    return f, n


def boot_diff(per_v, per_a, seqs, cond):
    rng = np.random.default_rng(SEED)
    fv = np.array([rate(per_v[s], cond)[0] for s in seqs], float)
    fa = np.array([rate(per_a[s], cond)[0] for s in seqs], float)
    n = np.array([rate(per_a[s], cond)[1] for s in seqs], float)
    idx = rng.integers(0, len(seqs), (B, len(seqs)))
    N = n[idx].sum(1)
    d = (fv[idx].sum(1) - fa[idx].sum(1)) / np.where(N > 0, N, np.nan)
    pt = (fv.sum() - fa.sum()) / n.sum() if n.sum() else float("nan")
    return pt, np.nanpercentile(d, 2.5), np.nanpercentile(d, 97.5)


def auroc(pos, neg):
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    allv = np.concatenate([pos, neg])
    ranks = allv.argsort().argsort().astype(float) + 1
    # average ties
    _, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    sums = np.bincount(inv, ranks); ranks = (sums / cnt)[inv]
    return (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


lines = []
P = lines.append
res = {}
for v in VARS:
    d = load(v)
    if d:
        res[v] = {s: analyze_seq(tr) for s, tr in d.items()}
REF = "a" if "a" in res else "T0"
if REF not in res:
    sys.exit("reference (a or T0) missing")
seqs = sorted(set.intersection(*[set(r) for r in res.values()]))
P(f"root {ROOT}\nvariants {list(res)}  common sequences {len(seqs)}: {' '.join(seqs)}\n")

P("== excluded frames / switch episodes (>=5 consecutive frames on another person)")
P(f"{'var':4} {'frames':>8} {'excl%':>6} {'onsets(i)':>9} {'frames_on_other(ii)':>19} {'mean_len':>8}")
for v, r in res.items():
    fr = sum(r[s][3] for s in seqs); ex = sum(r[s][4] for s in seqs)
    on = sum(r[s][1] for s in seqs); sf = sum(r[s][2] for s in seqs)
    P(f"{v:4} {fr:8d} {100*ex/max(fr,1):6.2f} {on:9d} {sf:19d} {sf/max(on,1):8.1f}")

for title, bins, unit in (("frames", BINS_F, 1), ("seconds", BINS_S, FPS)):
    for pre in (False, True):
        P(f"\n== outcome by gap length ({title}){' — pre_on events only' if pre else ' — all events'}: kept / switched / lost (n)")
        hdr = "var  " + " ".join(f"{(str(lo)+'-'+(str(hi) if hi < 10**8 else '')):>22}" for lo, hi in bins)
        P(hdr)
        for v, r in res.items():
            evs = [e for s in seqs for e in r[s][0] if (e["pre_on"] or not pre)]
            cells = []
            for lo, hi in bins:
                if unit == 1:
                    sel = [e for e in evs if lo <= e["L"] <= hi]
                else:
                    sel = [e for e in evs if lo * unit <= e["L"] < hi * unit]
                n = len(sel)
                if n == 0:
                    cells.append(f"{'-':>22}"); continue
                k = sum(e["outcome"] == "kept" for e in sel); w = sum(e["outcome"] == "switched" for e in sel)
                cells.append(f"{100*k/n:5.1f}/{100*w/n:4.1f}/{100*(n-k-w)/n:4.1f} ({n:4d})")
            P(f"{v:4} " + " ".join(cells))

P("\n== follow-up: mean fraction of the first 20 visible frames after reappearance on the own person (gaps >= 16, pre_on)")
for v, r in res.items():
    x = [e["follow_on"] for s in seqs for e in r[s][0] if e["L"] >= 16 and e["pre_on"]]
    P(f"{v:4} {np.nanmean(x) if x else float('nan'):.3f} (n={len(x)})")

P("\n== PRIMARY (paired: the same GT events in every variant): gaps >= 16 frames, switched+lost rate; diff vs reference")
P("   subsets: ref_pre_on = the reference was on the own person before the gap (spec primary); all = every event")
key = lambda e: (e["oid"], e["start"], e["L"])
ev = {v: {s: {key(e): e for e in res[v][s][0]} for s in seqs} for v in res}
for sub in ("ref_pre_on", "all"):
    def sel(s):
        return [k for k, e in ev[REF][s].items() if e["L"] >= 16 and (sub == "all" or e["pre_on"])]
    fa_s = np.array([sum(ev[REF][s][k]["outcome"] != "kept" for k in sel(s)) for s in seqs], float)
    n_s = np.array([len(sel(s)) for s in seqs], float)
    P(f"-- {sub}: {REF} fail {int(fa_s.sum())}/{int(n_s.sum())} = {100*fa_s.sum()/max(n_s.sum(),1):.1f}%")
    for v in res:
        if v == REF:
            continue
        fv_s = np.array([sum(ev[v][s][k]["outcome"] != "kept" for k in sel(s)) for s in seqs], float)
        rng = np.random.default_rng(SEED)
        idx = rng.integers(0, len(seqs), (B, len(seqs)))
        N = n_s[idx].sum(1)
        d = (fv_s[idx].sum(1) - fa_s[idx].sum(1)) / np.where(N > 0, N, np.nan)
        pt = (fv_s.sum() - fa_s.sum()) / max(n_s.sum(), 1)
        lo, hi = np.nanpercentile(d, 2.5), np.nanpercentile(d, 97.5)
        # transitions among the reference's failures / successes
        rescued = sum(ev[REF][s][k]["outcome"] != "kept" and ev[v][s][k]["outcome"] == "kept" for s in seqs for k in sel(s))
        broken = sum(ev[REF][s][k]["outcome"] == "kept" and ev[v][s][k]["outcome"] != "kept" for s in seqs for k in sel(s))
        ok = pt <= -0.10 and hi < 0 and rescued >= fa_s.sum() / 3
        P(f"   {v:4} fail {int(fv_s.sum())}/{int(n_s.sum())} = {100*fv_s.sum()/max(n_s.sum(),1):.1f}%  diff {100*pt:+.1f}pp "
          f"[{100*lo:+.1f}, {100*hi:+.1f}]  rescued {rescued}/{int(fa_s.sum())}, broken {broken}"
          f"{'  -> EFFECTIVE' if ok else '  -> not effective'} (criterion: <= -10pp, CI<0, rescued >= 1/3)" if sub == "ref_pre_on" else
          f"   {v:4} fail {int(fv_s.sum())}/{int(n_s.sum())} = {100*fv_s.sum()/max(n_s.sum(),1):.1f}%  diff {100*pt:+.1f}pp "
          f"[{100*lo:+.1f}, {100*hi:+.1f}]  rescued {rescued}, broken {broken}")
P("\n== AUROC (variant a): visible frames with a non-empty output; positive = on another person; low score = positive")
pos, neg = defaultdict(list), defaultdict(list)
da = load("a") if "a" in res else {}
for s in [x for x in seqs if x in da]:
    for oid, fr in da[s].items():
        for t, r in fr.items():
            if r["gt_state"] != "1" or r["empty"] == "1" or r["is_cond"] == "1":
                continue
            lab = f_(r["own_iou"]) < 0.5 and f_(r["other_iou"]) >= 0.5
            for k in ("pred_iou", "obj_score", "ptr_cos_cond"):
                x = f_(r[k])
                if np.isfinite(x):
                    (pos if lab else neg)[k].append(-x)
for k in ("pred_iou", "obj_score", "ptr_cos_cond"):
    P(f"{k:13} AUROC {auroc(np.array(pos[k]), np.array(neg[k])):.3f}  (pos {len(pos[k])}, neg {len(neg[k])})")

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
open(OUT, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
