#!/usr/bin/env bash
# C1 (spec 2026-11-17): 6 conditions in sequence on GPU 0 (RTX A4000). Run from anywhere; ~10-12 h in total.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
cd /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
OUT=runs/latent_corr/c1/20261118
mkdir -p $OUT
for c in softmax identity raft dis base3 base9; do
  [ -f $OUT/$c/c1_meta.json ] && continue
  echo "$(date -Is) start $c" | tee -a $OUT/run.log
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD:$D .venv-sam2/bin/python $D/c1_eval.py \
    --wswap $c --out-dir $OUT/$c 2>&1 | tee $OUT/$c.log
  echo "$(date -Is) done $c" | tee -a $OUT/run.log
done
.venv-sam2/bin/python $D/c1_summarize.py --runs $OUT --out $D/data/c1_summary.md
