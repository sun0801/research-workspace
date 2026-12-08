#!/usr/bin/env bash
# Candidate-mask analysis (12/8): re-run T-0 and T-BS at object-score threshold 0 with --save_candidate_debug,
# to get the 3 SAM2 candidate boxes per (frame, ID). Copy of run_lane_thr0.sh; the only changes are
# --save_candidate_debug, the output names (<cond>_thr0_cand[_pro4500]) and the done check (also needs the CSV).
# The .txt outputs are expected to be byte-identical to <cond>_thr0[_pro4500] (the flag only writes a CSV).
# Usage: bash run_lane_cand.sh <lane> <gpu> <A4000|PRO4500> <cond> [<cond> ...]
# NOTE: dancetrack0041/0094 run on the RTX PRO 4500 (both conds; method-2 state does not fit 16 GB), the other 23 on
# RTX A4000 -- same split as all T-0/T-Ab/T-BS results. Outputs differ by GPU kind; report 25 seqs with this note.
#   runs every sequence of lane_thr0_<lane>.txt (one per line) for each cond in turn (same lanes as 12/2).
#   cond T0  : official SAM2.1 Hiera-tiny, no Mamba
#   cond TBS : + temporal Mamba trained with blockshift (tbs_ckpt.txt)
set -u
LANE=$1; G=$2; KIND=$3; shift 3; CONDS="$*"
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt
R=$W/results/m2_tiny_20261126
PY=$M/.venv-sam2/bin/python
THR=0
cd $W
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
echo "host $(hostname) lane $LANE gpu $G: $NAME conds $CONDS thr $THR cand"
case "$KIND" in
  A4000) case "$NAME" in *A4000*) SUF="";; *) echo "not an RTX A4000; stop"; exit 1;; esac;;
  PRO4500) case "$NAME" in *"PRO 4500"*) SUF="_pro4500";; *) echo "not an RTX PRO 4500; stop"; exit 1;; esac;;
  *) echo "kind must be A4000 or PRO4500"; exit 1;;
esac
done_seq() {  # <out> <seq>: last frame reached, bins JSON says threshold 0, candidate CSV has rows
  $PY -c "
import json, sys
d = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
n = sum(1 for _ in open(sys.argv[3])) - 1
sys.exit(0 if d.get('last_yielded') == d.get('num_frames', 0) - 1 and b['threshold'] == $THR and b['logits_total'] > 0 and n > 0 else 1)" \
    $R/$1/sam2_tiny/$2_run.json $R/$1/sam2_tiny/$2_objscore_bins.json $R/$1/sam2_tiny/$2_candidate_debug.csv 2>/dev/null
}
for C in $CONDS; do
  case "$C" in
    T0) OPT="--sam2_checkpoint $W/checkpoints/sam2.1_hiera_tiny.pt";;
    TBS) OPT="--trainer_checkpoint $(cat $R/tbs_ckpt.txt)";;
    *) echo "unknown cond $C"; exit 1;;
  esac
  OUT=${C}_thr0_cand${SUF}
  while read -r SEQ; do
    [ -z "$SEQ" ] && continue
    if done_seq $OUT $SEQ; then echo "skip $OUT $SEQ (done)"; continue; fi
    while [ $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) -lt 50 ]; do sleep 30; done
    echo "$(date +%H:%M:%S) start $OUT $SEQ"
    PYTHONPATH=$W $PY $R/eval_thr_mot.py $THR $R/$OUT/sam2_tiny/${SEQ}_objscore_bins.json -- \
      scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name tiny --mode sam2 --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name m2_tiny_20261126/$OUT $OPT > $R/log_${OUT}_${SEQ}.txt 2>&1
    RC=$?
    if done_seq $OUT $SEQ; then ST=complete; else ST=INCOMPLETE; fi
    echo "$(date +%H:%M:%S) end $OUT $SEQ exit $RC $ST"
  done < $R/lane_thr0_$LANE.txt
done
echo "done lane $LANE: $(date)"
