# Kozy V51 + shared GLM offset

Spec: [2026-12-16-kozy-v51-glm-shared-offset-spec.md](../specs/2026-12-16-kozy-v51-glm-shared-offset-spec.md)

## Candidate preparation and private preview

- The v1 baseline is ref `59922433`, COMPLETE with Public `.741` and blank Private score. Aikh v38 ref `59928823` has since completed at Public `.743`, now the verified project best; this trial tests the approved additive component against its specified Kozy `.741` baseline, with the broader context recorded in README.
- Kirill v31's shared GLM offset is reported with a prompt-fold CV improvement, not an independent LB gain. The V51 v1 helper had no such offset. Residual public-asset provenance/license risk remains recorded under Rules 6(a); no new inputs, weights, or data were added.
- Implementation repo commit `624e0f3` changes only Notebook cells 1, 40, and 46: add `GLM_OFFSET=0.50`; subtract `0.50 * cal_info["w3"]` from both GLM logits after V1 delta only when the paired PB115 marginal path succeeded; pass the coefficient to `v1_stage.py` and report coefficient/applied value/row count. V1 fallback, all other classes and rows, readers, inputs, metadata, and postprocessing remain unchanged.
- Deterministic CPU check ran the exact embedded helper on two rows and four labels: with coefficient `.50` and weight `.8`, only `glm-5.3` and `glm-5.3-flash` changed, each by `-.4`; input remained unchanged. Notebook JSON and embedded Python syntax passed. A structural comparison verified all metadata and all non-target cells were identical to v1. `git diff --check` passed.
- Pushed private kernel `suntree0801/ntl-private-kozy-v51-0-741`, version 2. Immediate CLI status was `KernelWorkerStatus.RUNNING`; completion/output schema and mounts remain unverified. No full-scoring submission was made.

## Submission gate and resumption

- 2026-12-16 09:32 JST poll: ref `59928823` COMPLETE, Public `.743`, Private blank; refs `59930735` and `59940647` remain PENDING with blank scores. Thus the spec's pending-run gate for a new full-scoring replay has not passed. Recheck submissions only on the 30-minute cadence and record state changes.
- Before any full-scoring replay, recheck rate guard, GPU quota, daily slot, and pending-run gate. Use at most one replay. Compare the candidate with Kozy V51 ref `59922433` Public `.741` as specified, while also reporting current project best Aikh v38 `.743`. Do not tune after a negative result.
- Next: wait for the version 2 preview to reach COMPLETE; then inspect its output schema and all input mounts. A three-row preview only validates format/mounts. Do not submit a full run while refs `59930735` or `59940647` remain pending.

## Private v2 preview result

- 2026-12-16 09:55 JST: kernel v2 reached `COMPLETE`. Output log reports `Exact public format preview: True`, `Public example only`, and 3 verified rows. Downloaded Parquet has exactly columns `id, model`, three unique expected visible-sample IDs (`00353fb1c541`, `005f5a9a6139`, `0062a53d5487`) and the preview placeholder label `claude-fable-5`. Hash validation: 一致, `sha256sum -c`, prefix8 `cc49ddf4`.
- Pulled remote kernel metadata; its privacy, GPU T4, offline mode, competition/data/kernel/model source sets match the local v1 metadata (13 datasets, 20 models, one kernel and one competition). The preview's `FAST_COMMIT=True` skipped `KaggleInputs.check()` and the full inference cells, so this confirms configured source references and the visible output contract only, not runtime availability of every mount or the GLM offset path. The prior v1 public preview likewise only checked format; v1 full-scoring ref `59922433` did complete at Public`.741`, which is separate evidence for the unchanged pipeline.
- No full-scoring submission was made. As of the 09:32 poll, refs `59930735` and `59940647` were pending. Next: wait for both pending runs to resolve, then recheck all submission gates and quota immediately before one full replay.
