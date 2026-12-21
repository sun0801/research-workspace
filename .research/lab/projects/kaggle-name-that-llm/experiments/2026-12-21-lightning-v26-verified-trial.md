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
- Proxy OOF screen: on 2,699 strong-stack public OOF rows, known prompt-panel assignment gives BA `.936276` vs row argmax `.796925` (`+.139351`), with all five prompt-group folds higher. With the label-free fixed TF-IDF groups (`cap=18`, `thr=.15`), inferred-group assignment gives `.902168` (`+.105242`) and every fold is higher. Clustering ARI is `.867037`, homogeneity `.998959`, completeness `.918247`; 375 inferred groups. These are not exact V26 OOF or Public evidence.
- The local official `test.csv` has only three preview rows, so the same grouping vectorizer cannot fit (`max_df` below `min_df`) and test-group accuracy is unavailable. No conclusion about hidden-test group quality is drawn from that preview.
- Existing Lightning V22 submission ref `60195595` was still `PENDING` at 16:47 JST on 12/21. To keep one candidate at a time, this V26 candidate is prepared locally only; no push or submission yet.
- Risk line: the `.105` proxy lift is not exact V26 OOF and test grouping is unverified; the external Q14 adapter also has unclear provenance/license. Run one private fork trial only after V22 resolves and let the Public score decide.

## Next action

After ref `60195595` reaches a terminal status, push this new slug privately, verify the kernel reaches `COMPLETE` with output, then submit once if the private run meets the offline/runtime gates. Record the exact runtime and compare its Public score with refs `60117685` and `60195595`.
