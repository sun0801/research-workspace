"""Summary of the branch diagnosis at reappearance (branch_diag.py output; pointer-mamba spec 4th ed., 9., check 12).

Per split (tuning 20 events, fit 174 events = the training intervals; kept apart): events, events without t_v at r
(nothing read at r), check 12 (as_is == plain (1) to r+7; branches identical when r - f0 <= 15), and per branch
("as_is" = the state as it is, "rebuilt15" = s_{r-1} rebuilt from a zero state over r-15..r-1, at the one read of r):
mean J at r over the events with a visible GT at r (the immediate effect), "recovered" counts (mean J over the
visible frames of r..r+7 >= 0.5; the effect carried to later frames), and the events where the two branches
differ in "recovered". Descriptive only (no intervals).
With --mose-token DIR (the MOSE tuning evaluation of (1)): the plain (1) J of branch_diag at r..r+7 compared with
the evaluator's per-frame J of the same objects (the same path is expected to give the same values).

Usage: python bdiag_summary.py JSONL [JSONL ...] [--mose-token DIR] [--out JSON]
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np


def main():
    files = [a for a in sys.argv[1:] if a.endswith(".jsonl")]
    mose = sys.argv[sys.argv.index("--mose-token") + 1] if "--mose-token" in sys.argv else None
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    evs = [json.loads(l) for f in files for l in open(f) if l.strip()]
    summary = {}
    for split in ("tuning", "fit"):
        es = [e for e in evs if e["split"] == split]
        if not es:
            continue
        s = {"events": len(es), "no_t_v_at_r": sum(e["t_v_at_r"] is None for e in es),
             "within_15_of_first": sum(e["within_15_of_first"] for e in es),
             "check12_as_is_equals_plain_fail": sum(not e["check_as_is_equals_plain"] for e in es),
             "check12_within15_fail": sum(bool(e.get("check_within15_FAIL")) for e in es),
             "branches_identical": sum(e["branches_identical"] for e in es)}
        for b in ("as_is", "rebuilt15"):
            jr = [e[b]["J_r"] for e in es if e[b]["J_r"] is not None]
            s[b] = {"mean_J_r": float(np.mean(jr)) if jr else None, "n_J_r": len(jr),
                    "recovered": sum(e[b]["recovered"] for e in es), "read_at_r": sum(e[b]["read_at_r"] for e in es)}
        flip = Counter((e["as_is"]["recovered"], e["rebuilt15"]["recovered"]) for e in es)
        s["recovered_as_is_only"] = flip[(True, False)]
        s["recovered_rebuilt15_only"] = flip[(False, True)]
        dj = [e["as_is"]["J_r"] - e["rebuilt15"]["J_r"] for e in es
              if e["as_is"]["J_r"] is not None and e["rebuilt15"]["J_r"] is not None]
        s["J_r_as_is_minus_rebuilt15"] = {"mean": float(np.mean(dj)) if dj else None,
                                          "higher": sum(d > 0 for d in dj), "lower": sum(d < 0 for d in dj),
                                          "equal": sum(d == 0 for d in dj)}
        summary[split] = s
        print(f"== {split}: {json.dumps(s, ensure_ascii=False)}")
    if mose:
        objs = {(o["video"], o["object_id"]): {m["frame_id"]: m["J"] for m in o["frame_metrics"]}
                for o in map(json.loads, open(Path(mose) / "objects.jsonl"))}
        n = same = 0
        worst = 0.0
        for e in (x for x in evs if x["split"] == "tuning"):
            J = objs[(e["video"], e["obj"])]
            a = e["f0"] + e["r_rel"]
            for k, j in enumerate(e["as_is"]["J"]):
                if j is None:
                    continue
                n += 1
                same += J[a + k] == j
                worst = max(worst, abs(J[a + k] - j))
        summary["tuning_vs_evaluator"] = {"frames": n, "equal": same, "max_abs_diff": worst}
        print(f"== tuning (1) as_is vs the MOSE evaluation of (1): {same}/{n} frames equal, max |dJ| {worst:.3g}")
    if out:
        Path(out).write_text(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
