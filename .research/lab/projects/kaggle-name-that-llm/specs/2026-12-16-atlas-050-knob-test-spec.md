---
date: 2026-12-16
project: kaggle-name-that-llm
status: approved
tags: [spec, permissive, public-notebook, atlas]
---

# Aikh LoRA24/cl5 ATLAS weight 0.50 replay

## Objective

Measure whether changing only the paired-ATLAS duel weight from 0.44 to 0.50 improves the measured Aikh LoRA24/cl5 stack (ref `59928823`, Public `.743`). The candidate is Bigbag's public `ntl-0744-w050`, version 1; its own `.744` title-like label is not a verified score claim.

## Source and exact change

- Kaggle source: [bigbag1983/ntl-0744-w050](https://www.kaggle.com/code/bigbag1983/ntl-0744-w050), public version 1, visible source pulled 2026-12-16. The opening cell says “ATLAS duel weight 0.44 -> 0.50 (all else = 0.744 fork)”. Its metadata lists 15 public Datasets and 20 public Models, including the two Aikh merged LoRA24/cl5 assets.
- Compared with the candidate Aikh `.44` source, the 61 code cells match except `atlas_rules.py: WEIGHT = 0.44` becomes `WEIGHT = 0.50`. Preserve the rest of the inference code and inputs; only the private kernel identity/privacy metadata and this single weight differ.
- Search metadata reports a 2026-12-16 run while `get_notebook_info` and the pulled version-1 metadata report 2026-12-13. Treat the run date and any implied score as unresolved; do not describe `.744` as this setting's measured score.

## Gates and execution

1. Prepare a private T4 x2 kernel with Internet disabled and all public inputs attached. Run the visible three-row preview; validate all mounts, output IDs/order/schema/labels, and logs. Do not submit the preview artifact.
2. A visible preview may be prepared while the five daily full-scoring slots are used. Full scoring is limited to one private kernel replay after a slot returns. Compare its Public result with `.743` ref `59928823` and, if available, the `.44` replay ref `59955917`.
3. Run the full-scoring replay only if projected to fit Kaggle's 9-hour Notebook limit. The same stack's prior ref `59928823` reached COMPLETE within 7h39 total turnaround, but exact kernel execution time was unavailable; use this only as a projection anchor. Current T4 runtime remains unmeasured for weight 0.50.

## Rules and risk

- Before the upcoming private push, official Rules 2(a-b), 5(a), and 6(a) were read via Kaggle MCP on 2026-12-16: daily maximum five, up to two final submissions, winner open-source license obligation, and public/free or reasonable external-data conditions.
- The public inputs include `nuridudak/ntl-q14-lora-v4` with unclear `Other` license metadata. Under the user-approved 2026-12-15 permissive policy, Rule 6(a) was met by public/no-cost availability; residual license/provenance risk remains. No paid API or non-public data is used.

## Decision

**(a) 試す** as a visible-example preview candidate now; prepare it while today's 5/5 full-scoring slots are occupied. The single weight change is a useful parameter test on the current measured stack. Do not consume a full-scoring slot until one returns and runtime/asset gates are satisfied.
