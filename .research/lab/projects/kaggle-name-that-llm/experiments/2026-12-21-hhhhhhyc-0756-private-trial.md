---
date: 2026-12-21
project: kaggle-name-that-llm
source_notebook: hhhhhhyc/ntl-0756-pf-v1
source_version: 1
tags: [public-notebook, private-fork, runtime, score-validation]
---

# hhhhhhyc `.756 pf v1` private trial

## Candidate and evidence

- Source: [NTL 0756 pf v1](https://www.kaggle.com/code/hhhhhhyc/ntl-0756-pf-v1), Notebook id `153534728`, version 1. The title claims Public `.756`; no submission ref has been mapped to this version. The Notebook text names Paysis `.752` as its source score and changes the NF4 reader coefficient from `2.0` to `2.2`, with native share `.40` and ATLAS coefficient `.44`.
- The source text says the scoring path uses the full pipeline offline on 2×T4. Its public `variant-proof.json` is `visible_preview=true`, 3 rows, so that output is format evidence only and does not verify `.756` or full runtime. The Notebook detects `KAGGLE_IS_COMPETITION_RERUN` and disables the 3-row preview path in competition reruns.
- The candidate has the exact same 19 Dataset, 20 Model, 1 Kernel and competition reference sets, GPU-enabled and Internet-off settings as our completed `.754` ref `60117685`. That completed scoring run is an operational runtime precedent, not a runtime measurement for this exact code.
- Rules 2.6(a) was read from the official Competition Rules on 12/21. External assets are public on Kaggle and available without payment; that supports use under the external-data availability condition. The license of the `nuridudak/ntl-q14-lora-v4` adapter and some other model assets is not stated, so retain that provenance/license risk under the user-approved unknown-source policy. No paid API or private data is used.

## Private draft and preview

- Prepared `notebooks/ntl-private-hhhhhhyc-0756-pf-v1-20261221/` with the original Notebook bytes and source asset references unchanged. The inherited `id_no=153534728` was removed. The first push mistakenly set the unsupported metadata key `private=true` while leaving Kaggle's actual `is_private=false`; v1 was briefly public. No scoring submission was made. The Notebook and its dependencies are copies/references from public Kaggle assets; no private data or secrets were added.
- `sha256sum -c /tmp/ntl-0756-pf-source.sha256` returned `ntl-0756-pf-v1.ipynb: OK`; prefix8 `3281bc81`.
- At 01:20 JST, changed metadata to `is_private=true` (removed the unsupported `private` key) and pushed version 2. A fresh CLI pull and Kaggle MCP `get_notebook_info` both confirmed remote `is_private=true`, Internet off, and GPU enabled. Current version 2 status remains `QUEUED`; no scoring ref has been created or submitted.
- At 01:22 JST, checked the cached `strong-stack-oof-v2/stack_oof.npz`: it contains only aggregate `lp`, `y`, `folds`, `ids`, and `labels` arrays. It has no NF4-reader component scores, so the candidate's coefficient 2.0→2.2 change cannot be recomputed from this cache. The remaining score check therefore requires the candidate's own full competition rerun; do not substitute aggregate OOF BA as evidence for this version.

## Decision and next gate

- Try one private version because the `.756` claim is the strongest recent public lead above ref `60117685` `.754`, the code provides a full competition-rerun path, and a prior completed candidate used the same exact asset mounts and GPU/network settings. Treat `.756` as unverified until our own scoring result returns.
- Once preview reaches `COMPLETE`, inspect mount count, `submission.parquet` row count/order/labels and run proof. Before one full-scoring submission, repeat rate guard, weekly quota, active-ref and daily UTC submission checks. Risk: exact full runtime is unmeasured; reject/stop if available evidence indicates the 9-hour cap is exceeded. Do not submit a duplicate version.
