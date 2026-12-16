---
date: 2026-12-16
project: kaggle-name-that-llm
status: approved-for-screen
tags: [spec, cpu, open-pool, oof]
---

# Open Pool v24 4-view SVC CPU screen

## Question

Does public Open Pool v24 improve the existing fixed 4-view SVC over the already measured v15 pool on the same prompt-grouped folds? The current discussion lead reports a provenance-cleaning gain for a different classifier, but does not name the source. This screen tests the documented v24 pool directly without assuming it is the same source.

## Data and provenance

- Dataset: `crtproduction/name-that-llm-open-pool`, latest version 24, 478,404 rows, CC BY-SA 4.0. Kaggle metadata lists public/no-cost access; its description says the source rows are openly licensed and describes source/fidelity filtering. Rules 6(a) was checked in the 2026-12-16 official review.
- Compare against the existing local v15 dataset and its saved OOF result. Do not use the Discussion author's unidentified pool or any train/test-derived labels.
- Kaggle CLI downloads and run outputs go to `/tmp`; no Kaggle Dataset, Notebook, or submission is created.

## Fixed comparison

- Reuse the existing `cpu-openpool-4view-svc-v15` runner/config from implementation revision `b31ce099423afcb1997b41ac8deae7c56437f634`; make no edits to the implementation repository. A temporary copy will change only the pool input directory, config `candidate_id`/version, and output directory.
- Preserve the 4-view vectorizers and LinearSVC, saved primary GroupKFold, 2,500 uniformly sampled pool rows per label, pool row weight 0.35, 0.40 prompt-similarity exclusion, and exact normalized-text exclusion. Do not read publisher `match_weight` or test data.
- Primary comparison: paired prompt bootstrap (2,000 replicates, seed 42) against v15 OOF predictions on the identical 2,699 rows. Continue to the already specified confirmation split only if the primary 95% CI lower bound is above zero. Adopt only if confirmation also has a positive lower bound; otherwise stop and record no-go.

## Resource and integrity gates

- CPU only, at most 4 threads (the unchanged v15 config's fixed value); process-tree RSS must stay below 32 GiB and host `MemAvailable` at or above 16 GiB. The runner already monitors both and saves per-fold checkpoints.
- Before starting, verify the pool files are complete, the v24 parquet row count is consistent with metadata, and the expected 18 labels are present. Preserve the source v15 artifacts and all running Kaggle jobs.
- Do not include large data, downloaded files, or generated OOF artifacts in Git. Record hashes only with verification command plus result and first 8 hex characters.

## Decision and risk

Run one fixed CPU screen. The pool maintainer's reported results are not independent validation for this classifier, and a better grouped OOF score is only a filter, not evidence of a Public LB gain. No hyperparameter tuning or submission is included.
