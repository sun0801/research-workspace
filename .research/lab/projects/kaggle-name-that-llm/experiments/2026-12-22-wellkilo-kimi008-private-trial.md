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
- Preview (2026-12-22 07:03 JST): one `sleep 1800` + status query returned `COMPLETE`. `run-check.json` reports preview=true, 3 rows, status done, elapsed 14.51s. Parquet reader confirms 3 unique IDs and columns `id, model`; the file hash matches `run-check.json` via Python hashlib (prefix `8ec476c3`). The log includes a `last-good.parquet unavailable` message before the preview validation succeeds; the artifact is still explicitly preview-only and the 14.51s is not full runtime.
- Pre-submit gate (2026-12-22 07:04 JST): rate guard passed (5h 91%, weekly 43%); Kaggle GPU quota `29.91/30h`, refresh 2026-12-26 09:00 JST. Authenticated history had two 12/21 UTC submissions, both COMPLETE, no nonterminal refs. Official competition metadata/leaderboard showed 10,819 teams, self rank 571, Public best `.756`, leader `.844`, deadline 2027-01-14 23:59 UTC. Rules §2 allows at most five submissions/day; §6(a) allows qualifying public/free external resources. The private fork is offline. The linked `.757` and under-525-minute full-run basis remain author-reported, not independently mapped to a scoring ref or measured runtime.
- Full-scoring submission (2026-12-22 07:05 JST): submitted Notebook version 1 once with the pre-submit gates above. Kaggle returned ref `60238431`, initial status `PENDING`; this is the third submission on 2026-12-21 UTC, with two daily slots remaining. Do not retry this version.
- Polling: first `sleep 1800` + submission-list poll returned `PENDING` at about 07:35 JST; the second returned `PENDING` at about 08:05 JST; the third returned `PENDING` at 08:36 JST. The fourth combined wait/list process completed at 09:06 JST; the full table was truncated in tool output, so a targeted readback of ref `60238431` immediately recovered `PENDING`. Ref status is unchanged.

- Polling運用（2026-12-22 08:40 JST）: 時刻だけを見るターンを挟まず、`sleep 1800` の直後に認証済み提出一覧を1回取得する単一プロセスで待機中。通常sandboxは既知のbwrap loopback制限で起動失敗したため、既存プロセスを重複起動せず状態確認のみsandbox外で行った。

- Polling (2026-12-22 09:06 JST): started the next single process as `sleep 1800` followed by one authenticated submission-list query filtered to ref `60238431`; do not query early. The targeted recovery query was needed only because the preceding full output was truncated.

- Polling (2026-12-22 09:38 JST): next 30-minute authenticated poll completed with ref `60238431` still `PENDING`; no score/output change. A fresh single `sleep 1800` + filtered status query is now running.

- Polling (2026-12-22 10:08 JST): the scheduled 30-minute poll returned `PENDING` for ref `60238431`; no score/output change. Started the next combined `sleep 1800` + filtered submission query.
- Third-party score evidence (2026-12-22 10:13 JST): Hazard's public reproduction note reports its private scoring ref `60227663` at `.757`. Source inspection finds 35/35 code cells identical across Hazard v1, Wellkilo v2, and our offline lbjyang mirror. The public output available to inspect is only a 3-row preview, and Kaggle denied access to Hazard's private kernel; therefore the score/ref and under-9h run are reported claims, not independently inspected artifacts. This supports the already-running one-time full-score test `60238431`; no duplicate was started.

- Polling (2026-12-22 10:39 JST): scheduled 30-minute poll returned `PENDING` for ref `60238431`; the score remains unavailable. Started the next single `sleep 1800` + filtered status query.

- Polling (2026-12-22 11:10 JST): scheduled poll returned `PENDING` for `60238431`; no score or status change. Started the next combined 30-minute sleep and filtered query.

- Polling (2026-12-22 11:40 JST): scheduled 30-minute poll returned `PENDING` for `60238431`; no score change. Started the next combined `sleep 1800` + filtered status query.

- Resource recheck (2026-12-22 11:51 JST): `codex_rate_limit.py --guard 15` passed (5h 98%, weekly 42%); authenticated `kaggle quota` shows GPU 29.91/30h, refresh 2026-12-26 09:00 JST.

- Polling (2026-12-22 12:10 JST): scheduled 30-minute poll returned `PENDING` for ref `60238431`; no score is available. Started the next combined sleep and filtered status query.
- Additional lineage check (2026-12-22 12:13 JST): Alex Chilton's public version history reports another private Wellkilo `.757` scoring ref `60232841`; its own accessible output is only a 3-row preview. This supports the one-time Kimi `.08` trial but supplies no separately inspectable runtime or score artifact, so ref `60238431` remains the only active test.

- Polling (2026-12-22 12:40 JST): scheduled poll returned `PENDING` for `60238431`; no score/status change. Started the next single `sleep 1800` plus filtered submission query.

- Polling (2026-12-22 13:11 JST): scheduled 30-minute poll returned `PENDING` for `60238431`; score still unavailable. Started the next combined `sleep 1800` + filtered status query.

- Polling (2026-12-22 13:40 JST): the scheduled 30-minute poll still returned `PENDING` for `60238431`; no score output yet. Started the next combined `sleep 1800` + filtered status query.

