---
date: 2026-11-25
project: kaggle-name-that-llm
tags: [experiment, kaggle-notebook, private-preview, native-q8, diagnosis]
spec: specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md
---

# Strict native Q8 private preview — path-resolution failure

## Version 1 result

- Notebook: private `suntree0801/strict-alex704-qwen14-own-native-q8`, version 1; T4, internet disabled.
- Scheduled status check at 2026-11-25 00:43 JST returned `ERROR`. `kaggle kernels output .../1` retrieved the session log.
- Execution reached the asset checks after about 169 seconds and stopped at the assertion for `native-assets/manifest.json`. It did not load the native model, run GPU inference, produce submission output, or measure inference runtime.
- Kaggle Dataset v1 `suntree0801/ntl-native-qwen3-embedding-8b-own-stage2` is attached and its official file listing contains `native-assets/manifest.json`, all five fold trainables/calibrations, and the base files. The notebook source instead assigns the flat path `/kaggle/input/ntl-native-qwen3-embedding-8b-own-stage2/native-assets` directly. `MOUNT_ALIASES` has no entry for this private Dataset, while other attached inputs use namespaced `/kaggle/input/datasets/<owner>/<slug>` paths.
- Diagnosis: path resolution mismatch, not missing Dataset contents, model incompatibility, license, VRAM, or inference runtime. The existing `asset_path()` helper can resolve the private Dataset if given the matching alias.

## Next

- Local repair adds `/kaggle/input/ntl-native-qwen3-embedding-8b-own-stage2` → `/kaggle/input/datasets/suntree0801/ntl-native-qwen3-embedding-8b-own-stage2` to `MOUNT_ALIASES` and resolves `NATIVE_Q8_OWN_DIR` through `asset_path()`. Local metadata ID now matches the verified existing Kaggle ref.
- Pre-push gate at 00:48 JST: official Code Requirements and Rules refreshed; current Notebook ref is private/offline/T4, Dataset v1 is private/Ready/CC BY-SA 4.0, GPU quota 20.60 h remains, Codex rate guard passes. No submission was made.
- 2026-11-25 00:49 JST: pushed private Notebook version 2 to `suntree0801/strict-alex704-qwen14-own-native-q8`; Kaggle CLI confirmed it was successfully pushed. The session was `RUNNING` at the first status poll. Version 1 remains an unchanged failure diagnostic.
- Version 2's follow-up and failure are recorded below. Current live run is version 3; monitor it at 30-minute intervals and, on completion, verify native predictions, output rows/schema, and runtime. Do not submit until those checks and the required pre-submit refresh pass.

## Version 2 failure and version 3 preview

- 2026-11-25 01:19 JST scheduled poll changed v2 to `ERROR`. `kaggle kernels output suntree0801/strict-alex704-qwen14-own-native-q8/2 -p /tmp/kaggle-strict-native-v2-output` retrieved the logs and artifacts.
- The Dataset mount alias now resolves correctly. The Qwen3-Embedding-8B backbone and heads loaded; failure occurred before native prediction in `native_q8.windows()` at `tokenizer('', add_special_tokens=True)['input_ids'] == [151643]`. The runtime tokenizer's automatic empty-input special tokens are not the manual terminal-token contract. The upstream Qwen3-Embedding tokenizer config maps `<|endoftext|>` to 151643 and declares `<|im_end|>` as `eos_token` (151645). [Tokenizer config](https://huggingface.co/Qwen/Qwen3-Embedding-8B/blob/main/tokenizer_config.json)
- Kaggle model metadata confirms the attached source is `qwen-lm/qwen-3-embedding/Transformers/8b` v1, Apache 2.0; its official file list includes `tokenizer_config.json`. No model weights were downloaded locally.
- The downloaded `submission.parquet` has the expected `id, model` columns but only the 3-row public test preview; it was written by the blend before native failed and is not a valid native-candidate result. No submission was made. The failed run reached the assertion at about 1,313 seconds; this is not a completed runtime measurement.
- Runtime context from the v2 log: the public run loaded 2,699 official train rows plus 3 test rows. Its Qwen14 grouped-Gaussian feature pass processed 338 batches (training and test features) in 432 seconds; thus the 22-minute partial run is not a 3-row-only cost. Hidden-test runtime still needs projection from v3's measured native and test-only stages against the 9-hour limit.
- Repair keeps the approved `TERMINAL = 151643` sequence construction and checks `tokenizer.convert_tokens_to_ids('<|endoftext|>') == TERMINAL` instead. The change is in the actual push source `notebooks/ntl-alex704-q14-own-native-q8/ntl-alex704-q14-own-native-q8.ipynb` (one assertion only); no model, blend, share, or window-length settings changed.
- 2026-11-25 01:26 JST pre-push gate: Rules and Code Requirements refreshed (private Notebook, GPU enabled, internet disabled; 9-hour CPU/GPU cap; `submission.parquet`); team count 6,972, Public leader `.813`; quota 10.40/30.00 GPU hours used, 19.60 remaining; rate guard passed (95% five-hour, 42% weekly remaining). No submission was made.
- 2026-11-25 01:27 JST: pushed private version 3 to the same Notebook. First CLI status poll returned `RUNNING`; the scheduled 01:58 poll later changed to `ERROR`.
- Post-push source verification: pulled version 3 with `kaggle kernels pull .../3`; the token-ID assertion is present and the old empty-input assertion is absent. Remote metadata remains private, GPU-enabled, internet-disabled, T4. The active `MODELS` list contains Qwen/LLama/DeBERTa paths only; GLM appears in inherited source acknowledgments and class labels, not as a likelihood model or model source. OQ4 is absent from attached datasets and model paths.

## Version 3 failure diagnosis

