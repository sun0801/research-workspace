---
date: 2026-12-16
project: kaggle-name-that-llm
source_notebook: prvsiyan/beauty-in-residual-voices
source_version: 49
tags: [permissive, glm, notebook-trial]
---

# Beauty in Residual Voices v49 private replay

## Candidate and evidence

- Decision: **(a) try one private replay** under [spec](../specs/2026-12-16-beauty-residual-voices-v49-spec.md). This GLM-likelihood and multi-reader route is distinct from the Aikh v38 tie-break trial and V27+Native add-on. The author reports an official `.734` replay of the public `.733` GLM-ramp stack and gives `59742462` (`nex4`, `.734`) and `59742408` (`cover100`, `.732`). Those are author-reported Kaggle references; the exact relation between those runs and current v49 is not independently established. Compare our exact v49 run to baseline ref `59904027` Public `.726` and the `.733` bronze boundary.
- The public Notebook is v49, T4, GPU enabled, Internet disabled; its latest session reports `COMPLETE`. The notebook source has an 8.8-hour overall deadline and source-reported GLM-stage runtime near 1.93–2.0 hours; neither establishes the exact v49 end-to-end runtime.
- The kernel lists 23 Datasets, 15 Model variations and 10 Notebook sources. Exact Public-group searches found all 23 Dataset refs, and Kaggle metadata returned `Ready` for each. Identified Dataset licenses include CC BY 4.0 (`prvsiyan` extended corpus v14), Apache 2.0 (`pjmathematician` UltraBERT v1), MIT, CC BY-SA 4.0 and CC0. Other/Unknown assets include the lightningv08 inference bundle, Nuri's OQ4 adapter, Jing GLM/Flash segments, Qwen3.5 weights, and offline wheels. They are public/no-cost Kaggle assets; under the 2026-12-15 user policy, their incomplete provenance/license remains a recorded permissive risk. Model-variation license metadata was unavailable because Kaggle MCP denied `models.get`.
- Read all Notebook cells and reviewed the resource/input definitions, inference model manifest and time limits. Static scan found no network client/API calls, token reads, or shell-command cells. Subprocesses invoke local model workers. The Notebook explicitly disables internet.

## Local private-copy preparation

- Pulled the exact public source via `kaggle kernels pull prvsiyan/beauty-in-residual-voices --metadata` to `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/ntl-private-prvsiyan-beauty-v49/`.
- Notebook code cells are unchanged. Its local SHA-256 prefix is `11bbdf5c`. Only kernel metadata was changed: private owner slug/title and removal of the source `id_no`; T4, Internet-disabled mode and all source attachments are retained.
- The preview is expected to take the Notebook's `FAST_COMMIT` format-check branch; it does not run the full inference. Gate the visible schema and available mounts, then use at most one full-scoring submission to measure v49.
- 2026-12-16 02:16 JST: private kernel version 1 pushed successfully as `suntree0801/private-beauty-residual-voices-v49`. Kaggle readback confirms private, GPU T4, Internet disabled, 23 Datasets, 15 model variations and 10 Notebook inputs. Immediate CLI status was `QUEUED`. No competition submission was made.
- 2026-12-16 02:20 JST: one lightweight CLI status check changed from `QUEUED` to `RUNNING`. No additional polling or output retrieval was done during this check.

## Preview and result

- 2026-12-16 02:53 JST: private kernel v1 session `COMPLETE`. The log reports `Exact public format preview: True` and `Public example only. Three placeholders check the file format.` Downloaded `submission.parquet`; independently verified columns `id, model`, 3 unique IDs matching the first 3 local public test IDs in order, and all labels in the training label set. The 3 rows are a format preview, not hidden-test predictions or a runtime measurement.
- 2026-12-16 02:55 JST submission gates: rate guard 5h 78% / weekly 87%; GPU quota 29.74/30h (refresh 2026-12-19 09:00 JST); daily cap 4/5 before the new submission. Official Rules 6(a) was rechecked: external data must be public, equally accessible and no-cost; all 23 referenced datasets were previously found in Public-group search and this candidate remains offline. Residual `Unknown`/`Other` license/provenance risk remains accepted under the 2026-12-15 user policy; no paid/private inputs or API.
- 2026-12-16 02:58 JST: submitted the private Notebook's `submission.parquet` output (not the local 3-row preview file) with `kaggle competitions submit name-that-llm --file submission.parquet --kernel suntree0801/private-beauty-residual-voices-v49 --version 1 --message 'Permissive Beauty v49 full scoring replay; compare against Public .726 baseline'`. Kaggle returned ref `59930735` and `0 submissions remaining today`; no `--wait` was used. The full hidden-run status and Public score are not yet confirmed.

- Risk: `Unknown`/`Other` public weight and data licenses/provenance are incomplete, and the `.734` values are source-reported rather than independently mapped to current v49. The full inference may fall back to the base if its 8.8-hour deadline is reached.
- 2026-12-16 10:02 JST: the 30-minute CLI poll changed full-scoring ref `59930735` to `COMPLETE`, Public`.728`, Private blank. This is +`.002` over ref `59904027` Public`.726`, but remains below the estimated`.733` bronze boundary and current Aikh v38 Public`.743`. Do not repeat this exact v49; its claimed`.734` is not mapped to this version.
