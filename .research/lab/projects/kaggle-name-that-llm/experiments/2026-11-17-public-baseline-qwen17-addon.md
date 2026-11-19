---
date: 2026-11-17
project: kaggle-name-that-llm
type: experiment-log
status: .626-rebased-submitted-pending
---

# Qwen17 add-on to the Public `.620` blend: private preview runtime

## Candidate and result

- The Notebook source identifies the parent as the Public `.620` blend and adds Qwen3-8B, five-fold OLMo2-7B, and Qwen3-1.7B with fixed log-probability weight `.25` each. Its primary OOF screen reports BA `.596428` for Qwen8+OLMo and `.594937` after adding Qwen17 (delta `−.001491`, prompt-bootstrap 95% CI `[−.009310,+.006296]`). This is not clear OOF degradation; Public LB remains the decision.
- Private kernel `suntree0801/name-that-llm-qwen-olmo-qwen17-addon` v3 was `COMPLETE` when checked at 22:20 JST. The session output contains `submission.parquet`; no competition submission or Public LB result was produced.
- Kaggle session elapsed about 831 seconds. The preview input had 2,699 training rows, 3 test rows, and 2 GPUs. The model pipeline completed in 789 seconds before notebook conversion/output packaging.
- Qwen3-8B: 64-row pilot completed in 15.3s; projected hidden inference was 1,994.6s, with GPU0 peak reserved memory 7,236 MiB.
- Qwen3-1.7B: 64-row pilot completed in 2.7s; projected hidden inference was 2,202.1s, with GPU0 peak reserved memory 4,238 MiB.
- OLMo2-7B: five fold probes completed; peak reserved memory was 6,450 MiB. For the 3-row preview, the notebook projected 10,253.8s for 4,000 hidden rows, below its 28,800s internal gate. Adapter loading took 125.1s. This is a runtime projection from the notebook's pilot, not a measured full hidden run.
- This runtime supports the internal runtime/memory gate for the candidate pipeline. The downloaded preview `submission.parquet` has 3 rows and columns `id, model`, with no nulls or duplicate IDs. The three preview IDs and order match official `test.csv`; all predicted classes are within the 18-class `train.csv` domain. This preview is not the full hidden-scoring artifact, and improvement over `.626` on Public LB remains unverified.

## Next decision

Keep the candidate pending one Public LB comparison against current best ref `58456880`. The runtime candidate is authored as `.620` + Qwen8/OLMo/Qwen17 fixed additions; the `.626` comparison ref is the current OLMo-enhanced best. At the time of recovery, today's five competition submissions were already used, so no submission was made. Report the candidate and its preview-only runtime basis before submitting when a slot is available. No new model training was performed in this run.

## 2026-11-17 23:24 JST — `.626` + Qwen17 local candidate prepared

- Prepared `name-that-llm-private-olmo-qwen17-addon` from the exact local `.626` Notebook source for ref `58456880`, adding the existing Qwen3-1.7B inference cell at fixed log-probability weight `.25`. The `.626` baseline and OLMo branch, original final blend/Sinkhorn, offline setting, and private T4 metadata are preserved. Added only the already-used private Qwen17 assets and Qwen3-1.7B base model inputs.
- The inserted cell reuses the prior 64-row probability pilot, 1.25× projection for 4,000 rows, 8-hour internal projection gate, label alignment, and T4 memory reserve. It does not train a model or tune weights. The previous `.620`-parent OOF result is only a weak screen; this exact `.626` composition has no OOF comparison and Public LB decides adoption.
- Local source: [`name-that-llm-private-olmo-qwen17-addon`](../../../../../kaggle/name-that-llm/notebooks/name-that-llm-private-olmo-qwen17-addon/) and builder [`build_olmo_qwen17_addon_notebook.py`](../../../../../kaggle/name-that-llm/scripts/build_olmo_qwen17_addon_notebook.py). It is prepared but not pushed or run. Keep it behind the `.684` baseline submission and the in-flight NF4 Mistral runtime to avoid competing for Kaggle GPU quota.

## 2026-11-18 00:25 JST — `.626` + Qwen17 private preview queued

