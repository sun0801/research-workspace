---
date: 2026-12-21
project: kaggle-name-that-llm
type: experiment
status: complete
tags: [public-notebook, private-fork, cross-family-atlas, score-validation]
---

# Lightning V22 cross-family ATLAS private trial

## Candidate and selection evidence

- Parent Notebook: [lightningv08/0-756-qwen3-8-27b-kimi-cross-family-atlas](https://www.kaggle.com/code/lightningv08/0-756-qwen3-8-27b-kimi-cross-family-atlas), exact public version 22; cited Kaggle `scriptVersionId=385480656`. CLI-pulled V22 source has 46 code cells and the same 19 Dataset / 20 Model input references as current V26.
- Score provenance: the source author and two public ports attribute `.756` to V22; Kaggle's official Public Leaderboard independently shows the author's team, Vladislav Lavrentev, at `.756` (rank 149) on 12/21. The standalone submission ref for that score is not exposed, so the mapping is supported by the author's cited version and official team score, not by a retrieved submission receipt.
- Comparison baseline: our Public best is ref `60117685` at `.754`. Candidate effect expected from the published result is about `+.002` over that baseline; this is a distinct cross-family review recipe, not another coefficient perturbation of our current cluster postprocess.
- Direct source difference: V22 applies cross-family ATLAS weight `.32` uniformly. Current V26 instead uses `.30` generally and `.20` when the challenger appears only after GLM. The candidate is the earlier uniform `.32` build that the public ports identify as `.756`.
- Candidate rationale: the official leaderboard plus exact V22 attribution makes this the strongest newly verified public build found in this search. The score gap is modest and the error-overlap with ref `60117685` is unknown; one private full-scoring run will decide whether it improves the team's best.

## Runtime, inputs, and risk

- Parent metadata is GPU-enabled and Internet-off, with 19 public Kaggle Datasets, 20 public Kaggle Model parts, and the competition input. The source describes 2×T4 execution. V22's public `.756` score indicates the author completed a scored run under Kaggle's limit, but no exact elapsed runtime was found; leave runtime as unmeasured and note limited headroom risk.
- The dependencies include `nuridudak/ntl-q14-lora-v4` whose license field is `Other` with an empty description. Under the 12/15 delegate-boundary decision, use is allowed after checking Rules 6(a); record the source/license uncertainty as risk. All referenced assets are public on Kaggle; no paid API or private data is involved.
- The prior `.756`-title fork ref `60176252` scored `.740`, but it is a different Notebook and recipe. Do not treat that result as V22 evidence or reuse its code.

## Verification and next gate

1. Copy the exact V22 Notebook into a new private slug. Only change kernel metadata (`id`, title, `id_no` removal, and `is_private=true`); preserve all Notebook cells and Dataset/Model references.
2. Verify the copied Notebook source with `sha256sum -c`; in the log, record only `一致`, that command, and the first eight hash characters. Push privately and confirm the remote slug, privacy, Internet-off/GPU settings, and input list.
3. Run one private preview and check completion, output schema, and mounted inputs. Before full scoring, recheck the daily UTC submission count, Kaggle GPU quota, no other running ref, and the 9-hour/offline gates. Then submit once and record the new ref and public score.

## Current status

- 11:29 JST: rate guard passed (`codex_rate_limit.py --guard 15`), 5h remaining 82%, weekly remaining 74%.
- 11:31 JST: local private fork created at `notebooks/ntl-private-lightning-v22-cross-family-20261221/`. Only metadata (`id`, title, removal of `id_no`, and private flag) was changed; all 49 notebook cells and all 19 Dataset / 20 Model references were preserved. `sha256sum -c /tmp/ntl-v22-private.sha256` returned `一致` (prefix `705cb6f9`).
- 11:31 JST: `kaggle kernels push` succeeded. The push response resolved to URL slug `suntree0801/private-lightning-v22-cross-family-trial` and warned that title and requested `id` slug differ. The initially requested slug did not resolve through `kernels.get`; use the returned URL slug for later operations. Treat this as the single push-triggered preview; do not start a duplicate run.
- Rules 6(a) was checked in the official Rules page: external data must be publicly and freely accessible to all participants or meet the stated reasonableness condition. The public Kaggle input references fit the public-access path. The `nuridudak/ntl-q14-lora-v4` license description remains empty; under the 12/15 policy this is allowed with the source uncertainty recorded as a risk.
- 11:32 JST: remote CLI pull returned 49 cells matching the source cell-for-cell (`cell_sha256_prefix c17a4903`); `kaggle kernels list --mine` showed the returned URL slug under the signed-in user's kernels, and status reached `COMPLETE`. The preview produced `submission.parquet` with columns `id, model`, but only 3 public rows by design (`KAGGLE_IS_COMPETITION_RERUN` is absent); output proof says `visible_preview=true`. GPU quota was 29.94h/30h after the preview. The submissions list had no pending run and its newest ref was on 12/20 UTC, leaving 5/5 slots for 12/21 UTC.
- 11:43 JST: `kaggle kernels pull ... -m` returned remote metadata. Remote is `is_private=true`, GPU enabled, Internet disabled, T4; Dataset references match exactly and Model references match as sets (Kaggle reordered them). Kaggle assigned the saved ID `suntree0801/private-lightning-v22-cross-family-trial` and added its own `id_no`; the local source still has no `id_no`. Privacy/settings/input gate is verified.
- Runtime gate basis: the author and two public ports attribute `.756` to V22, but there is no mapped submission ref; this is conditional evidence only. If the mapping is correct, it suggests a successful competition rerun within Kaggle's cap, but runtime remains “unmeasured” with limited-headroom risk. The downloaded V22 source confirms competition rerun disables `FAST_COMMIT` and enters the full inference cells; Kimi is capped at 104,000 positions and ATLAS at 500,000 positions. These caps and V1's embedded timing coefficients do not establish total runtime. The public preview is not a full-run timing measurement.
- 13:32 JST runtime risk update: Discussion 770656 reports 3 GiB Kaggle Model reads ranging 15–173 s across four sessions, while its dataset-file reads were 8–11 s; two commenters report similar 5–10× NFS variation. This is participant evidence only, not an official explanation or measurement for ref `60195595`; keep this run's runtime as unmeasured and don't infer its completion margin from public practice timings.
- 11:36 JST: submitted the private kernel version once with `kaggle competitions submit -c name-that-llm -f submission.parquet -k suntree0801/private-lightning-v22-cross-family-trial -v 1`; Kaggle returned ref `60195595`, initially `PENDING`. Daily UTC slot count is now 1/5. Do not resubmit this version; wait for this ref to finish and record its score/runtime outcome.
- 11:56 JST: source path review confirmed competition rerun sets `FAST_COMMIT=false`, so this ref exercises full inference rather than the public 3-row preview. Only the ref's terminal status can provide direct completion/runtime evidence for this fork.
- 12:46 JST: Kaggle CLI still returned ref `60195595` as `PENDING`, with no public score. The public version's preview is complete, but exact full-run elapsed time remains unmeasured; continue the regular poll and do not resubmit.
- 20:18 JST: authenticated `kaggle competitions submissions name-that-llm --format json --page-size 200` returned ref `60195595` as `COMPLETE`, Public `.756`. It was submitted at 11:36:46.910 JST and was terminal by 20:18 JST, so observed completion is within the 9-hour cap (elapsed upper bound 8h41m52s); Kaggle CLI does not expose the exact completion timestamp or runtime. This beats our prior best ref `60117685` (`.754`) by `.002`. Do not resubmit V22; V26 is the next candidate.
