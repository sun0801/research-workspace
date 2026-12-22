"""Unit checks 2 and 3 of the pointer-slot spec (2026-12-19), on the MOSE evaluator path (one prompt tracked forward;
the pointer gathering is SAM2Base._prepare_memory_conditioned_features, the same function as the DanceTrack predictor).

check 2 (pointers read): with model.mem_debug, on fac3378e/1 (cut to 140 frames) for (N, M) in (16, -), (64, 16),
  (64, -), (128, 16), (128, -): at idx = t - f0 in 1, 16, 17, 64, 128 the source frames read must be the prompt frame
  (cond, distance idx) plus the non-conditioning frames idx-1 ... idx-min(idx-1, N-1) (distance 1 ...), the pointer
  tokens 4 x that count, and the denominator min(T, M) - 1 (M given) or min(T, N) - 1 (M omitted).
  Denominators also on a 36-frame (16 < T < 64) and a 10-frame (T <= 16) trajectory, and a 1-frame input must not
  reach the pointer path (no mem_debug row, no error).
check 3 (temporal position): the same distances (cond 200, then 1 ... N-1) through the model's own steps:
  before the projection, obj_pos / t_diff_max and the sine embedding of the prompt + t_diff 1..15 rows of N=64, M=16
  must be bit-identical to N=16; after obj_ptr_tpos_proj, the max difference of those rows in fp32 (autocast off,
  tolerance 1e-5) and in bf16 autocast (recorded only).

Usage (cwd = worktree, PYTHONPATH = worktree, CUDA_VISIBLE_DEVICES = one GPU):
  python unit_ptr_check.py OUT_JSON
"""
import dataclasses
import json
import sys
from pathlib import Path

import torch

from sam2.modeling.sam2_utils import get_1d_sine_pe
from training.eval_mose_fulltrack import evaluate_track
from training.mose_adapter_train import load_index
from training.mose_fulltrack import DEFAULT_DATA_ROOT, build_model

M = Path("/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2")
IDX = M / "runs/mose_temporal_mamba_20260930/tuning_trajectories.json"
out_path = Path(sys.argv[1])
dev = torch.device("cuda:0")
model, _ = build_model(M / "checkpoints/sam2.1_hiera_small.pt", 1024, dev, with_adapter=False)
model.min_obj_score_logits = 0.0
model.eval()
trs = load_index(IDX, DEFAULT_DATA_ROOT)
seed_of = {(t.video, t.object_id): 1000003 + i for i, t in enumerate(trs)}
by = {(t.video, t.object_id): t for t in trs}
result = {"check2": [], "check2_denominators": [], "check3": {}, "fail": []}


def cut(tr, n):
    return dataclasses.replace(tr, frame_ids=tr.frame_ids[:n], image_paths=tr.image_paths[:n], mask_paths=tr.mask_paths[:n])


def run(tr, n_ptr, m):
    model.max_obj_ptrs_in_encoder = n_ptr
    model.obj_ptr_tpos_max_frames = m
    model.mem_debug = []
    evaluate_track(model, tr, 1024, dev, "unit", seed_of[(tr.video, tr.object_id)])
    rows = {r["frame_idx"]: r for r in model.mem_debug}
    model.mem_debug = None
    return rows


# ---- check 2 ----
long_tr = cut(by[("fac3378e", 1)], 140)
for n_ptr, m in ((16, None), (64, 16), (64, None), (128, 16), (128, None)):
    rows = run(long_tr, n_ptr, m)
    T = long_tr.length
    for idx in (1, 16, 17, 64, 128):
        r = rows[idx]
        got = [(p["t"], p["pos"], p["kind"]) for p in r["obj_ptrs"]]
        k = min(idx - 1, n_ptr - 1)
        want = [(0, idx, "cond")] + [(idx - d, d, "non_cond") for d in range(1, k + 1)]
        den = (min(T, m) if m is not None else min(T, n_ptr)) - 1
        ok = got == want and r["num_obj_ptr_tokens"] == 4 * len(want) and r["obj_ptr_t_diff_max"] == den
        row = {"N": n_ptr, "M": m, "T": T, "idx": idx, "pointers": len(got), "non_cond": k,
               "oldest_non_cond_distance": got[-1][1] if k else None, "tokens": r["num_obj_ptr_tokens"],
               "t_diff_max": r["obj_ptr_t_diff_max"], "want_t_diff_max": den, "ok": ok}
        result["check2"].append(row)
        print(json.dumps(row), flush=True)
        if not ok:
            result["fail"].append(f"check2 N={n_ptr} M={m} idx={idx}: got {got[:3]}... want {want[:3]}...")

for key, n_ptr, m in ((("03c21af7", 1), 64, None), (("03c21af7", 1), 64, 16), (("b8e1ec26", 1), 64, None),
                      (("b8e1ec26", 1), 64, 16), (("b8e1ec26", 1), 16, None)):
    tr = by[key]
    rows = run(tr, n_ptr, m)
    dens = sorted({r["obj_ptr_t_diff_max"] for r in rows.values()})
    want = (min(tr.length, m) if m is not None else min(tr.length, n_ptr)) - 1
    row = {"traj": f"{key[0]}/{key[1]}", "T": tr.length, "N": n_ptr, "M": m, "t_diff_max_seen": dens,
           "want": want, "ok": dens == [want]}
    result["check2_denominators"].append(row)
    print(json.dumps(row), flush=True)
    if not row["ok"]:
        result["fail"].append(f"denominator {row}")
one = cut(by[("fac3378e", 1)], 1)
try:
    rows = run(one, 64, None)
    result["check2_T1"] = {"mem_debug_rows": len(rows), "ok": len(rows) == 0}
except Exception as e:  # noqa: BLE001
    result["check2_T1"] = {"error": f"{type(e).__name__}: {e}", "ok": False}
print(json.dumps(result["check2_T1"]), flush=True)
if not result["check2_T1"]["ok"]:
    result["fail"].append("T=1")

# ---- check 3 ----
tpos_dim = model.hidden_dim if model.proj_tpos_enc_in_obj_ptrs else model.mem_dim


def emb(n_ptr, den):
    pos = torch.tensor([200] + list(range(1, n_ptr)), device=dev)
    norm = pos / den
    sine = get_1d_sine_pe(norm, dim=tpos_dim)
    with torch.inference_mode():
        with torch.autocast("cuda", enabled=False):
            p32 = model.obj_ptr_tpos_proj(sine)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            pbf = model.obj_ptr_tpos_proj(sine)
    return norm, sine, p32, pbf


n16 = emb(16, 15)
for n_ptr in (32, 64, 128):
    nb = emb(n_ptr, 15)
    c = {"normalized_bit_equal": bool(torch.equal(n16[0], nb[0][:16])),
         "sine_bit_equal": bool(torch.equal(n16[1], nb[1][:16])),
         "proj_fp32_max_abs_diff": float((n16[2] - nb[2][:16]).abs().max()),
         "proj_bf16_max_abs_diff": float((n16[3].float() - nb[3][:16].float()).abs().max()),
         "proj_bf16_dtype": str(nb[3].dtype)}
    c["ok"] = c["normalized_bit_equal"] and c["sine_bit_equal"] and c["proj_fp32_max_abs_diff"] <= 1e-5
    result["check3"][f"N{n_ptr}_M16_vs_N16"] = c
    print(n_ptr, json.dumps(c), flush=True)
    if not c["ok"]:
        result["fail"].append(f"check3 N={n_ptr}")
result["ok"] = not result["fail"]
out_path.write_text(json.dumps(result, indent=1))
print("ALL OK" if result["ok"] else f"FAIL {result['fail']}")
