---
date: 2026-12-16
project: kaggle-name-that-llm
status: approved
approval_basis: 2026-12-15 user delegation (short spec permits new comparisons without waiting)
tags: [permissive, kozy-v51, glm-offset, ablation]
---

# Kozy V51 + shared GLM offset

## Question and source evidence

Test whether Kirill Tymchishin's shared GLM offset improves the current Kozy V51 `.741` private replay (ref `59922433`). Public Kirill v31 reports a prompt-fold training replay BA increase from `.72167` to `.72502`; this is an author-reported component result, not an independent LB result. Static inspection confirmed Kozy V51's embedded `v1_stage.py` has no offset, so this is a distinct add-on.

## Change scope

- Fork local candidate `notebooks/ntl-private-kozy-v51-0741/` as private version 2 of the existing kernel.
- Change only the embedded V1-stage offset path: for rows with paired 115-feature GLM likelihoods, subtract `0.50 * w3` from both `glm-5.3` and `glm-5.3-flash` logits after the V1 likelihood delta and before later readers. Leave the 54-feature fallback, all other logits, readers, inputs, and ranking/post-processing unchanged. Derive `w3` from the existing V1 calibration result; if the paired path is absent, apply no offset.
- No new model, Dataset, local GPU training, paid service, or forum post. Remain private and offline. Record residual public-asset provenance/licensing risk under Rules 6(a).

## Gates and decision

1. Before editing, retain the current v1 source and its `.741` result. Review the diff to ensure only the offset parameter and paired-row adjustment changed. Run a small deterministic CPU check that only the two GLM logits change by the expected amount on selected rows; all other cells/rows remain equal.
2. Push private v2, wait for `COMPLETE`, and inspect the preview artifact/schema and input mounts. A visible 3-row preview does not validate the full scoring path.
3. Use one full scoring submission only after the daily slot, GPU quota, and pending-run gates pass. Record exact submission ref, Public/Private scores, and runtime evidence; stop after one replay.
4. Compare against Kozy V51 ref `59922433` Public `.741`. Keep v2 as a candidate if its Public score is at least `.741`; otherwise mark this add-on a negative and make no tuning pass. An execution failure or runtime over 9 hours rejects this version.

## Resource and risk

This adds one vector operation to the existing T4/offline pipeline, which previously completed within a poll-bounded 8h40m (exact runtime unavailable). Current Kaggle weekly GPU quota was 29.73h at 2026-12-16 09:02 JST; recheck before full scoring. Residual risk: Kirill's prompt-fold gain may not transfer to Kozy V51 or the hidden prompts; public `.741` is our measured baseline, while the source `.725` is CV, not LB.
