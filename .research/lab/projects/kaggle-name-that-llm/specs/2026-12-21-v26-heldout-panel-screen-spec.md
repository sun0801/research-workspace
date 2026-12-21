---
date: 2026-12-21
project: kaggle-name-that-llm
type: spec
status: approved
tags: [kaggle, prompt-grouped, postprocessing]
---

# V26 held-out prompt-panel screen

## Purpose

Check whether the fixed label-free TF-IDF grouping used by Lightning V26 can recover panels for prompts excluded from fitting the grouping, before considering its Hungarian postprocess for the private candidate.

## Method

- Inputs: local official `train.csv` and cached `strong-stack-oof-v2/stack_oof.npz`, aligned by exact IDs. Use the existing five prompt-grouped folds and all OOF probability rows.
- For each fold independently, hide `prompt_id` and labels while constructing TF-IDF groups from held-out response text only. Match V26's fixed vectorizer (`sublinear_tf=True`, English stop words, `min_df=2`, `max_df=.05`), public `capped_agglo` helper, cap 18, and threshold `.15`. Do not tune settings.
- The cached `lp` array contains log-probabilities. Convert each row with stable softmax before Hungarian assignment, matching the candidate's objective on final probabilities; use argmax from the same rows as baseline. Evaluate inferred group agreement against `prompt_id` only after grouping. Report pooled BA, each fold, class recalls, group sizes, changed labels, ARI, homogeneity, completeness, and CPU elapsed time.
- Report panel-level predicted label diversity and exact panel accuracy as descriptive diagnostics. Also calculate a paired prompt-group bootstrap for the held-out assignment delta (2,000 resamples, fixed seed); this quantifies split variability on the proxy only.
- Treat this as train-distribution generalization evidence only. It is not exact V26 OOF, hidden-test evidence, or proof of Kaggle runtime. Do not use held-out labels to construct groups or tune any setting.

## Gate and safety

- CPU only; do not start GPU, Kaggle push, kernel, or submission work. Keep existing artifacts unchanged and save new script/report in `artifacts/public-stack-local-validation-v1/v26-heldout-panel-screen-20261221/`.
- If assignment fails to improve pooled BA and at least four of five folds, keep the V26 add-on on hold. If it improves, retain it as a candidate for one later Kaggle run only after V22 ref `60195595` is terminal and the existing offline/runtime gates are reviewed.
- Record command, timings, metrics, caveats, and the decision in `experiments/2026-12-21-lightning-v26-verified-trial.md`.
