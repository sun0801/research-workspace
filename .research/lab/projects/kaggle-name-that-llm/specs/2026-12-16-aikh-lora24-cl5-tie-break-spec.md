---
date: 2026-12-16
project: kaggle-name-that-llm
status: active
tags: [spec, permissive, public-notebook, tiebreak]
---

# Aikh LoRA24 + cl5 tie-break private replay

## Question

Does Aikhmelnytskyy's public `0-744-qwen27b-kimi-paired-atlas-tiebreak-lora24-cl` improve the already measured permissive `.743` Aikh v38 replay with ATLAS weight `.40→.44`?

## Candidate and scope

- Parent: `aikhmelnytskyy/0-744-qwen27b-kimi-paired-atlas-tiebreak-lora24-cl`, latest public source listed 2026-12-15 20:39 UTC; its title claims `.744`, which is unverified here. Its documented base is lightningv08 V65 version 65 (`scriptVersionId=382980027`), public `.743`; current local benchmark is Aikh V38 ref `59928823`, Public `.743`.
- Compare as `permissive`. The private Aikh v38 benchmark already contains the same LoRA24/cl5 workers and uses the same 15 Dataset, 20 Model, one Kernel, and competition inputs. A cell-by-cell source and metadata comparison found the latest public `.744` Notebook differs from v38 only in `atlas_rules.py`, where ATLAS weight changes from 0.40 to 0.44. This is a direct one-setting variant of our measured `.743` Aikh pipeline.
- Pending Dennis v42 ref `59940647` also uses ATLAS 0.44, but its private Notebook has 54 cells and 13 Datasets and omits the two merged Aikh datasets and LoRA24/cl5 workers. It is a different pipeline, so the Aikh replay tests the weight change on the current `.743` stack.
- A 3-row private visible-example preview was started with Internet disabled and T4 x2. After verifying its mounts/output, run one private full-scoring comparison only if the candidate is projected to finish within 9 hours. Compare its Public result with Aikh v38 ref `59928823` (`.743`) and interpret alongside Dennis v42.
- Create a private Kaggle copy with the notebook source unchanged. Only kernel ID/title/privacy metadata may differ. Internet remains disabled; use Kaggle T4 x2.
- Stage 1 is the ordinary visible-example preview (three official public rows), with a 20-minute timeout. Check every attached input, preview output IDs/schema/labels, and run logs. Do not run the full scoring path in this preview.
- If the preview passes, inspect the exact resolved source version and estimate total hidden runtime. Continue to one private full-scoring run only if all assets resolve and the expected runtime is within 9 hours; preserve the parent's inference code and settings. Submit only after the kernel is COMPLETE and the full output is validated.

## Rules and provenance

- Rules 2(b), 5(a), and 6(a) were checked against the official Rules on 2026-12-16. The public Kaggle datasets/models are available at no cost and the notebook has internet disabled. Unknown or `Other` license metadata on public Kaggle assets is allowed under the 2026-12-15 user-approved policy after Rule 6(a) and risk are recorded.
- The input list includes `nuridudak/ntl-q14-lora-v4` and other public model/data assets without clear license statements. This is a permissive candidate; the residual licensing/provenance risk is retained in the experiment log. No paid API or non-public asset is used.

## Decision gate

- Use current Aikh V38 Public `.743` as the comparison score. The `.744` title is not evidence of improvement until our own public submission completes.
- Current decision: **test the one-setting variant**. The `.744` title claim is unverified; the outcome will provide an independent score for ATLAS `.44` on the already measured Aikh V38 stack.
- Runtime evidence: the earlier Aikh v38 submission was accepted at 01:53 JST and reached `COMPLETE` by 09:32 JST (7h39 total turnaround; exact kernel execution time is unavailable). The latest Notebook uses the same code/inputs except the ATLAS weight, while its code caps tie-break work at 30 minutes and the 9-hour scoring limit remains. Treat 7h39 as a projection anchor, not a runtime measurement.
- Risks: the `nuridudak/ntl-q14-lora-v4` asset is `Other` with unclear license detail. The user-approved permissive policy allows public no-cost Kaggle inputs after Rule 6(a), with this residual risk recorded. The private preview does not prove full hidden runtime or score.
