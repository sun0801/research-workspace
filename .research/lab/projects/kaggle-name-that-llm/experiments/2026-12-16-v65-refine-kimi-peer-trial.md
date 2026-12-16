---
date: 2026-12-16
project: kaggle-name-that-llm
tags: [permissive, kimi, notebook-replay]
---

# V65 Kimi peer-evidence refinement replay

## Candidate and decision

- **Decision: (a) 試す**, under [the short trial spec](../specs/2026-12-16-v65-refine-kimi-peer-evidence-spec.md). Source: [Alaricer `ntl-fork-v65refine`, v1](https://www.kaggle.com/code/alaricer/ntl-fork-v65refine), based on [Lightning V65](https://www.kaggle.com/code/lightningv08/0-743-qwen3-8-27b-kimi-paired-atlas).
- The source reports prompt-grouped OOF over ten assignments: Qwen-only mean recall `.6743172→.6753567` (`+.0010395`), while six-reader-pool mean recall falls `.6705491→.6694750` (`-.0010741`). These are author-reported OOF figures; this exact Notebook version has no mapped LB score. One private replay tests its bounded same-prompt Kimi/peer adjustment as a distinct final-pair option.
- Pulled source comparison against Lightning V65 identified four changed modules only: added `final_review.py`; modified `duel_apply.py`, `infer.py`, and `sibling_variant.py`. Other embedded reader modules and input references match the parent. The candidate's `infer.py` adds lexical-cluster bookkeeping used by the final review; the new review is limited to same-family Claude/Gemini pairs and a 0.5% flip cap. No model call or training is added.

## Inputs, rules, and risk

- Kaggle metadata shows a T4 GPU, internet disabled, 13 Datasets, 20 Model variations, one Notebook source, and the competition attachment. All 13 Dataset versions returned `Ready` from Kaggle metadata. Model metadata identifies Apache 2.0 Qwen bases and describes the Kimi, GLM, and Llama licenses in their public source pages.
- The attached public inputs also include three `jinghengwu` IQ3 datasets marked `Unknown` with blank descriptions, `nuridudak/ntl-q14-lora-v4` marked `Other` with a blank description, and a mixed-license artifact bundle. These are publicly available Kaggle inputs for this competition; per the 2026-12-15 delegation, Rules 6(a) was checked in today's official-status gate and the residual provenance/license risk is accepted and recorded. No paid API, private input, or paid data is used.
- Risk: the author's OOF lift is small and reverses on the six-reader pool; the exact version's full runtime and Public score remain unverified. The `.743` figure is the parent claim and our separate Aikh replay result, not this candidate's score.

## Private preview and next gate

- Local candidate `notebooks/ntl-private-v65refine-kimi-peer/` copies the pulled Notebook byte-for-byte; only kernel metadata ID/title/privacy were adjusted. The candidate is configured private, T4, and offline. Kaggle CLI warned that the title slug does not exactly resolve to the requested ID; it nevertheless created `suntree0801/ntl-private-v65-refine-kimi-peer` version 1 and returned its kernel URL.
- 2026-12-16 around 10:50 JST: version 1 was pushed as a private preview. Immediate CLI status: `KernelWorkerStatus.RUNNING`. Notebook cell 3 checks the exact three-row public-format sample and selects `FAST_COMMIT`; in that path the visible output is format-only, while full inference and mount checks are skipped. Do not treat preview completion as full-path/runtime evidence.
- Wait for `COMPLETE`, then inspect the remote privacy/resource/input metadata and output Parquet IDs/order/labels. Before at most one full-scoring submission, refresh the daily official/rules/quota/slot gates and assess the active Kozy/Dennis queue. Compare Public against Aikh v38 `.743`, Kozy V51 `.741`, and the estimated medal boundary `.733`; runtime over 9 hours or score below `.733` rejects this exact version without tuning.
