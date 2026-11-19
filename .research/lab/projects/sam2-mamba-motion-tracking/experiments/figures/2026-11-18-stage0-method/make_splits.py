"""S1 / S2 of the 2026-11-17 spec: fit (training/assets/MOSE_short_clip_train_list.txt, 1,121) minus the T2 100 videos
(training.measure_correspondence.sample_videos(): random.Random(123).sample(sorted(fit), 100)), sorted, then
random.Random(20261117).sample(rest, 200); the first 100 are S1, the last 100 S2. Run from the SAM2 repo root."""
import json, random, sys
from pathlib import Path
from training.measure_correspondence import TRAIN_LIST, sample_videos, video_frames
fit = sorted(TRAIN_LIST.read_text().split())
t2 = sample_videos()
assert len(fit) == 1121 and len(t2) == 100 and set(t2) <= set(fit)
rest = sorted(set(fit) - set(t2))
sel = random.Random(20261117).sample(rest, 200)
out = {"S1": sel[:100], "S2": sel[100:], "T2": t2}
nf = {v: len(video_frames(v)[0]) for v in sel}
out["frames"] = nf
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
print(len(rest), "S1 frames", sum(nf[v] for v in out["S1"]), "S2 frames", sum(nf[v] for v in out["S2"]))
