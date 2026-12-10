#!/usr/bin/env bash
# 12/10: re-run the Hiera-small method-2 DanceTrack eval (S-F0 = F0, S-Ab = A-b checkpoint_22; 11/25 run
# results/m2_dancetrack_20261125, threshold -1, no fill) with threshold 0 and the fill-hole post-processing back on
# (sam2/_C.so could not be loaded 9/01-12/09). Same code (_dt worktree 9419a8f), weights, flags (+ --save_candidate_debug)
# as 11/25; threshold via eval_thr_mot.py as in m2_tiny_20261209_fill/run_lane_fill.sh.
# Usage: bash run_lane_fill.sh <lane> <gpu> <A4000|PRO4500>; lane_<lane>.txt has "<SF0|SAb> <seq>" lines.
# dancetrack0041/0094 run on the RTX PRO 4500 (method-2 state does not fit 16 GB), the other 23 on RTX A4000.
set -u
LANE=$1; G=$2; KIND=$3
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt
R=$M/results/m2_small_20261210_fill
PY=$M/.venv-sam2/bin/python
THR=0
cd $W
[ "$(git rev-parse --short HEAD)" = 9419a8f ] || { echo "_dt is not at 9419a8f; stop"; exit 1; }
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
echo "host $(hostname) lane $LANE gpu $G: $NAME thr $THR fill"
case "$KIND" in
  A4000) case "$NAME" in *A4000*) SUF="";; *) echo "not an RTX A4000; stop"; exit 1;; esac;;
  PRO4500) case "$NAME" in *"PRO 4500"*) SUF="_pro4500";; *) echo "not an RTX PRO 4500; stop"; exit 1;; esac;;
  *) echo "kind must be A4000 or PRO4500"; exit 1;;
esac
PYTHONPATH=$W $PY -c "import torch; from sam2 import _C" || { echo "sam2._C cannot be loaded; stop"; exit 1; }
done_seq() {  # <out> <seq>: last frame reached, bins JSON says threshold 0, candidate CSV has rows, no skip warning
  grep -q "Skipping the post-processing" $R/log_$1_$2.txt 2>/dev/null && return 1
  $PY -c "
import json, sys
d = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
n = sum(1 for _ in open(sys.argv[3])) - 1
sys.exit(0 if d.get('last_yielded') == d.get('num_frames', 0) - 1 and b['threshold'] == $THR and b['logits_total'] > 0 and n > 0 else 1)" \
    $R/$1/sam2_small/$2_run.json $R/$1/sam2_small/$2_objscore_bins.json $R/$1/sam2_small/$2_candidate_debug.csv 2>/dev/null
}
while read -r C SEQ; do
  [ -z "$C" ] && continue
  case "$C" in
    SF0) OPT="--sam2_checkpoint $M/runs/mose_temporal_mamba_20260930/F0_step_002789.pt";;
    SAb) OPT="--trainer_checkpoint $M/runs/short_clip/A_corr_ckpt/20261105T123304+0900_354e415/checkpoints/checkpoint_22.pt";;
    *) echo "unknown cond $C"; exit 1;;
  esac
  OUT=${C}_fill${SUF}
  if done_seq $OUT $SEQ; then echo "skip $OUT $SEQ (done)"; continue; fi
  while [ $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) -lt 50 ]; do sleep 30; done
  echo "$(date +%H:%M:%S) start $OUT $SEQ"
  PYTHONPATH=$W $PY $R/eval_thr_mot.py $THR $R/$OUT/sam2_small/${SEQ}_objscore_bins.json -- \
    scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name small --mode sam2 --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name m2_small_20261210_fill/$OUT $OPT > $R/log_${OUT}_${SEQ}.txt 2>&1
  RC=$?
  if done_seq $OUT $SEQ; then ST=complete; else ST=INCOMPLETE; fi
  echo "$(date +%H:%M:%S) end $OUT $SEQ exit $RC $ST"
done < $R/lane_$LANE.txt
echo "done lane $LANE: $(date)"
