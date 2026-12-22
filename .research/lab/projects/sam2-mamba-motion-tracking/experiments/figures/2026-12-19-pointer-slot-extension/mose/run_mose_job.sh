#!/usr/bin/env bash
# MOSE tuning evaluation of the pointer-slot spec (2026-12-19) on 141, worktree _slot at b2c8afa.
# Usage: bash run_mose_job.sh <gpu (PCI order)> <row> <N|-> <M|-> [<only-objects>]
#   Output: $M/runs/pointer_slot_20261219/mose/<row>/ (must not hold summary.json), log $R/logs/mose_<row>.log,
#   exit code $R/logs/rc_mose_<row>. Same command as the P0-thr0 of 12/10 plus the new arguments.
set -u
G=$1; ROW=$2; N=$3; MF=$4; ONLY=${5:-}
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_slot
R=$M/runs/pointer_slot_20261219
PY=$M/.venv-sam2/bin/python
IDX=$M/runs/mose_temporal_mamba_20260930/tuning_trajectories.json
cd $W
[ "$(git rev-parse --short HEAD)" = b2c8afa ] || { echo "stop: _slot is not at b2c8afa"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "stop: _slot has tracked changes"; exit 1; }
[ "$(sha256sum $IDX | cut -c1-16)" = 1cef53ce1e804e0a ] || { echo "stop: index sha256"; exit 1; }
GI=$(nvidia-smi -i $G --query-gpu=index,name,uuid --format=csv,noheader)
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
OUT=$R/mose/$ROW; JL=$R/logs/mose_${ROW}.log; RCF=$R/logs/rc_mose_${ROW}
[ -e $OUT/summary.json ] && { echo "skip mose $ROW (summary.json exists)"; exit 0; }
EXTRA=""; [ "$N" != - ] && EXTRA="$EXTRA --max-obj-ptrs $N"; [ "$MF" != - ] && EXTRA="$EXTRA --obj-ptr-tpos-max-frames $MF"
[ -n "$ONLY" ] && EXTRA="$EXTRA --only-objects $ONLY"
echo "$(date +%m/%d\ %H:%M:%S) start mose $ROW | host $(hostname) gpu [$GI] torch $NAME | args:$EXTRA"
T0=$(date +%s)
PYTHONPATH=$W $PY training/mose_adapter_eval.py --condition $ROW --sam2-checkpoint $M/checkpoints/sam2.1_hiera_small.pt \
  --min-obj-score-logits 0 --save-predictions --index-file $IDX --out-dir $OUT $EXTRA > $JL 2>&1
RC=$?
echo $RC > $RCF
S=$($PY -c "import json; s=json.load(open('$OUT/summary.json')); print('J&F', round(s['video_mean_J&F'], 4), 'objects', s['objects_evaluated'], 'videos', s['videos_evaluated'], 'ptrs', s['pointer_slots']['max_obj_ptrs_in_encoder'], 'tpos', s['pointer_slots']['obj_ptr_tpos_max_frames'], s['device_name'])" 2>&1 | tail -1)
echo "$(date +%m/%d\ %H:%M:%S) end mose $ROW exit $RC $(( $(date +%s) - T0 ))s host $(hostname) gpu$G | $S"
