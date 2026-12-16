#!/usr/bin/env bash
# Main training and evaluation of spec 2026-12-16-spatial-scan-2x2-spec.md (6 and 8) on one GPU, in order:
# train P0_<name>_f8_e10 -> check the run -> carry evaluation (--save-predictions) -> reset1 (if asked).
#
#   bash run_chain.sh <gpu (nvidia-smi index)> <scan|v3scan> <condition prefix, e.g. V3SCAN10> <reset1: 0|1> <code dir>
#
# Run from anywhere; works in the SAM2 repo $M (outputs and logs in $M/runs/short_clip/). <code dir> is the
# worktree (141) or the clone (143) holding commit $COMMIT; PYTHONPATH points to it.
set -u
G=$1; N=$2; C=$3; RESET1=$4; W=$5
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
COMMIT=80677724f0c95142ad9c19e1c9589cbac8867083
PY=$M/.venv-sam2/bin/python
L=$M/runs/short_clip/spatial_scan_logs
mkdir -p $L
log() { echo "$(date '+%F %T') $*"; }
stop() { log "STOP: $*"; exit 1; }
cd $M
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G PYTHONPATH=$W
name=$(nvidia-smi -i $G --query-gpu=name --format=csv,noheader)
[[ "$name" == *"RTX A4000"* ]] || stop "GPU $G is $name, not an RTX A4000"
[ "$(git -C $W rev-parse HEAD)" = $COMMIT ] || stop "code dir $W is not at $COMMIT"
[ -z "$(git -C $W status --short -- sam2 training)" ] || stop "code dir $W is dirty"
ST=$(date +%Y%m%dT%H%M%S%z)
RUN=runs/short_clip/P0_${N}_f8_e10/${ST}_${COMMIT:0:7}
log "train start: GPU $G ($name), run $RUN"
$PY $W/training/train.py -c configs/sam2.1_training/short_clip/P0_${N}_f8_e10.yaml --use-cluster 0 --num-gpus 1 \
  --experiment-log-dir $RUN > $L/train_${N}.log 2>&1
rc=$?
log "train exit $rc"
[ $rc = 0 ] || stop "training failed (see $L/train_${N}.log)"
[ -f $RUN/checkpoints/checkpoint_10.pt ] || stop "no checkpoint_10.pt"
nval=$(grep -c . $RUN/val_history.jsonl)
[ "$nval" = 6 ] || stop "val_history has $nval rows, expected 6 (before training and every 2 epochs)"
grep -q "Traceback" $L/train_${N}.log && stop "Traceback in the training log"
log "run checked: checkpoint_10.pt, 6 val rows"
for cond in "$C" $([ "$RESET1" = 1 ] && echo "$C-reset1"); do
  extra=(--save-predictions)
  [[ "$cond" == *-reset1 ]] && extra=(--reset-every-frame)
  log "eval start: $cond"
  $PY $W/training/mose_adapter_eval.py --condition $cond --trainer-checkpoint $RUN/checkpoints/checkpoint_10.pt \
    --sam2-checkpoint checkpoints/sam2.1_hiera_small.pt --min-obj-score-logits 0 "${extra[@]}" > $L/eval_${cond}.log 2>&1
  rc=$?
  log "eval exit $rc: $cond"
  [ $rc = 0 ] || stop "evaluation $cond failed (see $L/eval_${cond}.log)"
done
log "DONE $RUN"
