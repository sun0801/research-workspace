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

## Private preview push（2026-12-19 22:41 JST）

- `suntree0801/ntl-private-vkmxoa-0789-cluster-20261219` v1をprivate kernelとしてpush。初期statusは`QUEUED`。metadataはprivate、Internet off、T4、19 Dataset / 20 Model / 1 Kernel参照で、`id_no`なし。hidden scoringはまだ提出していない。
- pre-push gate: rate guardは22:38 JSTにpass（5h 89%、weekly 82%）、GPU quota 29.98h/30h、提出一覧はref`60095525`を含め全件COMPLETE、UTC当日の採点提出は1件。Rules 2(b)/5(a)/6(a)とPublic境界は同日確認済み。
- 親vkmxoa `.773`系統はhidden scoringでPublic`.747`完了済み。候補差分の追加postprocessはHost142 CPUで2,699行7.75秒（3,997行への概算約17秒）。これは9h内完走の補助根拠で、候補kernel全体のruntime実測ではない。preview完了後に出力schemaと実測できるruntime情報を確認し、hidden scoring前に残る不確実性を再評価する。
- 22:48 JSTの公開source追補: `gatewood/how-to-hit-0-754-ntl-one-weight-exact-lab` v3は27B reader weight`2.2`の構成でref`60086321` Public`.754`を著者報告。現在のdraftもweight`2.2`を含むため基準構成の補助根拠になるが、ref/score/hidden runtimeの独立照合は未完了。詳細は[公開版差分監査](2026-12-19-public-version-delta-audit.md)。
- 22:57 JSTに`kaggle kernels pull`でsource codeを取得してcell比較。Gatewood v3の全51 code cellsが本draftに完全一致し、draft固有差分はguard付きcluster cell 1つ（290行）。Gatewood対vkmxoa`.773`の差は51 cells中1 cell内の推論引数`--sinkhorn 0.30→0.0`のみで、ref`60095525`はこの`.0`版のPublic`.747`。したがって現draftは報告上`.754`の基準構成にcluster cellを足したものと対応する。`.754` ref/9h実績自体は依然として著者報告であり、独立照合ではない。
- 次のKaggle status確認は30分間隔に従う。previewがCOMPLETEし、出力が確認できるまで採点提出しない。

## Preview completion and full-scoring gate（2026-12-19 23:11–23:18 JST）

- 23:11 JSTにprivate kernel v1 status `COMPLETE`を確認し、`kaggle kernels output`で出力を取得。kernel logは`Exact public format preview: True`、`Verified 34 data, output and model mounts`、`cluster assign: disabled`、`Verified rows 3`。Kaggle Python venvでParquetを読み、列`id, model`、3行、unique ID、non-null predictions、公開sample IDと順序一致を確認。これは可視preview branchの検証で、hidden inferenceと追加cluster cellの実行結果ではない。
- 23:12 JST pre-submit gates: rate guard pass（5h 86%、weekly 82%）、GPU quota 29.97/30.00h、submission listは全ref `COMPLETE`、当UTC日の採点提出は1/5。preview kernelはCOMPLETE。Kaggle CLI helpでCode Competition用の`-f` / `-k` / `-v`を確認。
- 23:13–23:18 JSTにCompetition metadata / leaderboard / Rules / Code Requirementsを再確認。team count 10,390、current user rank 1,023、Public best `.844`、同日ページのrank 1,031 `.747`（bronze境界）、rank 515 `.753`（silver境界）。Rules 2(a)は日5件、2(b)はfinal 2件、5(a)はwinning codeのOSI license条件（入力に互換しないmodel/dataの例外を含む）、6(a)はExternal Dataの公開・全参加者アクセス可・無償等の条件。Code RequirementsはNotebook提出、CPU/GPU各9h以内、Internet off、output filename `submission.parquet`。Rules 6(a)下の公開資産provenance残余リスクは既記録のとおり。
- 2026-12-20 00:04 JST: Kaggle公式CLIでGatewood `.754` notebookの最新sessionを確認。statusは`COMPLETE`だが、取得したoutput logは`Exact public format preview: True`・34 mounts・`Verified rows 3`（27秒台）で、visible previewだけ。著者が記載するref`60086321`のhidden full scoring実行や9h内runtimeをこのlatest sessionから独立確認できず、runtimeは引き続き未測定として扱う。

## 追加公開候補のソース照合（2026-12-20 00:31 JST）

