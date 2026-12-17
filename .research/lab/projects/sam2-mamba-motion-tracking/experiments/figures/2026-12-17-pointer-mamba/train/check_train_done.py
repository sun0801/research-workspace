"""Completion check of one main-training run of the pointer-mamba spec (4th ed., 5. and the training stop criteria),
before its checkpoint is evaluated.

complete when: the lane log says "train exit 0"; 10 epochs (epoch_history 1..10, last step 7,740); val-25 at the
start and after epochs 2, 4, 6, 8, 10 (6 rows, every row 25 videos / 64 objects, one frozen-weights SHA-256 equal to
the pre-training one); misfire monitor: P0 once, every measurement with N = 929 and the line 47, never twice in a row
at or over the line (not checked for a run continued with the criterion off: resume_from.json), the last one
"_final"; checkpoints/checkpoint.pt exists; no misfire-stop checkpoint.
Prints "train-complete <md5 of checkpoint.pt> <summary>" (exit 0) or "TRAIN-INCOMPLETE: <reasons>" (exit 1).

Usage: python check_train_done.py RUN_DIR LANE_LOG
"""
import hashlib
import json
import sys
from pathlib import Path

run, log = Path(sys.argv[1]), Path(sys.argv[2])
bad = []
txt = log.read_text(errors="replace") if log.exists() else ""
if "train exit 0 " not in txt:
    bad.append("no 'train exit 0' in the lane log")


def rows(name):
    p = run / name
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


ep = rows("epoch_history.jsonl")
if [r["epoch"] for r in ep] != list(range(1, 11)) or (ep and ep[-1]["step"] != 7740):
    bad.append(f"epochs {[r['epoch'] for r in ep]} last step {ep[-1]['step'] if ep else None}")
val = rows("val_history.jsonl")
want_steps = [0, 1548, 3096, 4644, 6192, 7740]
if [r["step"] for r in val] != want_steps:
    bad.append(f"val steps {[r['step'] for r in val]} (want {want_steps})")
if any(r["val_videos"] != 25 or r["val_objects"] != 64 for r in val):
    bad.append("val rows not 25 videos / 64 objects")
if len({r["frozen_params_sha256"] for r in val}) != 1:
    bad.append(f"frozen weights changed: {sorted({r['frozen_params_sha256'][:12] for r in val})}")
mf = rows("misfire_history.jsonl")
p0 = [r for r in mf if r["p0"]]
ms = [r for r in mf if not r["p0"]]
if len(p0) != 1 or any(r["N"] != 929 for r in mf) or any(r.get("line") != 47 for r in ms):
    bad.append("misfire P0 / N / line")
over = [r["over"] for r in ms]
abort_off = (run / "resume_from.json").exists()  # continued with the stop criterion off (12/17, user decision)
if any(a and b for a, b in zip(over, over[1:])) and not abort_off:
    bad.append("misfire over the line twice in a row")
if not ms or not ms[-1]["label"].endswith("_final"):
    bad.append(f"last misfire label {ms[-1]['label'] if ms else None}")
ck = run / "checkpoints" / "checkpoint.pt"
if not ck.exists():
    bad.append("no checkpoints/checkpoint.pt")
if (run / "checkpoints" / "checkpoint_misfire_stop.pt").exists():
    bad.append("misfire-stop checkpoint exists")
if bad:
    print("TRAIN-INCOMPLETE: " + "; ".join(bad))
    sys.exit(1)
h = hashlib.md5()
with ck.open("rb") as f:
    for b in iter(lambda: f.read(1 << 24), b""):
        h.update(b)
print(f"train-complete {h.hexdigest()} | val J&F {[round(r['val_J&F'], 6) for r in val]} | misfire d "
      f"{[r['d'] for r in ms]} (over {sum(over)}/{len(over)}{', stop criterion off' if abort_off else ''}) | frozen {val[0]['frozen_params_sha256'][:12]}")
