---
date: 2026-12-16
project: kaggle-name-that-llm
tags: [public-source-audit, permissive]
---

# Public Notebook audit — 2026-12-16

- 00:10 JST | [Ozertuu Residual Sibling Gating + PB115 Hybrid](https://www.kaggle.com/code/ozertuu/0-730-residual-sibling-gating-pb115-hybrid), v130; latest run Dec 12 | Kaggle notebook metadata/source + latest session output inventory | **(b) 試さない** | Metadata is T4/offline and lists 13 Datasets/20 Models, including Q14 `Other` and GLM/Flash assets; code/title describes `.730+`, but no output ties that claim to v130 and the output contains code files plus `submission.parquet`, no runtime record. Source has no explicit 9h deadline/cap. It is a large V51-derived stack with an unmeasured runtime, while the V51 fork is already in the hidden runtime gate with a higher `.741` source claim. Unknown-license risk is accepted by current policy and is not the reason for this decision. Revisit only if the candidate’s exact score and a ≤9h runtime basis are established and the active V51 comparison leaves a useful gap.
- 00:10 JST | [Aevion Labs Dual Family Prompt Matching](https://www.kaggle.com/code/aevionlabs/ntl-lb-0-741-dual-family-prompt-matching-aevion), v11; latest run Dec 12 | Kaggle notebook metadata and version table in source | **(c) 保留** | Metadata marks the Notebook private. Its own table records V1`.734`, V2`.737`, V3 “scoring”; it does not substantiate the `.741` title. It cannot serve as a public-code-sharing candidate while private. Revisit if it becomes public and V3’s exact score is confirmed.

Search also surfaced lightningv08 `.743`, but that exact derivative/runtime concern was already recorded as **(b) 試さない** on 2026-12-15; no new code/result evidence appeared, so that decision stands without a duplicate entry. Current policy: keep the live V51 and V27+Native full-runtime submissions as the priority comparisons; no new Notebook is selected from this audit.

- 00:29 JST | [Roman Rozen IceFire v3](https://www.kaggle.com/code/romanrozen/ntl-icefire-v3), current Notebook version 2; last run 2026-12-12 15:30 UTC | Kaggle metadata and full Notebook source, including score ladder, GLM-head change, and runtime plan | **(b) 試さない** | The source describes the`.719` Guarded Fable Return as its parent and the v3 change as a 320-token GLM head plus a refit clock; it gives no completed score for v3. The`.745` value appears only as a plot-axis limit, not a result. Its T4/8.8h plan is static, and the source does not establish a gain over the active V51/V27+Native comparisons. Revisit only if an exact v3 score or independent OOF evidence shows a material gain. No fork, push, or submission.
