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
