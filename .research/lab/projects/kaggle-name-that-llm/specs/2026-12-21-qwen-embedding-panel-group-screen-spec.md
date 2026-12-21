---
date: 2026-12-21
project: kaggle-name-that-llm
type: spec
status: approved
tags: [kaggle, prompt-grouped, qwen-embedding]
---

# Qwen3-Embedding-8B panel-group CPU/GPU screen

## Goal and scope

Compare the Qwen3-Embedding-8B group IDs already used by Lightning V26 with its fixed TF-IDF groups for prompt-panel assignment on the same cached public-stack OOF. This is a local inference and CPU scoring screen; do not change the prepared V26 candidate, push a Notebook, start a Kaggle kernel, or submit.

## Fixed comparison

- Inputs: official train text, `tbn12321/ntl-stack-oof` v2 IDs/log-probabilities/folds, local `candidate08-qwen3-embedding-8b-kaggle-v1` model, and the public Apache-2.0 `qwen_groups.py` used by V26.
- First make a 72-row pilot (four complete prompt panels) at `max_len=512`, token budget 2048, and memory fraction `.70`. Keep the public grouping cap 18 and V26 `group_sim=.70` fixed. Estimate full 2,699-row time with a 20% margin; if the estimate exceeds six hours, stop after pilot.
- Start the full 2,699-row fold-isolated inference only if the pilot completes without OOM, produces finite 4,096-dimensional embeddings, peak GPU use stays below total VRAM minus `max(4 GiB, 25%)`, and host `MemAvailable` stays at or above 16 GiB. Preserve the same settings for all five held-out folds.
- Convert OOF natural-log probabilities to row probabilities with stable softmax before Hungarian assignment. Compare Qwen groups, the prior fixed TF-IDF groups, and row argmax using pooled/per-fold BA, class recall, ARI, homogeneity, completeness, group-size distribution, changed labels, prompt bootstrap (2,000, fixed seed), peak VRAM, elapsed time, and estimated 2,699-row runtime.
- No threshold, cap, or embedding settings are tuned. This is a train-distribution proxy, not exact V26 OOF or hidden-test evidence.

## Host and execution gates

- Host142 GPU0 only, fixed by UUID `GPU-135ac6e4-8006-058e-ae74-0bb708d0f143`. GPU1 was observed running a SAM2 user process, so leave it untouched. Set `CUDA_DEVICE_ORDER=PCI_BUS_ID`, pin `CUDA_VISIBLE_DEVICES` to the UUID, and limit visible GPU memory to `.70` (about 11.4 GiB); CPU offload is permitted for this pilot/screen.
- Recheck GPU0 processes/VRAM and `/proc/meminfo` immediately before launch. Keep at least 25% of GPU0 VRAM free and host `MemAvailable >= 16 GiB`. Run in an agent-created tmux session with `tee` logging. If any gate fails, stop before full inference, preserve pilot artifacts, and record the reason.
- The local model README identifies Qwen3-Embedding-8B as Apache-2.0; the grouping helper is copied from a public Apache-2.0 Kaggle Notebook. No external API, new training, or data beyond official train is used.

## Decision

The result may select a grouping signal for later local candidate work only. It cannot start or replace the one-at-a-time Kaggle candidate while ref `60195595` is pending. Record setup, resource gate, command, measured time/memory, metrics, and limitation in the current V26 candidate log.
