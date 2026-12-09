#!/usr/bin/env bash
# SAMURAI re-run with the fill-hole post-processing (12/9): same as samurai_rerun_20261208/run_lane_samurai.sh
# (Hiera-tiny, --mode samurai, fp16, threshold -1, --save_candidate_debug, all lanes RTX A4000, code _dt 9419a8f), but
# sam2/_C.so was rebuilt on 12/9, so the post-processing is back on. Extra checks: _C loads at start, and a sequence
# counts as done only if its log has no "Skipping the post-processing" warning.
# Usage: bash run_lane_samurai.sh <lane> <gpu>   (sequences from lane_<lane>.txt)
set -u
LANE=$1; G=$2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt
R=$W/results/samurai_fill_20261209
OUT=$R/samurai_tiny
PY=$M/.venv-sam2/bin/python
cd $W
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
echo "host $(hostname) lane $LANE gpu $G: $NAME code $(git rev-parse --short HEAD)"
case "$NAME" in *A4000*) ;; *) echo "not an RTX A4000; stop"; exit 1;; esac
PYTHONPATH=$W $PY -c "import torch; from sam2 import _C" || { echo "sam2._C cannot be loaded; stop"; exit 1; }
done_seq() {  # <seq>: the log says the iterator finished, no post-processing skip, the txt exists, the CSV has rows
  grep -q "Skipping the post-processing" $R/log_$1.txt 2>/dev/null && return 1
  grep -q "finished iterator normally" $R/log_$1.txt 2>/dev/null && [ -s $OUT/$1.txt ] && \
    [ $(wc -l < $OUT/$1_candidate_debug.csv 2>/dev/null || echo 0) -gt 1 ]
}
while read -r SEQ; do
  [ -z "$SEQ" ] && continue
  if done_seq $SEQ; then echo "skip $SEQ (done)"; continue; fi
  echo "$(date +%H:%M:%S) start $SEQ"
  PYTHONPATH=$W $PY scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name tiny --mode samurai --no_video --save_candidate_debug --exp_name samurai_fill_20261209 > $R/log_$SEQ.txt 2>&1
  RC=$?
  if done_seq $SEQ; then ST=complete; else ST=INCOMPLETE; fi
  echo "$(date +%H:%M:%S) end $SEQ exit $RC $ST"
done < $R/lane_$LANE.txt
echo "done lane $LANE: $(date)"
