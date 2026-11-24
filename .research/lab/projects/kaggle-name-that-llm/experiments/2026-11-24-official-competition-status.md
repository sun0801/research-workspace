# Official competition status — 2026-11-24

Retrieved through Kaggle MCP on 2026-11-24 13:35 JST.

- Competition: [Name That LLM](https://www.kaggle.com/competitions/name-that-llm). 6,902 teams; evaluation Balanced Accuracy; competition metadata deadline 2027-01-14 23:59 UTC.
- [Rules](https://www.kaggle.com/competitions/name-that-llm/rules): maximum 5 submissions/day, up to 2 final submissions; competition data CC BY-SA 4.0; winner code OSI license obligation.
- [Timeline](https://www.kaggle.com/competitions/name-that-llm): final submission deadline Jan 13, 2027 23:59 UTC. The Overview deadline and Timeline differ by one day; use the earlier Jan 13 date operationally.
- [Code requirements](https://www.kaggle.com/competitions/name-that-llm/code): Notebook submissions only; internet disabled; CPU/GPU runtime each <=9 h; `submission.parquet`.
- [Public leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard): top score `.809` at retrieval.
- Kaggle CLI `quota` (local authenticated read): GPU 0/30 h remaining 30/30 h; refresh 2026-11-28 09:00 JST.
- Candidate action at 13:35 JST: private Dataset v1 ready; strict `.704` Qwen14 candidate private Notebook preview pending.

## 2026-11-24 15:06 JST — pre-submit refresh

- Kaggle MCP refreshed official metadata immediately before submission: 6,905 teams, public top `.809`, 5 submissions/day, Notebook-only submission, internet disabled, CPU/GPU <=9 h, hidden test approximately 4,000 rows. Rules also confirm up to 2 final submissions; Timeline deadline is Jan 13, 2027 23:59 UTC (earlier than metadata's Jan 14 date, so Jan 13 remains operational cutoff).
- Authenticated CLI submission history had no entries dated Nov 24 before this attempt; daily capacity was available. The candidate Notebook and Dataset remain private.
- GPU quota before and immediately after submission: 0.73/30 h used, 29.27 h remaining; refresh 2026-11-28 09:00 JST.
- Strict `.704` family with GLM likelihood removed was submitted from private Notebook `suntree0801/name-that-llm-private-alex704-qwen14-own`, version 2, as submission ref `58814764`. CLI acknowledged 4 submissions remaining today; status is `PENDING`, with no score yet.

## 2026-11-24 19:47 JST — pre-private-Dataset push refresh

- Kaggle MCP refreshed competition metadata, Rules, Code Requirements, Data Description, Timeline, and public leaderboard before creating the native inference Dataset. Team count is 6,932; public top remains `.809`; submissions remain capped at 5/day and 2 final selections. Code submissions remain Notebook-only, offline, at most 9 hours CPU/GPU, with `submission.parquet`; interactive test has 3 rows and hidden rerun about 4,000. Metadata deadline Jan 14 conflicts with Timeline Jan 13, so Jan 13 UTC remains the operational cutoff.
- Rules reconfirm competition-data CC BY-SA 4.0, the winner-code OSI requirement, and public/free external data/model access. These gates are met by the self-trained native assets and the private Dataset; no OQ4 or GLM likelihood weights are included in the strict add-on.
- Authenticated Kaggle CLI quota at 19:33: 4.13/30 GPU hours used, 25.87 h remaining; refresh 2026-11-28 09:00 JST. Dataset creation is private by default; the upload command will omit `--public`.