- [Huanansu `ntl-vk789-c7`](https://www.kaggle.com/code/huanansu/ntl-vk789-c7)の最新sourceはT4・offline、data source 41件。Gatewood `.754` baseの全51 code cellsにcluster-assignment cellが1つ加わり、採点中private draftの52 code cellsと全て一致。41件のinput source集合もprivate draftと完全一致した。従って **(b) 別候補としては試さない**。現在のref`60117685`が検証している構成と同一で、重複提出はしない。公開sessionは`COMPLETE`だが、output logは`Exact public format preview: True`、cluster assignment disabled、3行であり、`.789`のfull-score/ref・全件runtimeの独立証明ではない。
- [hhhhhhyc `ntl-0754-glm60-v1`](https://www.kaggle.com/code/hhhhhhyc/ntl-0754-glm60-v1)はmarkdown上`GLM_ALPHA=0.60`と説明するが、実コードの有効値は`0.55`。Gatewoodの全51 code cellsと一致し、追加code cellはvisible-preview用の診断だけ。source metadataは41入力でGatewoodより6件多いが、新しい推論コードは確認できない。最新sessionも`COMPLETE`・3-row previewのみ。従って **(b) 試さない**。説明上のGLM変更が実装に反映されておらず、別LB確認を正当化する差分はない。
- 両Notebookの公開score/runtimeはtitleまたは説明文の主張と、3-row previewを区別する。Rules 6(a)・ライセンスriskは現候補ログの記録を引き継ぎ、有料API・データは不使用。
- **9h判断**: public Gatewood v3の51 code cellsが本draftに全て一致。Gatewoodの本文はref`60086321` Public`.754`と同じ構成の9h内完了を報告するが、ref対応と全体runtimeは独立確認できていない。手元の`60095525`はsinkhorn`.0`版でPublic`.747`までfull scoring完了。現在版はその`.30`系のreporting baselineにcluster cellを追加し、当該cellはHost142 CPUで2699行7.75秒・433 MiB、3997行概算約17秒。追加cellは可視previewでは動いていないが、prompt-grouped proxyのprimary/confirmation screenとsource/runtime根拠に基づき、9h gateを満たす見込みとしてfull scoringを**1回だけ**行う。全pipelineの実runtimeは採点後に記録し、再提出しない。
- Risk/decision: source `.789` score、Gatewood`.754` ref/score/runtimeはいずれも著者報告でありPublic scoreは未確定。ベース構成の既採点`.747`と大きなproxy改善、追加cellの小さな計測時間が一度のLB確認を正当化する。未知provenanceの公開Nuri DatasetはRules 6(a)条件確認と残余リスクを記録して利用。有料API・有料/非公開dataは不使用。

## Full-scoring submission（2026-12-19 23:19 JST）

- CLI command: `kaggle competitions submit name-that-llm -f submission.parquet -k suntree0801/ntl-private-vkmxoa-0789-cluster-20261219 -v 1 -m 'PERMISSIVE vkmxoa .789 cluster assignment; Gatewood v3 .754-reported base plus guarded cluster cell; compare with ref 60095525 Public .747; single full-scoring run after private preview; offline T4'`。Code Competition kernel/versionを指定し、`--wait`なしで受理された。
- ref`60117685`、submission list初回状態`PENDING`、UTC当日残り3/5。ref`60095525` `.747`と同版再提出なし。他にactive scoring refなし。
- hidden scoring開始時刻はKaggle表示14:19:37 UTC（23:19:37 JST）。full kernel runtimeとPublic scoreは未取得。結果が出るまで同版を再提出しない。

## Hidden scoring result（2026-12-20 07:21 JST）

- ref`60117685`はKaggle CLIで`COMPLETE`、Public`.754`。前回best ref`60095525`の`.747`を更新した。公式Public leaderboardは自チーム`sun` `.754`・636位、銀境界515位`.754`、銅境界1,031位`.750`、首位`.844`。同点帯を含めると銀まで121順位差、銅Public範囲内。Private順位は未確認。
- 受理時刻23:19:37 JSTから07:20:11 JSTの完了確認まで最大約8時間1分。9時間以内にCOMPLETEを観測したが、KaggleはNotebookの実runtimeをこの表示で返さないため、実行時間自体は未測定。
- Public`.754`はupstream Gatewood v3の`.754`作者報告と一致する。cluster cell単独の効果はscoreだけでは識別できず、proxy OOF gainをLB因果効果として扱わない。同版の再提出はしない。

## Sinkhorn strength 0.15 CPU screen（2026-12-20 07:25 JST）

- CC0 `tbn12321/ntl-stack-oof` v2上で、Maverick public V5のSinkhorn式（target mix`.35`、100 iterations）に従い、`.30`と`.15`を同一full batchとprompt-group foldsで比較。全2699行のBAは`.30`=`.796552`、`.15`=`.797666`（差`+.001114`、予測変更8行）。5-fold単位では`.15`は1 foldで+、1 foldで同値、3 foldsで負。
- 判断: **(b) 試さない（単独full-scoring候補としては出さない）**。全体差は小さくfold方向も不安定で、公開labの報告（skew mixで+.0027、even mixで+.0004）をこの現行stack上で再現しない。次の候補に組み込む根拠にはせず、近い設定の連投もしない。
- このscreenはcombiner-only OOF上の順位付けでありLB推定ではない。numpyで公式BA（class recallのmacro平均）を算出。実行環境にscikit-learnはなく、依存なしの式で評価した。
