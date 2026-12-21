---
date: 2026-12-22
project: kaggle-name-that-llm
type: experiment
status: in_progress
tags: [kaggle, permissive, wellkilo, kimi, atlas]
---

# Wellkilo Kimi 0.08 + ATLAS private trial

## Candidate and selection gate (2026-12-22 06:27 JST)

- Parent: [wellkilo/lb-0-757-name-that-llm-kimi-0-08-atlas](https://www.kaggle.com/code/wellkilo/lb-0-757-name-that-llm-kimi-0-08-atlas), explicit Kaggle Notebook version 1. Its first cell links `scriptVersionId=385753039` and attributes Public `.756→.757` to changing Kimi layer-69 probe weight `.10→.08`. This is an author claim; a competition submission ref and exact elapsed runtime are not exposed.
- Offline source: [lbjyang/ntl-757-wellkilo-kimi008-verbatim](https://www.kaggle.com/code/lbjyang/ntl-757-wellkilo-kimi008-verbatim), explicit version 1. It says two T4s, Internet off, a 525-minute wall-clock limit with checkpoints, and that its three visible rows only test the pipeline. Parent and mirror metadata have identical competition, 19 Dataset, 1 Kernel, and 20 Model references. GPU is enabled for both; parent Internet is enabled, mirror Internet is disabled. All 35 code cells match exactly; the remaining source differences are explanatory Markdown only.
- Runtime evidence/limit: parent v1's public score claim implies a hidden scoring run completed if its attribution is correct. The source's 525-minute cutoff is within the platform's 9-hour limit, but neither the exact full-run duration nor the claimed score-to-submission-ref mapping is independently confirmed. The public output is a three-row preview (15.23 seconds), not runtime evidence. Allow one private preview and, only after artifact and final gates pass, one full-scoring attempt; do not retry this recipe after timeout/error.
- Rules and resources: the 2026-12-22 official Rules §6(a) check allows external data if publicly available/equally accessible at no cost. All 19 Datasets, 1 Kernel, and 20 Models are public Kaggle refs. Some artifact provenance/licensing is unclear, including `nuridudak/ntl-q14-lora-v4`; under the 2026-12-15 user-approved permissive policy, use is allowed after the Rules check, with that risk retained. No paid API, paid compute, or nonpublic data is used; the fork remains private and offline.
- Comparator: our V22 ref `60195595`, Public `.756`. The claimed `.757` is only `+.001`; this is a one-time candidate with a version-linked author claim and a reported under-nine-hour guard, not a reason to repeat neighboring coefficient settings. Current quota/submission/official snapshot is recorded in [12/22 official status](2026-12-22-official-competition-status.md): 29.92 GPU hours remaining, two submissions on 12/21 UTC and no nonterminal refs, rate guard passed at 06:23 JST.
- Decision: proceed with one private fork of mirror v1 to verify offline inputs and preview artifact. Keep all 35 inference code cells and input references unchanged; change only private slug/title metadata and remove any inherited `id_no`. Submit once only if the preview reaches `COMPLETE`, the output passes format/integrity checks, and fresh pre-submit gates pass.

## Private fork preparation

- Local path: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/private-wellkilo-kimi008-atlas-20261222/`.
- Change record: metadata-only fork of lbjyang mirror v1. All 35 code cells and all four input-reference sets were exact matches before push. Metadata changed only to the new slug/title and private mode; GPU stayed enabled and Internet stayed disabled. No inference, scoring, or postprocessing code changed.
- Push (2026-12-22 06:32 JST): `kaggle kernels push` created private kernel version 1 at `suntree0801/private-wellkilo-kimi008-atlas-20261222`. One initial status query returned `RUNNING`. Kaggle readback confirms private, GPU/T4, Internet disabled, all input-reference sets unchanged, and all 41 cells identical; Kaggle assigned a fresh `id_no` `153918378`.
- Polling: one combined `sleep 1800` then `kaggle kernels status` process is active (shell session 59349). Do not query this kernel again before that command returns. No full-scoring submission has been made.
