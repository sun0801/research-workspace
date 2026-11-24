---
date: 2026-11-25
project: kaggle-name-that-llm
tags: [notebook-audit, licensing, strict-candidate]
---

# Public Notebook audit — 2026-11-25

- 01:49 JST | https://www.kaggle.com/code/junction985985/ntl-g721-plain v1 (last run 2026-11-22 JST) | Kaggle metadata and pulled source; active model config and inference cells | **(b) 試さない（strict候補）** | Code executes the GLM-5.3/Flash likelihood stage, loads OQ4 in the Qwen14 adapter blend, and uses legacy native Q8 weights at share 0.40. GLM path is excluded from the user's strict candidate; OQ4 and legacy native weights do not meet the explicit prediction-time license gate. The `.721`-like title is not independent score evidence.
- 01:49 JST | https://www.kaggle.com/code/mzishran/name-that-llm-which-sibling-wins v2 (last run 2026-11-22 JST) | Kaggle metadata and pulled source; active model config and inference cells | **(b) 試さない（strict候補）** | Same GLM likelihood, active OQ4 adapter, and legacy native Q8 path as `ntl-g721-plain`; no distinct strict-eligible component to test. Its single vote and title do not verify a scored result.
- 01:49 JST | https://www.kaggle.com/code/farhanagilalmunzid/notebook3e467a4c97 v3 (script; last run 2026-11-22 JST) | Metadata and full script source | **(b) 試さない** | CPU TF-IDF/Logistic Regression baseline. The author reports v1 Public 0.297 and v2 proxy grouped holdout 0.6667/CV 0.6639, while explicitly expecting real Public near 0.32. The reported Public is below our `.560` best, and the proxy does not establish a competitive candidate.
- 01:51 JST | https://www.kaggle.com/code/marceloasl99/0-722-sota-apex-glm-hung2-v35 v2 (last run 2026-11-22 JST) | Kaggle metadata and pulled source; active GLM and OQ4/native code paths | **(b) 試さない（strict候補）** | v35 still executes the GLM-5.3/Flash likelihood pipeline, loads OQ4 in the Qwen14 blend, and uses the legacy native Q8 asset at share 0.40. The `.722` title is not independent score evidence. The licensing and strict-candidate exclusions are unchanged from related GLM siblings.
