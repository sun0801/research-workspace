---
date: 2026-12-15
project: kaggle-name-that-llm
tags: [public-source-audit, permissive]
---

# Public Notebook audit — 2026-12-15

- 16:34 JST | [Kozy V51](https://www.kaggle.com/code/kozykappa/ntl-lb-0-741-dual-family-prompt-matching) `/51`; Areeb V44 score citation: [Fingerprint V44](https://www.kaggle.com/code/areebbb/0-738-every-model-leaves-a-fingerprint) | page search metadata + exact-version CLI pull + all 55 code cells compared | **(a) 試す** | Kaggle search metadata reports linked Public best`.741`; Areeb V44 explicitly attributes`.741` to Kozy V51. Local candidate's 55 code cells match V51, with private/offline/T4 push metadata. Notebook code has a 7h base phase plus a planned ~1.8h GLM likelihood phase and a final reserve; this is a static schedule, not a measured runtime. Risk: Areeb's cited old slug/version ID `382762375` returns 404 from current CLI, while current slug V51 pull is available and search metadata reports session `382764728`; alias/version mapping remains unverified. Candidate stays local until ref`59904027` is scored and the source mapping is rechecked.
- 16:34 JST | [Areeb Fingerprint V44](https://www.kaggle.com/code/areebbb/0-738-every-model-leaves-a-fingerprint) | exact-version CLI pull and source text | **(c) 保留** | Its V44 text says the three new submissions are pending and identifies`.741` as belonging to the public Kozy V51 source; the hybrid is not independently scored at V44. Revisit if its own submission completes or provides an OOF comparison.
- 16:34 JST | [Mizero Prompt-Paired Sibling Duels V17](https://www.kaggle.com/code/mizeroluckygall/ntl-prompt-paired-sibling-duels-gemini-claude) | Kaggle search metadata + exact V17 CLI pull and source text | **(b) 試さない** | Page metadata's`.738` is the notebook's best linked public result, but V17's own V3 change is marked “scoring”; no independent gain is established. It duplicates the same Gemini/Claude paired-calibration direction as Areeb V44, so no separate hidden run is justified now.

Rules 6(a) was checked against the official Rules on 2026-12-15. The datasets/models attached to Kozy V51 are public Kaggle references and available without a paid API; some license/provenance fields remain unclear. The permissive policy permits trying public sources after recording this residual rights/provenance risk. No forum post or public upload is part of this audit.
