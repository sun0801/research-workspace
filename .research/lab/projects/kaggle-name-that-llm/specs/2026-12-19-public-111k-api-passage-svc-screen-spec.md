---
date: 2026-12-19
project: kaggle-name-that-llm
status: approved-under-active-goal
authorization: active-user-goal-and-2026-12-15-delegation
tags: [spec, external-data, cpu-screen, prompt-grouped, cc-by-4.0]
---

# Public 111k API passages: prompt-grouped CPU add-on screen

## Objective and authorization

The active objective is Private bronze or better; Public `.746` is the current cushion target (main spec, 2026-12-19 revision). This CPU screen tests whether a newly public, labeled corpus adds complementary signal to the registered local SVC OOF blend, before any Kaggle Notebook edit or GPU work. The historical Public `.844` leader is context, not this screen's adoption comparator. A passing local screen is only a component candidate; it does not establish an improvement to the Dennis v42 stack or a medal-range LB score. This work is authorized by the active goal and the 2026-12-15 delegation rule. No paid API, paid data, or private external source will be used.

## Data and compliance gate

- Source: [Adisak, LLM-Generated Passages from 18 Models (111k)](https://www.kaggle.com/datasets/adisak/name-that-llm-generated-passages-18-models), version 1, CC BY 4.0. The dataset description states that it contains 111,480 API-generated passages from 18 competition classes, has no competition text, and omits the original prompt text. It contains 9,012 prompt groups. The publisher requests attribution to `adisak` and the dataset license.
- Before the screen, exclude all rows flagged `possible_reroute_to_gemini_3_8`; 109,704 rows remain. Use the recorded `model` as label; do not infer or change labels from route fields.
- Read-only audit on 2026-12-19 found zero normalized exact passage matches against local official train and the locally available public test preview. Since prompt text is not included and only the public preview is local, hidden prompt/response overlap remains unverified. Record this residual risk in results; stop if a test answer or prohibited source is discovered.
- No paid API calls will be made. The separate 13k Alisher corpus is excluded from this first screen because its provenance tiers and missing reliable Qwen-class coverage add another variable.
- Rules 2.6(b) and 6(a) are applied as checked in the official same-day review: source is public, freely accessible, and CC BY 4.0; retain the residual hidden-overlap uncertainty above.
- The publisher notes that individual model-provider terms may restrict outputs used to develop competing models. Use this corpus only as text for a private, non-generative authorship classifier; never train a generative model or distribute these classifier weights. Treat the provider-terms interpretation as a residual risk and record it with the result.

## Fixed comparison

- Baseline OOF: existing probability blend `cpu-qwen-prompt-centered-svc-probability-ensemble-v1`, primary BA `.586408` and independent confirmation BA `.567870`; preserve its predictions, class order, prompt folds, and source artifacts.
- Candidate: the existing four-view word/character/shape/function TF-IDF + LinearSVC family from the registered CPU SVC pipeline. For each registered fold, fit only on the 109,704 eligible external rows plus official training rows outside that fold; do not fit vectorizers or classifiers on held-out official rows. Use at most 45,000 external rows, sampled deterministically with seed 42, balanced to 2,500 rows per class where available and all available rows for underrepresented classes. Give external rows weight 0.1 and official training rows weight 1.0. Keep the SVC and text-view parameters fixed from the existing CPU pipeline; do not tune on confirmation.
- Primary and independent confirmation each use their pre-registered five-fold prompt-grouped assignments. Each official row must receive exactly one OOF prediction; no `prompt_id` may cross folds. Compare standalone candidate and one fixed-weight blend with the baseline; choose a blend weight using primary only, freeze it, then evaluate once on confirmation.
- Report BA, per-class recall, prompt-paired 2,000-replicate bootstrap intervals, all-fold convergence, peak RSS, and elapsed time. Preserve OOF artifacts and source manifests. Hash checks use `sha256sum -c`; logs may record only “一致”, command, and 8-character prefixes.

## Adoption and stop conditions

- Keep the add-on only if primary improves the baseline by at least `.010`, its paired 95% interval lower bound is above zero, and the frozen candidate also improves independent confirmation with a lower bound above zero. No class recall may fall by more than `.05` on either split.
- If the CPU resource gate or either adoption split fails, record the result and do not build a Notebook from this corpus. If it passes, prepare one private offline Notebook add-on on the latest scored Public-best base, then measure preview/runtime before any full-score submission. Compare any rejection decision with the team's Public best `.560`, not with the current leaderboard leader. Local OOF improvement alone is not evidence of benefit on the current stack or LB; require a single controlled integration check before adopting it. A title or unverified score claim alone is not adoption evidence.
- CPU run gate: rate guard `--guard 15` must pass; require at least 16 GiB `MemAvailable`, limit the screen to four CPU threads, and stop cleanly if peak RSS approaches 12 GiB. No GPU is used in this screen.

## Files and scope

- Add one evaluator in `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/scripts/` and write results only to `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/artifacts/cpu-public-111k-api-passage-screen-v1/`.
- Do not edit an existing public Notebook, change model weights, submit to Kaggle, or modify the active vkmxoa scoring candidate during this screen. Any later Notebook integration is a separate candidate step after these gates pass.
