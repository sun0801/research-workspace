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
- Next: monitor version 2 at 30-minute intervals. On completion, retrieve logs and outputs, verify native assets were discovered, inspect prediction rows/schema and actual runtime, then decide whether the existing gates pass. Do not submit until those checks and the required pre-submit refresh pass.
