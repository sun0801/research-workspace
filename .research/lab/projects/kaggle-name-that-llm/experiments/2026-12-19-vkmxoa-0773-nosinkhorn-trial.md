---
date: 2026-12-19
project: kaggle-name-that-llm
source_notebook: vkmxoa/ntl-0773-nosinkhorn
source_version: 1
tags: [public-notebook, permissive, private-fork, score-runtime]
---

# vkmxoa `.773` nosinkhorn candidate

## Selection / pre-run evidence

- Chosen from the 12/16+ public audit as one distinct post-processing change on the Paysis `.752` stack. Code diff is one argument: `--sinkhorn 0.0→0.30`; offline dependencies and inference code are otherwise inherited. Source title says “nosinkhorn” while the code argument is `.30`; use the executable value and preserve that discrepancy in the audit.
- Public score `.773` is a title/author claim only; no scoring ref mapped to version 1 was found. Official leaderboard has a `.773` row under team Gerwyn, but team identity is not attributable to the Notebook author from available records. Do not count `.773` as confirmed. Comparison target is our Dennis v42 ref`59940647` Public`.744`; parent Paysis v1 reports`.752` but its exact submission ref is absent.
- Parent Paysis source says v1 scored`.752`; the current v11 documentation version states scoring code is unchanged from v1. Fixed-version comparison confirmed the candidate v1 has the same 19 Dataset, 20 Model, one Kernel and competition references, T4 GPU, Internet disabled. The NF4 stage has a 1.15h hard limit. Source notes 666 rows at about 0.9s/row, extrapolated to about one hour for roughly 4,000 rows. Whole-pipeline exact runtime and slack are unreported; parent successful score is evidence of a completed run below Kaggle's 9h cap. The only current public session output is a 3-row preview (~27s), not a full-run measurement.
- Other options: kozykappa `.754` has no executable difference from Paysis v11 and no score mapping; Aikh`.50` changes one coefficient but its same-code`.44` full-scoring ref`59955917` exceeded 9h; Dennis intermediate score artifact is unavailable in our private output.
- Risk line: score claim is not mapped to this version; several public inputs have incomplete license/provenance metadata. Rules 6(a) was checked 2026-12-19; public/free access is accepted with that residual risk. No paid service or private data.

## Preview and full scoring gate

1. Prepare one private fork with only identity/privacy metadata changed; keep T4 x2, Internet disabled, all source asset refs and code unchanged.
2. Push and wait for `COMPLETE`; inspect the preview output/mounts/schema. A public 3-row preview by itself does not measure full runtime.
3. Before full scoring, recheck the rate guard, weekly Kaggle quota, UTC daily submission count, active refs, official Rules 2(b)/5(a)/6(a), and current Public boundary/team rank. Submit only if all are clear.
4. Make at most one full-scoring submission. Do not submit a duplicate version. Compare its own score with `.744` ref`59940647`; regard the `.773` claim as unverified until then. Record actual completion status and any runtime available from Kaggle; never substitute acceptance-to-completion wall time for kernel runtime.


## Private preview push attempt

- 2026-12-19 13:57 JST pre-push gate: rate guard passed (5h 100%, weekly 88%); Kaggle GPU quota 30.00h/30h, reset 2026-12-26 09:00 JST. Submission list contains only completed refs through Dec16, so no active ref and no Dec19 full-scoring submission. Competition metadata reports this account entered; official Rules 2(b), 5(a), and 6(a) were read today.
- Prepared local private kernel `suntree0801/ntl-private-vkmxoa-0773-nosinkhorn-20261219` with unchanged Notebook code and all 19 Dataset / 20 Model / 1 Kernel / competition refs, T4 GPU enabled, Internet disabled. The first push returned 403 and warned that title/slug differed. The title was then changed to match the requested slug; a second push still returned `403 Forbidden` from `SaveKernel` with “You don't have access to this resource.” The generic response suggests accepting competition rules, but Competition metadata already reports `user_has_entered=true`.
- Result: no Kaggle kernel version was created, no preview ran, no GPU quota was consumed, and no submission was attempted. Root cause of the new-kernel write denial is not established. Preserve the local candidate and continue read-only candidate/runtime work; do not classify the candidate as scored or active.

- 2026-12-19 14:15 JST: 403の原因は親Notebook由来の`id_no=153225847`残存とみられ、これをmetadataから削除後、新slugのprivate kernel v1 pushが成功して`COMPLETE`。34 mounts、`visible_preview=true`の3行`id, model`、official test先頭3 ID順、train内labelsを確認（previewのみ、hidden scoring未提出）。

- 2026-12-19 14:29 JST: 採点前gateを再確認（rate guard 5h 97%・weekly 88%、Kaggle GPU quota 29.99h、同日提出なし・active scoring refなし、RulesとLBは本日確認済み）。CLI初回は`-f submission.parquet`省略でローカルに`No file specified`となりrefは作成されなかった。正しい指定でprivate kernel v1をhidden scoringへ1回提出し、ref `60095525` は初回確認で`PENDING`、日次残り4件。30分おきの軽い状態確認を継続し、結果が出るまで同版を再提出しない。

- 2026-12-19 14:50 JST: SaveKernel 403対策として`id_no`なしの新slug `suntree0801/ntl-private-vkmxoa-0773-nosinkhorn-clean-20261219`を作成し、Notebook本体のSHA-256一致を確認してpush。v1 push受理、確認時`RUNNING`で403は再現せず。ただし作業開始時点の既存metadataも既に`id_no`なしだったため、旧403の原因を単独では確定できない。hidden-scoring再提出なし。

- 2026-12-19 15:24 JST: clean slugのprivate previewは`COMPLETE`。先行slugのCOMPLETE記録と合わせ、mirror差し替えなしのpreview実行可能性は確認できた。採点ref `60095525` は15:30 JSTも`PENDING`; 同版を重ねて提出せず、Public score/refの対応と9h hard capを引き続き待つ。
