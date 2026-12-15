---
date: 2026-12-16
project: kaggle-name-that-llm
source_notebook: aikhmelnytskyy/0-743-qwen27b-kimi-paired-atlas-tiebreak
source_version: 38
tags: [private-replay, permissive, notebook-trial]
---

# Aikh v38 tie-break candidate trial

## Selection and scope

- The source reports `.743` for parent Lightning V65; that score is not mapped to Aikh v38. v38 adds LoRA24/CL5 readers only for difficult same-family sibling ties. The reported component OOF values do not establish full-pipeline gain. One private replay was selected under the [approved spec](../specs/2026-12-16-aikh-0743-tiebreak-trial-spec.md) to measure its own score/runtime independently of the active V51 and V27+Native candidates.
- Pulled the exact public v38 Notebook to `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/ntl-private-aikh-0743-tiebreak/`. Inference code cells were left unchanged. `sha256sum <notebook.ipynb>` returned prefix `d8865742`; this records the local pulled file, not an independent comparison hash.
- Dataset/model attachments are preserved in the Kaggle repo's `kernel-metadata.json`: 15 datasets, 20 versioned model sources, one kernel source, and the competition data. The two Aikh merged-part datasets were checked through Kaggle metadata: both public, dataset version 1, CC0. Kaggle resolved input version IDs in private kernel version 1 metadata.

## Private preview

- On 2026-12-16 01:08 JST, the pre-push gates passed: rate guard 5h 87% / weekly 88%; GPU quota 29.98h remaining (refresh 2026-12-19 09:00 JST); submissions 3/5 in the current daily window, with refs `59922433` and `59923658` still pending. Official competition metadata confirmed Notebook-only submissions, max five per day, two final selections, deadline 2027-01-14 23:59 UTC, and new-entry deadline 2027-01-06. Rules 6(a) was checked; free public external assets are allowed if equally accessible. Risk: some inputs have incomplete provenance/license detail, accepted for this trial under the 2026-12-15 policy; no paid/private data or forum post is used.
- Pushed private GPU T4, Internet-disabled kernel version 1. Kaggle normalized the title to the actual ref `suntree0801/private-aikh-0-743-tie-break-replay` despite the initially supplied metadata slug; the code and all 15 dataset / 20 model sources were retained. `get_notebook_info` confirms `is_private=true`, GPU enabled, Internet disabled, and version 1. No duplicate push was made.
- 2026-12-16 01:09 JST: `kaggle kernels status suntree0801/private-aikh-0-743-tie-break-replay` returned `QUEUED`. Preview output, schema, and runtime are not yet available. No competition submission has been made.

## Result and next step

- Pending private preview. After it completes, verify `submission.parquet` has exactly `id, model`, unique expected IDs, and allowed labels. If the output gate passes, recheck rate guard, Rules, GPU quota, and daily submission count; then use a Notebook-based full scoring submission only if an authorized action is available.
- Risk: source `.743` is an author-reported parent score rather than a v38 score, and the inherited base path has no explicit v38-level hard 9-hour timer; timeout remains possible. Do not repeat this exact version if the replay fails or its own Public score does not support the medal-zone target.
