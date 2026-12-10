#!/usr/bin/env bash
# Spec 2026-11-17 (12/09) 8: one short-clip training (pilot or main) on one GPU, from a clean checkout.
# Usage: train_run.sh REPO GPU CONFIG LOG
# Logs the host, the GPU's name (CUDA_DEVICE_ORDER=PCI_BUS_ID), the commit and that the tracked files are clean,
# then runs experiments/short_clip/train.sh CONFIG (run dir runs/short_clip/CONFIG/<time>_<commit>) with
# PYTHONPATH=REPO (the venv's editable install points at the main checkout). The exit code is logged.
set -u
REPO="$1"; GPU="$2"; CONFIG="$3"; LOG="$4"
cd "$REPO"
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES="$GPU" PYTHONPATH="$REPO"
export PYTHON_BIN="${PYTHON_BIN:-/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/.venv-sam2/bin/python}"
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
NAME=$("$PYTHON_BIN" -c 'import torch; print(torch.cuda.get_device_name(0))' 2>/dev/null)
DIRTY=$(git status --porcelain --untracked-files=no | wc -l)
log "start $CONFIG: host $(hostname) GPU $GPU = $NAME, commit $(git rev-parse --short HEAD), modified tracked files $DIRTY"
nvidia-smi --query-gpu=index,name,memory.used --format=csv,noheader | tee -a "$LOG"
if [ "$DIRTY" != "0" ]; then log "STOP: tracked files modified"; exit 1; fi
bash experiments/short_clip/train.sh "$CONFIG" 2>&1 | tee -a "${LOG%.log}.out"
log "exit ${PIPESTATUS[0]} $CONFIG"
