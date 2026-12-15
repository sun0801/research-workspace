# Dennis6886 GLM Review and Sibling Odds v42 — private replay spec

Date: 2026-12-16 JST

## Decision and question

Run one private, unmodified replay of the public Kaggle Notebook `dennis6886/name-that-llm-glm-review-and-sibling-odds`, current version 42. The question is whether its public `.744` claim reproduces as a complete Name That LLM scoring run within the competition's 9-hour offline limit and at/above the local medal threshold `.733`.

The `.744` claim is reported by the public `banany338/name-that-llm-0-738-explained-readers-glm-kimi` Notebook as Dennis v42; that Notebook's own v11 remains marked “scoring.” Dennis v42 is public, T4-enabled, and internet-disabled. Its Kaggle session is `COMPLETE`, but the attached `variant-proof.json` says `visible_preview=true`, `rows=3` and the log says “Public example only”; this establishes format only, not full scoring or runtime. Its source describes a two-T4 full scoring path under 9 hours, with no internal 9-hour stop. This replay independently checks the reported score and runtime rather than treating the version-table mapping as established.

## Scope

- Fork the public v42 Notebook privately with the original inference/scoring code and attached public inputs unchanged.
- Do not adjust model weights, features, thresholds, post-processing, dataset references, or execution path.
- Use only the source's publicly attached Datasets/Models; no paid API, private data, or forum post.
- First run the lightweight private preview. Verify output schema and IDs. Do not interpret a preview as a full score.
- Once a daily submission slot is available and preview output is valid, submit the private Notebook for full hidden scoring. Do not submit while its kernel is queued/running; wait for `COMPLETE` and inspect the resulting artifact first.

## Gates and measurements

1. Recheck the daily submission count and GPU quota before the full submission; keep the kernel private and internet disabled.
2. Confirm the attached inputs resolve, the preview produces the expected `id, model` schema, unique test IDs, and only labels in train. Check the full scoring artifact separately.
3. Record kernel `COMPLETE`/failure, official elapsed runtime when available, submission reference, and Public score. A runtime over 9 hours, an invalid artifact, or an execution failure rejects the candidate for the current insurance baseline. A valid Public score at/above `.733` makes it medal-threshold eligible; compare its exact score with local Public best `.726` and record the margin.
4. If the exact score is below `.733`, retain the result as a negative replay; do not tune within this trial.

## Resource and provenance risk

The source is T4-enabled and internet-disabled; its code states that the full pipeline uses two T4s and fits inside 9 hours, but v42's exact runtime has not been independently measured. Static scan found per-stage timing logs but no internal 9-hour stop; the actual ceiling is enforced by Kaggle's runtime limit. Kaggle metadata resolved all 13 Dataset inputs and 20 Model variations. Dataset licenses include 5 `Other`/unknown entries; Model licenses include 15 `Other (specified in description)` variations (8 Kimi-K3 shards, one Llama 3.1 variation, and 6 GLM-5.3 shards). All are publicly attached Kaggle sources; the single kernel source is explicitly public. The preview's runtime mount checks still need to pass. Under the user's 2026-12-15 policy, use is allowed if Rules 6(a) is satisfied; that condition was rechecked on 2026-12-16 before current submissions. Record the remaining license/provenance risk without reproducing 64-digit hashes.

## Relationship to active trials

This is a distinct, exact-source replay alongside pending Kozy V51, Aikh v38, Beauty v49, and V27+Native submissions. Do not stop or alter those jobs. It changes no local model implementation and reserves no research GPU.
