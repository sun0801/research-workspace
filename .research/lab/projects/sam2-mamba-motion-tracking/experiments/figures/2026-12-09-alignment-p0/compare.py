"""Spec 2026-11-17 (12/09 revision) 7.3-7.5: J&F and R of the models and their paired differences.

J&F: per object -> per video (mean over its objects) -> mean over videos (``videos.json`` of each evaluation).
R(X) = J&F(X, state carried) - J&F(X-reset1), per video. Differences are paired by video; 95% intervals are a
paired bootstrap over videos (10,000 resamples, seed 123). Wording (7.5): lower > 0 "上がった" / upper < 0
"下がった" / otherwise "判定できなかった"; single R: "正" / "負" / "判定できなかった".

Usage: python compare.py MODELS_JSON [--out result.json]
MODELS_JSON maps a model name to {"carry": EVAL_DIR, "reset1": EVAL_DIR or null}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

B, SEED = 10_000, 123

# 7.4 comparisons (A - B). "R" compares R; "carry" / "reset1" compare those J&F only.
COMPARISONS = [
    ("1", "carry", "LJ", "BS"),
    ("2", "carry", "BS", "NONE"), ("2", "carry", "LJ", "NONE"),
    ("3", "carry", "NONE", "P0"), ("3", "carry", "BS", "P0"), ("3", "carry", "LJ", "P0"), ("3", "carry", "AB", "P0"),
    ("4", "R", "LJ", "BS"), ("4", "carry", "LJ", "BS"), ("4", "reset1", "LJ", "BS"),
    ("5", "carry", "BS", "AB"), ("5", "R", "BS", "AB"), ("5", "reset1", "BS", "AB"),
    ("5", "carry", "LJ", "AB"), ("5", "R", "LJ", "AB"), ("5", "reset1", "LJ", "AB"),
    ("6", "carry", "AB", "NONE"), ("6", "R", "AB", "NONE"), ("6", "reset1", "AB", "NONE"),
    # 7.5: R differences are read with the carry-vs-carry and reset1-vs-reset1 differences (comparisons 5, 6 too)
]


def per_video(eval_dir: str) -> dict[str, float]:
    rows = json.loads((Path(eval_dir) / "videos.json").read_text())
    return {r["video"]: r["J&F"] for r in rows if r["J&F"] is not None}


def interval(values: np.ndarray) -> dict:
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(values), size=(B, len(values)))
    boots = values[idx].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"mean": float(values.mean()), "lo": float(lo), "hi": float(hi), "videos": int(len(values))}


def word(ci: dict, single: bool = False) -> str:
    if ci["lo"] > 0:
        return "正" if single else "上がった"
    if ci["hi"] < 0:
        return "負" if single else "下がった"
    return "判定できなかった"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("models", type=Path)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()
    spec = json.loads(args.models.read_text())
    data = {m: {k: per_video(d) for k, d in v.items() if d} for m, v in spec.items()}
    videos = None
    for m, d in data.items():
        for k, pv in d.items():
            videos = set(pv) if videos is None else videos
            if set(pv) != videos:
                raise RuntimeError(f"{m}/{k}: video set differs")
    videos = sorted(videos)

    def vec(m, kind):
        d = data[m]
        if kind == "R":
            return np.array([d["carry"][v] - d["reset1"][v] for v in videos])
        return np.array([d[kind][v] for v in videos])

    out = {"videos": len(videos), "bootstrap": {"resamples": B, "seed": SEED}, "models": {}, "comparisons": []}
    for m, d in data.items():
        row = {k: float(np.mean(list(pv.values()))) for k, pv in d.items()}
        if "reset1" in d:
            ci = interval(vec(m, "R"))
            row["R"] = {**ci, "word": word(ci, single=True)}
        out["models"][m] = row
    for no, kind, a, b in COMPARISONS:
        if a not in data or b not in data or (kind in ("R", "reset1") and ("reset1" not in data[a] or "reset1" not in data[b])):
            continue
        ci = interval(vec(a, kind) - vec(b, kind))
        out["comparisons"].append({"no": no, "metric": kind, "a": a, "b": b, **ci, "word": word(ci)})
    text = json.dumps(out, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
