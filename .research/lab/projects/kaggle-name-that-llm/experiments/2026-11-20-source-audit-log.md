---
date: 2026-11-20
project: kaggle-name-that-llm
type: source-audit-log
---

# Public source audit — 2026-11-20

- 09:16 JST | https://www.kaggle.com/code/areebbb/0-704-fingerprints-sibling-specialis/versions/13 | Kaggle notebook metadata/source for current public v13; public, GPU/T4, Internet off; title claims `.704`, but no exact v13 submission ref/score was confirmed. The active `n14b_clean` inference path sets `adapters: [OQ4, N14B]`, weights `[0.72, 0.28]`; attached data includes `nuridudak/ntl-q14-lora-v4` (OQ4). Fresh Dataset metadata readback at 09:17 JST still reports `Other (specified in description)`, empty description, current version 1 last updated October 26, 2026. | **(b) 試さない** | Active OQ4 weights do not meet the approved license rule. A version update does not establish reuse rights or exact-version score evidence.
- 09:23 JST | https://www.kaggle.com/code/alexchilton/name-that-llm-0-702-all-public-what-failed | Current public v31 source and metadata read; T4/GPU, Internet off, 25 datasets, 9 Notebook dependencies, 9 Model sources. Notebook text reports the author's Public `.702` submission on Nov 19 and upstream `.704`, while current metadata's last run is Nov 17 UTC; exact score-to-version relation is unclear. Active `n14b_clean` explicitly mixes `[OQ4, N14B]` at `[0.72, 0.28]` and attaches `nuridudak/ntl-q14-lora-v4`. | **(c) 保留** | Promising `.702` self-reported line, but OQ4 is not eligible under the approved external-weight license rule. Reconsider after replacing OQ4 with the own Q14 adapter and auditing licenses of the actually loaded external weights/data; also pin a version-specific score source.
