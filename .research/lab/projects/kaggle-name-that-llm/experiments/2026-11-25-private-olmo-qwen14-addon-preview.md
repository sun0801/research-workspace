---
date: 2026-11-25
project: kaggle-name-that-llm
tags: [experiment, kaggle, private-preview, strict, olmo, qwen3-14b]
---

# Public `.626` baseline + own OLMo/Qwen14 add-on

## Candidate and gate

- Existing candidate: `suntree0801/name-that-llm-private-olmo-qwen14-own-add-on`; local source under `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/name-that-llm-private-olmo-qwen14-own-addon/`.
- Comparison target: existing Public `.626` Notebook family. The candidate preserves its fixed SVC, Qwen3-14B, Qwen2.5-14B, and DeBERTa components; adds the existing own-trained OLMo2 five-fold predictor at fixed weight `.25` and own-trained Qwen3-14B predictor at fixed weight `.25`. No new training or weight tuning in this trial.
- GLM route excluded. The target labels still include the competition's GLM classes; there is no GLM predictor or GLM likelihood feature. No OQ4 or third-party native Q8 weights are attached.
- Active external data/weights: `nishantdahal/ntl-handwriting-blend` (CC BY-SA 4.0), private own-OLMo assets (CC BY-SA 4.0), private own-Qwen14 adapter (CC BY-SA 4.0), and Qwen3-14B-Base, Qwen2.5-14B, OLMo2-7B model v1 (Kaggle variation metadata reconfirmed Apache 2.0 on 11/25). The attached bitsandbytes wheel is software; its embedded metadata and LICENSE were verified as MIT in the 11/17 and 11/21 logs.
- Metadata: private, GPU enabled, internet disabled, competition `name-that-llm`, T4. Attached dataset/model refs were checked against the local candidate metadata. Notebook code reuse follows Rules 3.6.b; active external weights/data were checked separately.

## Pre-push conditions and state

- 2026-11-25 official check: Notebook-only; internet disabled; CPU/GPU each capped at 9 hours; output `submission.parquet`; 5 submissions/day and 2 final selections. Public leaderboard top `.813`, 7,012 teams. Overview gives Jan 14 while Timeline gives Jan 13, 2027; use the earlier Jan 13 deadline.
- Codex rate guard passed: 5-hour remaining 94%, weekly remaining 38%. Kaggle GPU quota before push: 14.39/30 hours used, 15.61 hours remaining (refresh 2026-11-28 09:00 JST).
- The normal sandbox's bwrap setup fails (`RTM_NEWADDR`); the installed bwrap binary also cannot create a user namespace (`uid map: Permission denied`). Read-only gates and the already-authorized Kaggle CLI push succeeded through the approved elevated execution path.
- 2026-11-25 12時台: pushed the existing candidate as a private Notebook, version 1. Kaggle returned `suntree0801/name-that-llm-private-olmo-qwen14-own-add-on`; first status was `RUNNING`. No competition submission was made.

## Preview result

- Version 1 ended `ERROR` after about 704 seconds, at Notebook cell `In [7]`. OLMo completed all five 64-row pilot passes (0.8–1.0 s each; peak reserved 6,450 MiB) and its fixed `.25` predictor. Qwen14 then failed before model loading with `FileNotFoundError: Self-trained Qwen14 private Dataset is incomplete`; no `submission.parquet` was produced.
- Root cause confirmed from Kaggle Dataset v1 file listing: `adapter_config.json`, `adapter_model.safetensors`, `heads.safetensors`, and `meta.json` are at the Dataset root, while the Notebook assumed an `adapter/` subdirectory for the LoRA files. The files themselves are present; this is a path-layout mismatch, not missing weights or a runtime/memory failure.
- Corrected only the adapter path resolution in the existing Notebook and reusable `ADDON_CELL` source: accept either nested `adapter/` or flat root layout, report any missing relative paths, and load PEFT from the resolved directory. Model, pooling, weights, blend and privacy settings did not change. The Notebook cell compiles and matches the builder source.
- The first version 2 push was rejected with HTTP 409 because local metadata `id` did not match the established remote slug (`own-addon` vs `own-add-on`); no new Kaggle version was created. Updated only the ID to the existing remote slug. Version 2 then pushed successfully.
- 2026-11-25 12:26 JST pre-push refresh: 7,014 teams, Public top `.813`; Rules/Code Requirements still Notebook-only, offline, CPU/GPU <=9 hours, `submission.parquet`, 5 submissions/day and 2 final selections. GPU quota 14.59/30 hours used, 15.41 remaining; rate guard 92% five-hour/38% weekly.
- 2026-11-25 12:27 JST: remote version 2 is `RUNNING`; metadata readback confirms private, GPU enabled, internet disabled, with the approved datasets and models attached. No competition submission was made.
- Runtime projection, GPU peak for the self-Qwen14 pilot, Qwen inference, complete blend, and output parquet remain pending for version 2. Do not submit before retrieving and validating them.


## Version 2 failure and diagnostic version 3 (2026-11-25)

