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
- 2026-12-16 around 10:50 JST: version 1 was pushed as a private preview. Immediate CLI status: `KernelWorkerStatus.RUNNING`; at 11:20 JST it became `COMPLETE`. The CLI warned that the title does not resolve exactly to the kernel slug, but the requested ID and URL resolved and the private kernel ran.
- Preview output: `variant-proof.json` reports `visible_preview=true`, three rows. `submission.parquet` has columns `id, model`, three unique IDs in the expected local test order, and labels in the official training label set. Hash validation: 一致, `sha256sum -c`, prefix8 `8ec476c3`. Preview log reports `Exact public format preview: True`, `Verified 34 data, output and model mounts`, then `Public example only`; the run took about 25 seconds. Remote metadata is private/T4/offline and its Dataset, Model, Notebook, and competition source sets match local metadata (13/20/1/1); Model source ordering differs but set membership is identical. The four modified modules in the remote output match the local Notebook source byte-for-byte after notebook writefile newline handling.
- `FAST_COMMIT` validates mounted inputs and the visible output contract, but does not execute full inference or `final_review.py`, nor establish full runtime. The 9-hour limit remains a hard gate.

## Full-scoring submission

- 2026-12-16 11:23 JST pre-submit gate: rate guard 5h 90% / weekly 81%; Kaggle GPU quota `0.29/30h` used, `29.71h` remaining (refresh 2026-12-19 09:00 JST); two submissions were already in the Dec 16 UTC bucket, leaving three slots. Kozy ref`59943942` and Dennis ref`59940647` were both `PENDING`. Official MCP reported 9,790 teams, Public top`.842`, deadline 2027-01-14 23:59 UTC, new-entry deadline 2027-01-06 23:59 UTC, Notebook-only, max five daily and up to two final submissions. Rules 2(b), 5(a), 6(a) were reread: winning code must use an OSI-approved non-commercial-restrictive license, incompatible input-data/model licenses are excepted, and external data must be public/equally accessible at no cost or meet Reasonableness. No clearly prohibited action applies to this replay.
- Queue/quota decision: run this one distinct V65-refine full scoring alongside the two unrelated pending jobs. The `29.71h` weekly quota covers three 9-hour caps; residual risk is queue delay and the candidate's unmeasured end-to-end runtime. Compare Public with Aikh v38`.743`, Kozy V51`.741`, and medal estimate`.733`; reject this exact version if runtime exceeds 9h or Public is below`.733`, with no tuning pass.
- Submitted private kernel `suntree0801/ntl-private-v65-refine-kimi-peer`, version 1, once at 11:25 JST. Ref`59945668` is `PENDING`; Public/Private scores are blank. Kaggle reports two daily slots remaining. No same-kernel repeat; next check follows the 30-minute job-monitor cadence.

- 2026-12-19 13:41 JST reconciliation: authenticated Kaggle CLI reports ref`59945668` `COMPLETE` with the 9-hour runtime limit exceeded; no score. Exact elapsed execution time is not exposed, so runtime is recorded as over-limit, exact duration unmeasured. Do not resubmit this version.
