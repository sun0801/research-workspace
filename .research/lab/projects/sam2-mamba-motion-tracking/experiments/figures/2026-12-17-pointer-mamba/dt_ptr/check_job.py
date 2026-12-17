"""(12/17 copy for the pointer-mamba rows: the rows P0off ... last1 added, nothing else changed; _run.json allowed for those rows.)
Completion check of one job (spec 2026-12-11-method1-plus-method2-small-eval-spec.md, "2. 本番 / 完了の判定").
The job's log, threshold stats JSON, candidate CSV, MOT .txt and _run.json are checked as one set.

Usage: python check_job.py ROW SEQ OUT_DIR JOB_LOG EXIT_CODE [--v3]
Prints "complete" (exit 0) or "INCOMPLETE: <reasons>" (exit 1).
"""
import csv
import json
import os
import sys

ROW, SEQ, OUT, LOG, RC = sys.argv[1:6]
V3 = "--v3" in sys.argv[6:]
GT = f"/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val/{SEQ}"
CKPT_SHA = "e6892462c9de419ad2dafd0f68169054b8cad48060db8af35457e2851e3c583a"
ROWS = {  # row: (mode, config dir, samurai_mode, motion_model_type, with trainer checkpoint)
    "P-SAM2": ("sam2", "configs/sam2.1", False, "kalman", False),
    "P-KF": ("samurai", "configs/samurai", True, "kalman", False),
    "P-M1": ("samurai_mamba_stateful", "configs/samurai_mamba_stateful", True, "mamba_stateful", False),
    "P-M2": ("sam2", "configs/sam2.1", False, "kalman", True),
    "P-KFM2": ("samurai", "configs/samurai", True, "kalman", True),
    "P-M12": ("samurai_mamba_stateful", "configs/samurai_mamba_stateful", True, "mamba_stateful", True),
    # 12/17 pointer-mamba rows (same path as P-SAM2; their _run.json is checked by check_ptr_run.py)
    **{r: ("sam2", "configs/sam2.1", False, "kalman", False)
       for r in ("P0off", "lastvis", "token", "token_hist15", "resid_all", "last1")},
}
PTR_ROWS = ("P0off", "lastvis", "token", "token_hist15", "resid_all", "last1")
mode, cfg_dir, samurai_mode, motion_type, with_ckpt = ROWS[ROW]
cfg = f"{cfg_dir}/sam2.1_hiera_s.yaml"
bad = []

# expected (frame, id): every GT ID from its first GT frame f (1-based) to the last frame N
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
if "[INFO] finished iterator normally" not in log:
    bad.append("no 'finished iterator normally'")
if "Skipping the post-processing" in log:
    bad.append("post-processing skipped")
if f"[INFO] mode={mode}, config={cfg}," not in log:
    bad.append("mode/config line")
if f"[INFO] predictor.samurai_mode={samurai_mode}" not in log:
    bad.append("samurai_mode line")
if f"SAMURAI mode: {samurai_mode}, motion_model_type: {motion_type}" not in log:
    bad.append("SAMURAI/motion line")

stats_p = f"{OUT}/{SEQ}_objscore_bins.json"
try:
    s = json.load(open(stats_p))
    if s["threshold"] != 0.0:
        bad.append(f"threshold {s['threshold']}")
    if not (s["calls"].get("calls") == s["logits_total"] == n_exp):
        bad.append(f"calls {s['calls'].get('calls')} logits {s['logits_total']} expected {n_exp}")
    if s["attr_values_seen"] != {"0.0": 2 * n_exp}:
        bad.append(f"attr_values_seen {s['attr_values_seen']}")
    m = s.get("motion_fp32", {})
    if motion_type == "mamba_stateful":
        if not m.get("calls") or m.get("out_float32") != m.get("calls") or m.get("in_float32") != m.get("calls"):
            bad.append(f"motion not FP32: {m}")
    elif m.get("calls"):
        bad.append(f"motion calls in a row without the Mamba motion predictor: {m}")
    if not str(s.get("sam2_C_file", "")).endswith(".so") or not s.get("sam2_C_sha256"):
        bad.append("sam2._C not recorded")
    if V3:
        z = s.get("v3_zero_alphas", {})
        ch = z.get("checks", {})
        if not z.get("enabled") or z.get("alphas_after") != {"64": 0.0, "128": 0.0, "256": 0.0}:
            bad.append(f"alphas not zero: {z.get('alphas_after')}")
        if any(k.endswith("FAIL") for k in ch) or not ch.get("first_ok") or not ch.get("prop_ok") \
                or ch.get("first_ok", 0) + ch.get("prop_ok", 0) != n_exp:
            bad.append(f"v3 checks {ch} first_failure {z.get('first_failure')}")
    elif s.get("v3_zero_alphas", {}).get("enabled"):
        bad.append("zero-alphas on in a main run")
except Exception as e:  # noqa: BLE001
    bad.append(f"stats {type(e).__name__}: {e}")

try:
    rows = list(csv.DictReader(open(f"{OUT}/{SEQ}_candidate_debug.csv")))
    got = [(int(r["frame"]), int(r["obj_id"])) for r in rows]
    if len(got) != len(set(got)) or set(got) != expected:
        bad.append(f"candidate CSV (frame,id): {len(got)} rows, {len(set(got) ^ expected)} differ from expected {n_exp}")
    if {r["motion_model_type"] for r in rows} != {motion_type}:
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

rj = f"{OUT}/{SEQ}_run.json"
if with_ckpt:
    try:
        r = json.load(open(rj))
        want = {"adapter_type": "v3_corr", "corr_method": "blockshift", "corr_block_k": 9,
                "corr_block_transport": "bilinear", "corr_feature": "image", "corr_window": 15,
                "v3_levels": "64,128,256", "trainer_checkpoint_sha256": CKPT_SHA, "model_cfg": cfg,
                "autocast_dtype": "bfloat16", "num_frames": n_frames, "last_yielded": n_frames - 1}
        for k, v in want.items():
            if r.get(k) != v:
                bad.append(f"_run.json {k}={r.get(k)!r} (want {v!r})")
        if "adapter_state_offload" in r:
            bad.append("state offload on")
        if not r.get("device_name"):
            bad.append("_run.json device_name")
        upd = {int(k): v for k, v in r.get("adapter_updates_per_obj", {}).items()}
        want_upd = {tid: n_frames - f + 1 for tid, f in first.items()}
        if upd != want_upd:
            bad.append(f"updates per obj differ for {sorted(k for k in set(upd) | set(want_upd) if upd.get(k) != want_upd.get(k))}")
    except Exception as e:  # noqa: BLE001
        bad.append(f"_run.json {type(e).__name__}: {e}")
elif os.path.exists(rj) and ROW not in PTR_ROWS:  # pointer rows write _run.json (check_ptr_run.py)
    bad.append("_run.json exists in a row without the trainer checkpoint")

if bad:
    print("INCOMPLETE: " + "; ".join(bad))
    sys.exit(1)
print("complete")