- Polling (2026-12-22 14:10 JST): scheduled poll returned `PENDING` for ref `60238431` about 7h05m after submission. If runtime began at submission, the source-declared 525-minute mark would be 15:50 JST and the platform 9h mark 16:05 JST; Kaggle kernel start time is unknown, so these are reference points, not confirmed job deadlines. No status change yet. Started the next combined `sleep 1800` + filtered query.
- Resource recheck (2026-12-22 13:59 JST): rate guard passed (5h 96%, weekly 42%).

- Polling (2026-12-22 14:41 JST): scheduled poll remained `PENDING` for `60238431` (about 7h36m after submit). Next check follows the same 30-minute cadence; the source-declared 525-minute cutoff is 15:50 JST.

- Polling (2026-12-22 15:12 JST): scheduled poll returned `PENDING` for `60238431` (about 8h07m after submission). Next 30-minute poll is set for about 15:42 JST, shortly before the 15:50 JST 525-minute reference (assuming runtime began at submit; actual kernel start is unknown); no cancellation or duplicate run.

## Full-score result and next-candidate gate (2026-12-22 15:43 JST)

- Ref `60238431` reached `COMPLETE`, Public `.757` (poll output 15:40 JST). Submit-to-complete elapsed time was about 8h35m; the exact kernel start/runtime is not exposed, so this is end-to-end latency only. The score is above our previous `.756` ref `60195595` by `.001`.
- Re-read the private Notebook preview after completion: `run-check.json` says preview=true, 3 rows, status done, elapsed 14.51s. `submission.parquet` has unique IDs and `id,model` columns; `sha256sum -c` reported一致 (hash prefix `8ec476c3`). This remains a 3-row preview, not the hidden prediction artifact.
- Fresh pre-push gates for the next candidate at 15:43 JST: rate guard passed (5h 99%, weekly 42%); Kaggle GPU quota 29.91/30h, refresh 2026-12-26 09:00 JST; authenticated history shows ref `60238431` COMPLETE and no nonterminal refs. The 12/22 UTC daily submission count is zero so far; the completed `.757` submission was 12/21 22:05 UTC.
- Official refresh: 10,885 teams, our current rank 626, top Public score `.844`, deadline 2027-01-14 23:59 UTC; metric is balanced accuracy. Rules §2(a) allow at most five submissions/day and §2(b) two final submissions. Rules §6(a)-(b) permit external data that is publicly/equally accessible at no cost or reasonably accessible at minimal cost. The `.758` V1 reuses the same 19 Datasets / 1 Kernel / 20 Models as the `.757` fork; no new external inputs. No paid API, paid data, or paid compute.
- Decision: push the already prepared `.758` exact V1 as a private, Internet-off preview only. Its source claims 2×T4 and a 525-minute checkpoint guard but does not expose measured full runtime; the public `.758` score is author-reported against scriptVersion `385933609`. Recheck the submission gate after the preview before any full-scoring submission.

- Polling method (2026-12-22 15:48 JST): replaced time-only turns with one process that runs `sleep 1800` and then one authenticated `kaggle kernels status` query; the 30-minute interval was preserved.
- Private preview (2026-12-22 16:18 JST): kernel `suntree0801/private-wellkilo-kimi008-atlas-flash-20261222` v1 reached `COMPLETE`. `run-check.json` reports preview=true, 3 rows, status done, elapsed 17.78s. `submission.parquet` has columns `id,model`, 3 unique IDs, and zero null labels. `sha256sum -c` reported一致 (prefix `8ec476c3`). The preview is intentionally only the public 3-row fast path; code inspection confirms `KAGGLE_IS_COMPETITION_RERUN` disables it for official scoring. Preview latency is not full-runtime evidence.
- Fresh full-score gate (2026-12-22 16:21 JST): rate guard passed (5h 99%, weekly 42%); Kaggle GPU quota 29.90/30h, refresh 2026-12-26 09:00 JST; authenticated submission history has no nonterminal refs and no 12/22 UTC submission (latest is `60238431`, COMPLETE `.757`, at 12/21 22:05 UTC). Official metadata: 10,890 teams, our rank 637, deadline 2027-01-14 23:59 UTC, metric Balanced Accuracy; current Public leader `.844`. Rules §2(a)-(b) allow five daily and two final submissions; §6(a)-(b) permits qualifying public/equally accessible external resources. Candidate inputs match the already checked `.757` base and the kernel is Internet-off.
- Runtime/risk assessment: the source-linked `.758` is author-reported and has no independently measured full runtime. Its code has a 525-minute deadline/checkpoint guard (15 minutes below the 9-hour platform cap); our `.757` base took about 8h35 submit-to-complete, with exact runtime unknown. The preview and all local checks passed, so proceed with one full-scoring v1 run and no retry of this version if it fails.
- Full-scoring submission (2026-12-22 16:23 JST): submitted kernel `suntree0801/private-wellkilo-kimi008-atlas-flash-20261222` v1 once with `kaggle competitions submit ... --kernel ... --version 1`. Kaggle returned ref `60262917`, initial status `PENDING`, and four daily slots remaining (first submission on 12/22 UTC). No duplicate submission; poll at the 30-minute interval.
