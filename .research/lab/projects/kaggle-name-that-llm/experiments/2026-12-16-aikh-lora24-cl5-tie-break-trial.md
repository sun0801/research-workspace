---
date: 2026-12-16
project: kaggle-name-that-llm
source_notebook: aikhmelnytskyy/0-744-qwen27b-kimi-paired-atlas-tiebreak-lora24-cl
parent_version: lightningv08/0-743-qwen3-8-27b-kimi-paired-atlas v65 (scriptVersionId 382980027)
tags: [private-replay, permissive, notebook-trial]
---

# Aikh LoRA24 + cl5 tie-break trial

## Candidate audit

- **Areeb `.744` fingerprint** — **(c) 保留**。Notebook text says this reproduces Dennis v42 with ATLAS `.44` on V65; the matching private full-scoring submission ref `59940647` is still PENDING. Avoid an equivalent repeat until its score resolves.
- **Mizero ATLAS `.44` on `.743`** — **(c) 保留**. The only stated setting change is ATLAS weight `.40→.44`, overlapping Dennis v42 ref `59940647`; wait for that independent result.
- **Aikh `.744` LoRA24 + cl5 tie-break** — **(a) 試す**. Comparison with the previously measured Aikh v38 source and metadata found the same 65 code cells and all 15 Dataset, 20 Model, one Kernel, and competition inputs; the only source-code change is ATLAS `WEIGHT = 0.40→0.44`. This is a direct one-setting comparison on the measured `.743` Aikh stack, which already includes LoRA24/cl5. Pending Dennis ref `59940647` also uses `.44` but has 54 cells, 13 Datasets, and no LoRA24/cl5 inputs, so it tests a different pipeline. The `.744` title claim remains unverified.

## Selection and provenance

- Current measured baseline: Aikh v38 ref `59928823`, Public `.743`; V65 v65 is publicly described as `.743`. Aikh's public source was listed with last run 2026-12-15 20:39 UTC. The CLI list does not expose its own version number; the latest source file was pulled on 12/16 and retained in `/tmp/ntl-audit-aikh-tie/`.
- The notebook uses 15 public Kaggle Datasets, 20 public Kaggle Models, one public Kernel source, and the competition data. Internet is disabled. The inputs include `nuridudak/ntl-q14-lora-v4` (`Other`, license detail unclear); under the 2026-12-15 approved policy, Rules 6(a) was checked on 12/16 and public/no-cost availability is sufficient. Risk: some model/data licensing and training-source detail remains unclear. No paid API or non-public asset is used.
- **Reason/risk:** the `.744` title is unverified; the `.44` setting overlaps Dennis v42, but applying it to the measured Aikh V38 stack is a distinct candidate result. This trial measures the combined stack and cannot establish the isolated contribution of ATLAS weight outside this base.

## Private preview

- Rate guard at 2026-12-16 15:42 JST: 5h remaining 88%, weekly 78%; Kaggle GPU quota 29.71h/30h. Four of five daily full-scoring submissions were already in PENDING state at 15:54 JST; the preview itself does not consume a submission slot.
- On 2026-12-16 about 15:46 JST, created private kernel v1 `suntree0801/ntl-private-aikh-lora24-cl5-tie-break` from the public `.ipynb`. The source Notebook was byte-identical; only kernel ID/title/privacy metadata changed. Remote metadata confirms private=true, GPU T4, Internet disabled, 15 datasets and 20 models attached.
- This push is the normal visible-example path: `KAGGLE_IS_COMPETITION_RERUN` is absent, `FAST_COMMIT` requires the three fixed public example rows, and that branch builds only a small CPU TF-IDF/LinearSVC output. Push timeout is 20 minutes. The full hidden inference path has not been run or submitted.
- Kaggle status was `RUNNING` at 15:48 JST. At the next 30-minute job-monitor check, retrieve sanitized logs and the small proof/submission outputs if complete; verify exactly three visible IDs/schema/labels and all mounts. If the preview passes and the 9-hour runtime estimate gate passes, use the remaining daily submission slot for one hidden full-scoring run; never submit the three-row preview artifact.
- 16:13 JST reclassification: an initial hold due to overlap with ref `59940647` was revised after comparing the exact private Dennis notebook. Dennis omits the existing Aikh LoRA24/cl5 stage and its two merged Dataset inputs, so the current Aikh variant remains a distinct one-setting test.


## Private preview and full-scoring submission

- 2026-12-16 16:19 JST: the private v1 visible-example kernel completed on T4 with Internet disabled. Its preview-only path produced 3 rows with columns `id,model`; IDs exactly match the first three official public test rows, are unique, and labels are nonempty. `sha256sum -c` reported一致 (command: `sha256sum -c`, digest prefix `8ec476c3`). The proof/log identify this as a three-row public-example preview; full inference was not run here. All 34 data/output/model mounts were verified, LoRA24 folds were present, and the run took 10.4 minutes.
- 2026-12-16 16:27 JST: re-read official Rules via Kaggle MCP before submission (2(b): up to two final submissions; 5(a): winner open-source license obligation; 6(a): external data must be public/free or meet the reasonableness criteria). Rules 6(a) risk for public assets with unclear `Other` license metadata remains recorded above. Rate guard was 45% five-hour / 71% weekly; Kaggle GPU quota was 29.52/30h. Four daily full-scoring slots were already used. Submitted private kernel `suntree0801/ntl-private-aikh-lora24-cl5-tie-break` version 1 with the full-scoring output `submission.parquet`; Kaggle accepted submission ref `59955917`, consuming slot 5/5. Public/Private score and hidden runtime are not yet available. The earlier Aikh v38 turnaround was 7h39 to `COMPLETE`; this is only a projection anchor, not measured execution time for ref `59955917`. No code, inference setting, or attached input was changed for this replay.


## Submission status update

- 2026-12-16 16:54 JST scheduled poll: ref `59940647` (Dennis v42, ATLAS `.44`) changed from PENDING to `COMPLETE`, Public `.744`, Private blank. This verifies the other V65/ATLAS `.44` stack at `.744`; the Aikh ref `59955917` remains PENDING. Aikh retains its distinct LoRA24/cl5 stack, so its direct comparison against measured Aikh V38 `.743` is still unresolved.

- 2026-12-19 13:41 JST reconciliation: authenticated Kaggle CLI reports ref`59955917` `COMPLETE` with the 9-hour runtime limit exceeded; no score. Exact elapsed execution time is not exposed, so runtime is recorded as over-limit, exact duration unmeasured. Do not resubmit this version.
