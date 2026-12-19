# Kozy V51 + shared GLM offset

Spec: [2026-12-16-kozy-v51-glm-shared-offset-spec.md](../specs/2026-12-16-kozy-v51-glm-shared-offset-spec.md)

## Candidate preparation and private preview

- The v1 baseline is ref `59922433`, COMPLETE with Public `.741` and blank Private score. Aikh v38 ref `59928823` has since completed at Public `.743`, now the verified project best; this trial tests the approved additive component against its specified Kozy `.741` baseline, with the broader context recorded in README.
- Kirill v31's shared GLM offset is reported with a prompt-fold CV improvement, not an independent LB gain. The V51 v1 helper had no such offset. Residual public-asset provenance/license risk remains recorded under Rules 6(a); no new inputs, weights, or data were added.
- Implementation repo commit `624e0f3` changes only Notebook cells 1, 40, and 46: add `GLM_OFFSET=0.50`; subtract `0.50 * cal_info["w3"]` from both GLM logits after V1 delta only when the paired PB115 marginal path succeeded; pass the coefficient to `v1_stage.py` and report coefficient/applied value/row count. V1 fallback, all other classes and rows, readers, inputs, metadata, and postprocessing remain unchanged.
- Deterministic CPU check ran the exact embedded helper on two rows and four labels: with coefficient `.50` and weight `.8`, only `glm-5.3` and `glm-5.3-flash` changed, each by `-.4`; input remained unchanged. Notebook JSON and embedded Python syntax passed. A structural comparison verified all metadata and all non-target cells were identical to v1. `git diff --check` passed.
- Pushed private kernel `suntree0801/ntl-private-kozy-v51-0-741`, version 2. Immediate CLI status was `KernelWorkerStatus.RUNNING`; completion/output schema and mounts remain unverified. No full-scoring submission was made.

## Submission gate and resumption

- 2026-12-16 09:32 JST poll: ref `59928823` COMPLETE, Public `.743`, Private blank; refs `59930735` and `59940647` PENDING. This was the status snapshot before their later resolution/submission decisions.
- Before any full-scoring replay, recheck rate guard, GPU quota, daily slot, and pending-run gate. Use at most one replay. Compare the candidate with Kozy V51 ref `59922433` Public `.741` as specified, while also reporting current project best Aikh v38 `.743`. Do not tune after a negative result.
- Preview follow-up: v2 reached COMPLETE at 09:55; output/schema, metadata source sets, and remote generated-source match are recorded above. The three-row preview does not validate runtime availability or the full inference path.

## Private v2 preview result

- 2026-12-16 09:55 JST: kernel v2 reached `COMPLETE`. Output log reports `Exact public format preview: True`, `Public example only`, and 3 verified rows. Downloaded Parquet has exactly columns `id, model`, three unique expected visible-sample IDs (`00353fb1c541`, `005f5a9a6139`, `0062a53d5487`) and the preview placeholder label `claude-fable-5`. Hash validation: 一致, `sha256sum -c`, prefix8 `cc49ddf4`.
- Pulled remote kernel metadata; its privacy, GPU T4, offline mode, competition/data/kernel/model source sets match the local v1 metadata (13 datasets, 20 models, one kernel and one competition). The preview's `FAST_COMMIT=True` skipped `KaggleInputs.check()` and the full inference cells, so this confirms configured source references and the visible output contract only, not runtime availability of every mount or the GLM offset path. The prior v1 public preview likewise only checked format; v1 full-scoring ref `59922433` did complete at Public`.741`, which is separate evidence for the unchanged pipeline.
- At the time of the 09:55 preview-result checkpoint, no full-scoring submission had yet been made. Subsequent state changes and the 10:34 pre-submit decision are recorded under “Full-scoring replay” below.
- Remote output `v1_stage.py` was compared with the embedded source from the pushed Notebook; the only difference was a final newline added during Kaggle export. After normalizing that newline, `cmp` confirmed identical content. This verifies v2 carried the offset implementation, although the preview did not execute that full-path code.

## Full-scoring replay

- 2026-12-16 10:34 JST pre-submit gates: rate guard 5h 93% / weekly 81%; Kaggle GPU quota 0.28/30h used, 29.72h remaining (refresh 2026-12-19 09:00 JST); daily bucket 1/5 used before this run, four slots available. Official competition metadata: 9,784 teams, Public leader`.842`, deadline 2027-01-14 23:59 UTC, new-entry deadline 2027-01-06 23:59 UTC; Rules 2(b), 5(a), 6(a) checked from source. Ref `59940647` Dennis v42 was still PENDING; no Kozy v2 full replay was already active. Decision: use one daily slot for this distinct candidate rather than wait on an unrelated run. Risk: Kaggle queue contention can delay runtime and the two runs share weekly GPU quota; the remaining 29.72h covers their 9h caps. No paid/private inputs or API.
- 2026-12-16 10:35 JST: submitted private Notebook output for kernel `suntree0801/ntl-private-kozy-v51-0-741`, version 2, once; ref `59943942`. Immediate CLI status `PENDING`, Public/Private scores blank. Kaggle reports 3 submissions remaining today (2/5 used). Exact full-run runtime and score are not yet available. Do not repeat while this exact ref is pending; next check at the prescribed 30-minute cadence.

- 2026-12-19 13:41 JST reconciliation: authenticated Kaggle CLI reports ref`59943942` `COMPLETE`, Public`.730`, Private blank. This is the final score for the same v2; no same-version resubmission. Exact hidden runtime was not exposed, so runtime is unmeasured.
