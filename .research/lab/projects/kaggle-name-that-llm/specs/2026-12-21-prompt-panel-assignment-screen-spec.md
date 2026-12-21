---
date: 2026-12-21
project: kaggle-name-that-llm
type: spec
status: approved
tags: [kaggle, prompt-grouped, postprocessing]
---

# Prompt-panel assignment CPU screen

## Purpose

Evaluate whether one-to-one label assignment within each known prompt panel improves a strong existing public OOF stack. This is a CPU-only screen and does not alter a Kaggle Notebook or submission.

## Inputs and method

- Use cached `strong-stack-oof-v2/stack_oof.npz` (`lp`, `y`, `folds`, `ids`, `labels`) and local official `train.csv`. The source OOF was previously checked as 2,699 rows with five prompt-grouped folds; align through exact `id` values before use.
- Confirm each `prompt_id` maps to exactly one OOF fold and report group sizes. The cached `lp` values are natural-log probabilities: convert each row to probabilities with stable softmax, then use SciPy Hungarian assignment to maximize the summed probabilities, assigning each class at most once. The one 17-row panel uses rectangular assignment without filling a missing row.
- Compare against row-wise argmax on identical rows. Report pooled balanced accuracy, per-fold balanced accuracy, changed prediction count, and class recalls. Do not tune penalties or weights on this screen.

## Decision gates

- If assignment does not improve pooled and fold-level results consistently, record (b) and stop.
- If it improves OOF, retain it as a **proxy-screen result only**. It is not a submission candidate until the hidden test prompt panels can be reconstructed reliably without labels and an offline runtime within 9 hours is supported. The public Discussion's weak-baseline result is not evidence of transfer to this stack.

## Label-free grouping proxy

- Check the public TF-IDF grouping path used by the hhhhhhyc `.756` family on train text with `prompt_id` hidden: English stop words, sublinear TF, `min_df=2`, `max_df=0.05`, capped average-linkage clustering with cap 18 and the published `adapt_thr=0.15`. Keep this threshold fixed; do not tune against the true groups.
- Report clustering agreement with true `prompt_id` (ARI, homogeneity, completeness), inferred group-size distribution, and prompt-panel Hungarian BA using inferred groups. This is a train-distribution proxy only; test prompts are different.
- Run the same fixed TF-IDF grouping on the official test text without labels and report only cluster count/size distribution. This is a descriptive feasibility check and must not be presented as measured grouping accuracy.
- If inferred grouping adds little to the strong OOF, stop this path. If it remains promising, keep it on hold until a separate test-panel grouping and 9-hour offline runtime gate can be shown.

## Safety and scope

- CPU only, no model training, no GPU, no Kaggle write, no external data addition. Read-only inputs remain unchanged.
- Save the screen script and report under `artifacts/public-stack-local-validation-v1/prompt-panel-assignment-screen-20261221/`; record the actual command, elapsed time, metrics, and decision in the corresponding experiment log.

## Evidence source

- Discussion 770705, “Open Pool v22 Audit …” (read 2026-12-21): reports Hungarian assignment on a weak surface baseline and explicitly conditions use on a one-per-class test panel. The method is evaluated independently here because the reported `0.4745` is not transferable to the strong stack.

## Objective correction (2026-12-21)

The first screen version passed cached log-probabilities directly to Hungarian assignment. That differs from the candidate's probability-sum objective. Corrected evidence is in `specs/2026-12-21-v26-heldout-panel-screen-spec.md` and its artifact report; the earlier `.9363` known-prompt and `.9022` inferred-group scores are superseded, not comparable candidate results.
