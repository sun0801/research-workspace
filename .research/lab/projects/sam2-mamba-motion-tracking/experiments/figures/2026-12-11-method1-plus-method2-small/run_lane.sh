#!/usr/bin/env bash
# 12/11: method 1 + method 2 on SAM2.1 small (P0), DanceTrack val, inference only
# (spec 2026-12-11-method1-plus-method2-small-eval-spec.md, 4th ed.). Code fixed at the _dt worktree (9419a8f); the SAM2
# repo is not edited. Every job goes through run_m1m2.py (threshold 0 + FP32 motion predictor; --zero-alphas for V3)
# and is checked with check_job.py (the spec's completion check). Finished jobs are skipped on a rerun.
#
# Usage: bash run_lane.sh <gpu (PCI order)> <A4000|PRO4500> <queue file> [v3]
#   The queue file has one sequence per line (largest first). A lane takes a whole sequence (all 6 rows, same GPU):
#   it claims the sequence with $R/claims/<seq> (holding the GPU kind); a claimed sequence is only taken again by a
#   lane of the same kind (so a rerun keeps every sequence on its GPU kind). dancetrack0041/0094 go to the PRO 4500
#   only (method-2 state does not fit 16 GB).
#   With "v3": rows P-M2 P-KFM2 P-M12 with --zero-alphas into results/m1m2_small_20261211/v3/<ROW>/ (no claims).
set -u
G=$1; KIND=$2; QUEUE=$3; STAGE=${4:-main}
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt
R=$M/results/m1m2_small_20261211
PY=$M/.venv-sam2/bin/python
CKPT=$M/runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/checkpoints/checkpoint_10.pt
THR=0
cd $W
[ "$(git rev-parse --short HEAD)" = 9419a8f ] || { echo "stop: _dt is not at 9419a8f"; exit 1; }
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$KIND" in
  A4000) case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac;;
  PRO4500) case "$NAME" in *"PRO 4500"*) ;; *) echo "stop: not an RTX PRO 4500 ($NAME)"; exit 1;; esac;;
  *) echo "stop: kind must be A4000 or PRO4500"; exit 1;;
esac
CINFO=$(PYTHONPATH=$W $PY -c "import hashlib, os, torch; from sam2 import _C; f=os.path.realpath(_C.__file__); print(f, hashlib.sha256(open(f,'rb').read()).hexdigest()[:16])") \
  || { echo "stop: sam2._C cannot be loaded"; exit 1; }
echo "host $(hostname) stage $STAGE gpu $G: $NAME | thr $THR | autocast bfloat16 (motion predictor FP32) | fill_hole_area 8 | _C $CINFO | $(date)"
if [ "$STAGE" = v3 ]; then ROWS="P-M2 P-KFM2 P-M12"; else ROWS="P-SAM2 P-KF P-M1 P-M2 P-KFM2 P-M12"; fi
mkdir -p $R/claims
for SEQ in $(cat $QUEUE); do
  if [ "$STAGE" = main ]; then
    case "$SEQ" in dancetrack0041|dancetrack0094) [ "$KIND" = PRO4500 ] || continue;; esac
    if mkdir $R/claims/$SEQ 2>/dev/null; then echo $KIND > $R/claims/$SEQ/kind
    elif [ "$(cat $R/claims/$SEQ/kind 2>/dev/null)" != "$KIND" ]; then continue; fi
    echo "$(date +%H:%M:%S) seq $SEQ on $KIND"
  fi
  for ROW in $ROWS; do
    case "$ROW" in P-SAM2|P-M2) MODE=sam2;; P-KF|P-KFM2) MODE=samurai;; P-M1|P-M12) MODE=samurai_mamba_stateful;; esac
    case "$ROW" in P-M2|P-KFM2|P-M12) OPT="--trainer_checkpoint $CKPT";; *) OPT="";; esac
    if [ "$STAGE" = v3 ]; then
      EXP=m1m2_small_20261211/v3/$ROW; ZA="--zero-alphas"; CHK="--v3"; LD=$R/v3/logs
    else
      EXP=m1m2_small_20261211/$ROW; ZA=""; CHK=""; LD=$R/logs
    fi
    OUT=$M/results/$EXP/${MODE}_small
    JL=$LD/log_${ROW}_${SEQ}.txt; RCF=$LD/rc_${ROW}_${SEQ}
    mkdir -p $LD $OUT
    if [ -f $RCF ] && $PY $D/check_job.py $ROW $SEQ $OUT $JL "$(cat $RCF)" $CHK > /dev/null; then echo "skip $ROW $SEQ (complete)"; continue; fi
    while [ $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) -lt 50 ]; do sleep 30; done
    echo "$(date +%H:%M:%S) start $ROW $SEQ"
    PYTHONPATH=$W $PY $D/run_m1m2.py $THR $OUT/${SEQ}_objscore_bins.json $ZA -- \
      scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name small --mode $MODE \
      --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name $EXP $OPT > $JL 2>&1
    RC=$?
    echo $RC > $RCF
    ST=$($PY $D/check_job.py $ROW $SEQ $OUT $JL $RC $CHK)
    echo "$(date +%H:%M:%S) end $ROW $SEQ exit $RC gpu $NAME $ST"
  done
done
echo "done lane $KIND gpu $G stage $STAGE: $(date)"
