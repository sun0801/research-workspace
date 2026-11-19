#!/bin/bash
# 2026-11-19: clip length 4 and 8 on GPU 0 (RTX A4000, config A_v3 = A with activation checkpointing).
# 16 frames does not fit in 16 GB (OOM in MambaCell._step); 32 neither.
cd /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_ALLOC_CONF=expandable_segments:True
for nf in 8 4; do
  .venv-sam2/bin/python /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-19-clip-length-grad-probe/grad_probe_len.py --config A_v3 --checkpoint /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/A_v3_nockpt/20261027T154219+0900_1895c45/checkpoints/checkpoint.pt --clips 64 \
    --override scratch.num_frames=$nf --out /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-19-clip-length-grad-probe/data/grad_A_ep22_f${nf}_a4000.json > /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-19-clip-length-grad-probe/data/grad_A_ep22_f${nf}_a4000.log 2>&1
done
