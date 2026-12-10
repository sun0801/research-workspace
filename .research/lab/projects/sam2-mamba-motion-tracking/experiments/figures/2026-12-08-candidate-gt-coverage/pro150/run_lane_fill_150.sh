#!/usr/bin/env bash
# 150 copy (12/09 night): the PRO 4500 of 142 was busy, so the PRO 4500 lane (dancetrack0041/0094) runs on 150 in
# a copy of _dt (9419a8f) with the rebuilt _C.so, after checking that T0 dancetrack0041 matches 142 byte for byte.
# Comet: 150 has no API key, so comet_offline_shim/sitecustomize.py (on PYTHONPATH) makes Experiment() offline.
# 12/09: re-run T-0 and T-BS (threshold 0, bf16, --save_candidate_debug) with the fill-hole post-processing back on.
# sam2/_C.so could not be loaded from 9/01 (torch 2.10 update) to 12/09, so every earlier T-0/T-BS run skipped it.
# Copy of m2_tiny_20261126/run_lane_cand.sh; changes: output dir/names (<cond>_fill[_pro4500]) and the done check
# also requires that the log has no "Skipping the post-processing" warning.
# Usage: bash run_lane_fill.sh <lane> <gpu> <A4000|PRO4500> <cond> [<cond> ...]
# NOTE: dancetrack0041/0094 run on the RTX PRO 4500 (both conds; method-2 state does not fit 16 GB), the other 23 on
# RTX A4000 -- same split as all T-0/T-Ab/T-BS results.
# 12/09 evening: conds TAb (tab_ckpt.txt, as m2_tiny_20261126/run_lane.sh), TBdec (--sam2_checkpoint) and TCdec
# (--trainer_checkpoint; both as m2_tiny_dec_20261201/run_job.sh) added, so that every MTG number uses threshold 0 + fill.
set -u
LANE=$1; G=$2; KIND=$3; shift 3; CONDS="$*"
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
M=/mnt/SSD4TB/aburatani/2025_03_aburatani_sam2
W=/mnt/SSD4TB/aburatani/2025_03_aburatani_sam2_dt150
R=$W/results/m2_tiny_20261209_fill
PY=$M/.venv-sam2/bin/python
THR=0
cd $W
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
echo "host $(hostname) lane $LANE gpu $G: $NAME conds $CONDS thr $THR fill"
case "$KIND" in
  A4000) case "$NAME" in *A4000*) SUF="";; *) echo "not an RTX A4000; stop"; exit 1;; esac;;
  PRO4500) case "$NAME" in *"PRO 4500"*) SUF="_pro4500";; *) echo "not an RTX PRO 4500; stop"; exit 1;; esac;;
  *) echo "kind must be A4000 or PRO4500"; exit 1;;
esac
PYTHONPATH=$W:$R/comet_offline_shim $PY -c "import torch; from sam2 import _C" || { echo "sam2._C cannot be loaded; stop"; exit 1; }
done_seq() {  # <out> <seq>: last frame reached, bins JSON says threshold 0, candidate CSV has rows, no skip warning
  grep -q "Skipping the post-processing" $R/log_$1_$2.txt 2>/dev/null && return 1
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
    TAb) OPT="--trainer_checkpoint $(cat $R/tab_ckpt.txt)";;
    TBdec) OPT="--sam2_checkpoint $(cat $R/TBdec_ckpt.txt)";;
    TCdec) OPT="--trainer_checkpoint $(cat $R/TCdec_ckpt.txt)";;
    *) echo "unknown cond $C"; exit 1;;
  esac
  OUT=${C}_fill${SUF}
  while read -r SEQ; do
    [ -z "$SEQ" ] && continue
    if done_seq $OUT $SEQ; then echo "skip $OUT $SEQ (done)"; continue; fi
    while [ $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) -lt 50 ]; do sleep 30; done
    echo "$(date +%H:%M:%S) start $OUT $SEQ"
    PYTHONPATH=$W:$R/comet_offline_shim $PY $R/eval_thr_mot.py $THR $R/$OUT/sam2_tiny/${SEQ}_objscore_bins.json -- \
      scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name tiny --mode sam2 --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name m2_tiny_20261209_fill/$OUT $OPT > $R/log_${OUT}_${SEQ}.txt 2>&1
    RC=$?
    if done_seq $OUT $SEQ; then ST=complete; else ST=INCOMPLETE; fi
    echo "$(date +%H:%M:%S) end $OUT $SEQ exit $RC $ST"
  done < $R/lane_$LANE.txt
done
echo "done lane $LANE: $(date)"