- With the NF4 Mistral runtime complete and submission slots not yet confirmed for the new UTC day, pushed the local `.626` + Qwen17 candidate as private T4 kernel v1. Canonical remote ref is `suntree0801/name-that-llm-private-olmo-qwen17-add-on`; CLI status is `QUEUED`. Metadata readback confirms private, GPU enabled, Internet disabled, T4, plus the Qwen17 private asset and Qwen3-1.7B base inputs. No competition submission was made.
- Kaggle warned that the metadata ID did not resolve from the title. Remote readback established the canonical title-derived slug. The local builder and metadata now use that canonical slug for future pushes; the running v1 was not repushed.
- This is a private preview/runtime check of an existing component, not a new model-training run. LB submission order remains `.684` baseline, then NF4 Mistral on the resulting baseline, then Qwen17.

## 2026-11-18 01:57 JST — private preview status changed

- After the 30-minute polling interval, authenticated `kaggle kernels status suntree0801/name-that-llm-private-olmo-qwen17-add-on` changed from `QUEUED` to `RUNNING`. Rate guard passed immediately before polling (5-hour remaining 100%, weekly remaining 63%). No output or runtime result is available yet; no duplicate push or competition submission was made.

## 2026-11-18 02:27 JST — private preview complete

- Authenticated `kaggle kernels status suntree0801/name-that-llm-private-olmo-qwen17-add-on` changed to `COMPLETE`. Recovered output with `kaggle kernels output`; the session log ends at about 716 seconds. The downloaded `submission.parquet` has 3 rows, columns `id, model`, no nulls or duplicate IDs, and labels within the 18-class domain. This remains a public-format preview: the log reports `test (3, 2)` and does not verify the hidden full-test runtime. No competition submission or duplicate push was made.

## 2026-11-18 17:23 JST — `.626` + Qwen17 competition submission

- Pre-submit gates: current Public best parent `.626` (ref `58456880`); fixed Qwen17 log-probability weight `.25`; no tuning. Prior primary OOF screen was a small negative delta (`−.001491`, paired prompt-bootstrap 95% CI `[−.009310,+.006296]`), so it is not a clear rejection and the Public LB comparison is informative. Private T4 preview completed and validated 3-row schema/IDs/labels; a 64-row pilot and 1.25× projection feed the candidate's 8-hour internal gate. This is a projection, not a measured hidden full-run runtime.
- License audit for the exact private Notebook inputs: `ntl-handwriting-blend`, private OLMo adapter assets, and private blend assets list CC BY-SA 4.0; Qwen3-14B, Qwen2.5-14B, Qwen3-1.7B, and OLMo-2 model sources have explicit Apache-2.0 metadata. The exact source baseline Notebook code license is unverified (see 2026-11-19 correction below). The private bitsandbytes dataset metadata field is `Other`, but its official file listing includes the pinned `0.50.2` wheel, `LICENSE`, provenance README, and checksum; the wheel package metadata explicitly declares MIT and the saved integrity check passed. The asset audit does not clear the full candidate while parent code rights remain unverified.
- Immediately before submission: rate guard passed (5-hour 99%, weekly 54%); Kaggle GPU quota was 27.12h/30h; submission history showed one submission that day (`58492917`) and four slots remaining. Private kernel v1 `suntree0801/name-that-llm-private-olmo-qwen17-add-on`, T4/GPU enabled, Internet disabled.
- Submitted with `kaggle competitions submit name-that-llm --file submission.parquet --kernel suntree0801/name-that-llm-private-olmo-qwen17-add-on --version 1`; accepted as ref `58501557`. Immediate authenticated submission-list read showed `PENDING`, score fields blank, and three daily slots remaining. Do not repeat or alter the candidate while scoring; resume with the 30-minute status cadence and record only a state change.


## 2026-11-18 19:35 JST — competition result recovered

- Authenticated `kaggle competitions submissions name-that-llm` changed ref `58501557` from `PENDING` to `COMPLETE`, Public score `.624`. Against current best `.626` (ref `58456880`), delta is `−.002`, below the `.005` noise threshold; do not adopt. No private score or full hidden runtime was exposed in the CLI result.

## 2026-11-19 follow-up — `.626` parent code-license correction

- The exact `.620` parent source is `nishantdahal/two-stage-lora-part-two` v2. Its current Kaggle metadata has no code-license value, and its source only declares licenses for the data and model inputs. The `.626` private parent kernel metadata also has `license: null`; the previous pre-submit statement that the source Notebook code was Apache-2.0 is unsupported and is superseded.
- Kaggle's public-Notebook fork feature and service-scoped Terms do not identify an explicit code license for this Notebook. The `.624` result remains a historical LB observation, but this fork lineage is not cleared for future derivations under the project's explicit-license rule. No further notebook from this lineage will be pushed or submitted unless the code license is explicitly confirmed or a separately approved clean-room plan is adopted.
