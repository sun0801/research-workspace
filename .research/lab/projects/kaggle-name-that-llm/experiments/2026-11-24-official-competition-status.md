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

## 2026-11-24 20:08 JST — native candidate pre-push refresh

- Kaggle MCP refreshed competition metadata, Rules, Code Requirements, Data Description, Timeline, and Public leaderboard. Team count is 6,933; Public leader is now `.813` (up from `.809` at 19:47). Submission cap remains 5/day with 2 final selections. Notebook-only, offline, <=9 h CPU/GPU and `submission.parquet` requirements remain unchanged. Hidden test is about 4,000 rows on unseen prompts. Overview deadline Jan 14 UTC still differs from Timeline Jan 13 UTC; use Jan 13.
- Rules and asset-license audit remain unchanged for this private strict candidate: competition notebook code is permitted under the public-code-sharing rule; prediction-time external weights/data are checked, and no GLM likelihood or OQ4 asset is attached. The native Dataset is private, CC BY-SA 4.0; base Qwen3-Embedding-8B is Apache 2.0.
- Authenticated CLI GPU quota: 4.68/30 h used, 25.32 h remaining; refresh 2026-11-28 09:00 JST. These gates were checked immediately before private Notebook version 1 was pushed.

## 2026-11-24 20:34 JST — quota poll

- Authenticated Kaggle CLI quota: GPU 5.11/30 h used, 24.89 h remaining; refresh 2026-11-28 09:00 JST. The permissive `.721` private preview remained `RUNNING` at 20:33; native strict candidate v1 remained queued at its last scheduled check. No state change to either job was inferred from quota alone.
