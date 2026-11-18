---
date: 2026-11-18
project: kaggle-name-that-llm
type: experiment-log
status: primary-screen-complete-composite-not-prioritized
spec: ../specs/2026-11-06-gpu-autonomous-first-place-spec.md#方針の改訂2026-11-16ユーザー承認
---

# Fixed Qwen17 + Mistral composition screen

## Purpose and fixed formulas

The current Public `.626` parent has no merged OOF prediction artifact, so an exact prompt-grouped screen on that parent is not currently available. To decide whether a combined LB candidate merits preparation, we screened the existing Qwen3-1.7B and Mistral components on their shared saved primary OOF, using the older `.586408` baseline. This is a secondary screen only; it does not establish value on the `.626` parent or predict Public LB.

- Qwen17 only: `0.75 * P_base + 0.25 * softmax(Qwen17 logits)`.
- Mistral only: `0.75 * P_base + 0.25 * softmax(Mistral logits)`.
- Fixed combination: `0.50 * P_base + 0.25 * softmax(Qwen17 logits) + 0.25 * softmax(Mistral logits)`.
- No new training, weight search, GPU use, Kaggle push, or submission.

## Alignment and reproducibility

The saved primary GroupKFold split covers 2,699 unique official train IDs, 150 prompts, and five folds. All components matched IDs, prompt IDs, fold assignments, and labels; each saved component's logits reproduced its stored hard predictions. Every prompt remained within one fold.

Input verification: 一致。Command: `sha256sum -c artifacts/cpu-qwen17-mistral-fixed-composition-screen-v1/input-files.sha256`; manifest prefix `0bf9e57d`. The reproducible evaluator is [`evaluate_qwen17_mistral_fixed_composition.py`](../../../../../kaggle/name-that-llm/scripts/evaluate_qwen17_mistral_fixed_composition.py); predictions and detailed input prefixes are in the ignored artifact directory `artifacts/cpu-qwen17-mistral-fixed-composition-screen-v1/`.

## Primary OOF results

All balanced accuracies use the fixed 18-class label domain. Paired prompt bootstrap uses 5,000 prompt resamples with seed 42.

| Formula | BA | Delta vs `.586408` baseline | 95% paired-prompt CI | Screen |
|---|---:|---:|---:|---|
| Baseline | `.586408` | — | — | — |
| Qwen17 only | `.578623` | `−.007785` | `[−.015185, −.000748]` | Reject |
| Mistral only | `.599769` | `+.013361` | `[+.001852, +.025215]` | Adopt on this primary screen |
| Qwen17 + Mistral | `.595324` | `+.008916` | `[−.001852, +.020070]` | Uncertain |

Against Mistral alone, the fixed combination delta was `−.004444` with 95% CI `[−.010741, +.001121]`; it did not show an improvement. Do not prioritize the composite for a submission. The Mistral-only ref `58501877` and Qwen17-only ref `58501557` were both still `PENDING` at the 19:05 JST status check. Continue with their Public LB results; do not transfer this old-parent OOF conclusion to the current `.626` parent.

License basis for the already-existing components is documented in the [Qwen17 audit](2026-11-17-public-baseline-qwen17-addon.md) and [Mistral NF4 audit](2026-11-17-public-best-mistral-nf4-addon.md). This CPU screen adds no new submitted component.
