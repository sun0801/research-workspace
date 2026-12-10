"""Run scripts/main_inference_mot.py with a given object-score threshold (SAM2Base.min_obj_score_logits)
and count the object-score logits returned by _forward_sam_heads. Diagnostic only: the repo is not edited.
Same idea as $M/runs/2026-11-24-objscore-threshold/eval_thr.py (MOSE), here for DanceTrack (H1 check, 12/2).

The comparison is sam2/modeling/sam2_base.py:499  `object_score_logits > self.min_obj_score_logits`, so logits
in (-1, 0] are the ones whose decision differs between -1 (repo default) and 0 (official SAM2).

Usage (cwd = $W, PYTHONPATH=$W):
  python eval_thr_mot.py THR STATS_JSON -- scripts/main_inference_mot.py <original args>
STATS_JSON gets the threshold, the logit bins (<=-1, (-1,0], (0,1], >1), the number of patched calls and the
attribute values seen right before and after the original call (they must all equal THR).
"""
import json
import os
import os.path as osp
import runpy
import sys
from collections import Counter

thr = float(sys.argv[1])
stats_path = osp.abspath(sys.argv[2])
assert sys.argv[3] == "--", "usage: eval_thr_mot.py THR STATS_JSON -- <script> <args>"
script = sys.argv[4]
sys.argv = [script] + sys.argv[5:]
# mimic `python scripts/main_inference_mot.py`: the script's own directory is sys.path[0]
sys.path[0] = osp.dirname(osp.abspath(script))

from sam2.modeling import sam2_base  # noqa: E402

orig = sam2_base.SAM2Base._forward_sam_heads
bins = Counter()
attr_seen = Counter()
calls = Counter()


def patched(self, *a, **k):
    self.min_obj_score_logits = thr
    attr_seen[repr(float(self.min_obj_score_logits))] += 1
    assert self.min_obj_score_logits == thr
    out = orig(self, *a, **k)
    # the attribute must still be thr after the call (nothing inside resets it)
    attr_seen[repr(float(self.min_obj_score_logits))] += 1
    assert self.min_obj_score_logits == thr
    calls["calls"] += 1
    calls[type(self).__name__] += 1
    s = out[6].detach().float().flatten().cpu()
    for v in s.tolist():
        if v <= -1:
            bins["le_-1"] += 1
        elif v <= 0:
            bins["-1_to_0"] += 1
        elif v <= 1:
            bins["0_to_1"] += 1
        else:
            bins["gt_1"] += 1
    return out


sam2_base.SAM2Base._forward_sam_heads = patched


def dump():
    os.makedirs(osp.dirname(stats_path), exist_ok=True)
    with open(stats_path, "w") as f:
        json.dump({"threshold": thr, "logit_bins": {k: bins.get(k, 0) for k in ("le_-1", "-1_to_0", "0_to_1", "gt_1")},
                   "logits_total": sum(bins.values()), "calls": dict(calls),
                   "attr_values_seen": dict(attr_seen), "argv": sys.argv}, f, indent=2)


try:
    runpy.run_path(script, run_name="__main__")
finally:
    dump()
