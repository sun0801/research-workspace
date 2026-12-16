---
date: 2026-12-16
project: kaggle-name-that-llm
source_notebook: aikhmelnytskyy/0-743-qwen27b-kimi-paired-atlas-tiebreak
source_version: 38
tags: [private-replay, permissive, notebook-trial]
---

# Aikh v38 tie-break candidate trial

## Selection and scope

- The claimed parent is public Lightning Notebook version 65, ref `lightningv08/0-743-qwen3-8-27b-kimi-paired-atlas` (T4, Internet disabled). Kaggle reports its latest session `COMPLETE`, but its output log says `Public example only` and `Verified rows 3`; the displayed `.743` is not tied to full scoring by that run. Aikh v38 itself also has only a three-row fast preview, not a mapped LB result. v38 adds LoRA24/CL5 readers only for difficult same-family sibling ties; reported component OOF values do not establish full-pipeline gain. One private replay was selected under the [approved spec](../specs/2026-12-16-aikh-0743-tiebreak-trial-spec.md) to measure its own score/runtime independently of the active V51 and V27+Native candidates.
- Kaggle's latest session for public Aikh v38 is `COMPLETE`; its output log says `FAST_COMMIT=True`, `Public example only`, `Verified rows 3`, and reports all 34 data/output/model mounts verified. The run reached `CHECK OK` at about 671 seconds and ended around 679 seconds (11.3 minutes), with `cl5 False`. This is a three-row visible-format preview, not full scoring or evidence that the inherited base completes within 9 hours.
- Pulled the exact public v38 Notebook to `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/ntl-private-aikh-0743-tiebreak/`. Inference code cells were left unchanged. `sha256sum <notebook.ipynb>` returned prefix `d8865742`; this records the local pulled file, not an independent comparison hash.
- Dataset/model attachments are preserved in the Kaggle repo's `kernel-metadata.json`: 15 datasets, 20 versioned model sources, one kernel source, and the competition data. The two Aikh merged-part datasets were checked through Kaggle metadata: both public, dataset version 1, CC0. Kaggle resolved input version IDs in private kernel version 1 metadata.

## Private preview

- On 2026-12-16 01:08 JST, the pre-push gates passed: rate guard 5h 87% / weekly 88%; GPU quota 29.98h remaining (refresh 2026-12-19 09:00 JST); submissions 3/5 in the current daily window, with refs `59922433` and `59923658` still pending. Official competition metadata confirmed Notebook-only submissions, max five per day, two final selections, deadline 2027-01-14 23:59 UTC, and new-entry deadline 2027-01-06. Rules 6(a) was checked; free public external assets are allowed if equally accessible. Risk: some inputs have incomplete provenance/license detail, accepted for this trial under the 2026-12-15 policy; no paid/private data or forum post is used.
- Pushed private GPU T4, Internet-disabled kernel version 1. Kaggle normalized the title to the actual ref `suntree0801/private-aikh-0-743-tie-break-replay` despite the initially supplied metadata slug; the code and all 15 dataset / 20 model sources were retained. `get_notebook_info` confirms `is_private=true`, GPU enabled, Internet disabled, and version 1. No duplicate push was made.
- 2026-12-16 01:48 JST: Private kernel v1 returned `COMPLETE`. The log confirms `Exact public format preview: True`, `CHECK OK`, `Verified 34 data, output and model mounts`, then `Public example only`; the preview produced 3 rows. Downloaded output has exactly `id, model`, three unique expected test IDs, and labels within the official training label set. This validates the visible format and mounts only; it does not score the full test set.

## Result and next step

- 2026-12-16 09:32 JST: routine CLI submission poll changed ref `59928823` from `PENDING` to `COMPLETE`; Kaggle reports Public `0.743`, Private score blank. This is an independently measured full-scoring result for the private Aikh v38 replay (not just the parent title claim). It is currently the project’s best verified Public score and exceeds the `.733` bronze-zone estimate. The notebook output/runtime from the hidden scoring run is not present in the local preview output, so exact runtime remains unverified.

- 2026-12-16 01:51 JST: Rechecked rate guard (5h 84%, weekly 88%), GPU quota (29.79h remaining; refresh 2026-12-19 09:00 JST), current submissions (4/5, one slot remaining), and official Rules/competition conditions. The first CLI attempt omitted the required output filename and exited before creating a ref; the next used `submission.csv` and returned HTTP 400 without creating a ref. CLI help and notebook output identified the actual artifact as `submission.parquet`. Submitted via Notebook output with `kaggle competitions submit ... -f submission.parquet -k suntree0801/private-aikh-0-743-tie-break-replay -v 1`; ref `59928823` is `PENDING` on immediate status check. No local file upload was used.
- Next: do not repeat Aikh v38; its own replay now measures Public `.743`. Continue checking refs at the prescribed 30-minute cadence and record only status changes. The parent v65 result remains unverified as a separate run; Aikh’s full-run exact runtime is not available.
- Risk: source `.743` is a title/author claim for parent v65, and neither v65 nor v38 has a full-scoring run mapped in the available session outputs. v38's only runtime evidence is an 11.3-minute three-row fast preview, while the inherited full base path has no explicit v38-level hard 9-hour timer. Full-run timeout remains unmeasured. Do not repeat this exact version if the replay fails or its own Public score does not support the medal-zone target.
