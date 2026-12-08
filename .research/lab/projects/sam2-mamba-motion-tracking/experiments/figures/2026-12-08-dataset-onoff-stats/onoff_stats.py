"""Per-ID on/off statistics of MOT ground truth (DanceTrack, MOT17, MOT20, SportsMOT).

For every GT ID, each frame in the sequence is "on" (visible) or "off". Two levels:
  full : off = no box in that frame            (DanceTrack, SportsMOT: no visibility column)
         off = no box, or visibility == 0       (MOT17/MOT20: boxes are annotated through occlusion)
  half : off = full-off, or the box is >= 50% covered
         DanceTrack/SportsMOT: max_j area(g ∩ j) / area(g) >= 0.5 over the other GT boxes (proxy, no depth order)
         MOT17/MOT20: visibility < 0.5
The ID's span is [first on frame, last on frame]. Inside the span:
  on-run  = maximal run of on frames  (映り続ける長さ)
  off-gap = maximal run of off frames with on frames on both sides (= one disappear→reappear event)
  cycle   = frames between consecutive off-gap onsets of the same ID (one on/off period)
MOT17/MOT20: class == 1 (pedestrian) and consider flag == 1. MOT17 uses the FRCNN copy (GT is identical across detectors).
Gap "edge": the last on-box before or the first on-box after the gap is within 2% of the image border
(likely left/entered the view) vs "interior" (likely occlusion).
Confidence intervals: cluster bootstrap over sequences (5,000, seed 123).
Usage: python3 -I onoff_stats.py <out_dir>
"""
import configparser
import glob
import json
import os
import sys
from collections import defaultdict

import numpy as np

ROOT = "/mnt/HDD10TB-2/aburatani"
DATASETS = {
    "DanceTrack": [p for s in ("train1/train1", "train2/train2", "val/val")
                   for p in sorted(glob.glob(f"{ROOT}/dataset/DanceTrack/{s}/dancetrack*"))],
    "MOT17": sorted(glob.glob(f"{ROOT}/TrackEval/data/gt/mot_challenge/MOT17-train/MOT17-*-FRCNN")),
    "MOT20": sorted(glob.glob(f"{ROOT}/TrackEval/data/gt/mot_challenge/MOT20-train/MOT20-*")),
    "SportsMOT": sorted(glob.glob(f"{ROOT}/dataset/SportsMOT_annotations/*/v_*")),
}
HAS_VIS = {"MOT17", "MOT20"}
EDGE = 0.02  # a box within 2% of the image size from the border counts as touching it
FRAME_BINS = [(1, 2), (3, 6), (7, 15), (16, 40), (41, 10**9)]
SEC_BINS = [(0, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 1e9)]
B, SEED = 5000, 123


def seqinfo(d):
    c = configparser.ConfigParser()
    c.read(os.path.join(d, "seqinfo.ini"))
    s = c["Sequence"]
    return float(s["frameRate"]), int(s["seqLength"]), float(s["imWidth"]), float(s["imHeight"])


def ioa_max(boxes):
    if len(boxes) < 2:
        return np.zeros(len(boxes))
    x1, y1, w, h = boxes.T
    x2, y2 = x1 + w, y1 + h
    iw = np.clip(np.minimum(x2[:, None], x2[None]) - np.maximum(x1[:, None], x1[None]), 0, None)
    ih = np.clip(np.minimum(y2[:, None], y2[None]) - np.maximum(y1[:, None], y1[None]), 0, None)
    ioa = iw * ih / (w * h + 1e-9)[:, None]
    np.fill_diagonal(ioa, 0)
    return ioa.max(1)


def runs(on):
    """on: bool array over the ID's span (starts and ends with True). Returns on-run lengths, off-gap (start, len)."""
    d = np.diff(np.concatenate([[0], on.astype(int), [0]]))
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    on_len = e - s
    gaps = [(e[k], s[k + 1] - e[k]) for k in range(len(s) - 1)]
    return on_len, s, e, gaps


