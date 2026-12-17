"""pointer-mamba spec 7. (DanceTrack part): every GT ID advanced its Mamba once per frame from its first appearance
(the first GT frame, where it is added) to the last frame of the sequence: updates == N - first + 1 and
last_frame - first_frame + 1 == updates; the mode recorded in _run.json is the row's.
Usage: python check_ptr_run.py RUN_JSON SEQ EXPECTED_MODE   (EXPECTED_MODE "none" for the Mamba-off reproduction)
Prints "ptr-ok ..." or "ptr-bad <reason>"."""
import json
import os
import sys

run = json.load(open(sys.argv[1]))
seq, want = sys.argv[2], (None if sys.argv[3] == "none" else sys.argv[3])
gt = f"/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val/{seq}"
n = len(os.listdir(f"{gt}/img1"))
first = {}
for line in open(f"{gt}/gt/gt.txt"):
    v = line.split(",")
    fr, tid = int(float(v[0])), int(float(v[1]))
    first[tid] = min(fr, first.get(tid, fr))
mode = run.get("ptr_mamba_mode")
if mode != want:
    print(f"ptr-bad mode {mode} != {want}")
    sys.exit(0)
counts = {int(k): v for k, v in (run.get("adapter_updates_per_obj") or {}).items()}
if want is None:
    print("ptr-ok off" if not counts else f"ptr-bad off but {len(counts)} states")
    sys.exit(0)
bad = sorted(t for t in set(first) | set(counts)
             if t not in counts or t not in first or counts[t]["updates"] != n - first[t] + 1
             or counts[t]["last_frame"] - counts[t]["first_frame"] + 1 != counts[t]["updates"])
print(f"ptr-bad ids {len(counts)}/{len(first)} mismatched {bad[:5]}" if bad else f"ptr-ok {len(counts)} ids")
