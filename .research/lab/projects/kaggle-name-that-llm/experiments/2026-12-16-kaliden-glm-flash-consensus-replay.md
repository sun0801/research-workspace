---
date: 2026-12-16
project: kaggle-name-that-llm
tags: [permissive, glm, flash, consensus, notebook-replay]
---

# Kaliden GLM/Flash + GPT consensus V6 replay

## Candidate and decision

- **Decision: (a) 試す** as a distinct permissive fallback for the final pair. Source: [Kaliden Aiarys, `0.737 | GLM vs Flash | GPT Consensus V6`](https://www.kaggle.com/code/kalidenaiarys/0-737-glm-vs-flash-gpt-consensus-v6), version link `scriptVersionId=382628595`. The author reports Public`.737`; this is source-reported and has no independent submission reference in the source table. The notebook is adapted from Kirill V27 and combines a GLM-5.3/Flash within-family classifier and GPT consensus. Its own version notes show the GLM-pair and GPT-consensus changes tied earlier`.737` versions at displayed precision.
- This pipeline is distinct from the current Aikh`.743` best and the three stronger full-scoring replays in flight. It may supply a different-family candidate if its public score/runtime gates hold. It is not selected over those candidates now.
- The new [reproduction audit](2026-12-16-source-audit-log.md) reports a separate author's Kirill V27 copy at`.725` versus the`.737` source claim. Treat Kaliden's`.737` as author-reported, not an expected repeat score; that gap lowers its priority until the stronger replays resolve.
- Pulled public source to `/tmp/ntl-kaliden-glmflash`; the private copy preserves the `.ipynb` unchanged and changes only kernel ID, title, and privacy metadata. The private metadata sets T4, internet off, one competition, 13 Datasets, 20 Model variations, and one Notebook source.
- Version check: Kaggle metadata identifies the pulled public Notebook as current v7; the`.737` markdown claim links to v6 (`scriptVersionId=382628595`). An explicit v6 pull compared against current v7 shows 95 cells in each and only cell 0 markdown differs; all 94 other cells, including all executable cells, match. The private preview was cloned from v7, so its inference code is the same as score-linked v6. The`.737` remains an author report without an independently mapped submission ref; current v7 metadata gives last-run time but no full-runtime evidence.

## Inputs, rules, and risk

- The full-inference code resolves and passes Qwen3-14B adapters/OQ4 assets and native Qwen3-Embedding-8B artifacts into the runner, in addition to public GLM, Flash, Kimi, GPT-classifier, and other model/data inputs. These are public Kaggle references; the 2026-12-15 delegation permits public unknown-license weights after Rules 6(a) is checked and residual risk is recorded. No paid API or private input is configured. Risk: multiple externally published weights and bundled artifacts have incomplete provenance/license descriptions, and a full run can establish execution but not eliminate a future award-stage license review risk.
- The source config sets a 7-hour main-run horizon and reserves a separate likelihood stage; the author describes this as fitting within Kaggle's 9-hour limit. No full runtime has been measured, so the 9-hour gate remains open.

## Private preview

- Created `suntree0801/private-kaliden-glm-flash-consensus-v6-20261216`, version 1, with `is_private=true`, T4, and internet disabled. Kaggle CLI `--mine` lists the exact private kernel. The first push attempt returned HTTP 400 because the title slug did not match the kernel ID; matching the title to the ID resolved it, and version 1 was created successfully.
- Pulled the saved private kernel and compared all 95 cells: cell types and source text are identical to the public v6. The private metadata retains the same sets of 13 Datasets, 20 Models, one Notebook source, and one competition; Kaggle reordered the source lists.
- The preview reached `COMPLETE`. Its log reports `Exact public format preview: True`, `Public example only`, and `Verified rows 3`. The downloaded `submission.parquet` has columns `id, model` and three unique IDs with class labels from the CPU character-ngram preview classifier. This is the visible-sample FAST_COMMIT path; full model inference and runtime were not exercised.
- Artifact integrity: 一致, `sha256sum -c`, prefix8 `8ec476c3`.

## Full scoring gate

- As of the 13:01 JST submission poll, Dennis ref`59940647`, Kozy ref`59943942`, and V65-refine ref`59945668` were all `PENDING`. This candidate is prepared but has not been full-scoring-submitted. Wait for those results and available weekly GPU quota, then run at most one full scoring if this remains a useful diverse final-pair candidate. Compare with current Public best`.743` and medal estimate`.733`; do not tune this source after the result. Record the actual Public/Private scores and runtime separately from the author's`.737` claim.
