---
date: 2026-12-20
project: kaggle-name-that-llm
type: spec
status: authorized
tags: [kaggle, qwen3-4b, claude-classlm, prompt-grouped]
---

# Qwen3-4B Claude Class-LM add-on pilot

## Authorization and rationale

This short GPU comparison is authorized by the main spec's 2026-12-15 delegation rule for new comparisons after a short spec is written. No paid API/resource or public post is involved.

Gatewood's public strong-stack OOF lab reports that a Claude class-LM blend at weight 0.2 improved nested balanced accuracy by 0.0026 in all folds. The candidate-specific OOF files are not public, so that figure is a lead rather than an independently reproduced result. The associated model asset is `yurimizuki99/ntl-claude-classlm-4b` v1 (CC0-1.0); use Qwen3-4B-Base (`qwen-lm/qwen-3`, Transformers `4b-base`) under the Qwen team's Apache-2.0 open-weight license. The adapter's training-corpus details are not documented; Rules 6(a) is checked below and this provenance limit will stay in the experiment log.

## Objective and scope

Measure whether five-class Claude likelihood features from this adapter add useful, prompt-grouped evidence to the current `.754` public stack, with a same-feature screen against Dennis V42 OOF. This is an independent local adaptation; it must not be described as reproducing Gatewood's private candidate OOF.

Files may be added only in the external Kaggle repository `scripts/` and ignored `artifacts/`, plus the dated experiment log and README. Do not modify or push a Kaggle Notebook during the pilot. The inputs are Qwen3-4B-Base, the CC0 adapter/head/reference files, and competition `train.csv`; no test labels, paid source, or other data are used.

## Rules and license gate

The official competition Rules 6(a) allow external data when it is publicly available and equally accessible to participants at no cost, or meets the Rules' reasonableness criteria. The adapter files are a public Kaggle CC0 dataset; Qwen3-4B-Base is publicly available under Apache 2.0. This satisfies the availability/cost gate. The adapter's training corpus is unspecified, so record that as a provenance risk and do not add any unlisted private or paid material.

Official source: [Name That LLM Rules](https://www.kaggle.com/competitions/name-that-llm/rules); [QwenLM Qwen3 license statement](https://github.com/QwenLM/Qwen3#license-agreement).

## Stage 0: Host142 pilot and resource gate

- Prefer Host142 GPU0 (A4000, 16 GB) to match Kaggle T4 VRAM. Use only after the immediate local process, UUID, free-VRAM, utilization, and host `MemAvailable` gate in the main spec passes. Do not SSH to Host142. Set `CUDA_DEVICE_ORDER=PCI_BUS_ID` and pin the chosen GPU by UUID. Keep Host142 GPU1 available for the scheduled two-GPU Kimi extraction.
- Require no competing process on the chosen GPU, at least `max(4 GiB, 25% of total VRAM)` free reserve after measured peak, and host `MemAvailable >=16 GiB`. If any condition fails, do not start.
- Merge the public LoRA into Qwen3-4B-Base as `W += 2.0 * B @ A` (FP32 accumulation, then cast to model dtype), and compute token log-probabilities under each of the five class prefixes for up to 288 passage tokens. The 70-feature layout is the five-class extension of the public class-tagged LM reader: per class, 12 summaries of its token log-probability minus the per-token five-class mean (mean, standard deviation, percentiles 10/25/50/75/90, first 16/32/64-token means, second-half mean, and tokenwise winning share), plus 10 pairwise mean-difference t-like scores. This exact feature reconstruction is a hypothesis until validated against the artifact reference. Apply the saved mean/scale and linear softmax head only for compatibility checking. First reproduce the 8 public reference rows from `claude_classlm_reference.json`; all 70 features and class probabilities must be finite and probabilities must be within the reference's `tol_p=0.05`, with matching argmax on every row. Then time at least 64 train passages across 16 prompt groups and record rows/sec, tokens/sec, peak allocated/reserved VRAM, and RAM.
- Use the adapter's `claude_classlm_head.json` only for this compatibility check. Do not use its fixed fitted coefficients for OOF scoring because the fold provenance is not given.

## OOF evaluation and adoption gate

- Extract label-free 70-dimensional features for all 2,699 train passages, with a 288-token cap. Keep row IDs aligned exactly to `train.csv`.
- For each fold, fit any five-class standardization/logistic head (`C=0.02`) on fold-train passages from the five Claude classes only. Verify that no `prompt_id` crosses train/validation. The held-out labels are used only after predictions are fixed.
- For the independent adaptation, convert the fold-local head output to five-class `predict_log_proba`, center each row by its five-class mean, then add `0.2 * centered_log_probability` to the corresponding five Claude columns of the baseline logits. Apply this fixed weight once, with no sweep, to (a) the CC0 strong-stack OOF v2 and (b) the existing Dennis V42 primary/confirmation OOF. Gatewood's public lab does not expose the candidate OOF or state the class-LM merge line; its visible `LP[:, idx] += w * (cand - cand.mean(...))` is for a separate TF-IDF family head. Therefore this formula is a documented local adaptation, not a claim to reproduce Gatewood's exact class-LM blend. Report baseline and augmented balanced accuracy per fold and pooled, plus changed rows and rescued/regressed errors. Treat the strong-stack OOF as a ranking screen only: its README says only the combiner is OOF and estimates about 0.04 optimism versus LB.
- Continue to a private Notebook preview only if reference compatibility passes, the added component improves pooled BA in both the strong-stack screen and at least one V42 split with no material regression in the other V42 split, and the measured throughput projects the added hidden-test stage to at most 30 minutes with a combined full pipeline estimate at or below 8 h 30 min. The 30-minute reserve is against Kaggle's 9-hour limit.
- If any gate fails, record the finding and do not submit this component. If all gates pass, make one private preview and one full-scoring submission at most, after the normal rate/quota/Rules/privacy/runtime checks. Do not infer LB gain from OOF alone.

## Distinction from current runner

This adds one independent 4B model's five-class likelihood features and a fold-local head. It does not alter the Kimi/V42 runner, the 18-class baseline scores, or the existing `.754` Notebook. Stage 1 Kimi work continues independently; the pilot must finish and release GPU0 before the later two-GPU Kimi extraction begins.
