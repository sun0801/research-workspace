# Public `.682` matched-rerank + Mistral NF4 add-on

## Candidate

- Parent: public `.676` matched-prompt-rerank Notebook with observed Public `.682` (submission ref `58565764`); preserve its reranker and all parent weights.
- Add only the five previously confirmed primary Mistral NF4 folds at fixed weights: 0.75 parent probabilities + 0.25 Mistral probabilities, followed by the unchanged reranker. No weight search. The earlier `.626` + Mistral Public `.629` test was below the `.005` adoption threshold; this is a new baseline-complementarity check on `.682`.
- The candidate uses existing, separately confirmed artifacts; no new model training or spec was needed. It excludes confirmation-fold artifacts and OQ4. The private Mistral bundle and pinned MIT bitsandbytes wheel are attached; Mistral 7B v0.1 model source is Apache 2.0. Parent component provenance/licenses are documented in [the matched-rerank log](2026-11-19-publicbest-matched-prompt-rerank.md) and [Mistral NF4 log](2026-11-17-public-best-mistral-nf4-addon.md).
- Runtime gate: 64-row official-train pilot, measured peak + 10% VRAM reserve per GPU, fixed test projection with 1.25 multiplier, total estimate below 7h45m to retain the parent rerank gate. The 3-row preview is format-only and does not run full test inference.

## Private push and pre-push checks

- 2026-11-20 17:34 JST: official pre-push check: public leader `.776`, 6,512 teams, 5 daily submissions, Notebook-only, offline, <=9-hour GPU runtime. Metadata final deadline is Jan 14 UTC while Timeline says Jan 13 UTC; use the earlier Timeline date. Foundational Rules §3.6.b permits competition-code sharing under OSI terms; external weights/data still require an explicit acceptable license.
- Before runtime start, rate guard passed (5h 86%, weekly 20%) and Kaggle GPU quota was 23.00/30.00h.
- 2026-11-20 17:37 JST: pushed private kernel version 1. Kaggle resolved the actual slug to `suntree0801/ntl-public-682-matched-rerank-mistral-nf4` and reported `RUNNING`. The CLI warned that the notebook title-derived slug differs from the configured id; monitor and pull by the returned slug. Do not push another version while this run is active.
- Pulled remote metadata confirms private, GPU-enabled, Internet-disabled, T4; the OQ4 Dataset is absent. Raw `.ipynb` hashes differ because Kaggle serializes cell `source` arrays as strings. After normalizing that representation, the complete parsed Notebook JSON is identical: `一致`, checked with `sha256sum -c /tmp/ntl-mistral-682-normalized.sha256`, prefix `87aea875`.
- No competition submission has been made. Do not query session outputs until the kernel is terminal; then inspect pilot/runtime gates and report before any submission.
- 2026-11-20 17:46 JST: Targeted local artifact inventory found the five-fold Mistral OOF, but no aligned `.676/.682` matched-rerank parent OOF probabilities under the artifact tree. Therefore a fixed prompt-grouped combination screen cannot be computed from the saved artifacts; keep CV as a cutoff only and use the already-authorized fixed-weight Public LB check for the adoption decision. No OOF artifact was modified.
- Follow-up local preparation: after Kaggle warned that the title-derived slug differed from the configured kernel id, aligned the builder and local metadata id to the actual remote slug `suntree0801/ntl-public-682-matched-rerank-mistral-nf4`. The active remote v1 was not modified or re-pushed.
- Also corrected the candidate-only generated pilot failure text to name the actual 7h45m gate; the shared `.626` builder remains unchanged. This local follow-up is for future builds only and has not been pushed.

## 2026-11-20 18:07 JST — private preview runtime gates passed

- Authenticated CLI reported the private kernel `suntree0801/ntl-public-682-matched-rerank-mistral-nf4` version 1 `COMPLETE`. Downloaded only after terminal status. The 64-row official-train pilot took 247.49 s across five primary NF4 folds. Both GPUs were Tesla T4 (14,911 MiB); max reserved peaks were 2,182/2,346 MiB, so the 10% per-GPU reserve gate passed.
- The 4,000-row Mistral inference estimate is 5,793.98 s; projected total including parent elapsed, model loading, 1.25× margin, and the fixed overhead is 2.8024 h, below the 7h45m parent-reranker cap. This is a projection, not a hidden-run runtime measurement.
- Preview output is exactly 3×2 (`id`, `model`), matches the first three local public test IDs in order, has no nulls or duplicate IDs, and all predictions are in the official 18-class label domain. `submission.mode.json` says `exact_public_format_preview`, `model_weights_loaded=false`, `hidden_runtime_verified=false`, and `full_mistral_test_inference=false`; the scoring path has not run and this preview has no LB score.

## Pre-submission report gate (2026-11-20 18:11 JST)

- Official readback: Public leader `.776`, 6,513 teams; Timeline deadline Jan 13, 2027 UTC while metadata says Jan 14 UTC. Code Requirements remain Notebook-only, offline, <=9 hours, with `submission.parquet`. Foundational Rules §3.6.b was rechecked. Use the earlier Timeline date.
- Rate guard passes (5-hour remaining 83%, weekly 20%). GPU quota is 22.29/30.00 h. Authenticated submission history has no Nov 20 entry (five daily slots available).
- Candidate is technically eligible for the fixed Public LB check: fixed 0.75 parent + 0.25 primary Mistral, unchanged reranker, pilot VRAM gate passed, projected runtime passes. However, the completed v1 was format-only; full hidden inference, actual runtime, competition submission, and LB score are unverified. **Do not submit until the user has received this report and responds.**
- 2026-11-20 18:17 JST: The pre-submission report has been delivered in chat. No user response has arrived; the competition submission remains withheld. Continue the independent Qwen and W125 jobs without affecting the completed Mistral v1.

## Competition submission result (2026-11-21)

- 2026-11-20 22:29 JST: after the user approved submission (22:28 JST, Claude Code session), submitted private kernel v1 with `kaggle competitions submit name-that-llm --kernel suntree0801/ntl-public-682-matched-rerank-mistral-nf4 --version 1 --file submission.parquet`. Ref `58615208`; four slots remained that UTC day. GPU quota before submit: 18.74 h remaining.
- 2026-11-21 07:19 JST check: `COMPLETE`, **Public `.676`**. Versus the `.682` parent (ref `58565764`) the difference is `−.006`, beyond the `.005` noise threshold in the unfavorable direction. **Rejected**; the `.682` matched-prompt rerank v1 remains the Public best. The hidden rerun finished within the 9-hour cap (scored ~8.8 h after submission; exact runtime not exposed).
- Together with the earlier `.626`+Mistral NF4 result (`.629`, +.003, within noise), the fixed 0.25 Mistral add-on has not improved Public LB on either base. Do not repeat this add-on on the `.682` line.

## Competition result (2026-11-21 07:26 JST, Claude Code)

- User approved the submission on 2026-11-20 22:28 JST. Submitted 22:29 JST as ref `58615208` from private kernel `suntree0801/ntl-public-682-matched-rerank-mistral-nf4` v1 (`submission.parquet`); four slots remained that UTC day. Hidden scoring took roughly 8–9 h and ended `COMPLETE`.
- **Public `.676`** vs. the `.682` base (ref `58565764`): **−.006**, beyond the `.005` noise threshold in the unfavorable direction. **Not adopted.** Together with `.626`+Mistral = `.629` (+.003), the fixed 0.25 Mistral addition shows no reliable Public gain on either base. Do not retune the weight against LB.