def analyse_seq(ds, d):
    fps, n, W, H = seqinfo(d)
    a = np.loadtxt(os.path.join(d, "gt", "gt.txt"), delimiter=",", ndmin=2)
    if ds in HAS_VIS:
        a = a[(a[:, 7] == 1) & (a[:, 6] == 1)]
    f = a[:, 0].astype(int)
    ids = a[:, 1].astype(int)
    if ds in HAS_VIS:
        full_on = a[:, 8] > 0
        half_on = a[:, 8] >= 0.5
    else:
        full_on = np.ones(len(a), bool)
        occ = np.zeros(len(a))
        for fr in np.unique(f):
            m = np.where(f == fr)[0]
            occ[m] = ioa_max(a[m, 2:6])
        half_on = occ < 0.5
    mx, my = EDGE * W, EDGE * H
    edge = (a[:, 2] <= mx) | (a[:, 3] <= my) | (a[:, 2] + a[:, 4] >= W - mx) | (a[:, 3] + a[:, 5] >= H - my)
    out = {}
    for lvl, onv in (("full", full_on), ("half", half_on)):
        recs = []
        for i in np.unique(ids):
            m = (ids == i) & onv
            if not m.any():
                continue
            fr, ix = np.unique(f[m], return_index=True)
            e_on = edge[np.where(m)[0][ix]]
            span = np.zeros(fr[-1] - fr[0] + 1, bool)
            span[fr - fr[0]] = True
            on_len, s, e, gaps = runs(span)
            first, last = fr[0], fr[-1]
            # an on-run is censored if it touches the first/last frame of the sequence
            cens = [(k == 0 and first == 1) or (k == len(on_len) - 1 and last == n) for k in range(len(on_len))]
            onsets = [g[0] for g in gaps]
            # a gap is "edge" if the last box before it or the first box after it touches the image border
            pos = {int(x): k for k, x in enumerate(fr - fr[0])}
            gap_edge = [bool(e_on[pos[g0 - 1]] or e_on[pos[g0 + gl]]) for g0, gl in gaps]
            recs.append(dict(
                span=int(len(span)), on=on_len.tolist(), on_cens=[bool(c) for c in cens],
                gaps=[int(g[1]) for g in gaps], gap_edge=gap_edge,
                cycles=np.diff(onsets).tolist(),
            ))
        out[lvl] = recs
    return dict(fps=fps, n=n, levels=out)


def q(x, ps=(0.5, 0.75, 0.9, 0.99)):
    x = np.asarray(x, float)
    return [float(np.quantile(x, p)) if len(x) else float("nan") for p in ps]


