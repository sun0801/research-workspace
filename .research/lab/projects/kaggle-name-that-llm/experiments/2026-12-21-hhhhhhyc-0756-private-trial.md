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
- At 01:20 JST, changed metadata to `is_private=true` (removed the unsupported `private` key) and pushed version 2. A fresh CLI pull and Kaggle MCP `get_notebook_info` both confirmed remote `is_private=true`, Internet off, and GPU enabled.
- At 01:22 JST, checked the cached `strong-stack-oof-v2/stack_oof.npz`: it contains only aggregate `lp`, `y`, `folds`, `ids`, and `labels` arrays. It has no NF4-reader component scores, so the candidate's coefficient 2.0→2.2 change cannot be recomputed from this cache. The remaining score check therefore requires the candidate's own full competition rerun; do not substitute aggregate OOF BA as evidence for this version.
- At 02:04 JST, Kaggle CLI changed v2 from `QUEUED` to `COMPLETE`. Retrieved output under the ignored implementation `.cache`: `variant-proof.json` says `visible_preview=true`, `rows=3`, `variant=exp4`; `submission.parquet` is a 3-row `id`/`model` format preview; the log reports 34 verified mounts and `Public example only`. The preview took about 38 seconds and does not establish full-scoring runtime, submission ref, or Public score.
- Pre-submit gate at 02:05 JST: CLI showed 29.95h Kaggle GPU quota remaining and no 12/21 submission in the history; current own v2 preview was `COMPLETE` and no own full-scoring ref was active. Rate guard was 78% (5h), 89% weekly at 02:01 JST. The exact candidate runtime is still unmeasured. Proceed with one scoring run because its full asset/machine configuration matches the earlier `.754` run observed to complete in about 8h; risk is less than one hour of observed slack to the 9h cap. The candidate's `.756` is still only a title claim without a mapped public ref, and no score is assumed before scoring.
- The first CLI submit call omitted the required code-competition output name and returned `No file specified`; it created no ref. The corrected single call used `--file submission.parquet` and returned ref `60176252` at 02:10 JST, with 4 submissions remaining today. This is the one intended full-scoring run; wait for its result and do not submit another candidate meanwhile.
- At 02:29 JST, `kaggle kernels status` said `COMPLETE`, but the latest kernel output was still the same 3-row preview (`visible_preview=true`, 1,743-byte parquet, log says `Public example only`); the competition submission ref remained `PENDING`. Treat kernel `COMPLETE` as the earlier preview session, not as completion of ref `60176252`; leave the accepted scoring ref pending.
- The 02:40 JST 30-minute poll still showed ref `60176252` `PENDING`; no score or full-scoring runtime is available yet. Keep the single accepted submission in place and do not repeat it.
- At 04:04 JST, a score-ranked source audit found [bigheadjr V24](https://www.kaggle.com/code/bigheadjr/ntl-v24-b754-tbox17). Its text says its V20 was an exact copy of Kozy's `.754` configuration (NF4 weight `2.0→2.2`, all 41 inputs unchanged); V24 itself has no mapped score/ref. Its active native share `.40` and ATLAS coefficient `.44` also match this trial's base recipe. This is corroborating evidence for the configuration family, not evidence that the current PF fork reaches `.756`; confidence in the title-only incremental gain is lower. Keep ref `60176252` pending and wait for its own score; do not cancel or resubmit.

## Decision and next gate

- Try one private version because the `.756` title claim was the strongest recent public lead above ref `60117685` `.754`, the code provides a full competition-rerun path, and a prior completed candidate used the same exact asset mounts and GPU/network settings. The newly found bigheadjr `.754` exact-copy report weakens the incremental-gain claim; treat `.756` as unverified until our own scoring result returns.
- Preview gate passed for mount count and the 3-row output format only. One full-scoring submission is the next gate. The matching asset/compute configuration previously completed the `.754` full-scoring ref `60117685` in about 8 hours of observed elapsed time, but this version's runtime remains unmeasured and has limited headroom to the 9-hour cap. Do not treat the preview as score evidence or submit a duplicate version.
