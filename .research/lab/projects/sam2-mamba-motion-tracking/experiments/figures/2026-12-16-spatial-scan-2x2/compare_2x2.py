"""Spec 2026-12-16-spatial-scan-2x2-spec.md, 8: J&F, R and the paired differences of the 2x2.

Models (MODELS_JSON maps a name to {"carry": EVAL_DIR, "reset1": EVAL_DIR or null}):
  P0 (12/09 P0-thr0), NONE (12/09 NONE10 / NONE10-reset1), SCAN (1), V3SCAN (2).
J&F: per object -> per video (mean over its objects, ``videos.json``) -> mean over videos. R = carry - reset1 per
video. All differences in pp, paired by video, 95% interval of a paired bootstrap over videos (10,000 resamples,
seed 123, the same resamples for every difference: a fresh generator with the same seed and shape each time).
Before that: the 125 videos / 313 objects (``objects.jsonl``) are the same in every evaluation, and the provenance
of each evaluation (evaluator, index, base, threshold, GPU, evaluation-entry SHA-256) is listed.

Wording (spec, judgment criteria): only comparison 1 (H1) is confirmatory ("上がった" if lower > 0, "下がった" if
upper < 0, else "判定できなかった"); 2-4 are secondary / exploratory estimates (interval only, not corrected for
multiplicity); "ref" is descriptive.

Usage: python compare_2x2.py MODELS_JSON [--out result.json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

B, SEED = 10_000, 123

# (no, role, metric, terms): the difference is sum(coef * metric(model)); metric carry / reset1 / R
COMPARISONS = [
    ("1 (H1)", "confirmatory", "carry", {"V3SCAN": 1, "NONE": -1}),
    ("2 (H2)", "secondary", "R", {"V3SCAN": 1, "NONE": -1}),
    ("2 (H2) carry", "secondary", "carry", {"V3SCAN": 1, "NONE": -1}),
    ("2 (H2) reset1", "secondary", "reset1", {"V3SCAN": 1, "NONE": -1}),
    ("3 (H3)", "secondary", "carry", {"SCAN": 1, "P0": -1}),
    ("4 interaction", "exploratory", "carry", {"V3SCAN": 1, "NONE": -1, "SCAN": -1, "P0": 1}),
    ("ref", "descriptive", "carry", {"V3SCAN": 1, "SCAN": -1}),
    # for reference: each model against P0
    ("ref", "descriptive", "carry", {"NONE": 1, "P0": -1}),
    ("ref", "descriptive", "carry", {"V3SCAN": 1, "P0": -1}),
]


def per_video(eval_dir: str) -> dict[str, float]:
    rows = json.loads((Path(eval_dir) / "videos.json").read_text())
    return {r["video"]: r["J&F"] for r in rows if r["J&F"] is not None}


def objects(eval_dir: str) -> list[tuple[str, int]]:
    return [(r["video"], r["object_id"]) for r in map(json.loads, (Path(eval_dir) / "objects.jsonl").read_text().splitlines())]


def provenance(eval_dir: str) -> dict:
    s = json.loads((Path(eval_dir) / "summary.json").read_text())
    return {k: s.get(k) for k in ("eval_script_sha256", "evaluator_sha256", "trajectory_index_sha256",
                                  "base_checkpoint_sha256", "base_kind", "min_obj_score_logits",
                                  "min_obj_score_logits_source", "device_name", "videos_evaluated",
                                  "objects_evaluated", "video_mean_J&F", "elapsed_seconds", "seconds_per_frame")} | {
        "adapter_type": (s.get("adapter") or {}).get("adapter_type"),
        "reset_every_frame": (s.get("adapter") or {}).get("reset_every_frame"),
        "trainer_checkpoint_sha256": (s.get("adapter") or {}).get("trainer_checkpoint_sha256")}


def interval(values: np.ndarray) -> dict:
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(values), size=(B, len(values)))
    boots = values[idx].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"mean_pp": float(values.mean()) * 100, "lo_pp": float(lo) * 100, "hi_pp": float(hi) * 100,
            "videos": int(len(values)), "up": int((values > 0).sum()), "down": int((values < 0).sum())}


def word(ci: dict) -> str:
    if ci["lo_pp"] > 0:
        return "上がった"
    if ci["hi_pp"] < 0:
        return "下がった"
    return "判定できなかった"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("models", type=Path)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()
    spec = json.loads(args.models.read_text())
    dirs = {(m, k): d for m, v in spec.items() for k, d in v.items() if d}
    # same 125 videos / 313 objects everywhere
    obj = {key: objects(d) for key, d in dirs.items()}
    ref_key = next(iter(obj))
    ref = obj[ref_key]
    same_objects = all(o == ref for o in obj.values())
    if not same_objects:
        raise RuntimeError("object lists differ: " + str({f"{m}/{k}": len(o) for (m, k), o in obj.items()}))
    data = {m: {k: per_video(d) for k, d in v.items() if d} for m, v in spec.items()}
    videos = sorted(next(iter(data.values()))["carry"])
    for m, d in data.items():
        for k, pv in d.items():
            if sorted(pv) != videos:
                raise RuntimeError(f"{m}/{k}: video set differs")

    def vec(m, metric):
        d = data[m]
        if metric == "R":
            return np.array([d["carry"][v] - d["reset1"][v] for v in videos])
        return np.array([d[metric][v] for v in videos])

    out = {"videos": len(videos), "objects": len(ref), "same_objects_in_every_evaluation": same_objects,
           "bootstrap": {"resamples": B, "seed": SEED},
           "provenance": {f"{m}/{k}": provenance(d) for (m, k), d in dirs.items()}, "models": {}, "comparisons": []}
    for m, d in data.items():
        row = {k: float(np.mean(list(pv.values()))) * 100 for k, pv in d.items()}
        if "reset1" in d:
            row["R"] = interval(vec(m, "R"))
        out["models"][m] = row
    for no, role, metric, terms in COMPARISONS:
        if any(m not in data or (metric in ("R", "reset1") and "reset1" not in data[m]) for m in terms):
            continue
        diff = sum(c * vec(m, metric) for m, c in terms.items())
        ci = interval(diff)
        out["comparisons"].append({"no": no, "role": role, "metric": metric,
                                   "terms": " ".join(f"{'+' if c > 0 else '-'}{m}" for m, c in terms.items()),
                                   **ci, "word": word(ci) if role == "confirmatory" else None})
    text = json.dumps(out, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
