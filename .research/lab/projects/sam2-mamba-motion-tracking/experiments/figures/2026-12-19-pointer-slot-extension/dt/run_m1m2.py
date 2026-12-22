"""Wrapper for scripts/main_inference_mot.py (spec 2026-12-11-method1-plus-method2-small-eval-spec.md, 4th ed.).
Diagnostic only: the SAM2 repo is not edited. Same idea as fill_20261210/eval_thr_mot.py, plus:

1. object-score threshold THR (SAM2Base.min_obj_score_logits, overwritten before every _forward_sam_heads call),
   with the logit bins / call counts / attribute values of eval_thr_mot.py;
2. method-1 motion predictor in FP32: MambaStateful.forward (the `self.model(...)` of MambaStatefulMotionFilter in
   _rebuild_state_from_history / _advance_state) runs with autocast disabled; a forward hook counts the calls and
   the output dtypes (rows without the stateful motion predictor simply record 0 calls);
3. --zero-alphas (V3 only): after the trainer checkpoint is loaded, set the three level alphas of the temporal
   adapter to 0, check they are 0, and check on every stream_step (first appearance and propagation) that the 3
   levels keep dtype/shape, are finite and torch.equal to the input.

Usage (cwd = $W, PYTHONPATH=$W):
  python run_m1m2.py THR STATS_JSON [--zero-alphas] -- scripts/main_inference_mot.py <original args>
"""
import json
import os
import os.path as osp
import runpy
import sys
from collections import Counter

thr = float(sys.argv[1])
stats_path = osp.abspath(sys.argv[2])
rest = sys.argv[3:]
zero_alphas = False
if rest and rest[0] == "--zero-alphas":
    zero_alphas, rest = True, rest[1:]
assert rest and rest[0] == "--", "usage: run_m1m2.py THR STATS_JSON [--zero-alphas] -- <script> <args>"
script = rest[1]
sys.argv = [script] + rest[2:]
# mimic `python scripts/main_inference_mot.py`: the script's own directory is sys.path[0]
sys.path[0] = osp.dirname(osp.abspath(script))

import torch  # noqa: E402
from sam2.modeling import sam2_base  # noqa: E402
from sam2.utils import mamba_stateful_motion_filter as msmf  # noqa: E402

# ---- 1. object-score threshold (as eval_thr_mot.py) ----
orig_heads = sam2_base.SAM2Base._forward_sam_heads
bins = Counter()
attr_seen = Counter()
calls = Counter()


def patched_heads(self, *a, **k):
    self.min_obj_score_logits = thr
    attr_seen[repr(float(self.min_obj_score_logits))] += 1
    assert self.min_obj_score_logits == thr
    out = orig_heads(self, *a, **k)
    attr_seen[repr(float(self.min_obj_score_logits))] += 1
    assert self.min_obj_score_logits == thr
    calls["calls"] += 1
    calls[type(self).__name__] += 1
    for v in out[6].detach().float().flatten().cpu().tolist():
        if v <= -1:
            bins["le_-1"] += 1
        elif v <= 0:
            bins["-1_to_0"] += 1
        elif v <= 1:
            bins["0_to_1"] += 1
        else:
            bins["gt_1"] += 1
    return out


sam2_base.SAM2Base._forward_sam_heads = patched_heads

# ---- 2. motion predictor in FP32 ----
motion = Counter()
orig_motion_forward = msmf.MambaStateful.forward


def fp32_motion_forward(self, x, inference_params=None):
    with torch.autocast(device_type=x.device.type, enabled=False):
        out = orig_motion_forward(self, x, inference_params=inference_params)
    motion["calls"] += 1
    motion[f"out_{str(out.dtype).replace('torch.', '')}"] += 1
    motion[f"in_{str(x.dtype).replace('torch.', '')}"] += 1
    motion[f"autocast_outside_{torch.is_autocast_enabled(x.device.type)}"] += 1
    return out


msmf.MambaStateful.forward = fp32_motion_forward

# ---- 3. alphas = 0 (V3) ----
v3 = {"enabled": zero_alphas, "alphas_after": None, "checks": Counter(), "first_failure": None}
if zero_alphas:
    from training import mose_adapter_eval

    orig_load = mose_adapter_eval.load_trainer_checkpoint

    def load_and_zero(model, path, device):
        info = orig_load(model, path, device)
        ad = model.temporal_mamba_adapter
        with torch.no_grad():
            for p in ad.alphas.values():
                p.zero_()
        v3["alphas_after"] = {k: float(p.detach().float().cpu()) for k, p in ad.alphas.items()}
        assert set(v3["alphas_after"]) == {"64", "128", "256"} and all(v == 0.0 for v in v3["alphas_after"].values())
        orig_step = ad.stream_step
        seen = set()

        def checked_step(pix_feat, high_res_features, *, frame_idx, obj_id, corr_feat=None):
            ins = [pix_feat, high_res_features[0], high_res_features[1]]
            ins_copy = [t.clone() for t in ins]
            pf, hr = orig_step(pix_feat, high_res_features, frame_idx=frame_idx, obj_id=obj_id, corr_feat=corr_feat)
            outs = [pf, hr[0], hr[1]]
            phase = "first" if int(obj_id) not in seen else "prop"
            seen.add(int(obj_id))
            ok = all(o.dtype == i.dtype and o.shape == i.shape and bool(torch.isfinite(o).all()) and torch.equal(o, i)
                     for o, i in zip(outs, ins_copy))
            v3["checks"][f"{phase}_{'ok' if ok else 'FAIL'}"] += 1
            if not ok and v3["first_failure"] is None:
                v3["first_failure"] = {"frame_idx": int(frame_idx), "obj_id": int(obj_id), "phase": phase}
            return pf, hr

        ad.stream_step = checked_step
        return info

    mose_adapter_eval.load_trainer_checkpoint = load_and_zero


def dump():
    os.makedirs(osp.dirname(stats_path), exist_ok=True)
    try:
        from sam2 import _C
        import hashlib
        c_file = osp.realpath(_C.__file__)
        c_sha = hashlib.sha256(open(c_file, "rb").read()).hexdigest()
    except Exception as e:  # noqa: BLE001
        c_file, c_sha = f"ERROR {e!r}", None
    with open(stats_path, "w") as f:
        json.dump({"threshold": thr, "logit_bins": {k: bins.get(k, 0) for k in ("le_-1", "-1_to_0", "0_to_1", "gt_1")},
                   "logits_total": sum(bins.values()), "calls": dict(calls),
                   "attr_values_seen": dict(attr_seen), "motion_fp32": dict(motion),
                   "v3_zero_alphas": {**v3, "checks": dict(v3["checks"])},
                   "sam2_C_file": c_file, "sam2_C_sha256": c_sha, "argv": sys.argv}, f, indent=2)


try:
    runpy.run_path(script, run_name="__main__")
finally:
    dump()
