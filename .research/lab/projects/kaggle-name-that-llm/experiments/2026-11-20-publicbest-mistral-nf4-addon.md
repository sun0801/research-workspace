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
