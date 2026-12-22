"""Completion check of one DanceTrack job of the pointer-slot spec (2026-12-19), copied from
figures/2026-12-17-pointer-mamba/dt_p0/check_job.py (row P-SAM2 only) with the stats path as an argument and the
pointer-slot line checked. Same criteria as 12/17: exit code, "finished iterator normally", post-processing not
skipped, mode/config/samurai lines, threshold 0 with every call seen (attr_values_seen), sam2._C recorded, candidate
CSV covering every (frame, id) from each ID's first GT frame, MOT .txt well formed.

Usage: python check_job.py SEQ OUT_DIR STATS_JSON JOB_LOG EXIT_CODE PTRS TPOS
  PTRS: the max_obj_ptrs_in_encoder in effect (16 for P0); TPOS: obj_ptr_tpos_max_frames in effect ("none" or M)
Prints "complete ptrs=N tpos=M" (exit 0) or "INCOMPLETE: <reasons>" (exit 1).
"""
import csv
import json
import os
import sys

SEQ, OUT, STATS, LOG, RC, PTRS, TPOS = sys.argv[1:8]
GT = f"/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val/{SEQ}"
cfg = "configs/sam2.1/sam2.1_hiera_s.yaml"
bad = []
n_frames = len(os.listdir(f"{GT}/img1"))
first = {}
for line in open(f"{GT}/gt/gt.txt"):
    v = line.split(",")
    fr, tid = int(float(v[0])), int(float(v[1]))
    first[tid] = min(fr, first.get(tid, fr))
expected = {(fr, tid) for tid, f in first.items() for fr in range(f, n_frames + 1)}
n_exp = len(expected)

if RC != "0":
    bad.append(f"exit {RC}")
log = open(LOG, errors="replace").read() if os.path.exists(LOG) else ""
for need in ("[INFO] finished iterator normally", f"[INFO] mode=sam2, config={cfg},",
             "[INFO] predictor.samurai_mode=False", "SAMURAI mode: False, motion_model_type: kalman"):
    if need not in log:
        bad.append(f"no '{need}'")
if "Skipping the post-processing" in log:
    bad.append("post-processing skipped")
ptr_lines = [ln for ln in log.splitlines() if ln.startswith("[INFO] pointer slots: ")]
try:
    p = json.loads(ptr_lines[-1][len("[INFO] pointer slots: "):])
    want = {"max_obj_ptrs_in_encoder": int(PTRS), "obj_ptr_tpos_max_frames": None if TPOS == "none" else int(TPOS),
            "use_obj_ptrs_in_encoder": True, "add_tpos_enc_to_obj_ptrs": True, "samurai_mode": False}
    for k, v in want.items():
        if p.get(k) != v:
            bad.append(f"pointer slots {k}={p.get(k)!r} (want {v!r})")
    if len(ptr_lines) != 1:
        bad.append(f"{len(ptr_lines)} pointer-slot lines")
except Exception as e:  # noqa: BLE001
    bad.append(f"pointer-slot line {type(e).__name__}: {e}")

try:
    s = json.load(open(STATS))
    if s["threshold"] != 0.0:
        bad.append(f"threshold {s['threshold']}")
    if not (s["calls"].get("calls") == s["logits_total"] == n_exp):
        bad.append(f"calls {s['calls'].get('calls')} logits {s['logits_total']} expected {n_exp}")
    if s["attr_values_seen"] != {"0.0": 2 * n_exp}:
        bad.append(f"attr_values_seen {s['attr_values_seen']}")
    if s.get("motion_fp32", {}).get("calls"):
        bad.append(f"motion calls {s['motion_fp32']}")
    if not str(s.get("sam2_C_file", "")).endswith(".so") or not s.get("sam2_C_sha256"):
        bad.append("sam2._C not recorded")
    if s.get("v3_zero_alphas", {}).get("enabled"):
        bad.append("zero-alphas on")
except Exception as e:  # noqa: BLE001
    bad.append(f"stats {type(e).__name__}: {e}")

try:
    rows = list(csv.DictReader(open(f"{OUT}/{SEQ}_candidate_debug.csv")))
    got = [(int(r["frame"]), int(r["obj_id"])) for r in rows]
    if len(got) != len(set(got)) or set(got) != expected:
        bad.append(f"candidate CSV (frame,id): {len(got)} rows, {len(set(got) ^ expected)} differ from expected {n_exp}")
    if {r["motion_model_type"] for r in rows} != {"kalman"}:
        bad.append(f"CSV motion_model_type {set(r['motion_model_type'] for r in rows)}")
except Exception as e:  # noqa: BLE001
    bad.append(f"candidate CSV {type(e).__name__}: {e}")

try:
    lines = open(f"{OUT}/{SEQ}.txt").read().splitlines()
    for ln in lines:
        v = ln.split(",")
        assert len(v) == 10 and 1 <= int(v[0]) <= n_frames and int(v[1]) in first and int(v[4]) >= 0 and int(v[5]) >= 0
    if not lines:
        bad.append("MOT .txt empty")
except Exception as e:  # noqa: BLE001
    bad.append(f"MOT .txt {type(e).__name__}: {e}")
if os.path.exists(f"{OUT}/{SEQ}_run.json"):
    bad.append("_run.json exists (no trainer checkpoint in this spec)")

if bad:
    print("INCOMPLETE: " + "; ".join(bad))
    sys.exit(1)
print(f"complete ptrs={PTRS} tpos={TPOS}")
