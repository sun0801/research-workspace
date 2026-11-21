---
date: 2026-11-19
project: kaggle-name-that-llm
type: official-status
---

# Official competition status — 2026-11-19

- Kaggle competition metadata checked at 19:49 JST: 6,421 teams; metadata deadline `2027-01-14T23:59:00.817Z` (2027-01-15 08:59 JST); new-entrant deadline `2027-01-06T23:59:00Z`; Notebook-only submissions; five submissions per day; two final submissions.
- Public leaderboard checked at 19:49 JST: top `.776` (Meni David Gottesman), 2nd `.771`, 3rd `.770`, 10th `.761`. The selected license-clear local baseline remains `.626`; leaderboard top is a target, not a reusable component.
- Timeline page gives the final submission deadline as January 13, 2027, 23:59 UTC, while metadata gives January 14, 2027, 23:59 UTC, a 24-hour discrepancy. Retain both sources and recheck before final submissions.
- Rules and Code Requirements: Notebook submissions only; CPU/GPU rerun ≤9 hours; internet disabled; up to two final submissions. Winner code must use an OSI-approved license; external data must be public and reasonably accessible at no cost/minimal cost. Competition data and the competition page specify CC BY-SA 4.0.
- Kaggle CLI quota checked at 19:55 JST: GPU 27.12/30h remaining, refresh 2026-11-21 09:00 JST; TPU 20/20h. The separate Codex rate guard is also passing.
- Submission asset policy: use only components with an explicit license or documented rights. License-unclear Notebook code, models, datasets, or other assets remain excluded, even if a displayed score is high. The approved Qwen run uses Qwen3-14B-Base (Apache 2.0), Open Pool v15 (CC BY-SA 4.0), and competition train data (CC BY-SA 4.0); OQ4 weights/data are excluded.
- Host142 local check at 20:04 JST: Qwen fold0 PID `1578367` remained active at step 7800 on GPU1, with 21,864 MiB free; MemAvailable was 211,944,536 kB. The 15%-margin full-fit estimate is still about 91.7 h, so full-data fitting remains unstarted pending the fold0 BA gate and a fresh duration report.

Sources: [competition overview](https://www.kaggle.com/competitions/name-that-llm/overview), [rules](https://www.kaggle.com/competitions/name-that-llm/rules), [timeline](https://www.kaggle.com/competitions/name-that-llm/overview), [code requirements](https://www.kaggle.com/competitions/name-that-llm/overview#code-requirements), [leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).

- 21:20 JST recheck via Kaggle MCP: team count is 6,426 (up from 6,421 at 19:49); Public top remains`.776`. Metadata deadline remains `2027-01-14T23:59Z`, while the current Timeline says January 13, 2027, 23:59 UTC; use the earlier date operationally. Rules/foundational-rules/Code Requirements reconfirmed Notebook-only, five submissions per day, two final submissions, offline execution, ≤9 hours, balanced accuracy, CC BY-SA 4.0 competition data, and the user-approved Rules 3.6.b public-code interpretation. No change to the active fold0 job. CPU report and 2026-11-06 cycle artifacts remain present.
