---
date: 2026-11-25
project: kaggle-name-that-llm
tags: [strict-candidate, olmo2, mistral, private-notebook]
---

# Strict `.667` + OLMo2 + Mistral add-on

## Rationale and scope

- Based on the strict GLM-free submission ref `58851014` (Public `.667`) plus the fixed `.25` own-OLMo2 add-on currently under LB evaluation (`58878374`). Adds the existing five-fold primary Mistral v14 component at fixed probability share `.25`; no new training, no weight tuning, no GLM likelihood, and no OQ4.
- The historical fixed screen on the older `.586408` primary baseline showed `.599769` with Mistral alone and `.602724` with OLMo2 then Mistral. Those results are only a reason to test transfer on the current `.667` baseline; the Public LB decides adoption.
- Mistral base `mistral-ai/mistral/PyTorch/7b-v0.1-hf/1` was rechecked through Kaggle model metadata: Apache 2.0. Existing primary-fold adapters/heads are in `suntree0801/name-that-llm-private-blend-assets` v2, private, CC BY-SA 4.0; the official file listing includes all five fold bundles. The candidate reads only `mistral/fold-0..4`; other files in that Dataset are not loaded. Existing OLMo assets are private CC BY-SA 4.0 and its base is Apache-2.0. The inherited strict parent uses the previously audited assets. No paid API.
- Reused the existing NF4 inference implementation. The sequence is fixed: apply OLMo at `.25` in logit space, softmax the resulting strict parent probabilities, then blend `0.75 * P_parent_plus_olmo + 0.25 * P_mistral`. The OLMo-adjusted logits stay live for the following cell; the original parent scoring/inference cells and final schema checks are preserved.

## Gates and implementation

- Mistral pilot: 64 official training rows over all five folds on Kaggle T4 x2. Each GPU must retain at least 10% free VRAM. Estimate the 4,000-row hidden inference from pilot load and seconds/row, add 30 minutes overhead and 1.25 margin to elapsed end-to-end Notebook time, and stop if the projected total is at least 8 hours. Full inference has the same 10% per-GPU reserve check.
- Candidate metadata is private, GPU enabled, Internet disabled, T4; inputs add only the licensed Mistral v14 Dataset and Apache-2.0 Mistral base to the existing strict OLMo candidate. The inherited 18 labels remain output classes; there is no GLM predictor/likelihood path.
- Static checks passed: all code cells parse after IPython transforms, strict parent pipeline and final output-validation cells match the source candidate, metadata is private/offline, exact Mistral refs are present, and both VRAM/runtime gates are present.
- 2026-11-25 18:22 JST pre-push check: Kaggle metadata reports 7,037 teams and 5 submissions/day. Rules refreshed at 18:08; Code Requirements and Timeline refreshed at 18:22: Notebook-only, internet disabled, CPU/GPU <=9h, `submission.parquet`, 2 final selections, Jan 13, 2027 UTC final deadline. Public leader `.813` was checked earlier today. GPU quota 16.71/30h used, 13.29h remaining (refresh Nov 28 09:00 JST); Codex rate guard 84% five-hour, 34% weekly.
- Private kernel `suntree0801/strict-qwen14-native-q8-olmo-mistral-add-on` v1 pushed at 18:24 JST. Remote metadata confirms private, T4 GPU, Internet disabled, Mistral model and approved datasets attached. Initial state `QUEUED`. No competition submission made; hidden runtime/LB and actual Mistral pilot remain pending.
- 2026-11-25 19:06 JST: Local artifact inventory found no prompt-grouped OOF for the current strict `.667` composite parent. Available Mistral/OLMo OOF predictions come from different bases, so they do not provide a valid CPU cut screen for this candidate. Keep the private preview and leaderboard result as the relevant transfer evidence; do not infer a decision from the mismatched OOFs.
- 2026-11-25 19:28 JST scheduled poll: the same kernel changed from `QUEUED` to `RUNNING`. Kaggle GPU quota is 17.08/30 h used, 12.92 h remaining (refresh Nov 28 09:00 JST). Submission refs `58878374`, `58872640`, and `58868708` remain `PENDING`; no new submission was made.
- 2026-11-25 20:00 JST: v1 ended `ERROR`. Logs show the parent prediction pipeline finished in 1,205 seconds and all five OLMo pilot folds completed (1.0–1.5 seconds/fold, peak reserved 6,442 MiB); Mistral was not loaded and its pilot/VRAM/runtime gates were not reached. The Mistral cell called `pd.read_csv(DATA)` even though `DATA` is `/kaggle/input/competitions/name-that-llm`, causing `IsADirectoryError`; the log ends at 1,661 seconds. No Mistral candidate submission was made.
- v2 fixes the input to `pd.read_csv(os.path.join(DATA, 'test.csv'))` and corrects the stale `.626` blend labels; blend coefficients and gates are unchanged. Official pre-push refresh confirms Notebook-only, Internet disabled, CPU/GPU <=9 hours and 5 submissions/day; competition metadata lists 7,049 teams. Pre-push guard at 20:03: 5-hour 97%, weekly 33%; GPU quota 17.17/30 h used, 12.83 h remaining. Private kernel v2 pushed at 20:04 JST; initial status `RUNNING`. No competition submission made.
- Implementation commit: `9d819dd`. Workspace record and README are committed together at this candidate milestone.

## Next

Wait for the scheduled 30-minute status poll. If the preview fails, diagnose the exact stage before changing inference settings. If it passes, record the measured 64-row GPU peak, parent-inclusive runtime projection, output parquet checks, and preview-only runtime limitation; report candidate and current submission quota before any competition submission.
