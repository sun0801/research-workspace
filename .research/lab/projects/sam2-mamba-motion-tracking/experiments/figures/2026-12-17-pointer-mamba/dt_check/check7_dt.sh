#!/usr/bin/env bash
# Spec 7.7 (DanceTrack part): dancetrack0018 frames 1..100 with the two IDs that appear midway (ID 7 from frame 24,
# ID 6 from frame 57), run through the DanceTrack entry (same settings as run_ptr_lane.sh) three times: both IDs,
# ID 7 alone, ID 6 alone. Pass: each ID's MOT rows and final pointer-Mamba state (sha in _run.json) are the same
# together and alone, and its updates == 100 - first + 1. The MOT entry cannot start without an object on the first
# frame (real sequences always have one), so ID 1 (frames 1..100) is in all three runs as the anchor.
# Also spec 7.1: the untrained (1) (w_out = 0) on the full dancetrack0081 vs P0 (difference recorded).
# Usage: bash check7_dt.sh <gpu (PCI order)> <pilot (1) checkpoint>
set -u
G=$1; CKPT=$2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr
PY=$M/.venv-sam2/bin/python
C=$M/runs/pointer_mamba_20261217/check7_dt
R=$M/results/pointer_mamba_20261217
SRC=$M/data/DanceTrack/val/val/dancetrack0018
cd $W
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
echo "host $(hostname) gpu $G: $NAME | ckpt $CKPT md5 $(md5sum $CKPT | cut -c1-32) | $(date)"
for V in both id7 id6; do
  case $V in both) IDS="1 7 6";; id7) IDS="1 7";; id6) IDS="1 6";; esac
  S=$C/data/$V/dancetrack0018; rm -rf $S; mkdir -p $S/img1 $S/gt
  for f in $(seq 1 100); do ln -s $SRC/img1/$(printf %08d $f).jpg $S/img1/; done
  awk -F, -v ids=" $IDS " '$1<=100 && index(ids, " "$2" ")' $SRC/gt/gt.txt > $S/gt/gt.txt
  echo "$V: ids $IDS, gt rows $(wc -l < $S/gt/gt.txt), frames $(ls $S/img1 | wc -l)"
  OUT=$R/check7_$V/sam2_small; mkdir -p $OUT
  PYTHONPATH=$W $PY $D/../dt_ptr/run_m1m2.py 0 $OUT/dancetrack0018_objscore_bins.json -- \
    scripts/main_inference_mot.py --video_folder $C/data/$V --sequence dancetrack0018 --model_name small --mode sam2 \
    --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name pointer_mamba_20261217/check7_$V \
    --trainer_checkpoint $CKPT > $C/log_$V.txt 2>&1
  echo "$V exit $?"
done
$PY - <<PYEOF
import json
R="$R"
def rows(v, i):
    return [l for l in open(f"{R}/check7_{v}/sam2_small/dancetrack0018.txt") if l.split(",")[1] == str(i)]
def run(v):
    return json.load(open(f"{R}/check7_{v}/sam2_small/dancetrack0018_run.json"))["adapter_updates_per_obj"]
both = run("both")
ok = True
for i, v, first in ((7, "id7", 24), (6, "id6", 57)):
    alone = run(v)
    same_rows = rows("both", i) == rows(v, i)
    same_state = both[str(i)]["state_sha"] == alone[str(i)]["state_sha"]
    upd = (both[str(i)]["updates"], alone[str(i)]["updates"], 100 - first + 1)
    good = same_rows and same_state and upd[0] == upd[1] == upd[2] and len(rows(v, i)) > 0
    ok &= good
    print(f"ID {i}: rows together/alone equal {same_rows} ({len(rows('both', i))} rows), state sha equal {same_state} "
          f"({both[str(i)]['state_sha']}), updates together/alone/expected {upd} -> {'PASS' if good else 'FAIL'}")
a = [run(v)["1"]["state_sha"] for v in ("both", "id7", "id6")]
print("anchor ID 1: state sha", a, "rows equal", rows("both", 1) == rows("id7", 1) == rows("id6", 1))
print("check 7 (DanceTrack):", "PASS" if ok else "FAIL")
PYEOF
# 7.1: untrained (1) on dancetrack0081 (full) vs P0
# the checkpoint goes into a run directory with the pilot's manifest and configs (the entry reads the mode there)
RUN=$(dirname $(dirname $CKPT)); IR=$C/init_token_run; mkdir -p $IR/checkpoints
cp -p $RUN/manifest.json $RUN/config.yaml $RUN/config_resolved.yaml $IR/
INIT=$IR/checkpoints/checkpoint_w_out0.pt
$PY $D/make_init_ckpt.py $CKPT $INIT
OUT=$R/check71_init_token/sam2_small; mkdir -p $OUT
PYTHONPATH=$W $PY $D/../dt_ptr/run_m1m2.py 0 $OUT/dancetrack0081_objscore_bins.json -- \
  scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence dancetrack0081 --model_name small \
  --mode sam2 --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name pointer_mamba_20261217/check71_init_token \
  --trainer_checkpoint $INIT > $C/log_init_token_0081.txt 2>&1
echo "init (1) 0081 exit $?"
cmp -s $OUT/dancetrack0081.txt $R/P0/sam2_small/dancetrack0081.txt && echo "init (1) == P0 bytewise" || echo "init (1) differs from P0 (expected; recorded)"
echo "done $(date)"
