"""MOSE tuning: reappearance events rescued / broken by each row against P0 (pointer-mamba spec 4th ed., 9.).

Events: the 20 tuning events (16 videos) of ../2026-12-17-pointer-mamba-counts/mose_rows.jsonl (>= 16 empty GT
frames between two visible ones; r = first visible frame again). P0 = 12/09 P0-thr0 (same entry, threshold 0,
bf16; reuse checked on the first tuning video on 12/17).

From each evaluation directory (objects.jsonl, obj_scores.jsonl, predictions/<video>/obj_<id>/<frame>.png):
- recovered: mean J over the frames of r..r+7 (inside the video) with a visible GT >= 0.5 (12/16's definition);
- P0's class, fixed from P0 only (12/16's definitions): "persist" (r-15..r-1 all logit <= 0), "last_only"
  (logit(r-1) <= 0, fewer than 15), "tracked_other" / "tracked_none" (logit(r-1) > 0; some gap frame's prediction
  with IoU >= 0.5 with another GT object, or not).
Each row: rescued (P0 not recovered, the row recovered) and broken (P0 recovered, the row not) per P0 class.
Counts only (20 events): no intervals.

Usage: python mose_rescue.py P0=DIR ROW=DIR [ROW=DIR ...] [--out JSON]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROWS = HERE.parent / "2026-12-17-pointer-mamba-counts" / "mose_rows.jsonl"
ANN = Path("/mnt/HDD10TB-2/aburatani/dataset/MOSE-v1-data/MOSE_release/train/Annotations")


def load_dir(d):
    d = Path(d)
    objs = {(o["video"], o["object_id"]): o for o in map(json.loads, open(d / "objects.jsonl"))}
    scores = {(o["video"], o["object_id"]): o for o in map(json.loads, open(d / "obj_scores.jsonl"))}
    return d, objs, scores


def gt_frames(video):
    fs = sorted(p for p in (ANN / video).glob("*.png") if not p.name.startswith("."))
    return fs


def judge(d, objs, scores, e, gts, other_check):
    key = (e["video"], e["obj"])
    o, s = objs[key], scores[key]
    fids = s["frame_ids"]
    logit = dict(zip(fids, s["object_score_logits"]))
    J = {m["frame_id"]: m["J"] for m in o["frame_metrics"]}
    n = len(gts)
    r = e["a"]  # index in the annotation list == frame number (sequential, checked below)
    vis = []
    for i in range(r, min(r + 7, n - 1) + 1):
        a = np.asarray(Image.open(gts[i]))
        if (a == e["obj"]).any():
            vis.append(J[int(gts[i].stem)])
    rec = bool(vis) and float(np.mean(vis)) >= 0.5
    out = {"recovered": rec, "meanJ": float(np.mean(vis)) if vis else None}
    if other_check:
        n15 = sum(logit[int(gts[i].stem)] <= 0 for i in range(r - 15, r))
        lr1 = logit[int(gts[r - 1].stem)]
        other = False
        for i in range(e["gap_start"], r):
            pred = np.asarray(Image.open(d / "predictions" / e["video"] / f"obj_{e['obj']}" / f"{int(gts[i].stem):08d}.png")) > 0
            a = np.asarray(Image.open(gts[i]))
            for oid in np.unique(a):
                if oid in (0, e["obj"]):
                    continue
                g = a == oid
                inter, union = (pred & g).sum(), (pred | g).sum()
                if union and inter / union >= 0.5:
                    other = True
                    break
            if other:
                break
        cls = "persist" if n15 == 15 else "last_only" if lr1 <= 0 else ("tracked_other" if other else "tracked_none")
        out.update(n_noobj15=int(n15), logit_r_minus1=float(lr1), cls=cls)
    return out


def main():
    args = [a for a in sys.argv[1:] if "=" in a]
    out_json = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    dirs = dict(a.split("=", 1) for a in args)
    assert "P0" in dirs
    evs = [json.loads(l) for l in open(ROWS)]
    evs = [e for e in evs if e["split"] == "tuning" and e["kind"] == "reappear"]
    assert len(evs) == 20 and len({e["video"] for e in evs}) == 16, (len(evs), len({e['video'] for e in evs}))
    loaded = {k: load_dir(v) for k, v in dirs.items()}
    res = defaultdict(dict)
    for i, e in enumerate(evs):
        gts = gt_frames(e["video"])
        assert all(int(p.stem) == j + int(gts[0].stem) for j, p in enumerate(gts)), "frame numbers not sequential"
        assert int(gts[0].stem) == 0
        for name, (d, objs, scores) in loaded.items():
            res[i][name] = judge(d, objs, scores, e, gts, other_check=(name == "P0"))
    print(f"P0 classes: {dict(Counter(res[i]['P0']['cls'] for i in res))}; P0 recovered "
          f"{sum(res[i]['P0']['recovered'] for i in res)}/20")
    summary = {}
    for name in dirs:
        if name == "P0":
            continue
        tab = defaultdict(Counter)
        for i in res:
            c = res[i]["P0"]["cls"]
            p, q = res[i]["P0"]["recovered"], res[i][name]["recovered"]
            tab[c]["events"] += 1
            tab[c]["P0_recovered"] += p
            tab[c]["row_recovered"] += q
            tab[c]["rescued"] += (not p) and q
            tab[c]["broken"] += p and not q
        tot = sum(tab.values(), Counter())
        summary[name] = {"by_class": {k: dict(v) for k, v in tab.items()}, "total": dict(tot)}
        print(f"\n== {name}: recovered {tot['row_recovered']}/20 (P0 {tot['P0_recovered']}/20), rescued "
              f"{tot['rescued']}, broken {tot['broken']}")
        for c in ("persist", "last_only", "tracked_other", "tracked_none"):
            if c in tab:
                t = tab[c]
                print(f"  {c:14} events {t['events']:2d}  P0 rec {t['P0_recovered']:2d}  row rec "
                      f"{t['row_recovered']:2d}  rescued {t['rescued']:2d}  broken {t['broken']:2d}")
    if out_json:
        Path(out_json).write_text(json.dumps({"events": [{**evs[i], **res[i]} for i in res], "summary": summary},
                                             indent=1))


if __name__ == "__main__":
    main()
