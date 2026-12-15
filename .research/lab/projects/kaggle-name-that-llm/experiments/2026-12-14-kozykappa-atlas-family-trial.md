---
date: 2026-12-14
project: kaggle-name-that-llm
tags: [permissive-candidate, public-notebook, atlas, submission]
---

# Kozykappa `.737` ATLAS family trial

## Decision

初期判定（15:54 JST）は(a)試すだったが、12/14の目標改訂を適用した最終判定は **(b) 試さない／提出しない**。公開V42は「`.737` baseline上の別実験」と自ら説明し、このvariant固有のscoreを求めている。scoreの帰属が確かめやすい候補を優先する新しい保険条件では、後続Notebookが正確なV27提出版と`.737`の関係を明示するKirill V27がより適切。新規学習はせず、既に作成済みのpreview forkだけ残す。

## Source and audit

- Source: [Kozykappa NTL `.737` ATLAS family weights](https://www.kaggle.com/code/kozykappa/ntl-lb-0-737-atlas-family-weights), current public version 42, retrieved 2026-12-14. Kaggle metadata: public, GPU enabled, internet disabled, Tesla T4. Source notebook says it is a separate experiment on a `.737` public-LB baseline and asks to submit this variant to compare; the score for this exact variant is unverified.
- Read the full current notebook through Kaggle MCP and pulled v42 through the authenticated CLI. Version metadata attaches 13 datasets, 20 model variations and one kernel source. The notebook describes 25 inputs, a seven-hour planning horizon and a 5,400-second timeout for an optional 27B stage. It contains GLM and Kimi inference and references the OQ4 Qwen14 adapter. Classify it as **permissive**, not strict, under the 2026-11-21 two-track policy; do not select it as a final submission without user approval.
- The upstream version 42 output log says “Public example only” and writes three placeholder rows in about 14 seconds. This is a format preview, not a full inference or runtime measurement. The configured seven-hour planning horizon with 1.25× reserve projects 8.75 hours, under the official 9-hour cap, but this remains an estimate; full hidden runtime has not been demonstrated. The full scoring run is needed to measure its actual score and runtime.

## Private fork and current state

- Copied upstream v42 code unchanged; changed only kernel metadata to the current account, a short unique slug and `is_private=true`. Verified metadata: `suntree0801/name-that-llm-private-kozy737-atlas`, GPU enabled, internet disabled, competition `name-that-llm` attached.
- Kaggle kernel version 1 was accepted at 15:50 JST. CLI status at 15:51 JST: `KernelWorkerStatus.QUEUED`; MCP had not exposed outputs yet. No competition submission has been made from this candidate. Do not submit this candidate; its own score remains unverified.
- The first two SaveKernel attempts returned HTTP 400; the first explicitly reported title/slug mismatch and the next returned a generic 400. After shortening to a 35-character slug with matching title, private version 1 was accepted. Neither failed attempt produced a kernel or competition submission.
- Local private-fork source checkpoint: Kaggle repository commit `1e458fc`; no Git push. Retain the existing private preview as a separate, already-started job; do not use it for the priority insurance submission. Record its status at the next regular poll only if it changes or reaches a terminal state.

## Reassessment after the 2026-12-14 policy change

The attached inputs include `jinghengwu/ntl-flash-iq3xxs-segs` and `jinghengwu/ntl-glm53-iq3xxs-segs-a/b`, whose Kaggle license/provenance metadata is Unknown/blank. Source V42 describes GLM and Kimi inference and the attached IQ3 segment readers; the candidate therefore fails the explicit Unknown-provenance exclusion. Its private fork `suntree0801/name-that-llm-private-kozy737-atlas` was deleted before submission; it has no submission ref. This supersedes the earlier queued/retained state. **(b) do not use.**

## 2026-12-16 policy reconciliation

- The 2026-12-15 delegation decision supersedes the 12/14 Unknown-provenance exclusion: public, no-cost assets may be considered after checking Rules 6(a) and recording the residual risk. Therefore license metadata alone is no longer the reason to reject this candidate.
- Final decision remains **(b) do not use**. Public v42's `.737` is attributed to its baseline family, not independently to this variant; the upstream output is only a three-row preview. Private v1 was still queued at its last recorded check and was deleted before it could produce a completed output or competition submission. The more score-attributable Kirill V27 fork was selected for the insurance baseline and measured Public `.726`. The Kozy preview fork has no competition submission ref and must not be re-pushed as this trial.
- Risk line: its public inputs include `Other`/`Unknown` assets (allowed under the current delegation after Rule 6(a)), while the score and full runtime of this exact variant remain unproven.
