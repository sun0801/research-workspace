# Official competition status — 2026-11-25

Retrieved through Kaggle MCP and authenticated Kaggle CLI on 2026-11-25 00:01–00:03 JST.

- [Competition metadata](https://www.kaggle.com/competitions/name-that-llm): 6,966 teams; Balanced Accuracy; metadata deadline 2027-01-14 23:59 UTC; daily submission cap 5.
- [Public leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard): current top `.813`.
- [Timeline](https://www.kaggle.com/competitions/name-that-llm): final submission deadline 2027-01-13 23:59 UTC. Overview and Timeline differ by one day; keep Jan 13 as the operational deadline.
- [Code requirements](https://www.kaggle.com/competitions/name-that-llm/code): Notebook-only submissions, internet disabled, CPU or GPU runtime no more than 9 hours, output `submission.parquet`; public/free external data and pretrained models are allowed.
- [Rules](https://www.kaggle.com/competitions/name-that-llm/rules): maximum 5 submissions/day and 2 final submissions; competition data is CC BY-SA 4.0; winner code has an OSI-license obligation. External data/models must satisfy the official accessibility requirements.
- [Data description](https://www.kaggle.com/competitions/name-that-llm/data): interactive test has 3 rows; hidden rerun has about 4,000 passages from prompts absent in train.
- Authenticated `kaggle quota`: GPU 8.58/30.00 h used, 21.42 h remaining; refresh 2026-11-28 09:00 JST. TPU 0.00/20.00 h used.

No changes to the current candidate gates: prediction-time external weights/data still require explicit usable terms, strict candidate excludes GLM likelihood and OQ4, and the permissive `.721` path remains subject to separate final-selection approval.

## 2026-11-25 00:48 JST — private candidate pre-push refresh

- Competition metadata: 6,970 teams, Balanced Accuracy, metadata deadline 2027-01-14 23:59 UTC, daily cap 5; Public leaderboard leader remains `.813`.
- Code requirements and Rules were refreshed: Notebook-only, internet disabled, CPU/GPU <=9 hours, `submission.parquet`, up to 2 final submissions; external data/models must satisfy public/free or reasonable-accessibility requirements.
- Private Dataset `suntree0801/ntl-native-qwen3-embedding-8b-own-stage2` v1 is `Ready`, `is_private=true`, CC BY-SA 4.0. Existing Notebook ref `suntree0801/strict-alex704-qwen14-own-native-q8` is v1, private, internet disabled, GPU-enabled.
- Authenticated `kaggle quota`: GPU 9.40/30.00 h used, 20.60 h remaining; refresh 2026-11-28 09:00 JST. Codex rate guard passed: 96% five-hour remaining, 42% weekly remaining.
- Proceeding with a private version 2 after repairing the native Dataset path alias. No submission is being made.

## 2026-11-25 01:26 JST — private candidate pre-push refresh

- Competition metadata: 6,972 teams; Public leaderboard leader remains `.813`; maximum 5 submissions/day and 2 final submissions.
- Rules and Code Requirements refreshed: private Notebook uses GPU with internet disabled; runtime limit is 9 hours; output is `submission.parquet`; external data/models must satisfy official accessibility terms.
- Existing target Notebook `suntree0801/strict-alex704-qwen14-own-native-q8` is private, GPU-enabled, and offline. No submission was made.
- Authenticated `kaggle quota`: GPU 10.40/30.00 h used, 19.60 h remaining; refresh 2026-11-28 09:00 JST. Rate guard passed: 95% five-hour and 42% weekly remaining.


## 2026-11-25 02:09 JST — v4 private preview pre-push refresh

- Rules and Code Requirements refreshed: Notebook-only, internet disabled, CPU/GPU <=9 hours, `submission.parquet`, maximum 5 submissions/day and 2 final submissions. Interactive `test.csv` preview has 3 rows; hidden rerun has about 4,000 rows.
- Existing strict candidate Notebook metadata remains private, GPU-enabled, offline, attached to `name-that-llm`; this change reuses the existing target and inputs. No submission was made.
- Authenticated `kaggle quota`: GPU 11.51/30.00 h used, 18.49 h remaining; refresh 2026-11-28 09:00 JST. Rate guard last passed at 01:56 JST (92% five-hour, 41% weekly remaining).


## 2026-11-25 05:18 JST — strict v5 private-push gate

- Rules and Code Requirements refreshed: Notebook-only, offline, CPU/GPU <=9 hours, `submission.parquet`; 5 submissions/day and 2 final submissions.
- Target Notebook remains private/GPU-enabled/offline. Its active model and dataset refs contain no GLM or OQ4 input. The v5 source change is Markdown-only; v4’s inference code and 25m52s preview result are unchanged.
- Authenticated quota: GPU 14.01/30.00 h used, 15.99 remaining; refresh 2026-11-28 09:00 JST. Rate guard passes (5-hour 97%, weekly 40%). No competition submission was made.

## 2026-11-25 06:21 JST — strict v5 submission gate

- Refreshed official Rules and Code Requirements: submissions must be through Notebooks; internet disabled; CPU/GPU runtime each <=9 hours; output `submission.parquet`; daily max 5 and final max 2. Rules retain CC BY-SA 4.0 for competition data. Overview deadline is Jan 14, but Timeline gives Jan 13, 2027 23:59 UTC; continue using the earlier date.
- Competition metadata: 6,992 teams, max 5 submissions/day. Public leaderboard top `.813`. Submission history showed ref `58814764` (`.652`) earlier in this Kaggle day; this candidate is the second, leaving 3 submissions today.
- Target v5 metadata: private, Notebook, GPU enabled, internet disabled, competition `name-that-llm`; attached inputs exclude GLM/OQ4. The completed preview has a valid 3-row parquet and measured pipeline runtime 1,343 s; hidden-run time remains an estimate below the 9-hour limit.
- Authenticated quota: GPU 14.39/30.00 h used, 15.61 h remaining; refresh 2026-11-28 09:00 JST. Rate guard passes (5-hour 95%, weekly 40%).
- Submitted v5 once as ref `58851014`; status changed from `PENDING` to `COMPLETE` at 11:54 JST, Public `.667`, Private blank. This clears the `.652 + .005` adoption line. Three submissions remained at the time of submission; no final submission selection was changed.

## 2026-11-25 12:03 JST — next strict private-candidate pre-push refresh

- Competition metadata now reports 7,012 teams; Public leaderboard top remains `.813`. Official Rules and Code Requirements remain Notebook-only, offline, CPU/GPU <=9 hours, `submission.parquet`, maximum 5 submissions/day and 2 final selections. Overview/Timeline still differ by one day; use Jan 13, 2027 UTC.
- Candidate metadata is private, GPU-enabled, internet-disabled, and attached to the intended competition. No competition submission was made for this candidate.
- Authenticated quota remains GPU 14.39/30.00 h used, 15.61 h remaining; refresh 2026-11-28 09:00 JST. Codex rate guard passed (5-hour 94%, weekly 38%).

## 2026-11-25 12:26 JST — private v2 retry gate

- Version 1 of the existing private candidate is terminal `ERROR`; the Qwen14 Dataset's flat file layout was confirmed as the path mismatch. Version 2 changes only that path resolver and the metadata ID needed to match the existing remote slug; privacy, GPU, offline, refs, models, and blend settings remain unchanged.
- Refreshed official metadata: 7,014 teams, Public top `.813`, max 5 submissions/day. Rules/Code Requirements still require Notebook-only, internet disabled, CPU/GPU <=9 hours, and `submission.parquet`; 2 final submissions maximum. No submission was made.
- Authenticated quota: GPU 14.59/30.00 h used, 15.41 h remaining; refresh 2026-11-28 09:00 JST. Rate guard passes (5-hour 92%, weekly 38%).


## 2026-11-25 13:01 JST — private diagnostic v3 pre-push refresh

- Competition metadata: 7,017 teams, Public top `.813`, max 5 submissions/day, Notebook submissions only. Rules page was refreshed; the candidate remains a private offline Notebook with CPU/GPU <=9-hour gates and `submission.parquet` output. Final-selection limit remains 2.
- Candidate metadata readback: private, GPU-enabled, internet-disabled; same competition, datasets, and model refs. GLM likelihood/model route and OQ4/third-party native weights are absent. Version 2 was terminal `ERROR`.
- Authenticated quota: GPU 14.82/30.00 h used, 15.18 h remaining; refresh 2026-11-28 09:00 JST. Rate guard: 89% five-hour, 37% weekly. Submission history has no entry dated Nov 25 JST.
- Private diagnostic version 3 was pushed. No competition submission was made.


## 2026-11-25 13:36 JST — private FP32 retry gate

- Reused the 13:01 JST official Rules/metadata refresh for today's pre-push gate: Notebook-only, offline, CPU/GPU <=9h, `submission.parquet`; max 5/day and 2 final selections. Candidate remains private/GPU/offline with unchanged data/model refs.
- Authenticated quota after v3: GPU 15.04/30.00 h used, 14.96 h remaining; refresh 2026-11-28 09:00 JST. Rate guard: 88% five-hour and 37% weekly.
- Private version 4 pushed with FP32 Qwen14 inference; initial status `RUNNING`. No competition submission was made.


## 2026-11-25 14:10 JST — v4 submission accepted

- `kaggle competitions submissions -c name-that-llm` showed no earlier Nov 25 entry. Submitted private Notebook version 4 via code submission; ref `58868457` is `PENDING`, leaving 4/5 daily submissions. No final submission selection changed.
- GPU quota after v4 preview: 15.29/30.00 h used, 14.71 h remaining; refresh 2026-11-28 09:00 JST. Rate guard: 86% five-hour and 37% weekly.
- Public/Private score and hidden full-test runtime remain pending.


## 2026-11-25 14:15 JST — second strict code submission

- Submitted the pre-audited private `.684` parent + own OLMo v1 as ref `58868708`; initial status `PENDING`. Ref `58868457` is also `PENDING`. Three of five daily slots remain.
- This candidate's helper runs an OLMo pilot and includes parent elapsed time in an 8-hour projected runtime cutoff; no hidden runtime result is yet available.
- Rate guard: 85% five-hour and 37% weekly. Authenticated quota unchanged at 15.29/30.00h used, 14.71h remaining (refresh 2026-11-28 09:00 JST).

## 2026-11-25 15:03 JST — private `.684` + OLMo + Mistral v2 pre-push refresh

- Competition metadata now reports 7,022 teams; Public leaderboard top remains `.813`. Refreshed Rules, Evaluation, Code Requirements, and Timeline: Notebook-only, Internet disabled, CPU/GPU <=9h, `submission.parquet`, maximum 5 submissions/day and 2 final selections; operational deadline is the earlier Timeline date, Jan 13, 2027 UTC.
- The candidate is a private T4/GPU, offline Notebook. The `.684` parent + fixed OLMo/Mistral add-on remains behind the total-runtime gate; no competition submission was made in this pre-push check.
- Authenticated Kaggle quota: GPU 15.29/30.00h used, 14.71h remaining; refresh 2026-11-28 09:00 JST. Codex rate guard passed at 14:58 JST (5-hour 97%, weekly 36%).
- Private kernel v2 was pushed at 15:05 JST after binding the add-on cells to the dedicated private MIT bitsandbytes wheel. Immediate status was `QUEUED`.

## 2026-11-25 18:08 JST — strict `.667` + OLMo v3 pre-submit refresh

- Competition metadata reports 7,035 teams, Balanced Accuracy, and max 5 submissions/day. Public leader remains `.813` from today's earlier official leaderboard check. Rules/Code Requirements/Timeline refreshed: Notebook-only, internet disabled, CPU/GPU <=9 hours, `submission.parquet`, up to 2 final selections, and Jan 13, 2027 UTC as the earlier final deadline.
- Candidate is private, GPU-enabled, offline, and GLM-5.3/Flash-likelihood-free; no OQ4/unknown-license weights or data. Interactive preview passed output schema validation, but its 3-row input does not measure hidden runtime.
- Authenticated quota: GPU 16.71/30.00h used, 13.29h remaining; refresh 2026-11-28 09:00 JST. Rate guard: 85% five-hour and 34% weekly remaining. Submission history showed two pending submissions before this candidate; this submission leaves one of five daily slots.
- After the pre-submit report, strict `.667` parent + own OLMo fixed `.25` was submitted as ref `58878374`; initial status `PENDING`. No final selection changed.

## 2026-11-25 18:22 JST — strict OLMo + Mistral v1 pre-push refresh

- Competition metadata: 7,037 teams, Balanced Accuracy, max 5 submissions/day. Public top remains `.813` from today's earlier leaderboard check. Code Requirements and Timeline refreshed: Notebook-only, Internet disabled, CPU/GPU <=9h, `submission.parquet`, up to 2 finals, Jan 13, 2027 UTC final deadline. Rules were refreshed at 18:08 today.
- Candidate is private, T4 GPU, offline. The added Mistral model is Apache 2.0; the private fivefold Mistral Dataset is CC BY-SA 4.0. Existing strict OLMo candidate assets remain unchanged. Mistral has a 64-row pilot, 10% per-GPU reserve, and parent-inclusive 8-hour projection gate.
- Authenticated GPU quota: 16.71/30.00h used, 13.29h remaining (refresh 2026-11-28 09:00 JST). Rate guard: 84% five-hour, 34% weekly remaining. One of five daily submission slots remained; this action is only a private kernel push, not a competition submission.
- Private kernel v1 was pushed at 18:24 JST and initially returned `QUEUED`; no competition submission was made.

## 2026-11-25 23:46 JST — strict `.676` + self-Q14 private preview pre-push refresh

- Official competition metadata: Balanced Accuracy, 7,070 teams, max 5 submissions/day; public leaderboard top remains `.813`. The public leaderboard query is at [Kaggle Leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).
- [Official Rules](https://www.kaggle.com/competitions/name-that-llm/rules), Rule 3.6.b, permit public sharing of competition code when third-party IP is respected; public shared code is deemed OSI-approved with no commercial-use restriction. This supports use of the licensed public Notebook code in the candidate.
- [Code Requirements](https://www.kaggle.com/competitions/name-that-llm/code): Notebook submission only, CPU/GPU <=9h, Internet disabled, external public data/pretrained models allowed, output `submission.parquet`. The [Timeline](https://www.kaggle.com/competitions/name-that-llm/overview) lists Jan 13, 2027 23:59 UTC as final deadline; metadata overview says Jan 14, so operate to the earlier date.
- Candidate kernel was configured private/GPU/offline and pushed only for preview; no competition submission was made. Submission history showed all five daily slots used. Latest authenticated quota (22:22 JST) is 17.99/30 GPU hours used, 12.01h remaining (refresh 2026-11-28 09:00 JST); rate guard at 23:47 JST passed with 84% five-hour and 31% weekly remaining.
