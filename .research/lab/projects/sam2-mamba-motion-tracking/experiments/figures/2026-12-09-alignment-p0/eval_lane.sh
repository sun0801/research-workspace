#!/usr/bin/env bash
# Spec 2026-11-17 (12/09) 4.2 / 8: run MOSE tuning evaluations one after another on one GPU (RTX A4000 only).
# Usage: eval_lane.sh REPO GPU LOG JOB [JOB ...]
#   JOB = "CONDITION|CHECKPOINT|EXTRA ARGS"; CHECKPOINT "-" = no trainer checkpoint (P0: EXTRA must carry
#   --sam2-checkpoint, --min-obj-score-logits and --out-dir).
# Each job: the GPU's name is checked (must be an RTX A4000) and logged, then training/mose_adapter_eval.py runs
# with CUDA_DEVICE_ORDER=PCI_BUS_ID; the exit code is logged. A failed job does not stop the later ones.
set -u
REPO="$1"; GPU="$2"; LOG="$3"; shift 3
cd "$REPO"
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES="$GPU" PYTHONPATH="$REPO"
PY="${PYTHON_BIN:-/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/.venv-sam2/bin/python}"
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
NAME=$("$PY" -c 'import torch; print(torch.cuda.get_device_name(0))' 2>/dev/null)
log "lane start: host $(hostname) GPU $GPU = $NAME, repo $REPO commit $(git rev-parse --short HEAD) dirty=$(git status --porcelain --untracked-files=no | wc -l)"
if [ "$NAME" != "NVIDIA RTX A4000" ]; then log "STOP: not an RTX A4000"; exit 1; fi
for job in "$@"; do
  IFS='|' read -r COND CKPT EXTRA <<< "$job"
  log "start $COND $CKPT $EXTRA"
  if [ "$CKPT" = "-" ]; then
    "$PY" -m training.mose_adapter_eval --condition "$COND" $EXTRA >> "${LOG%.log}_$COND.out" 2>&1
  else
    "$PY" -m training.mose_adapter_eval --condition "$COND" --trainer-checkpoint "$CKPT" $EXTRA >> "${LOG%.log}_$COND.out" 2>&1
  fi
  log "end $COND exit $?"
done
log "lane done"
