#!/usr/bin/env bash
# SAMURAI re-run (12/8): SAMURAI (Hiera-tiny, --mode samurai, fp16 = the script default, same as the 5/20 runs) on
# DanceTrack val with the current code and --save_candidate_debug. Purpose: (1) a SAMURAI row for the candidate-mask
# table whose run conditions are known, (2) see which of the two 5/20 SAMURAI outputs (my_samurai_model 54.11 /
# results/samurai/samurai_tiny 48.75) the current code is closer to. Code: worktree 2025_03_aburatani_sam2_dt
# (9419a8f; inference code identical to dev 3409907 -- dev only adds training yamls). All lanes on RTX A4000.
# Note: the current .venv-sam2 cannot load sam2/_C.so (no fill-hole post-processing), so no byte match with May outputs.
# Usage: bash run_lane_samurai.sh <lane> <gpu>   (sequences from lane_<lane>.txt)
set -u
LANE=$1; G=$2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt
R=$W/results/samurai_rerun_20261208
OUT=$R/samurai_tiny
PY=$M/.venv-sam2/bin/python
cd $W
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
echo "host $(hostname) lane $LANE gpu $G: $NAME code $(git rev-parse --short HEAD)"
case "$NAME" in *A4000*) ;; *) echo "not an RTX A4000; stop"; exit 1;; esac
done_seq() {  # <seq>: the log says the iterator finished, the txt exists and the candidate CSV has rows
  grep -q "finished iterator normally" $R/log_$1.txt 2>/dev/null && [ -s $OUT/$1.txt ] && \
    [ $(wc -l < $OUT/$1_candidate_debug.csv 2>/dev/null || echo 0) -gt 1 ]
}
while read -r SEQ; do
  [ -z "$SEQ" ] && continue
  if done_seq $SEQ; then echo "skip $SEQ (done)"; continue; fi
  echo "$(date +%H:%M:%S) start $SEQ"
  PYTHONPATH=$W $PY scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name tiny --mode samurai --no_video --save_candidate_debug --exp_name samurai_rerun_20261208 > $R/log_$SEQ.txt 2>&1
  RC=$?
  if done_seq $SEQ; then ST=complete; else ST=INCOMPLETE; fi
  echo "$(date +%H:%M:%S) end $SEQ exit $RC $ST"
done < $R/lane_$LANE.txt
echo "done lane $LANE: $(date)"
