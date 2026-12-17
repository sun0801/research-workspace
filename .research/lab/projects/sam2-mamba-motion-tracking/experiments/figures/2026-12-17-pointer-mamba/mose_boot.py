"""MOSE tuning (125 videos / 313 objects) J&F of the pointer-mamba rows and their paired differences (spec 4th ed., 9.).

J&F: per object -> per video (mean over its objects, ``videos.json``) -> mean over videos (as 12/16's compare_2x2.py).
Differences in pp, paired by video, 95% interval of a paired bootstrap over videos (10,000 resamples, seed 123, the
same resamples for every difference). Before that: the same 125 videos / 313 objects in every row, and the provenance
of each row (evaluator, index, base, threshold, GPU, checkpoint, history condition).
P0 = 12/09 P0-thr0 (reused; checked on 12/17). Comparisons (spec, judgment criteria): 4 (token - P0, resid_all - P0,
descriptive with an interval), and for reference token - token_hist15, token - lastvis, last1 - P0, lastvis - P0,
token - resid_all. Pairs whose rows are not given are skipped.

Usage: python mose_boot.py P0=DIR ROW=DIR [ROW=DIR ...] [--out JSON]
"""
import json
import sys
from pathlib import Path

import numpy as np

B, SEED = 10_000, 123
PAIRS = [("4", "token", "P0"), ("4", "resid_all", "P0"), ("ref (H2)", "token", "token_hist15"),
         ("ref (H2)", "token", "lastvis"), ("ref (H3)", "last1", "P0"), ("ref", "lastvis", "P0"),
         ("ref", "token_hist15", "P0"), ("ref", "token", "resid_all")]


def per_video(d):
    return {r["video"]: r["J&F"] for r in json.loads((Path(d) / "videos.json").read_text()) if r["J&F"] is not None}


def objects(d):
    return [(r["video"], r["object_id"]) for r in map(json.loads, (Path(d) / "objects.jsonl").read_text().splitlines())]


def provenance(d):
    s = json.loads((Path(d) / "summary.json").read_text())
    a = s.get("adapter") or {}
    keep = ("eval_script_sha256", "evaluator_sha256", "trajectory_index_sha256", "base_checkpoint_sha256", "base_kind",
            "min_obj_score_logits", "min_obj_score_logits_source", "device_name", "videos_evaluated",
            "objects_evaluated", "video_mean_J&F", "elapsed_seconds", "seconds_per_frame")
    return {k: s.get(k) for k in keep} | {k: a.get(k) for k in ("ptr_mamba_mode", "ptr_trained_mode", "ptr_history",
                                                                "trainer_checkpoint_sha256")}


def interval(v):
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(v), size=(B, len(v)))
    lo, hi = np.percentile(v[idx].mean(axis=1), [2.5, 97.5])
    return {"mean_pp": float(v.mean()) * 100, "lo_pp": float(lo) * 100, "hi_pp": float(hi) * 100,
            "videos": int(len(v)), "up": int((v > 0).sum()), "down": int((v < 0).sum())}


def main():
    dirs = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    assert "P0" in dirs
    obj0 = objects(dirs["P0"])
    assert len(obj0) == 313 and len({v for v, _ in obj0}) == 125, (len(obj0),)
    pv, prov = {}, {}
    for k, d in dirs.items():
        assert objects(d) == obj0, f"{k}: objects differ from P0"
        pv[k] = per_video(d)
        assert set(pv[k]) == set(pv["P0"]) and len(pv[k]) == 125, k
        prov[k] = provenance(d)
        assert prov[k]["min_obj_score_logits"] == 0.0, (k, prov[k]["min_obj_score_logits"])
    vids = sorted(pv["P0"])
    print("== provenance")
    for k in dirs:
        p = prov[k]
        print(f"{k:13} J&F {100 * np.mean([pv[k][v] for v in vids]):7.4f} (summary {100 * p['video_mean_J&F']:.4f}) | "
              f"{p['device_name']} | thr {p['min_obj_score_logits']} | mode {p['ptr_mamba_mode']} trained "
              f"{p['ptr_trained_mode']} history {p['ptr_history']} | ckpt {str(p['trainer_checkpoint_sha256'])[:12]} | "
              f"eval {str(p['eval_script_sha256'])[:12]} | {p['seconds_per_frame']:.3f} s/frame")
    res = []
    print("\n== paired differences (pp, mean over 125 videos; paired bootstrap over videos 10,000, seed 123)")
    for no, a, b in PAIRS:
        if a not in pv or b not in pv:
            continue
        v = np.array([pv[a][x] - pv[b][x] for x in vids])
        ci = interval(v)
        res.append({"no": no, "a": a, "b": b, **ci})
        print(f"{no:9} {a:>13} - {b:<13} {ci['mean_pp']:+6.2f} [{ci['lo_pp']:+6.2f}, {ci['hi_pp']:+6.2f}] "
              f"{'includes 0' if ci['lo_pp'] <= 0 <= ci['hi_pp'] else 'excludes 0'}  up {ci['up']}/125 down "
              f"{ci['down']}/125")
    if out:
        Path(out).write_text(json.dumps({"provenance": prov, "differences": res,
                                         "per_video": {k: pv[k] for k in dirs}}, indent=1))


if __name__ == "__main__":
    main()
