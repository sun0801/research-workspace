---
date: 2026-12-21
project: kaggle-name-that-llm
type: spec
status: approved
tags: [kaggle, permissive, postprocessing]
---

# Lightning V26 prompt-panel assignment add-on

## Objective

Test one postprocessing change on the exact Lightning V26 public recipe: after all existing model blends, enforce distinct predicted classes inside the fixed TF-IDF prompt clusters using Hungarian assignment.

## Evidence and limits

- The parent V26 was attributed Public `.756`; the author's team has an official leaderboard `.756` entry. Exact runtime was not exposed, but the score was completed under Kaggle's 9-hour execution ceiling.
- On strong cached public OOF (`tbn12321/ntl-stack-oof` v2), log-probabilities were converted to probabilities before matching the candidate's Hungarian objective. The fixed TF-IDF capped grouping path (`min_df=2`, `max_df=.05`, English stop words, sublinear TF, cap 18, `thr=.15`) reached BA `.881772` vs row argmax `.796925` when grouping all train rows. Grouping only within each held-out prompt fold reached `.883627` (`+.086701`), improving all five folds. All 18 class recalls improved (class delta `.0267`–`.2400`). The prompt-paired bootstrap 95% percentile interval for delta was `[+.07152,+.10153]` (2,000 resamples, seed 20261221). Fold grouping ARI was `.8240–.8746`, homogeneity `1.0`, and completeness `.8613–.9076`. This is proxy-stack evidence, not exact V26 OOF or test evidence; the earlier raw-log-probability values are superseded.
- Local `test.csv` is only a 3-row public preview, so test-group accuracy cannot be measured locally. The full private candidate must be evaluated through Kaggle.

## Change scope

- Modify only the locally prepared private fork of Lightning V26 at `notebooks/ntl-private-lightning-v26-panel-assign-20261221/0-756-qwen3-8-27b-kimi-cross-family-atlas.ipynb`.
- Preserve the original TF-IDF clusters as `Gte_tfidf` before V26's optional Qwen-embedding clusters replace `Gte` for the existing Gaussian/native features.
- After the existing final native blend, apply SciPy `linear_sum_assignment` to final row probabilities within each `Gte_tfidf` group, cap 18. Keep every reader, weight, dataset, model and existing postprocess unchanged. Save final logits consistent with the assigned submission so current output assertions still pass.
- No new model, data, training, or local GPU job. The public OOF screen script/report remain immutable except for reporting corrections.

## Verification and submission gates

1. Confirm the diff is limited to preserving TF-IDF group IDs and applying the final group assignment. Check output IDs, label vocabulary, finite saved logits, and output/logit argmax agreement in the Notebook's existing assertions.
2. Prepare the private candidate locally while ref `60195595` is pending; do not push or start another Kaggle job until that ref is terminal.
3. Afterward push the new private slug and require `COMPLETE`, a valid output, and no runtime failure before submitting once. The added assignment has at most 18 labels per group and should be negligible CPU time, but record measured full runtime.
4. Compare the Public score with `.754` ref `60117685` and the terminal V22 result. If the run fails or scores below `.754`, record that result and do not retry the same recipe.

## Risk

The strong OOF gain may not transfer to V26 or unseen test prompts. The grouping is label-free but approximate; its train ARI is `.867`, and the local test preview has no useful group ground truth. Treat the Public result as the decisive validation.
