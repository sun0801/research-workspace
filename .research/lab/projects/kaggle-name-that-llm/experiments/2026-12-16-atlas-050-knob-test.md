---
date: 2026-12-16
project: kaggle-name-that-llm
source_notebook: bigbag1983/ntl-0744-w050
source_version: 1
tags: [private-preview, permissive, atlas, parameter-test]
---

# Aikh LoRA24/cl5 ATLAS weight 0.50 preview

## Source audit and decision

- Selected **(a) 試す** for a visible-example preview. Public Notebook [bigbag1983/ntl-0744-w050](https://www.kaggle.com/code/bigbag1983/ntl-0744-w050), version 1, declares `ATLAS duel weight 0.44 -> 0.50 (all else = 0.744 fork)`. Compared with our Aikh `.44` candidate, the two sources have 61 code cells each; only `atlas_rules.py` differs, `WEIGHT = 0.44` versus `0.50`. Both attach the same 15 Datasets, 20 Models and one Kernel.
- Kaggle search metadata showed a run at 2026-12-16 06:47 UTC, while `get_notebook_info` and the pulled v1 metadata showed 2026-12-13. The title/description identifies `.744` as the parent fork; no score for `.50` was verified. Do not attribute `.744` to this parameter setting.
- The public inputs include `nuridudak/ntl-q14-lora-v4` with unclear `Other` license detail. Under the 2026-12-15 user-approved permissive policy, this public/no-cost input is allowed after Rule 6(a); the residual licensing/provenance risk remains. No paid API or non-public data is used.

## Private preview setup

- 2026-12-16 16:34 JST: created local private kernel folder `notebooks/ntl-private-aikh-atlas050-cl5/` from the pulled public version-1 Notebook. Only the ATLAS `.50` source already present in that candidate and private kernel metadata are used; the 61 code cells were confirmed to differ from the `.44` source in only the one weight.
- Pushed private version 1 with a 1,200-second run cap and T4 accelerator. Kaggle canonicalized the URL to `suntree0801/private-aikh-lora24-cl5-atlas-0-50`; the submitted metadata id string differs from this title-derived canonical slug. Kaggle MCP confirms canonical version 1 is private, GPU-enabled, Internet-disabled, T4, with the expected 15 Datasets, 20 Models, one Kernel, and competition input.
- The preview was started to validate the 3-row visible path and mounts; its execution status/output have not yet been checked. It does not use a full-scoring submission slot. No full-scoring run has been submitted.

## Full-score gate

- Daily full-scoring slots were 5/5 after ref `59955917`; the `.50` full replay waits until a slot is available. Compare with the measured Aikh `.743` ref `59928823` and, if resolved, the `.44` replay ref `59955917`.
- Runtime gate: previous Aikh `.743` reached COMPLETE in 7h39 total turnaround (exact runtime unavailable). Treat this only as a projection anchor; require expected completion within Kaggle's 9-hour limit before full scoring.


- 2026-12-16 16:46 JST: rate guard fell to 11% five-hour / 66% weekly, below the 15% start gate. The optional OOF artifact download/screen was not started. No further extended candidate work is started in this session. Existing Kaggle full-scoring submissions and the private preview were left untouched. Resume after the guard recovers by polling submissions/kernel at the normal 30-minute cadence, then validate the `.50` preview; do not consume a full-score slot until one returns.


## Preview result

- 2026-12-16 16:54 JST scheduled poll: canonical private kernel `suntree0801/private-aikh-lora24-cl5-atlas-0-50` v1 is `COMPLETE`. Kaggle output was retrieved; `atlas_rules.py` confirms `WEIGHT = 0.50`. Runtime was 10.3 minutes. The log confirms all 34 data/output/model mounts, all five LoRA24 folds for OLMo-7B/Gemma-4B/Llama-3.2-3B, and identifies the path as a visible-public-example-only preview; cl5 inference is intentionally skipped in this path.
- Output gate: `submission.parquet` has three unique rows, columns `id,model`, IDs equal the first three official test rows in order, and every label is nonempty. `sha256sum -c` reported一致 (command: `sha256sum -c`, digest prefix `8ec476c3`). Preview passed. It did not execute the hidden full-inference path and did not consume a full-scoring slot.
- At the same poll, ref `59940647` changed to `COMPLETE`, Public `.744`, Private blank. Refs `59943942`, `59945668`, `59951567`, and `59955917` remained `PENDING`; daily submissions are 5/5. The `.50` full-scoring replay waits for the next daily slot and the 15% rate guard to recover.
