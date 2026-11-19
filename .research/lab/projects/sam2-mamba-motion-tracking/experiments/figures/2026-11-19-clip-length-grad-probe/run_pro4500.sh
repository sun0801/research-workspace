#!/bin/bash
# 2026-11-19: clip length 4, 8, 16 (and a try at 32) on GPU 1 (RTX PRO 4500, 32 GB), config A_v3 (adapter checkpointing),
# full backprop through the whole clip. All lengths on the same GPU so they compare with each other.
cd /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTORCH_ALLOC_CONF=expandable_segments:True
for nf in 16 8 4; do
  .venv-sam2/bin/python /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-19-clip-length-grad-probe/grad_probe_len.py --config A_v3 --checkpoint /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/A_v3_nockpt/20261027T154219+0900_1895c45/checkpoints/checkpoint.pt --clips 64 \
    --override scratch.num_frames=$nf --out /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-19-clip-length-grad-probe/data/grad_A_ep22_f${nf}_pro4500.json > /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-19-clip-length-grad-probe/data/grad_A_ep22_f${nf}_pro4500.log 2>&1 \
    || echo "nf=$nf failed (see log)"
done