- 2026-11-25 01:58 JST scheduled `kaggle kernels status` changed v3 to `ERROR`. `kaggle kernels output .../3 -p /tmp/kaggle-strict-native-v3-output` retrieved the output after an initial unversioned request was denied. No configuration was changed and no submission was made.
- The tokenizer and Dataset mount fixes passed; the native Qwen3-Embedding-8B worker exited 0, built its backbone/heads, and produced all five fold outputs. Each fold had only the three public preview rows (three windows, zero non-finite rows); all five native folds took 157 seconds total.
- The Notebook then computed per-fold agreement against the blend `[0.667, 0.667, 0.333, 0.333, 0.667]` and stopped at `native_min_agree=0.35`, because the minimum was `0.333`. On a three-row preview, agreement changes in 1/3 increments, so this failure is caused by the preview-sized guard crossing the cutoff. It does not establish a quality failure on the full hidden test set; equally, it is not a valid candidate result. The full run ended around 1,545 seconds (25.8 minutes), but this is only a three-row preview runtime.
- The output includes a small `submission.parquet`, but the notebook raised before completing inference; it is not accepted as a valid native-blend submission. Kaggle status/output access for the explicit version worked, so there is no outstanding log-access blocker.
- Resolution: after reporting the gate behavior, version 4 made the check diagnostic only for the <=3-row preview while preserving the .35 refusal gate for larger inputs. Version 4 remains pending; no competition submission until output validation and the 9-hour runtime gate are satisfied.


## Version 4 preview-only guard

- After reporting the v3 gate behavior, changed only the native/blend agreement guard: for `len(test) <= 3`, agreement remains logged but is diagnostic; for larger inputs, the existing `.35` minimum gate is unchanged. Model sources, weights, blend, shares, and other inference settings are unchanged.
- 2026-11-25 02:09 JST pre-push refresh: official Rules and Code Requirements still require Notebook-only submission, internet disabled, CPU/GPU runtime <=9 hours, and `submission.parquet`; interactive test has 3 rows and hidden rerun about 4,000. Local metadata remains private, GPU-enabled, offline, with the same attached refs. GPU quota 11.51/30.00 h used, 18.49 remaining (refresh 2026-11-28 09:00 JST); rate guard passed at 01:56 (92% five-hour, 41% weekly remaining).
- 2026-11-25 02:10 JST: pushed private version 4 to the same Notebook. Initial status is `QUEUED`. No competition submission was made. Preview success will validate the pipeline and artifact shape only; full hidden-test runtime still requires a valid estimate under the 9-hour limit.
- 2026-11-25 03:10 JST runtime projection (not a full-size measurement): v3 native used batch size 4 and processed 3 windows in 1–2 seconds per fold, excluding fold load; the approved test size is about 4,000 passages. Linear scaling at roughly one window per passage gives about 1.9–3.7 hours for five native folds. The existing 25.8-minute run already includes the 2,699-row train-side pipeline, while Qwen14's largest logged train pass was 338 batches/436 seconds; allowing roughly another 10–30 minutes for the extra hidden rows in other feature stages gives a working end-to-end projection around 2.5–5 hours, below the 9-hour cap. This extrapolation is uncertain because the preview has only three rows and hidden passage lengths/window counts may differ; do not report it as measured runtime.
- 2026-11-25 04:12 JST: `kaggle kernels pull .../4` readback confirms the remote Notebook has the <=3-row diagnostic path and retains the `.35` rejection gate for larger inputs. No GLM/model/blend changes were introduced in v4.
- 2026-11-25 04:18 JST remote v4 source audit: configured inference members are `q14v5`, `q8v5`, `ll8v5`, `n14b_clean`, `q25_14`, and `deb`, plus the own native Q8 stage; no GLM likelihood member is active. The inherited markdown cell still described the parent GLM ensemble, so its strict-candidate description was corrected locally. This documentation-only edit is not pushed while v4 is queued; include it in a later version after v4 reaches a terminal state.
- 2026-11-25 04:40 JST scheduled `kaggle kernels status` changed version 4 from `QUEUED` to `RUNNING`. No submission was made.
- 2026-11-25 05:10 JST scheduled status changed v4 from `RUNNING` to `COMPLETE`. `kaggle kernels output .../4 -p /tmp/kaggle-strict-native-v4-output` retrieved the session log and `submission.parquet`.
- v4 completed the full private preview in 1,552 seconds (25m52s) with 2,699 train rows and the 3-row public test preview. The native worker built Qwen3-Embedding-8B and completed all five folds, each with 3 windows and zero non-finite rows; native stage total was 266 seconds. Per-fold agreement remained `[0.667, 0.667, 0.333, 0.333, 0.667]`; the preview-only branch logged it diagnostically and wrote the native-share-0.40 blend. The `.35` refusal gate remains for larger inputs. `wrote blend without ATLAS` is expected here: this candidate's CLI defaults `atlas_mode=off` and passes no Atlas directory; it is not a runtime failure.
- Independent artifact check with the Kaggle Python environment: Parquet has exactly 3 rows and columns `id, model`; IDs match the local official `data/test.csv` in order, are unique/non-null, and all predictions are valid training labels. No Public LB score exists because no competition submission was made.
- Runtime remains a preview measurement, not the hidden run. The current working projection for about 4,000 hidden rows is 2.5–5 hours with uncertainty from token/window lengths; this is below the 9-hour cap as an estimate, not a measured full-size result.
- 2026-11-25 05:16 JST: authenticated quota is 14.01/30.00 GPU hours used, 15.99 remaining (refresh 2026-11-28 09:00 JST); rate guard passes (5-hour 97%, weekly 40%). The local-only GLM-free markdown correction remains unpushed; prepare the corrected descriptive version before the one competition submission. No submission yet.
