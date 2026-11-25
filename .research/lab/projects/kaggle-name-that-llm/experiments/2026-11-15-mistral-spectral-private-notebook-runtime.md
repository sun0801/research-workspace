---
date: 2026-11-15
project: kaggle-name-that-llm
type: experiment-log
spec: ../specs/2026-11-15-mistral-spectral-private-notebook-runtime-spec.md
status: kaggle-v3-t4-vram-gate-failed
---

# Mistral + Spectral private Notebook runtime check

## Decision

The independent confirmation passed with BA `.676823` vs `.653828` baseline, delta `+.022995`, paired prompt-bootstrap 95% CI `[+.011596, +.034074]`, and both fixed class-retention simulations positive in 20/20 replicates. Because the only CV-to-Public observations are v12 `.586` → `.541` and v13 `.654` → `.560`, a single private candidate runtime/submission check is worthwhile to measure transfer; the `.771` public top remains the actual target.

## Local implementation and packaging

- Approved scope: [runtime spec](../specs/2026-11-15-mistral-spectral-private-notebook-runtime-spec.md). New source: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/name-that-llm-private-baseline-v14-mistral-spectral-source/`; v13 source is preserved.
- Five primary-fold stage2 epoch-2 LoRA adapters and matching classifier/norm heads were packaged from completed checkpoints. Head export excludes optimizer and RNG state. Existing v13 dataset assets were copied to an isolated private staging tree; source artifacts remain unchanged.
- Package command: `./.venv/bin/python scripts/package_mistral_v14_assets.py --baseline-assets notebooks/name-that-llm-private-baseline/dataset-assets --run-dir artifacts/gpu03-mistral-7b-v0-1-openpool-v15/primary --output artifacts/mistral-v14-private-dataset-staging`.
- Package result: five folds, 61 files, 855,657,969 bytes. Integrity: 一致, verified by `sha256sum -c ASSET-SHA256SUMS`.
- Notebook builder: `./.venv/bin/python scripts/build_mistral_v14_notebook.py`. Static source validation passed for all code cells, fixed blend formula, private metadata, and disabled internet. v13 preservation check: 一致 via `sha256sum -c /tmp/mistral-v13-preserved.sha256`.

## Pending gates

- The Host141 64-row five-fold pilot passed on GPUs 1–2 (two RTX A4000, 15,974 MiB each). Per-fold load took 20.4–29.4 s and 64-row inference 9.1–11.8 s; peak reserved was 6,776 / 7,222 MiB, leaving over 8 GiB per card. The fixed 4,000-row Mistral-only projection with 1.25 margin is 1.754 hours; reserve and runtime gates passed. Input was the three unlabeled visible test rows repeated to 64, matching the v13 timing-probe policy. Result JSON: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/artifacts/mistral-v14-host141-pilot/pilot.json`.
- Existing v13 Kaggle preflight projected 2.59 hours for the baseline and passed its runtime gate. Adding the local A4000 Mistral-only projection gives a rough sum of 4.34 hours, below the 9-hour cap; this is an inference, not a v14 T4 measurement. The v14 Notebook's combined T4 probe remains necessary.
- Three setup attempts exited before inference/GPU allocation: Host141 did not have the new script; the visible test file had only three rows; then one launch used the wrong staging prefix. The script/assets were staged, the spec clarified repetition of visible unlabeled test rows, and paths corrected. No weights, checkpoints, or other jobs changed.
- Host141's existing base cache matched all nine pinned files: 一致 via `ssh 141 'cd ...candidate10-mistral-7b-v0-1-hf && sha256sum -c /tmp/mistral-v14-base-files.sha256'`; model shard prefix `9742cb47`. Transferred bundle: 一致 via `sha256sum -c ASSET-SHA256SUMS`; fold-0 adapter prefix `052be7d0`. v13 source preservation: 一致 via `sha256sum -c /tmp/mistral-v13-preserved.sha256`; Notebook prefix `344b65ab`.
- No Kaggle push or submission was made. Host142 checks found no Kaggle write credential sources (`KAGGLE_USERNAME`, `KAGGLE_KEY`, `KAGGLE_API_TOKEN`, configured credential files); credential values were not read. Host141 checks at 03:44 JST found no `kaggle` CLI, default config file, credential environment variables, or alternate `KAGGLE_CONFIG_DIR` configuration. The connected Kaggle tools are read-only. Recheck official rules/leaderboard, privacy, runtime, and quota immediately before any Kaggle write.
- At the time of the original entry, OLMo primary continued on Host142 GPU0; the 02:40 JST checkpoint is recorded in the [OLMo log](2026-11-14-olmo2-7b-4bit-openpool-lora.md).

## 2026-11-26 01:21 JST remote v3 T4 probe result

- Kaggle private Notebook `suntree0801/name-that-llm-private-v14-mistral-spectral` v3 is private, offline, and uses two Tesla T4 GPUs. Its latest session (2026-11-22 16:13:57 UTC) ended `ERROR`; do not submit v3.
- Captured session output shows the 64-row SVC probe succeeded (`(64,18)`), Qwen stages ran, and five-fold Mistral inference began. The pilot then raised `RuntimeError: Mistral pilot failed the 10% per-GPU VRAM reserve gate`. No CUDA OOM was reported. Allocated GPU memory before Mistral was 2,275 / 1,071 MiB; exact Mistral per-GPU peak reserved values were not emitted before the exception, so they are unavailable.
- The approved runtime spec requires the per-GPU reserve and runtime gates to pass before submission. This run failed the reserve gate; no submission or code change was made. Keep this candidate private/local-only pending an approved plan for any changed runtime or quantization path.
