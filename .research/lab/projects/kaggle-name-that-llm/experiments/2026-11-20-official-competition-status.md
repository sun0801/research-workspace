---
date: 2026-11-20
project: kaggle-name-that-llm
type: official-status
---

# Official competition status — 2026-11-20

- Checked official competition metadata, leaderboard, rules, timeline, data description, and Code Requirements at about 09:12 JST. Team count: 6,479; public leader remains `.776`, second `.771`, third `.770`. The current private best is `.682` (submission ref `58565764`), still below the public leader.
- Metadata deadline is `2027-01-14T23:59:00.817Z` (2027-01-15 08:59 JST); the Timeline page says January 13, 2027 at 23:59 UTC. Retain the discrepancy and operate against the earlier Timeline deadline.
- Submission rules remain five submissions per day and two final submissions. This is a notebook-only competition; CPU/GPU runtime is limited to nine hours, Internet must be disabled, and output must be `submission.parquet`. Interactive preview has three rows while hidden scoring uses about 4,000 passages.
- Evaluation remains balanced accuracy. Competition data license is CC BY-SA 4.0. Rules 3.6.b public-code interpretation remains the user-approved basis for using public competition notebook code; external prediction weights and datasets still require individual rights/license review.

Sources: [competition overview](https://www.kaggle.com/competitions/name-that-llm/overview), [rules](https://www.kaggle.com/competitions/name-that-llm/rules), [timeline](https://www.kaggle.com/competitions/name-that-llm/overview), [code requirements](https://www.kaggle.com/competitions/name-that-llm/overview#code-requirements), [leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).

- Pre-push readback at 2026-11-20 10:15 JST: public leader `.776`, second `.771`, third `.770`; team count 6,482; metadata deadline remains Jan 14 UTC while Timeline requires Jan 13 UTC. Rules/Code Requirements still require offline Notebook submissions, GPU runtime at most 9 h, and `submission.parquet`. Daily allowance is 5; final allowance 2. Kaggle quota is 27.11/30 GPU hours, refreshing 2026-11-21 09:00 JST. Codex guard passed (5-hour 90%, weekly 26%).

- Pre-push readback at 2026-11-20 11:10 JST: public leader `.776`, second `.771`, third `.770`; team count 6,488. Metadata still says Jan 14 UTC while Timeline says Jan 13 UTC; use Jan 13. Code Requirements still require a Notebook, Internet off, GPU runtime ≤9 h and `submission.parquet`; daily allowance is 5 and final allowance 2. Kaggle quota is 27.05/30 GPU hours (refresh Nov 21 09:00 JST); Codex rate guard passed (5-hour 85%, weekly 26%).
- Pre-push readback at 2026-11-20 13:14 JST: public leader remains `.776`; Timeline remains Jan 13, 2027 UTC. Official data description confirms interactive `test.csv` is 3 rows and hidden rerun is about 4,000; Code Requirements still require offline Notebook submissions within 9 hours and `submission.parquet`; allowance remains five daily/two final. Kaggle quota is recorded in the candidate runtime log.
- Pre-push readback at about 2026-11-20 16:25 JST for private GLM W125 rehearsal: public leader `.776`, second `.771`, third `.770`; team count 6,509. Metadata deadline remains Jan 14 UTC while Timeline says Jan 13 UTC; use Jan 13. Rules 3.6.b permits public competition Notebook code subject to third-party rights. Code Requirements remain Notebook-only, Internet off, at most 9 hours, `submission.parquet`; preview is 3 rows and hidden rerun about 4,000. Allowance remains five submissions daily/two final. GPU quota 24.05/30 h (refresh Nov 21 09:00 JST) and rate guard 5h 92%/weekly 21%. The push was private kernel version 1 only; no competition submission.
- Pre-push readback at 2026-11-20 19:19 JST for W125 version 2: public leader `.776`; team count 6,519. Official data description: 2,699 train passages and about 4,000 hidden test passages; Timeline Jan 13 UTC (earlier than metadata Jan 14 UTC). Notebook-only, Internet off, ≤9 h; five submissions daily/two final. Kaggle GPU quota 21.83/30 h, refresh Nov 21 09:00 JST. The only Kaggle write was a private timing-rehearsal kernel version; no competition submission.
