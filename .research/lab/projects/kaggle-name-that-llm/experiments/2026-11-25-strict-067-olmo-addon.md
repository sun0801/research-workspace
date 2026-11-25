---
date: 2026-11-25
project: kaggle-name-that-llm
tags: [strict-candidate, olmo2, private-notebook]
---

# Strict `.667` + OLMo2 add-on

## Decision and scope

- The user chose to exclude the GLM-5.3/Flash likelihood route from strict candidates. Parent is the GLM-free/OQ4-free strict `.667` result, submission ref `58851014`.
- Existing OLMo fixed-weight screens improved an older `.586408` baseline (BA `.595309`, delta `+.008901`), but this does not establish transferability to the current strict parent. A private LB check is the decision test; weight remains fixed at `.25`.
- Artifact inventory found OLMo component OOF only; no aligned current strict-parent OOF predictions exist for an independent CPU blend confirmation.
- Created `notebooks/ntl-alex704-q14-own-native-q8-olmo-addon/` from the current strict Notebook. Inherited scoring code and blend settings are unchanged; the new cell adds the existing five-fold OLMo probability as `.25 * log(P_OLMo)` to saved parent logits.
- Active OLMo assets: AllenAI OLMo 2 1124-7B (Apache-2.0) and self-trained five-fold adapter/head assets (Dataset CC BY-SA 4.0; trained from Open Pool v15 and fold-specific official train rows). The parent `N14B` adapter used at weight `.28` resolves to `nishantdahal/ntl-handwriting-blend/lora_qwen3_14b`, whose Dataset description states CC BY-SA 4.0. The Nuri `ntl-q14-lora` Dataset has `Other` with a blank description, but its root `meta.json` does not match the Notebook’s `lora_qwen3_14b/meta.json` lookup. No GLM-5.3/Flash likelihood path, OQ4 weight/data, or new training.
- Candidate is private, GPU T4, Internet disabled. The helper's pilot projects parent-inclusive runtime and stops at the 8-hour gate. `NB_T0` supplies elapsed parent runtime. The public 3-row preview cannot establish hidden runtime; hidden rerun must exercise its full-data projection.

## Push and checks

- Static checks passed: inherited scoring cells unchanged, added cell parses, final-logit ID/label order and shape are asserted, OLMo probabilities are checked, and the existing output schema validation follows the add-on cell.
- Kaggle private Notebook v1 pushed as `suntree0801/strict-qwen14-native-q8-olmo-add-on` (title-derived canonical slug). Initial kernel state at 15:31 JST: `RUNNING`.
- No competition submission was made. Before any submission, inspect preview/runtime logs, verify output schema and runtime/license gates, and report the candidate and evidence first.

## Next

Poll the running kernel on the 30-minute cadence; record only a state change. If successful, read back the exact output and runtime logs, then use the required pre-submission report before spending a competition submission.

## Post-push review

- v1 reached terminal `ERROR` at about 1,914 seconds. The parent blend and native Q8 completed (native folds 0–4, no non-finite rows); the OLMo cell failed before loading OLMo because `DATA` is a directory but was passed directly to `pd.read_csv`, raising `IsADirectoryError`. No OLMo inference or runtime projection occurred.
- The post-push scope review also found that `LABELS` exists only inside generated `infer.py`. The local v2 cell now reads `DATA/test.csv`, takes label order from `final-logits.npz`, and validates length/uniqueness before invoking OLMo. Static validation passed: parent scoring cells unchanged; private/offline T4 metadata and OLMo license inputs present.
- v2 reached terminal `ERROR` after parent/native inference (about 1,236 seconds in the parent pipeline). The OLMo helper rejected the parent `LABELS` order before loading OLMo; its metadata requires a different order for the same 18 labels. No OLMo model inference or runtime projection occurred.
- v3 reads the helper’s declared `baseline_labels`, asserts the same class set, then remaps returned probabilities into the exact parent-logit order. Static validation passed and parent scoring cells remain unchanged. Kaggle logs confirm the private preview completed successfully: native folds 0–4 had no non-finite rows; OLMo loaded in FP16 and all five pilot folds passed (peak reserved 6,442 MiB); the fixed `.25` OLMo add-on completed. Pipeline time was 1,595 seconds. Output validation reached the end-cell schema assertions for `submission.parquet`. Since interactive `test.csv` has only 3 rows, full hidden runtime and the 8-hour projection remain unmeasured in preview.
- At 18:08 JST, refreshed the rate guard (5h remaining 85%, weekly 34%) and authenticated quota (GPU 16.71/30h used, 13.29h remaining; refresh Nov 28 09:00 JST). Official Kaggle check at 18:08 reported 7,035 teams, Public leader `.813`, max 5 submissions/day and 2 final selections; Notebook-only, Internet disabled, CPU/GPU <=9h, `submission.parquet`; Timeline deadline Jan 13, 2027 UTC. GLM-5.3/Flash likelihood remains excluded, and no OQ4 or unknown-license weights/data are used.
- After the pre-submission report, submitted private Notebook v3; competition ref `58878374` was `PENDING` at 18:10 JST, leaving 1/5 daily slots. The other Nov 25 refs `58868708` and `58872640` are also pending. Public score and hidden full-test runtime remain pending; no final-submission selection changed.
