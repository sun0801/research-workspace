---
date: 2026-12-21
project: kaggle-name-that-llm
type: experiment
status: in_progress
tags: [kaggle, permissive, lightning-v26]
---

# Lightning V26 prompt-panel assignment trial

## Candidate evidence

- Source: [hazard1919/0-756-verified-public-lab-name-that-llm](https://www.kaggle.com/code/hazard1919/0-756-verified-public-lab-name-that-llm), authored as an unchanged reproduction of [lightningv08 V26](https://www.kaggle.com/code/lightningv08/0-756-qwen3-8-27b-kimi-cross-family-atlas). Kaggle MCP source comparison found all 46 code cells identical to Lightning V26. The original V22 has 46 code cells but differs in the cross-family review cell and preview proof: V22 uses uniform `.32`; V26 uses `.30` and `.20` for a novel Claude/GLM challenger.
- Score evidence: hazard1919's public notebook attributes private ref `60186898` to Public `.756` (rank 220 in the author's snapshot). The official Public leaderboard currently shows team `hazard1919` at `.756` (rank 224). Kaggle does not expose the submission-ref-to-leaderboard-row mapping here, so the exact ref mapping remains author-reported; team-level score is independently corroborated. This exceeds our best `.754` by `.002`, while remaining below the global leader `.844`.
- Runtime evidence: the attributed score is a completed Kaggle scoring run, so it passed Kaggle's 9-hour execution ceiling; exact elapsed runtime is not exposed. The fork itself has not run. The source is T4-enabled and offline, with 19 Dataset and 20 Model input refs.
- Rules/inputs: official Rules 2.6(a) says external data must be publicly available, equally accessible to all participants for the competition, and free. The source inputs are public Kaggle resources. It reads `nuridudak/ntl-q14-lora-v4`, whose Dataset metadata is `Other (specified in description)` with an empty description. Under the 2026-12-15 user-approved permissive policy, a public resource with unknown licensing may be used after Rules 6(a) is checked and this provenance/licensing risk is recorded. This is permissive; model license and provenance remain unclear.

## Preparation and decision

- The unchanged Lightning V26 base was pulled and compared: 46/46 code cells matched. The local candidate now uses slug `suntree0801/ntl-private-lightning-v26-panel-assign-20261221` under `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/ntl-private-lightning-v26-panel-assign-20261221/`; metadata has no inherited `id_no`, GPU enabled, internet disabled, and the original inputs. Exactly one notebook cell changed: it preserves the TF-IDF groups before the existing Qwen-group replacement and applies SciPy Hungarian assignment to final native-blend probabilities within those TF-IDF groups. Assigned one-hot logits keep the existing submission/logit assertion consistent. The generated `infer.py` parses successfully.
- Proxy OOF screen correction: the cached OOF `lp` is log-probability, while the candidate maximizes summed probabilities. The first screen used `lp` directly; its `.936276` known-prompt and `.902168` inferred-group BA values are invalid for the candidate objective and are superseded. After stable-softmax conversion, row argmax is `.796925`; known-prompt assignment is `.907721`; all-train inferred TF-IDF assignment is `.881772` (`+.084847`). More importantly, grouping each held-out prompt fold independently gives `.883627` (`+.086701`), improves all five folds, and has fold ARI `.8240–.8746`. This remains CC0 public-stack proxy evidence, not exact V26 OOF or test evidence. Report: `artifacts/public-stack-local-validation-v1/v26-heldout-panel-screen-20261221/report.json`.
- The local official `test.csv` has only three preview rows, so the same grouping vectorizer cannot fit (`max_df` below `min_df`) and test-group accuracy is unavailable. No conclusion about hidden-test group quality is drawn from that preview.
- Existing Lightning V22 submission ref `60195595` was still `PENDING` at 16:47 JST on 12/21. To keep one candidate at a time, this V26 candidate is prepared locally only; no push or submission yet.
- Risk line: the `.087` held-out proxy lift is not exact V26 OOF; grouping on the hidden test cannot be scored locally because only three public preview rows exist. The external Q14 adapter also has unclear provenance/license. Run one private fork trial only after V22 resolves and let the Public score decide.

## Probability-objective held-out screen (2026-12-21)

- Ran `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/.venv/bin/python /mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/artifacts/public-stack-local-validation-v1/v26-heldout-panel-screen-20261221/screen.py` on CPU. The system interpreter lacked scikit-learn; switching to the existing venv resolved the environment issue without installing packages. The screen aligned 2,699 cached CC0 OOF rows to official train text and validated each prompt stays within one of five folds.
- The OOF artifact stores natural-log probabilities. Stable softmax was applied before Hungarian matching so the score sum matches the candidate's final probability objective. Row argmax BA was `.796925`; assignment using known prompts was `.907721`; full-train fixed TF-IDF grouping gave `.881772` (`+.084847`). Independently grouping only each held-out fold gave `.883627` (`+.086701`), with improvement in all 5 folds. The grouping config was unchanged: cap 18, threshold `.15`, `min_df=2`, `max_df=.05`. Runtime was 1.52 seconds on CPU.
- A prompt-paired bootstrap (2,000 resamples, seed `20261221`) on held-out fold predictions gives the BA delta 95% percentile interval `[+.07152,+.10153]`; no resample was non-positive. In panel-level diagnostics, mean distinct predicted labels rose from `14.89` to `17.42` of 18, fully unique panels from `1/150` to `97/150`, and completely correct panels from `0/150` to `43/150`. The final rerun including these diagnostics took 7.91 seconds on CPU. These train-panel diagnostics do not establish hidden-test grouping quality.
- Per-class held-out recall also increased for all 18 labels; delta ranged from `+.0267` to `+.2400` (largest for `gemini-3.7-flash`). This is a descriptive proxy diagnostic and does not remove the source stack's OOF optimism or establish exact V26/test behavior.
- This corrects the earlier raw-log-probability screen, which reported `.936276` known-prompt and `.902168` inferred-group BA. Those values do not match the candidate objective and must not be used as evidence. Corrected artifacts are under `artifacts/public-stack-local-validation-v1/v26-heldout-panel-screen-20261221/`; the prior reports now link to the correction.
- Risk/decision: held-out train panels support the method, but the OOF stack is optimistic and not exact V26; the 3-row local test preview cannot validate hidden-test grouping. Keep candidate local until V22 is terminal; then its single private full run is the next deciding evidence.

## Next action

After ref `60195595` reaches a terminal status, push this new slug privately, verify the kernel reaches `COMPLETE` with output, then submit once if the private run meets the offline/runtime gates. Record the exact runtime and compare its Public score with refs `60117685` and `60195595`.
