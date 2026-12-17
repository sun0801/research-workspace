#!/usr/bin/env bash
# MOSE tuning 125 videos of one pointer-mamba row (spec 4th ed., 9.) on an RTX A4000: the evaluation entry
# training/mose_adapter_eval.py of the _ptr worktree, threshold 0, --save-predictions, bf16 (evaluate_track).
# Usage: bash run_mose_row.sh <gpu (PCI order)> <row: lastvis|token|token_hist15|resid_all|last1> [checkpoint]
#   Output: $M/runs/pointer_mamba_20261217/mose/<row>/ (P0 = 12/09 P0-thr0, reused; checked 12/17).
set -u
G=$1; ROW=$2; CKPT=${3:-}
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr
PY=$M/.venv-sam2/bin/python
OUT=$M/runs/pointer_mamba_20261217/mose/$ROW
cd $W
NAME=$(PYTHONPATH=$W $PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
case "$ROW" in
  lastvis) A="--sam2-checkpoint checkpoints/sam2.1_hiera_small.pt --min-obj-score-logits 0 --ptr-mode lastvis";;
  token|resid_all|last1) A="--trainer-checkpoint $CKPT";;
  token_hist15) A="--trainer-checkpoint $CKPT --ptr-mode token_hist15";;
  *) echo "stop: unknown row $ROW"; exit 1;;
esac
echo "host $(hostname) gpu $G (PCI order): $NAME | row $ROW | $A | $(date)"
PYTHONPATH=$W $PY training/mose_adapter_eval.py --condition $ROW $A --split tuning --out-dir $OUT --save-predictions
echo "exit $? $(date)"
