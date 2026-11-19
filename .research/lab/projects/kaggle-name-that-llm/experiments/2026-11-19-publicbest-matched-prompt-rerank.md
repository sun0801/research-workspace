---
date: 2026-11-19
project: kaggle-name-that-llm
type: experiment-log
status: adopted-public-best
parent: lbjyang/ntl-684-ozertuu-mirror-v4
component: kozykappa/name-that-llm-matched-prompt-reranking-v3
tags: [matched-prompt, reranking, cpu-screen, private-notebook, public-lb]
---

# Matched-prompt reranking on the Public `.676` baseline

## Candidate selection and CPU screen

- Parent is `lbjyang/ntl-684-ozertuu-mirror` v4, submitted as Public `.676` (ref `58492917`). Its active external components were license-audited; the new candidate removes the unused OQ1/OQ4 datasets from attached sources.
- Component source is `kozykappa/name-that-llm-matched-prompt-reranking` v3. The full source Notebook remains (c) hold because its parent uses OQ4; only its text-only postprocessor cells are reused. Rules 3.6.b covers public competition Notebook code. The new candidate uses official train text/labels and the `.676` parent’s final log probabilities; it adds no external weights or data.
- Reproduced the source Notebook’s exact validation code on local official train, holding out the same 30 prompt groups (540 rows). The CPU control BA was `.412963`; matched-prompt reranking was `.427778` (`+.014815`). Prompt-paired bootstrap 95% interval was `[+.001852, +.029630]`. Sparse two/three-answer batches improved `.003704`; unequal-model-mix subset improved `.009433`. Runtime was 50.65 s on CPU. This reproduces the author’s CPU experiment and is not an independent `.676` OOF result; Public LB remains the adoption decision.

## Private Notebook and current status

- Pre-push gate (2026-11-19 23:08 JST): official metadata showed Public top `.776`, 6,433 teams, Notebook-only submission, five daily submissions maximum, and the existing deadline discrepancy (metadata Jan 14 UTC vs Timeline Jan 13 UTC). The official Data Description says interactive preview uses three rows while hidden scoring uses about 4,000. Codex rate guard was 5-hour 78% / weekly 39%; Kaggle quota was 27.12h/30h.
- Built from the exact 55-cell `lbjyang` v4 source, adding the text-only `PeerExpert`, `MatchedStyle`, `PromptMatcher`, and `Refinement` code from reranker v3. Parent weights and blend are unchanged. The postprocessor reads the parent’s `/kaggle/temp/ntl-gsq-v27-work/final-logits.npz`, verifies ID/label ordering and unchanged argmax, and applies the fixed reranking rule. It preserves the parent output if the parent run has consumed 7 h 45 min; otherwise it applies the reranker only while the total remains under the internal 8-hour target.
- Private kernel `suntree0801/name-that-llm-676-matched-prompt-rerank` v1 was pushed at about 23:09 JST. Remote metadata readback confirms private, GPU/T4 enabled, Internet disabled, correct competition, and 22 datasets (neither OQ1 nor OQ4 attached). All 60 cell sources match the local candidate. Kaggle CLI reported `KernelWorkerStatus.COMPLETE` at 23:39 JST.
- The remote metadata also retains `mercurydust/ntllm-chatgpt-a-b`. A source audit found it only in the inherited mount-shim inventory; no prediction/config path reads that dataset. The source has no active OQ1/OQ4 path, matching the 22-dataset attachment list.
- Pulled the completed output. `submission.mode.json` says `exact_public_format_preview`, 3 rows, `model_weights_loaded=false`, and `hidden_runtime_verified=false`. The Parquet is 3×2 with columns `id, model`; thus the output-schema smoke passed, but the model/reranker path and full hidden runtime remain unverified. This preview did not itself submit a competition entry; the separate LB submission is recorded below.
- The code review confirms that full inference checks exact ID order and requires saved parent logits to reproduce the unchanged parent argmax. It preserves the parent result when elapsed time reaches 7h45m and only overwrites it when the reranker completes before the 8h internal ceiling. The `.676` parent previously received a completed Public LB score, but its exact hidden runtime is not present in the local CLI record. Submit only after reporting this runtime boundary, the fixed CPU-screen result, and the remaining unverified full-run gate.
- CPU-only runtime pilot of the exact remote helper cells (2-thread limit) fit on all 2,699 official train rows and generated postprocessor evidence for 4,000 query texts cycled from official train text. Fit took 29.91 s, query evidence 43.03 s, total 72.94 s; peak RSS was 487,212 KiB. This surrogate timed the fixed postprocessor only (no score was computed and no ensemble weights were loaded); hidden-test inputs may take a different time.

## Pre-submission gate

- Official Kaggle readback at 23:45 JST: public leader `.776`, 6,437 teams; Timeline final deadline January 13, 2027 UTC; five submissions per day; Code Requirements require notebook-only, offline, and GPU runtime at most nine hours. Data Description explicitly distinguishes the 3-row interactive preview from about 4,000 hidden rows.
- Rules 3.6.b Public Code Sharing was rechecked in the current foundational rules. The parent `.676` Notebook's active external components were license-audited; the current candidate attaches no OQ1/OQ4. `mercurydust/ntllm-chatgpt-a-b` appears only in the static mount-shim inventory and is not read by the prediction path.
- Remote v1 is private, T4/GPU enabled, and offline. The 23:39 CLI submission-history snapshot has no 2026-11-19 submission, leaving the five-per-day allowance available. Kaggle GPU quota at 23:45 was 27.11/30.00 hours remaining; Codex rate guard was 5-hour 98% / weekly 39%.
- The parent ref `58492917` scored Public `.676` and completed. Its exact hidden runtime is unavailable in the local CLI record. This candidate's fixed postprocessor adds about 73 seconds in the 4,000-row CPU surrogate; code skips reranking at 7h45m and preserves parent output unless processing finishes within its 8-hour internal ceiling, under Kaggle's 9-hour cap. The full hidden run remains the runtime verification.
- The CPU reranker result is a reproduced reserved-prompt screen, not `.676` OOF. This submission is the authorized LB check of the fixed add-on; do not tune it on the resulting Public score.

## Submission

- Submitted private kernel v1 with the `submission.parquet` output at about 2026-11-19 23:56 JST using `kaggle competitions submit name-that-llm --kernel suntree0801/name-that-llm-676-matched-prompt-rerank --version 1 --file submission.parquet`. Kaggle returned ref `58565764` and four submissions remaining today.
- 2026-11-20 08:28 JST: ref `58565764` became `COMPLETE`, Public score `.682`, Private score blank. This is `.006` above the `.676` hand-best parent and clears the fixed `.005` adoption threshold, so v1 is the new hand-best baseline. The latest official leaderboard read was at 2026-11-19 23:45 JST: top `.776`; this candidate remains `.094` below it, so the goal is not achieved.
- `kaggle kernels status` reports `KernelWorkerStatus.COMPLETE`. However, `kaggle kernels output` and `kaggle kernels logs .../1` return the interactive three-row preview: `submission.mode.json` says `model_weights_loaded=false` and `hidden_runtime_verified=false`, and the preview log ends around 24 seconds. The competition submission record exposes score/status but no runtime. Treat the `.682` score as the completed hidden-scoring result, but do not report the preview duration as hidden inference runtime; exact hidden runtime is unavailable from the current CLI output.

## Next

Use fixed v1 as the current hand-best parent for later pre-approved add-on checks; do not tune the reranker on LB. If Kaggle exposes the submission-run runtime through another result endpoint, record it separately from the preview log. Continue toward the official top `.776`.
