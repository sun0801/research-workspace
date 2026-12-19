---
date: 2026-12-19
project: kaggle-name-that-llm
source_notebook: vkmxoa/ntl-0789-cluster-assign-on
source_version: 1
tags: [public-notebook, cluster-assignment, prompt-grouped, runtime]
---

# vkmxoa `.789` cluster-assignment trial

## Source and exact diff

- Public title claims `.789`, but no scoring ref mapped to version 1 was found. Treat `.789` as an author/title claim, not a verified Public score.
- Against active vkmxoa `.773` source, the `.789` version changes `--sinkhorn` from `0.0` to `0.30` and adds one guarded TF-IDF word+character cluster-assignment cell. All other existing code cells match. The `.773` comparison itself is Paysis v11 `0.30` to vkmxoa `.773` `0.0`; the earlier audit's direction was corrected after inspecting exact source.
- It preserves the 19 Dataset / 20 Model / 1 Kernel references, T4 x2, Internet disabled. Cluster postprocessing uses only predictions and test text, with a 35% changed-row cap, default max cluster size 18 and margins; the preview path disables it via `FAST_COMMIT`.

## Prompt-grouped screen

- Started from five public reader OOF caches and fold-fitted `LogisticRegression(C=.1)` meta-stack logits. For each registered primary/confirmation outer fold, stacker fitting and Sinkhorn class-prior fitting used training prompts only. The public candidate cell received held-out rows only; target labels were used after the cell for BA scoring.
- Pooled BA: primary meta-stack `.689098` → Sinkhorn `.690950` → cluster `.802438`; independent confirmation `.689843` → `.692066` → `.807626`.
- Cluster recovery was exact (ARI `1.0`) in all ten held-out folds; zero mixed-prompt clusters. The cell changed 702/701 rows by split. This is a proxy screen, not an evaluation of the full vkmxoa model, and is not a Public LB prediction.
- Error transitions after Sinkhorn: primary fixed/regressed `439/138` (net `+301` correct); confirmation `444/132` (net `+312`). Per-class recall rose for all 18 labels; the smallest gain was `+0.0200` primary and `+0.0067` confirmation.

## Runtime and draft

- On Host142 CPU, the exact cell took 7.75 seconds over 2,699 official training texts, with peak process RSS 433 MiB. The per-fold validation executions totaled 4.46 seconds per split. Quadratic extrapolation to 3,997 rows is about 17 seconds. This estimates only the extra CPU stage; it is not Kaggle T4 runtime or full-pipeline proof. Local `test.csv` had only the 3-row preview.
- Private local draft: `notebooks/ntl-private-vkmxoa-0789-cluster-20261219/`. Only the fork identity/privacy metadata changed; private=true, Internet off, T4 enabled, all inputs preserved, and `id_no` absent. Notebook source-copy verification: `sha256sum -c /tmp/ntl-vkmxoa-0789-draft.sha256` returned “一致”; prefix8 `49a28a45`.
- Draft is not pushed. Active ref `60095525` must finish first. Then record its score/runtime, repeat rate/quota/daily-count/active-ref and official gates, push/preview this private candidate, and make at most one full-scoring submission if preview/schema and 9h gates pass.

## Decision and risk

- **(a) 試す** after active ref completion. The fold-safe proxy gain and small measured postprocessing cost justify one private LB check; use actual LB to decide whether it adds value.
- Risk: the public `.789` claim is not version-to-ref verified, the base OOF stack is only a proxy, and Host142 timing does not prove Kaggle runtime. No paid API/data or public/private data outside Kaggle's available assets is used.
