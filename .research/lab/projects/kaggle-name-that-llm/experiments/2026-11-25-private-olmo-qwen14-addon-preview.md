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