def boot(per_seq, pred):
    """Share (%) of items satisfying pred, with a cluster bootstrap over sequences. Returns (point, lo, hi)."""
    k = np.array([sum(bool(pred(x)) for x in s) for s in per_seq], float)
    n = np.array([len(s) for s in per_seq], float)
    if n.sum() == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(n), (B, len(n)))
    ks, ns = k[idx].sum(1), n[idx].sum(1)
    v = 100.0 * ks[ns > 0] / ns[ns > 0]
    return 100.0 * k.sum() / n.sum(), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def main():
    out_dir = sys.argv[1]
    allres = {}
    lines = []

    def P(x):
        lines.append(x)
        print(x, flush=True)
    for ds, dirs in DATASETS.items():
        if not dirs:
            P(f"\n######## {ds}: no sequences found, skipped")
            continue
        res = {os.path.basename(d): analyse_seq(ds, d) for d in dirs}
        allres[ds] = res
        fps_set = sorted({r["fps"] for r in res.values()})
        P(f"\n######## {ds}: {len(res)} seqs, fps {fps_set}, frames {sum(r['n'] for r in res.values())}")
        for lvl in ("full", "half"):
            P(f"\n=== {ds} / level={lvl}")
            seq_ids = [r["levels"][lvl] for r in res.values()]
            seq_fps = [r["fps"] for r in res.values()]
            ids = [x for s in seq_ids for x in s]
            gaps_f = [g for s in seq_ids for x in s for g in x["gaps"]]
            gaps_s = [g / fp for s, fp in zip(seq_ids, seq_fps) for x in s for g in x["gaps"]]
            on_f = [o for s in seq_ids for x in s for o, c in zip(x["on"], x["on_cens"])]
            on_s = [o / fp for s, fp in zip(seq_ids, seq_fps) for x in s for o in x["on"]]
            on_unc_s = [o / fp for s, fp in zip(seq_ids, seq_fps) for x in s
                        for o, c in zip(x["on"], x["on_cens"]) if not c]
            cyc_f = [c for s in seq_ids for x in s for c in x["cycles"]]
            n_gap_id = np.array([len(x["gaps"]) for x in ids])
            span_min = np.array([x["span"] for s, fp in zip(seq_ids, seq_fps) for x in s]) / \
                np.array([fp for s, fp in zip(seq_ids, seq_fps) for x in s]) / 60.0
            P(f"IDs {len(ids)}, ID span frames median {np.median([x['span'] for x in ids]):.0f}, "
              f"span/seq-length median {np.median([x['span'] / r['n'] for r in res.values() for x in r['levels'][lvl]]):.2f}")
            P(f"[off-gap] events {len(gaps_f)} | frames q50/75/90/99 {q(gaps_f)} | sec q50/75/90/99 "
              f"{[round(v, 2) for v in q(gaps_s)]}")
            P("  frame bins (share of events %): " + ", ".join(
                f"{lo}-{hi if hi < 10**9 else ''}: {100 * np.mean([(lo <= g <= hi) for g in gaps_f]):.1f}" for lo, hi in FRAME_BINS))
            P("  sec bins   (share of events %): " + ", ".join(
                f"{lo}-{hi if hi < 1e9 else ''}s: {100 * np.mean([(lo < g <= hi) if lo > 0 else (g <= hi) for g in gaps_s]):.1f}" for lo, hi in SEC_BINS))
            # per-seq payloads for bootstrap
            gaps_per_seq = [[g for x in s for g in x["gaps"]] for s in seq_ids]
            gaps_sec_per_seq = [[g / fp for x in s for g in x["gaps"]] for s, fp in zip(seq_ids, seq_fps)]
            for th in (7, 9, 16, 41):
                pt, lo, hi = boot(gaps_per_seq, lambda g, th=th: g >= th)
                P(f"  gaps >= {th:>2} frames: {pt:.1f}% [{lo:.1f}, {hi:.1f}]")
            for th in (1.0, 2.0):
                pt, lo, hi = boot(gaps_sec_per_seq, lambda g, th=th: g >= th)
                P(f"  gaps >= {th:.0f} s: {pt:.1f}% [{lo:.1f}, {hi:.1f}]")
            ge = [(g, e) for s in seq_ids for x in s for g, e in zip(x["gaps"], x["gap_edge"])]
            gi = [g for g, e in ge if not e]
            P(f"  edge gaps (box before/after touches border): {100 * np.mean([e for _, e in ge]):.1f}% | "
              f"interior gaps {len(gi)}: frames q50/90 {q(gi, (0.5, 0.9))}, >=16f {100 * np.mean(np.array(gi) >= 16) if gi else float('nan'):.1f}%, "
              f">=41f {100 * np.mean(np.array(gi) >= 41) if gi else float('nan'):.1f}% | "
              f"edge gaps >=16f {100 * np.mean([g >= 16 for g, e in ge if e]) if any(e for _, e in ge) else float('nan'):.1f}%")
            P(f"[on-run] runs {len(on_f)} | frames q50/75/90/99 {q(on_f)} | sec q50/75/90/99 {[round(v, 2) for v in q(on_s)]}"
              f" | uncensored sec q50/90 {[round(v, 2) for v in q(on_unc_s, (0.5, 0.9))]} | censored {100 * (1 - len(on_unc_s) / max(len(on_s), 1)):.1f}%")
            for th in (8, 16, 64, 200):
                P(f"  on-runs >= {th:>3} frames: {100 * np.mean(np.array(on_f) >= th):.1f}%  "
                  f"(share of on-frames in such runs: {100 * np.sum([o for o in on_f if o >= th]) / max(np.sum(on_f), 1):.1f}%)")
            P(f"[per-ID] off-gaps per ID: mean {n_gap_id.mean():.2f}, median {np.median(n_gap_id):.0f}, max {n_gap_id.max()} | "
              f"IDs with 0: {100 * np.mean(n_gap_id == 0):.1f}%, 1: {100 * np.mean(n_gap_id == 1):.1f}%, "
              f"2-4: {100 * np.mean((n_gap_id >= 2) & (n_gap_id <= 4)):.1f}%, >=5: {100 * np.mean(n_gap_id >= 5):.1f}%")
            P(f"  off-gaps per minute of ID span: median {np.median(n_gap_id / span_min):.2f}, mean {np.mean(n_gap_id / span_min):.2f}")
            ids_per_seq = [[(len(x["gaps"]), max(x["gaps"], default=0)) for x in s] for s in seq_ids]
            pt, lo, hi = boot(ids_per_seq, lambda t: t[1] >= 16)
            P(f"  IDs with at least one gap >= 16 frames: {pt:.1f}% [{lo:.1f}, {hi:.1f}]")
            pt, lo, hi = boot(ids_per_seq, lambda t: t[0] >= 2)
            P(f"  IDs with >= 2 off-gaps (on/off repeats): {pt:.1f}% [{lo:.1f}, {hi:.1f}]")
            P(f"[cycle] consecutive off-onset intervals {len(cyc_f)} | frames q50/75/90 {q(cyc_f, (0.5, 0.75, 0.9))} | "
              f"<= 8 frames: {100 * np.mean(np.array(cyc_f) <= 8) if cyc_f else float('nan'):.1f}% | "
              f"<= 16: {100 * np.mean(np.array(cyc_f) <= 16) if cyc_f else float('nan'):.1f}%")
            if ds == "SportsMOT":
                for sport in ("basketball", "football", "volleyball"):
                    names = set(open(f"{ROOT}/dataset/SportsMOT_annotations/splits_{sport}.txt").read().split())
                    sub = [r["levels"][lvl] for k, r in res.items() if k in names]
                    g = [g for s in sub for x in s for g in x["gaps"]]
                    P(f"  [{sport}] seqs {len(sub)}, gaps {len(g)}, >=16f {100 * np.mean(np.array(g) >= 16) if g else float('nan'):.1f}%, "
                      f">=41f {100 * np.mean(np.array(g) >= 41) if g else float('nan'):.1f}%, gaps/ID {len(g) / max(sum(len(s) for s in sub), 1):.2f}")
    txt = "\n".join(lines)
    open(os.path.join(out_dir, "onoff_stats_out.txt"), "w").write(txt + "\n")
    json.dump(allres, open(os.path.join(out_dir, "onoff_records.json"), "w"))


if __name__ == "__main__":
    main()
