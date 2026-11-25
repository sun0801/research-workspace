---
date: 2026-11-25
project: kaggle-name-that-llm
tags: [strict-candidate, olmo2, private-notebook]
---

# Strict `.667` + OLMo2 add-on

## Decision and scope

- The user chose to exclude the GLM-5.3/Flash likelihood route from strict candidates. Parent is the GLM-free/OQ4-free strict `.667` result, submission ref `58851014`.
- Existing OLMo fixed-weight screens improved an older `.586408` baseline (BA `.595309`, delta `+.008901`), but this does not establish transferability to the current strict parent. A private LB check is the decision test; weight remains fixed at `.25`.
- Created `notebooks/ntl-alex704-q14-own-native-q8-olmo-addon/` from the current strict Notebook. Inherited scoring code and blend settings are unchanged; the new cell adds the existing five-fold OLMo probability as `.25 * log(P_OLMo)` to saved parent logits.
- Active OLMo assets: AllenAI OLMo 2 1124-7B (Apache-2.0) and self-trained five-fold adapter/head assets (Dataset CC BY-SA 4.0; trained from Open Pool v15 and fold-specific official train rows). No GLM-5.3/Flash likelihood path, OQ4 weight/data, or new training.
- Candidate is private, GPU T4, Internet disabled. The helper's pilot projects parent-inclusive runtime and stops at the 8-hour gate. `NB_T0` supplies elapsed parent runtime. The public 3-row preview cannot establish hidden runtime; hidden rerun must exercise its full-data projection.

## Push and checks

- Static checks passed: inherited scoring cells unchanged, added cell parses, final-logit ID/label order and shape are asserted, OLMo probabilities are checked, and the existing output schema validation follows the add-on cell.
- Kaggle private Notebook v1 pushed as `suntree0801/strict-qwen14-native-q8-olmo-add-on` (title-derived canonical slug). Initial kernel state at 15:31 JST: `RUNNING`.
- No competition submission was made. Before any submission, inspect preview/runtime logs, verify output schema and runtime/license gates, and report the candidate and evidence first.

## Next

Poll the running kernel on the 30-minute cadence; record only a state change. If successful, read back the exact output and runtime logs, then use the required pre-submission report before spending a competition submission.

## Post-push review

- After v1 started, a scope review found that the parent defines `LABELS` inside its generated `infer.py`, not in the Notebook global scope. The added cell's direct `LABELS` reference would therefore fail. The running v1 was left untouched; the local candidate now takes the exact label order from `final-logits.npz` and validates length/uniqueness before calling the helper. Push a v2 only after v1 reaches a terminal state, then repeat static and runtime checks. No competition submission was made.
