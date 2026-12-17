"""Make a new run directory that continues a main-training run from one of its epoch-end checkpoints (12/17, user
decision: (2)(3) run to the end with the misfire stop criterion off). The original directory is left as it is.

Copied: checkpoints/<CKPT> as checkpoints/checkpoint.pt (the trainer resumes from it), train_videos.txt, misfire/
set.json and the misfire / val outputs of the steps up to the checkpoint's step; the jsonl histories cut to the updates up to
that step (samples.jsonl: step < it, 0-based; epoch / val / misfire: step <= it). A file resume_from.json records the source.

Usage: python make_resume_dir.py SRC_RUN CKPT_NAME DST_RUN
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import torch

src, name, dst = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
assert not dst.exists(), dst
ck = torch.load(src / "checkpoints" / name, map_location="cpu", weights_only=False)
step, epoch = int(ck["steps"]["train"]), int(ck["epoch"])
del ck
(dst / "checkpoints").mkdir(parents=True)
(dst / "misfire").mkdir()
(dst / "val").mkdir()
shutil.copy2(src / "checkpoints" / name, dst / "checkpoints" / "checkpoint.pt")
shutil.copy2(src / "train_videos.txt", dst / "train_videos.txt")
shutil.copy2(src / "misfire" / "set.json", dst / "misfire" / "set.json")
for sub in ("misfire", "val"):
    for p in sorted((src / sub).glob("*step_*.jsonl")):
        s = int(p.stem.split("step_")[1][:6])
        if s <= step:
            shutil.copy2(p, dst / sub / p.name)
kept = {}
for h in ("samples.jsonl", "epoch_history.jsonl", "val_history.jsonl", "misfire_history.jsonl"):
    rows = [l for l in (src / h).read_text().splitlines() if l.strip()]
    # samples.jsonl numbers updates from 0 (the update done at "step" s is the (s+1)-th); the others count updates done
    keep = [l for l in rows if (json.loads(l)["step"] < step if h == "samples.jsonl" else json.loads(l)["step"] <= step)]
    (dst / h).write_text("".join(l + "\n" for l in keep))
    kept[h] = [len(keep), len(rows)]
md5 = hashlib.md5((dst / "checkpoints" / "checkpoint.pt").read_bytes()).hexdigest()
info = {"source_run": str(src), "checkpoint": name, "checkpoint_md5": md5, "step": step, "epoch": epoch,
        "rows_kept_of_source": kept}
(dst / "resume_from.json").write_text(json.dumps(info, indent=1))
print(json.dumps(info))
