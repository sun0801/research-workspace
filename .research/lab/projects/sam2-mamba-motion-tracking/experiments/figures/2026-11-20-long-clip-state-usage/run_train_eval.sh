#!/bin/bash
# Spec 2026-11-20 (long-clip state usage): main training and evaluation.
#   GPU 1 (RTX PRO 4500): A16 (16 frames, 10 epochs), then A8 (8 frames, 10 epochs)  [same GPU: the spec's rule,
#                          because the A16 pilot estimates about 7.5 h, under 16 h]
#   GPU 0 (RTX A4000):    evaluation on the 125 tuning videos, carry and reset1, with checkpoint_10.pt
#                          (A16's evaluation runs while A8 trains)
set -u
cd /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
C=$(git rev-parse --short HEAD)
R16=runs/short_clip/A_v3_f16_e10/$(date +%Y%m%dT%H%M%S%z)_${C}
echo "A16 run: ${R16}"
CUDA_VISIBLE_DEVICES=1 experiments/short_clip/train.sh A_v3_f16_e10 "${R16}" || { echo "A16 training failed"; exit 1; }

( CUDA_VISIBLE_DEVICES=0 experiments/short_clip/eval.sh A16 "${R16}/checkpoints/checkpoint_10.pt" \
  && CUDA_VISIBLE_DEVICES=0 experiments/short_clip/eval.sh A16-reset1 "${R16}/checkpoints/checkpoint_10.pt" --reset-every-frame
) > "${R16}/eval_tuning.log" 2>&1 &
EVAL16=$!

R8=runs/short_clip/A_v3_f8_e10/$(date +%Y%m%dT%H%M%S%z)_${C}
echo "A8 run: ${R8}"
CUDA_VISIBLE_DEVICES=1 experiments/short_clip/train.sh A_v3_f8_e10 "${R8}" || { echo "A8 training failed"; wait ${EVAL16}; exit 1; }

wait ${EVAL16} || echo "A16 evaluation failed (see ${R16}/eval_tuning.log)"
CUDA_VISIBLE_DEVICES=0 experiments/short_clip/eval.sh A8 "${R8}/checkpoints/checkpoint_10.pt" > "${R8}/eval_tuning.log" 2>&1 \
  && CUDA_VISIBLE_DEVICES=0 experiments/short_clip/eval.sh A8-reset1 "${R8}/checkpoints/checkpoint_10.pt" --reset-every-frame >> "${R8}/eval_tuning.log" 2>&1 \
  || echo "A8 evaluation failed (see ${R8}/eval_tuning.log)"
echo "ALL DONE $(date '+%F %T')  A16=${R16}  A8=${R8}" | tee runs/short_clip/long_clip_state_usage_20261120.done
