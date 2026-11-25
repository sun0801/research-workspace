---
date: 2026-11-26
project: kaggle-name-that-llm
tags: [leaderboard, public-notebook-audit, resource-gate]
---

# Leaderboard source review and resource gate

## Current official state (00:37 JST)

- Kaggle competition metadata reports 7,072 teams, maximum 5 submissions/day, Notebook-only submissions, and Balanced Accuracy. Public leaderboard top remains `.813` (team name `NguyenThanhNhan`).
- Refreshed Code Requirements: CPU and GPU notebooks must each finish within 9 hours, Internet disabled, external data/models freely and publicly available, and output named `submission.parquet`. Rules retain the daily maximum of five and two final submissions. Timeline specifies Jan 13, 2027 23:59 UTC; use that earlier date over the Jan 14 metadata deadline.

## Search for the `.813` source

- Kaggle competition Notebook search for `0.813`, `NguyenThanhNhan`, and exact-name variants returned no public Name That LLM scoring notebook attributable to the leaderboard entry. Searching `andy2709` with the competition filter also returned no notebooks; identity is not inferred from unrelated search hits.
- One generic result, `farhanagilalmunzid/notebook3e467a4c97`, has no saved source cells, no Name That LLM dataset or competition attachment, and no score evidence; its metadata only lists a DeBERTa model. **Decision: (b) 試さない**—there is no reproducible scoring method to evaluate.
- The public `.724` Notebook search results remain GLM-likelihood descendants. The strict audit already classified those GLM routes as unusable for strict candidates; the prior source audit holds a separate permissive derivative until pending GLM-free LB results resolve. No fork or configuration change is made in this review.
- **Source search decision: (c) 保留**—continue checking for a public, reproducible solution source for the `.813` entry if one appears; do not infer its method from the leaderboard score alone.

## Host resource check

- Host141 (through `ssh 141`): GPUs 0/1/2 show 9,198 / 11,260 / 7,153 MiB used with 0% utilization; `MemAvailable=702,208 kB`. RAM is below the 16 GiB combined-run gate and each GPU has another-study memory allocated. Leave all Host141 jobs untouched.
- Host142 (local commands only): GPU0 has 15 MiB used and remains reserved for the user's research. GPU1 has 172 MiB used, but the approved native Stage2 GPU set excludes it. Do not start a run there.
- Rate guard passed at 00:37 JST: 99% five-hour remaining, 30% weekly remaining. Latest authenticated Kaggle GPU quota record remains 17.99/30.00 h used, 12.01 h remaining, refresh 2026-11-28 09:00 JST (checked 11/25 22:22 JST).
- No training job, Kaggle Notebook, or submission was started in this review. Daily submission slots remain exhausted from the last checked submission history; the next status poll follows the 30-minute cadence.
