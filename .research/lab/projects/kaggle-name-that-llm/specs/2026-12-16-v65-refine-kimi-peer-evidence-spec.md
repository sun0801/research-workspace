---
date: 2026-12-16
project: kaggle-name-that-llm
status: approved
approval_basis: 2026-12-15 user delegation (public Notebook forks/add-on LB checks and short specs may proceed without further approval)
tags: [permissive, kimi, prompt-groups, notebook-trial]
---

# V65 Kimi peer-evidence refinement trial

## Decision and source

**(a) 試す。** Test the public Alaricer adaptation `alaricer/ntl-fork-v65refine` v1 (T4, GPU enabled, Internet disabled) as one private replay. It builds on Lightning V65 and adds one bounded final-family margin review using existing Kimi probe deltas and same-prompt peer evidence. Its source reports prompt-grouped OOF results across ten assignments: Qwen-only mean recall improves `.6743172→.6753567` (`+.0010395`), while the six-reader pool declines `.6705491→.6694750` (`-.0010741`). These are author-reported OOF results, not an LB score; the Notebook says this exact version still needs its own score.

The source explicitly changes only four modules relative to the pulled V65 source: new `final_review.py`, and changes to `duel_apply.py`, `infer.py`, and `sibling_variant.py`. It preserves the V65 reader stack and input attachments. A separate `csvyyds/ntl-743-areebbb-fingerprint-fork` v1 is not selected: its own description attributes `.744` to Dennis V42 and its only stated variant is ATLAS weight `.40→.44`, duplicating the already audited `.44` fork family without an exact score for this fork.

## Change scope

- Create a local private candidate from the exact public v1 source; preserve all inference and post-processing code unchanged. Change only kernel metadata needed to assign the private candidate slug/title and `is_private=true`. Keep T4, Internet disabled, and all existing source attachments.
- Candidate behavior: after the existing paired ATLAS and sibling decision, compute same-prompt peer support from the saved embedding and lexical clusters plus the existing Kimi margin delta; allow only Claude/Gemini within-family pairs; clip each adjustment to `±0.25`; apply at most `len(test)//200` (0.5%) flips. There is no new model call or training.
- Use no paid API, private data, or new external weights/data. The public source lists 13 Datasets, 20 Model variations, and one Notebook source. Apply the current Rules 6(a) policy; document the remaining public asset provenance/license risk.

## Validation and gates

1. Compare the pulled local source to the remote source; verify all four modified modules and that the remaining modules/metadata inputs are unchanged. Check the local fork is private, T4, and offline before push.
2. Push the private kernel and wait for `COMPLETE`. Validate the visible `submission.parquet` schema, row count, IDs, and labels; compare remote and local privacy/resource/input metadata. In this Notebook the `KaggleInputs.check()` runs before the preview branch and checks mounted files/sizes, but a `FAST_COMMIT` three-row preview does not execute full inference or `final_review.py` and does not establish full runtime.
3. Make at most one full-scoring submission after rechecking rate guard, quota, and daily slots. Do not duplicate a full run of this exact kernel/version. An unrelated pending candidate may run concurrently if the daily cap/quota pass; record queue-contention risk.
4. Compare Public against current project best Aikh v38 ref `59928823` (`.743`), Kozy V51 ref `59922433` (`.741`), and the estimated medal boundary `.733`. Runtime must complete within the competition's 9-hour limit. A failed run, runtime over 9 hours, or Public below `.733` rejects this exact version; no tuning pass. A `.733–.742` score can remain a diverse medal-zone final-pair candidate, but is not a new best. Public at least `.743` merits consideration for the best slot.

## Runtime and risk

The source runs the same large-reader stack as V65 and adds a CPU-only bounded margin adjustment. T4/offline resource metadata is explicit, but the exact full runtime of this derivative is unmeasured; the 9-hour limit is a hard rejection gate. OOF evidence is mixed (positive on Qwen-only, negative on the six-reader pool), and the `.743` parent result is not this exact version's score. Unknown/Other public assets retain provenance/license risk under the current Rules 6(a) policy.

Risk line: the public OOF lift is small and reverses on the six-reader pool, so only this one exact full replay can establish whether the Kimi peer adjustment helps the hidden test.