- Version 2 ended `ERROR` after about 813 seconds at the 64-row self-Qwen14 probability gate. OLMo completed its five pilot folds and fixed predictor; Qwen14 Dataset resolution and model load succeeded. No `submission.parquet` was created, and runtime projection, Qwen14 GPU peak, and full blend were not reached.
- The exception combined non-finite probabilities and row-sum mismatch, so the log does not identify which predicate failed. Since probabilities are checked immediately after fp32 softmax, non-finite activations/logits are the leading hypothesis; the exact first bad tensor and affected examples remain unconfirmed. No model, precision, batch, pooling, weight, or blend configuration was changed.
- Per the user's choice, exclude the GLM likelihood route from this strict candidate. Its only GLM references are the required output label classes; there are no GLM model/dataset refs or GLM inference features. OQ4 and third-party native Q8 remain absent.
- Added diagnostic-only output to the Notebook and its `ADDON_CELL` generator source. It reports the first non-finite stage (selected hidden state/layer, normalized pool, features, logits, or probabilities), affected pilot rows/token lengths, and finite row-sum range/error. It does not change inference values or candidate settings.
- After the 13:01 JST pre-push refresh (7,017 teams; Public top `.813`; 5 submissions/day; 2 final selections; Notebook-only/offline; CPU/GPU <=9h; `submission.parquet`), pushed private version 3. Kaggle readback remains private, GPU-enabled, and internet-disabled with the same approved inputs. Status was `RUNNING`; no competition submission was made.
- At push, Kaggle GPU quota was 14.82/30h used, 15.18h remaining (refresh 2026-11-28 09:00 JST); rate guard was 89% five-hour and 37% weekly remaining.
- Next: collect version 3 output/log on the next 30-minute poll. If validation fails, use the printed stage/row diagnostics before considering a configuration change. Do not submit without a valid parquet and runtime/resource gate.


## Version 3 diagnosis and FP32 retry (2026-11-25)

- Version 3 ended `ERROR` at 13:33 JST after about 809 seconds. Its 64-row pilot had 846 non-finite probability entries across 47 rows; the first bad *selected* hidden state was layer 9. Bad rows span token lengths 56–348, so this is not limited to long prompts. Among finite rows, probability sums ranged 0.99999994–1.00000012 (maximum absolute error `1.2e-7`); the row-sum predicate was not the cause. No `submission.parquet`, runtime projection, or Qwen14 peak was produced.
- Recipe comparison: the approved Qwen14 training runner enforces BF16 4-bit compute; the Notebook used FP16 4-bit compute and FP16 autocast. This precision mismatch is the leading explanation for non-finite hidden states, though activation overflow is not proven from the available tensors. NVIDIA's CUDA programming guide lists BF16 operations as unavailable for CC 7.x, so simply switching the Kaggle T4 to native BF16 is not viable (https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html).
- After reporting the failure, changed only own-Qwen14 inference to keep NF4/double-quantized weights but use FP32 model/4-bit compute and no FP16 autocast. Batch size, pooling, weights, blend, data and other members are unchanged. The existing post-load 4-GiB reserve and measured pilot/8-hour projection remain the gates.
- Version 4 was pushed at 13:37 JST; readback status `RUNNING`. It remains private, GPU-enabled and offline with the same inputs. Kaggle GPU quota at 13:36 was 15.04/30h used, 14.96h remaining; rate guard was 88% five-hour and 37% weekly. No competition submission was made.
- Next: collect v4 logs/output on the next scheduled 30-minute poll. Continue only if FP32 resolves the non-finite values and the memory/runtime gates pass; otherwise report the exact error and retain the current strict `.667` submission as best.


## Version 4 preview and competition submission (2026-11-25)

- Version 4 completed at 14:07 JST; preview pipeline took 864 seconds. The Qwen14 64-row pilot returned finite probabilities, took 66.0 seconds, and projected 4,000-row total runtime to 6,019.5 seconds with a 1.25 margin (below the internal 8-hour gate). GPU 0 peak reserved memory was 9,178 MiB; the 4-GiB post-load reserve gate passed. No selected hidden-state non-finite diagnostics appeared.
- OLMo five-fold pilot completed (0.8–0.9 seconds/fold; peak reserved 6,450 MiB). Fixed `.25` OLMo and `.25` own-Qwen14 members ran. The Notebook preview itself used the public 3-row `test.csv`; `submission.parquet` has columns `id,model`, 3 IDs in test order, 0 nulls, 0 duplicate IDs, and labels inside the 18-class set. Hidden full-test runtime is still a projection, not measured runtime.
- Readback confirms kernel v4 remains private, GPU-enabled, offline, T4, with only the approved `.626`/OLMo/own-Qwen14 sources and no GLM inference path.
- After the pre-submission report, submitted v4 as competition ref `58868457` at 14:09 JST. Initial status is `PENDING`; four of five daily submissions remain. Public/Private score and actual hidden runtime are pending.
- Next: check ref `58868457` on the 30-minute cadence. Compare Public score to the strict best `.667` (ref `58851014`); a gain below `.005` is noise under the spec. Do not select a Final submission yet.

## Competition result and runtime evidence (2026-11-25 17:10 JST)

- Submission ref `58868457` reached `COMPLETE` with Public BA `.643`. Its parent reference was Public `.626`, so the fixed own-OLMo `.25` + own-Qwen14 `.25` candidate improved that parent by `.017`; it is `.083` above the user's local Public-best `.560` comparison point.
- The remote version 4 logs available through `kaggle kernels logs .../4` show only the 3-row preview (pipeline about 864 s, OLMo and Qwen14 pilots/gates pass). They do not expose the hidden submission rerun's full elapsed time. Treat the real hidden runtime as unavailable, not as 864 seconds.
- Keep this result as positive LB evidence for the two existing components on the `.626` parent. It does not replace the current strict `.667` reference, and no score-based configuration change was made.
