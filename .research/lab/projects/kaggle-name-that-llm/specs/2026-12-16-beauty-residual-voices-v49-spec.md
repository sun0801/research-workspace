---
date: 2026-12-16
project: kaggle-name-that-llm
tags: [spec, permissive, notebook-replay, glm]
---

# Beauty in Residual Voices v49 private replay

## Decision and basis

Try one private, unchanged-code replay of public Kaggle Notebook `prvsiyan/beauty-in-residual-voices`, version 49. This is a GLM-likelihood / multi-reader route, materially different from the Aikh tie-break replay and the V27+Native candidate. The author reports an official `.734` replay of the `.733` GLM ramp stack and maps `nex4` to submission `59742462` at `.734` and `cover100` to `59742408` at `.732`; those refs and score-to-v49 mapping have not been independently verified. This trial measures the exact current v49 fork against our Public `.726` baseline (`59904027`) and medal-zone boundary `.733`.

## Scope

- Source: [public Notebook v49](https://www.kaggle.com/code/prvsiyan/beauty-in-residual-voices), T4, Internet disabled. Create one private copy. Change only kernel identity/title/privacy metadata; preserve Notebook cells and source attachment versions. No inference, score, or post-processing changes.
- Private preview gates: verify the source diff is metadata-only; all declared mounts are available; preview finishes; `submission.parquet` has `id, model`, expected visible IDs, unique IDs, and labels from official train. Record that its `FAST_COMMIT` path is format-only and does not prove full inference/runtime.
- If preview gates pass, perform at most one Notebook-based full scoring submission after rechecking the rate guard, official Rules, GPU quota, and daily limit. Do not upload a locally generated prediction file. Require `COMPLETE` within the Notebook's 8.8-hour internal deadline / competition's 9-hour limit; compare its Public LB to `.726` and the current medal boundary. Do not repeat this exact v49 if it fails or scores below `.733`.

## Resource and external-input gates

- Notebook metadata requests a T4 with Internet disabled. The source sets a 7-hour base-stage budget, then a global 8.8-hour deadline for the final GLM likelihood stage; its reported two-model full-coverage cost is about 1.93 hours, which excludes the other stages. These are source estimates and guards, not a measured v49 full runtime.
- The current Notebook lists 23 Datasets, 15 model variations, and 10 Notebook inputs. Exact Public-group searches returned all 23 Dataset refs; Kaggle metadata marks each `Ready`. Identified licenses include CC BY 4.0 for `prvsiyan/prvsiyans-extended-name-that-llm-dataset` v14 and Apache 2.0 for `pjmathematician/ultrabert-380m-ntl` v1. The source also loads public Kaggle assets marked `Unknown` or `Other`, including GLM segments, OQ4 and Qwen3.5 weights. Model-variation metadata was not available through Kaggle MCP (`models.get` denied). Under the user's 2026-12-15 delegation decision, use only publicly accessible, no-cost Kaggle assets allowed by Rules 6(a); do not use paid APIs, private/unavailable data, or nonpublic assets.
- Residual risk: public access does not establish a compatible license or complete provenance for the `Unknown`/`Other` assets. The `.734` claim is author-reported and does not establish the exact score of v49. The model-stage runtime estimate omits complete Notebook overhead.

## Validation record

Use the Kaggle private preview's mount/output logs, exact source-vs-fork code-cell comparison, and Kaggle CLI submission status/LB score. Log the actual Notebook version, preview result, full-run wall time, submission ref and Public score. No local GPU training is part of this trial.
