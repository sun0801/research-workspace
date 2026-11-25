---
project: kaggle-name-that-llm
status: active
summary: strict bestはref `58868708` Public`.676`。self-Q14追加のprivate previewが実行中、他3提出はPENDING。native Stage2はGPU/RAM gate待ち。
created: 2026-11-02
last_updated: 2026-11-25
---

# Kaggle — Name That LLM

## 概要

18種類のLLMの生成文章からモデル名を識別するコンペ。ユーザーは主に方針・制約を伝え、AIが調査・記録・承認済み範囲の実装を担当する。知見と作業履歴をMarkdownで共有して会話をまたいで再開する。

- [公式コンペ](https://www.kaggle.com/competitions/name-that-llm)
- [コードの作業場所](../../../../../kaggle/name-that-llm/README.md)
- [環境・認証・操作ガイド](../../../../../kaggle/README.md)

## 現在の状況

- **11/24 19:33 JST、11/25 22:18 JST**: 自前Qwen14 fold0 BA`.648`でgate pass、full-fit・private Dataset v1完了。GLM-free self-Q14提出ref `58814764`はPublic`.652`（親Notebookの`.704`とは別）。strict `.704`派生version 3 previewはCOMPLETE、推論1,119秒、3行parquetのID・label・null/重複なしを検証。hidden runtime・LB未確認。GLM-5.3/Flash likelihood/OQ4経路なし、提出枠0のため新規提出なし。native Stage2はHost141 GPU 0–2が別研究で使用中・MemAvailable約0.67 GiBのため開始せず。Host142 GPU0は予約中、GPU1はnative specの許可対象外。[Qwen14/候補ログ](experiments/2026-11-18-qwen3-14b-own-adapter.md)・[native log](experiments/2026-11-20-native-qwen3-embedding-8b-own.md)
- **11/25 11:54 JST**: strict self-Q14+native share`.40` v5はprivate preview `COMPLETE`（pipeline 1,343秒、previewのみ）。native 5 fold・3行推論完了、non-finiteなし。parquet schema・ID順・重複・null・labelを検証済み。提出ref `58851014`はPublic`.667`、比較ref `58814764`の`.652`から`+.015`。固定採用線`.657`を通過し、現strict bestとして採用。hidden runtimeの正確な実行時間とPrivate LBはCLIに未表示。GLM/OQ4なし。[preview/submission log](experiments/2026-11-25-native-q8-private-preview.md)。native OOF BA`.684643`、Dataset v1はReady。[native学習ログ](experiments/2026-11-20-native-qwen3-embedding-8b-own.md)
- **11/25 17:10–22:49 JST**: ref`58868457`（`.626` parent + own OLMo`.25` + Qwen14`.25`）はPublic`.643`。ref`58868708`（`.676` parent + own OLMo`.25`）はPublic`.676`でCOMPLETE、前strict best`.667`から`+.009`、採用線`.672`を通過。親ref`58492917`と同点で、OLMo add-on単体は親から改善なし。CLIはhidden runtimeを表示しない。ライセンス監査済みstrict経路であるため現strict bestに更新。ref`58872640`と`58878374`、`58884697`はPENDING。[Qwen14 log](experiments/2026-11-25-private-olmo-qwen14-addon-preview.md)・[.684+OLMo audit](experiments/2026-11-17-public-684-system-private-runtime.md)
- **11/25 18:10 JST**: strict`.667` GLM-free parent + own OLMo`.25` v3 previewは完了（pipeline 1,595s、OLMo peak 6,442 MiB、parquet schema検査到達）。3行previewのためhidden runtimeは未測定。提出ref `58878374`はPENDING。今日の残り枠1件。GLM尤度/OQ4なし。[候補ログ](experiments/2026-11-25-strict-067-olmo-addon.md)
- **11/25 19:28 JST**: strict`.667` + own OLMo`.25` + Mistral NF4`.25` v1のprivate/offline T4 kernelが`RUNNING`へ変化。quota 17.08/30 h使用、12.92 h残（11/28 09:00 JST refresh）。64-row pilotでGPU reserveとparent-inclusive 8h gateを確認後、LB候補にする。未提出。[候補ログ](experiments/2026-11-25-strict-067-olmo-mistral-addon.md)
- **11/25 20:00–20:04 JST**: Mistral候補v1はparent推論（1,205秒）とOLMo 5-fold pilotを終えた後、Mistral pilot前に`IsADirectoryError`で失敗（`DATA` directoryを`test.csv`として読込）。pathだけ直したv2を20:04にprivate pushし、初期状態`RUNNING`。Mistral VRAM/runtime gateは未実測。quotaは20:03に17.17/30 h使用、12.83 h残。未提出。[候補ログ](experiments/2026-11-25-strict-067-olmo-mistral-addon.md)
- **11/25 20:36–20:41 JST**: Mistral候補v2 previewは`COMPLETE`（1,767秒）。64-row五fold pilotでT4 peak 2,176/2,346 MiB（各14,911 MiB）、10% reserve gate通過。4,000行hidden runtimeは1.25倍margin込み3.23 h予測、内部8 h gate通過。3行parquetは`id/model`、unique ID、nullなし、label適合を検査。提出ref `58884697`は`PENDING`。今日の提出枠は0。[候補ログ](experiments/2026-11-25-strict-067-olmo-mistral-addon.md)
- **11/25 20:53 JST**: native Q8 OOFに固定`.25` OLMo確率を足すCPU screenはBA`.684643`→`.686503`（`+.001859`）、prompt-bootstrap 95% CI `[−.007027,+.011124]`で未確定。現strict Notebook OOFとは異なるtransfer screenで、OLMo単体ref`58878374`のLB確認を置き換えない。[native log](experiments/2026-11-20-native-qwen3-embedding-8b-own.md)
- **11/25 21:06 JST**: native Q8 OOFへの固定`.25` Qwen3-8B/1.7B log-prob追加はBA`.684643`→`.682789`/`.679093`（差`−.001854`/`−.005551`）で両screenとも点推定悪化。現strict Notebook OOFとは異なるtransfer screen。[native log](experiments/2026-11-20-native-qwen3-embedding-8b-own.md)
- **11/25 23:47 JST**: ref`58868708` strict `.676` parentにself-Q14 plain headを固定`.25`で足す、spec承認済みprivate preview v1をpush。Kaggleはslug`name-that-llm-strict-676-olmo-qwen14-add-on`で受理し、remote readbackはprivate/GPU/offline、状態`RUNNING`。出力・runtime gateは未確認、提出なし。[Qwen14 log](experiments/2026-11-18-qwen3-14b-own-adapter.md)
- **11/25 21:10 JST**: native Q8＋OLMoを提出Notebookと同じ`.25` log-prob加算で再screenし、BA`.686508`（`+.001864`）、prompt-bootstrap 95% CI `[−.007407,+.011126]`で未確定。現strict parentとは異なるtransfer screen。[native log](experiments/2026-11-20-native-qwen3-embedding-8b-own.md)
- **11/25 15:42 JST**: `.684` parent + fixed OLMo`.25` + NF4 Mistral`.25` v2のpreviewは`COMPLETE`だが3-row format-only（weights未load、hidden runtime未検証）。事前報告後Notebook rerunをref`58872640`として提出、score/runtime pending。日次枠2件残。strict bestは引き続き`.667`。[候補ログ](experiments/2026-11-18-publicbest-olmo-mistral-addon-screen.md)
- **11/25 14:33 JST**: 既存native Q8 + Mistral固定`.25` CPU OOF screenはBA`.68464`→`.68057`（`−.00407`）。native-only組合せは優先せず。ただしself-Q14を含むstrict`.667` NotebookのOOFではないため、同NotebookへのLB評価を直接否定しない。[native log](experiments/2026-11-20-native-qwen3-embedding-8b-own.md)
- **11/25 04:33 JST**: permissive `.721` private preview v1は`CANCEL_ACKNOWLEDGED`（当セッションからstop要求なし）。version 1のログ・partial artifactsを回収したが、Qwen14 adapter folds0–4後に停止し、`submission.parquet`・scoreなし。ログにキャンセル理由はない。未提出・自動再実行なし。最終選定にはユーザー承認が必要。[candidate log](experiments/2026-11-24-permissive-0721-candidate.md)
- 現strict bestは`.676`（ref `58868708`）。比較元のGLM-free self-Q14は`.652`（ref `58814764`）。`.704`は親NotebookのPublic scoreであり、自前Qwen14置換候補とは区別する。`.721` permissive候補の最終選定は引き続きユーザー承認待ち。
- 公式状況（11/25 18:22 pre-push確認）: 7,037 teams、Public首位`.813`、提出5件/日・最終2件、Notebook offline、CPU/GPU各9時間上限。締切はOverview 1/14 UTC・Timeline 1/13 UTCの差があるため早い1/13を運用基準にする。[公式確認ログ](experiments/2026-11-25-official-competition-status.md)
- Kaggle GPU週次枠は使用17.99/30時間・残量12.01/30時間、更新は11/28 09:00 JST（11/25 22:22確認）。Host142 GPU0は研究用予約を維持。有料APIは使用しない。
- 過去の比較・提出診断・ライセンス監査は日付別[実験ログ](experiments/)に保持。Qwen14/nativeの承認条件は各[spec](specs/2026-11-18-qwen3-14b-own-adapter-spec.md)と[11/20 native spec](specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md)を参照。

## 記録方針

2026-11-12改訂：見送り・保留の公開調査は `experiments/YYYY-MM-DD-source-audit-log.md` に1行ずつ集約する。新しい個別文書は実際に試す候補のspec・結果ログを基本とし、監視・提出診断の変化なしは追記しない。既存記録は保持する。開始・再開時は[承認済みspecの記録運用改訂](specs/2026-11-06-gpu-autonomous-first-place-spec.md#記録運用の改訂2026-11-12ユーザー方針)を読む。

- [2026-11-24 public Notebook audit](experiments/2026-11-24-source-audit-log.md)
- [2026-11-25 public Notebook audit](experiments/2026-11-25-source-audit-log.md)

## マイルストーン

- [x] Kaggle共通ディレクトリとName That LLMプロジェクトを作成
- [x] 公式CLI・MCP設定・収集コマンドと共同作業スキルを整備
- [x] 初期のコンペ調査と有力資料の知見を保存
- [x] 公開Notebook 3本の精読と手法・検証条件・計算資源の比較を保存
- [x] 承認済みCPUサイクルのbaseline＋5候補、最良再CV、全件fit、保存モデル再推論、比較報告を完了

## 関連記録

- [2026-11-17公式状況・公開baseline OLMo add-on pilot/runtime](experiments/2026-11-17-official-competition-status.md) · [実験ログ](experiments/2026-11-17-public-baseline-olmo-addon-pilot.md)

- [2026-11-14 OLMo2-7B 4-bit + Open Pool二段階LoRA spec](specs/2026-11-14-olmo2-7b-4bit-openpool-lora-spec.md) · [実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- [Mistral + Spectral independent confirmation spec](specs/2026-11-12-mistral-spectral-complementarity-confirmation-spec.md) · [2026-11-15 private Notebook runtime spec](specs/2026-11-15-mistral-spectral-private-notebook-runtime-spec.md)
- [2026-11-12 README状況整理・提出失敗診断更新](experiments/2026-11-12-readme-status-archive.md)
- (a) specにして試す — [DeBERTa-v3-large clean-base candidate](experiments/2026-11-12-deberta-v3-large-candidate-selection.md) · [fixed prompt-grouped spec](specs/2026-11-12-deberta-v3-large-official-prompt-grouped-spec.md)
- (b) 試さない — [Qwen3-14B single-model `.657` Discussion audit](experiments/2026-11-12-qwen14b-0657-single-model-discussion-audit.md)（CV/LBの区別と再現根拠なし）
- (b) 試さない — [No-paid-data / top-10 Discussion audit](experiments/2026-11-12-no-paid-data-top10-discussion-audit.md)（手法・OOF・順位の根拠なし）
- (b) 試さない — [`.668 fork + response corpus` Notebook audit](experiments/2026-11-12-whitegg-ntl-fuse33-notebook-audit.md)（全体OOF/score provenance未確認、既存候補と重複）
- (b) 試さない — [RanJeet Nov12 WEMM ensemble Notebook](experiments/2026-11-12-ranjeet-nov12-wemm-notebook-audit.md)（3行FAST_COMMITのみ、full inference/OOF/score未確認）
- (b) 試さない — [Lin Junren Week4 AV Notebook](experiments/2026-11-12-linjunren-week4-av-audit.md)（new 60k/style-score Public未採点、既存Open Pool SVCと重複）
- (b) 試さない — [Toyns Freg ModernBERT v2 validation Notebook](experiments/2026-11-12-toynsfreg-modernbert-v2-audit.md)（単一grouped holdout、v2実行出力なし、主張`.68`は現leader`.768`未満）
- (b) 試さない — [Zhihao Huan NTL 0663 V31 ATLAS20](experiments/2026-11-12-zhihaohuan-0663-v31-atlas20-audit.md)（title`.663`、現leader`.768`とMistral+Spectral primary未満、大規模外部依存）
- (b) 試さない — [OsakanaTeishoku Qwen3-14B-Base score](experiments/2026-11-12-osakanateishoku-qwen14b-base-audit.md)（`.620`/`.622`は本人報告のみ、該当モデルsourceなし）
- (b) 試さない — [Evgen Dvorkin forensic EDA / inference v28](experiments/2026-11-12-evgendvorkin-v28-notebook-audit.md)（既知`.684` ensemble系譜、現leader`.768`未満、multi-source）
- (b) 試さない — [Heliosli Qwen3 embedding ensemble v14](experiments/2026-11-12-heliosli-v14-delta-audit.md)（target mix変更のみ、title`.683`、OOFなし）
- (c) 保留 — Alex Chilton/xiewenwei29 `.684` all-public系統。元Alex NotebookはAPIで404、公開mirrorには利用権の未確認なQwen14B adapter datasetsが残る。[11/17監査](experiments/2026-11-17-source-audit-log.md) · [旧調査](experiments/2026-11-12-alexchilton-0684-all-public-notebook-audit.md)
- (b) 試さない — [Kirill fixed punctuation prior](experiments/2026-11-12-kirill-punctuation-prior-audit.md) · [screen result](experiments/2026-11-12-spectral-punctuation-prior-screen.md)（primaryでBA差0・予測変更0、confirmationなし）
- (b) 試さない — [Hidden-rerun late post-processing Discussion](experiments/2026-11-12-hidden-rerun-postprocess-discussion-audit.md)（こちらのbaselineに同じCUDA subprocess方式なし）
- (c) 保留 — [WeMM4 expanded LoRA component](experiments/2026-11-12-wemm4-expanded-lora-component-audit.md)（source dataset/license未確認、公開OOF splitが登録splitと不一致）

- [2026-11-11公式コンペ状況確認](experiments/2026-11-11-official-competition-status.md)
- [2026-11-12公式コンペ状況確認](experiments/2026-11-12-official-competition-status.md)
- [2026-11-12 Host141候補OOF追加screen](experiments/2026-11-12-host141-candidate-addition-screen.md)
- [2026-11-12 DeBERTa-v3-large pilot/primary OOF](experiments/2026-11-12-deberta-v3-large-pilot-primary.md)
- [2026-11-12 Host142継続poll](experiments/2026-11-12-host-continuation-poll.md)
- [2026-11-12 baseline benchmark push](experiments/2026-11-12-baseline-benchmark-push.md)
- [2026-11-12 Qwen3-8B + Spectral complementarity screen](experiments/2026-11-12-qwen8b-spectral-complementarity-screen.md)
- [2026-11-12 Qwen3-1.7B + Spectral complementarity screen](experiments/2026-11-12-qwen17b-spectral-complementarity-screen.md)
- [2026-11-12 4-view SVC + Spectral complementarity screen](experiments/2026-11-12-4view-svc-spectral-complementarity-screen.md)
- [2026-11-12 Prompt-centered Twin SVC + Spectral screen](experiments/2026-11-12-prompt-centered-twin-spectral-complementarity-screen.md)
- (b) 試さない — [top 1% validation Discussion](experiments/2026-11-12-top1-validation-discussion-audit.md)
- (b) 試さない — [hidden rerun post-processing Discussion](experiments/2026-11-12-hidden-rerun-discussion-audit.md)
- (c) 保留 — [`.684` public Notebook mirrors](experiments/2026-11-12-public-0684-notebook-audit.md) (11/17 update: shared Qwen14B adapter license/version not verified)
- (b) 試さない — [The Prompt Is Not the Author v32](experiments/2026-11-12-prompt-is-not-author-audit.md)
- (b) 試さない — 現leader NguyenThanhNhanのNotebook user/title searchと`.768`/team名のDiscussion検索で、再現可能な手法sourceは見つからず。[監査](experiments/2026-11-12-current-leader-public-notebook-search.md)
- (c) 保留 — [Alex Chilton “0.684: All Public + What Failed”](experiments/2026-11-12-alexchilton-0684-all-public-audit.md)の当初判断は現leader未満を理由としており、2026-11-16方針でsuperseded。現行mirrorの利用権を確認できるまではforkしない。[11/17監査](experiments/2026-11-17-source-audit-log.md)
- (b) 試さない — [whitegg “ntl fuse33 (0.668 fork + response corpus)”](https://www.kaggle.com/code/whitegg/ntl-fuse33-0-668-fork-response-corpus)はtitle上の`.668`が現leader`.768`未満で、21 dataset・8 kernel由来の大規模ensembleに独立CV/ablationの比較根拠がない。

- [共同作業と自動化の設計メモ](../../../secretary/notes/brainstorm/2026-11-02-kaggle-collaboration-setup.md)

- [認証トラブルの診断とトークン方式](experiments/2026-11-02-kaggle-auth-troubleshooting.md)

- [認証後のNotebook取得確認](experiments/2026-11-02-authenticated-notebook-discovery.md)

- [公開Notebook 3本の精読比較](experiments/2026-11-02-public-notebook-comparison.md)

- [CPU自動実験サイクルspec](specs/2026-11-05-cpu-autonomous-cycle-spec.md)

- [CPU実装の検証結果・CLIへの引き継ぎ](experiments/2026-11-06-cpu-cycle-handoff.md)

- [CPU実験の最終比較・最良候補・再現確認・再実行コマンド](experiments/2026-11-06-cpu-cycle-results.md)

- [GPU自動実験の開始時確認と候補01](experiments/2026-11-06-gpu-autonomous-initial-check.md)

- [Open Pool v15 階層型SVC候補plan](experiments/2026-11-07-openpool-hierarchical-svc-candidate.md)

- [Open Pool v15 family-mass-preserving rerank spec](specs/2026-11-07-openpool-family-mass-rerank-spec.md)

- [Open Pool SVC complementary fixed probability blend spec](specs/2026-11-07-openpool-svc-complementary-fixed-probability-blend-spec.md)

- [Qwen + Open Pool SVC probability ensemble spec](specs/2026-11-07-qwen-svc-probability-ensemble-spec.md)

- [Qwen + prompt-centered SVC probability ensemble spec](specs/2026-11-07-qwen-prompt-centered-svc-probability-ensemble-spec.md)

- [Prompt-centered SVC low-pool-weight spec](specs/2026-11-07-openpool-prompt-centered-low-pool-weight-spec.md)

- [Public Mistral/OLMo OOF primary screen](experiments/2026-11-08-public-mistral-olmo-oof-primary-screen.md)

- [OLMo 2 1124 7B Open Pool v15 candidate spec](specs/2026-11-08-olmo2-1124-7b-openpool-v15-spec.md)

- [Fold-local typography class guards](specs/2026-11-08-nested-typography-guards-spec.md) — primaryで不採用

- [公開response corpusとNotebookのライセンス・性能主張監査](experiments/2026-11-09-public-response-corpus-and-notebook-audit.md) — (b) 試さない。全体provenance/license不明、性能転移の独立根拠なし。

- [公開ensembleのアブレーションと採点version監査](experiments/2026-11-09-public-ensemble-ablation-audit.md) — (b) 試さない。reported`.663`は`.755`未満で、OOF/採点versionは未検証。

- [Spectral Notebook prompt-cluster recovery spec](specs/2026-11-09-spectral-prompt-cluster-recovery-screen-spec.md)

- [Spectral Notebook prompt-cluster recovery result](experiments/2026-11-09-spectral-prompt-cluster-recovery-screen.md)

- [Spectral cluster mean-field primary spec](specs/2026-11-09-spectral-cluster-meanfield-primary-spec.md)

- [Spectral cluster mean-field primary result](experiments/2026-11-09-spectral-cluster-meanfield-primary.md)

- [Areeb 0.673 Notebook v2 source audit](experiments/2026-11-09-areeb-0-673-notebook-audit.md) — (b) 試さない。score未検証、外部data/provenanceとcluster補正が未確認。

- (b) 試さない — [xiangqizhang .681 Notebook source audit](experiments/2026-11-10-xiangqizhang-0681-notebook-audit.md)。score/OOF未確認、previewなし再現sourceがない。

- [Hande Akin Qwen3 embedding + LR + Sinkhorn Notebook audit](experiments/2026-11-10-handeakn-embedding-sinkhorn-audit.md) — (b) 試さない。equal-18仮定が不均等test分布と不整合で、独立OOF/score根拠なし。

- (b) 試さない — [Jaime Oliver 0.742+ DeBERTa ensemble Notebook review](experiments/2026-11-10-jaime-oliver-deberta-0742-notebook-review.md)。dependency checkpointはcompetition trainで学習済み、score/OOF差異とprovenance未解消。

- [Qwen3-Embedding公開blend Notebook review](experiments/2026-11-09-qwen3-embedding-public-notebook-review.md) — (b) 試さない。`.681`/`.595`未検証、candidate08と重複し、首位超えの根拠なし。

- [Candidate11/13 OOF comparator readiness](experiments/2026-11-10-oof-comparator-readiness.md) — 旧CPU/SVC/Qwen+SVC OOFの整合を確認

- [Qwen blend sibling-style residual spec](specs/2026-11-09-qwen-blend-sibling-style-residual-spec.md) — primaryで不採用

- [Qwen blend sibling-style residual result](experiments/2026-11-09-qwen-blend-sibling-style-residual.md)
- [InStyle Qwen3-14B / public extra-pool Notebook audit](experiments/2026-11-09-instyle-qwen14-and-extra-pool-notebook-audit.md) — (b) 試さない。score/version/OOF未検証、prompt overlap・provenance・nested confirmationに未解決点あり。

- [GLM-5.3 OOF corner Discussion and GGUF feasibility audit](experiments/2026-11-09-glm53-oof-corner-discussion-audit.md) — (b) 試さない。追加コメントはGLM/Claude混同を示すが、GLM likelihood実験なし・動作するoffline経路なし。
- (b) 試さない — [Model Parameterizations Discussion](https://www.kaggle.com/competitions/name-that-llm/discussion/757125) reports best mean-pooling/linear-head accuracy`.64–.65` and no better tested alternative; no reproducible gain over current confirmation best`.653828`. — (b) 試さない

- [Omkar Pattanaik v28 Sovereign Titan Apex Notebook triage](experiments/2026-11-10-omkar-v28-apex-notebook-triage.md) — (b) 試さない。記載目標`.690–.711`は確認済み公開首位`.755`未満で、実LB score根拠なし。
- (b) 試さない — [CatBoost-based Discussion](https://www.kaggle.com/competitions/name-that-llm/discussion/757303) reports its CatBoost/LightGBM/XGBoost + TF-IDF stack at`.336`, well below adopted OOF`.653828`; the separate`.673` transformer claim has no reproducible method in the post. — (b) 試さない
- (b) 試さない — [首位提出者James Liebelの公開Notebook検索](https://www.kaggle.com/jamesliebel)ではコンペNotebookが見つからず、公開GLM-5.3 GGUF mirrorだけでは再現手法を特定できない。 — (b) 試さない
- (b) 試さない — [two-base ensemble ablation Discussion](https://www.kaggle.com/competitions/name-that-llm/discussion/756088) reports best public score`.663` (above local OOF`.653828` but below current leader`.755`), with a large multi-model stack and no path toward the goal margin. — (b) 試さない

## 共同作業の引き継ぎ

- Host141/142は実際に空いている場合に利用可。停止指示は指定hostだけに適用する。
- 停止対象の途中結果と正確な再開位置を保存し、そのhostのKaggle jobと自動投入watcherを停止してGPU解放を確認する。もう一方は継続し、停止hostは明示的な再利用指示まで予約する。
- 実行中jobは30分ごとに軽い1コマンドで監視し、変化時だけ記録する。公式情報は1日1回とNotebook push・提出直前に確認する。
- 今回は停止指示ではない。実行中benchmarkの再開位置は[11/12 benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)、Host141/142の直近診断は[継続ログ](experiments/2026-11-12-host-continuation-poll.md)、過去の引き継ぎ記録は[archive](experiments/2026-11-10-readme-handoff-history.md)。

## 更新履歴

- 2026-11-17: OLMo add-on private kernel v1はKaggle offline imageのbitsandbytes欠落で失敗。PyPI MIT wheelをprivate Datasetに分離し、Notebook v2をofflineで再実行。v2はpreview COMPLETE、artifact gate pass、hidden scoring ref `58456880`がPENDING。v3 sourceは未push。[runtime log](experiments/2026-11-17-public-baseline-olmo-addon-pilot.md)

- 2026-11-17: 公式ルール・採点条件・公開順位を更新。OLMo add-onのsingle-base 5-fold pilotを通し、assetsをprivate Datasetへ作成してprivate T4 kernelをpush。hidden full-run runtimeとSpectral LBは採点待ち。[状況・根拠](experiments/2026-11-17-official-competition-status.md) · [実験ログ](experiments/2026-11-17-public-baseline-olmo-addon-pilot.md)

- 2026-11-15: 定刻pollでOLMo primary fold 1 step 750を確認。Host142 GPU0で継続し、次pollは03:40 JST。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-15: 定刻pollでOLMo primary fold 1 step 900を確認。Host142 GPU0で継続し、次pollは04:10 JST。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-15: Mistral v14 private Notebook/source assetを準備し、Host141 2×A4000の64-row inference pilotがVRAM reserve・4,000-row projection gateを通過。Kaggle runtimeと提出は未実施。書込みcredentialが見つからない。[runtime log](experiments/2026-11-15-mistral-spectral-private-notebook-runtime.md)
- 2026-11-15: Mistral confirmation全5 foldと固定CPU評価が完了。確認gateを通過しBA`.676823`、CI下限`+.011596`、mild/moderate simulationsは各20/20 positive。Notebook push・提出は未実施。[継続ログ](experiments/2026-11-13-host-continuation-poll.md)
- 2026-11-15: Kaggle公式MCPでLeaderboard・Rules・Evaluationを再確認。公開首位`.771`、5,848 teams。OLMo primary fold 0完了（BA`.574074`）、fold 1 stage 1がstep 150に進行。[公式状況](experiments/2026-11-15-official-competition-status.md) · [OLMo実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-14: ユーザー承認に基づき、OLMo2-7B NF4 + Open Pool二段階LoRAのspecを作成。新規runner/config実装と静的確認を完了。重み取得とpilotはrate/GPU資源gate後に進める。[spec](specs/2026-11-14-olmo2-7b-4bit-openpool-lora-spec.md) · [実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-14: Kaggle CLIでOLMo2 1124-7B version 1をcandidate18専用cacheへ取得。configはOLMo2/32層/hidden 4096、6 shards計29,194,510,544 bytesで整合。pilot直前のgate待ち。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-14: Host142 GPU0の初回pilotはfinite出力/勾配とreserve gateを通過（peak reserved 7,284 MiB）。長時間run向けにcheckpoint間隔を25 optimizer stepsへ変更し、変更後config/runner identityで再pilotしてからprimary OOFを始める。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-14: 更新後config/runner identityで再pilotをHost142 GPU0に起動（tmux `olmo4-pilot`、PID`3468098`）。起動前のrate guard・2 snapshot・lock・RAM・disk gateは通過。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-14: 最終identityの再pilotがpass（peak reserved 7,284 MiB、finite outputs/gradients、resource reserve通過、checksum一致）。rate guardとHost142 GPU0の直前gate後、primary OOFをtmux `olmo4-primary`（PID`3469081`）で開始。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)
- 2026-11-14: OLMo primary fold 0 stage 1がstep 50まで進み、450 rowsごとのcheckpoint保存を確認。GPU0/RAM reserve gateは維持。[実験ログ](experiments/2026-11-14-olmo2-7b-4bit-openpool-lora.md)

- 2026-11-12: 記録運用を改訂。見送り・保留は日次一覧、実験はspec・結果ログへ集約し、変化なしの監視追記を省く。詳細は承認済みspecの記録運用改訂を参照。

- 2026-11-12: Discussion 753177由来のm=2/3 prompt-shape meanfield screen完了。primaryはuniform条件で差が負、confirmationは正。primary robustness flagとし、公開複合stackは(b)試さない。[screen](experiments/2026-11-12-spectral-meanfield-small-prompt-shape-screen.md) · [audit](experiments/2026-11-12-alexchilton-0684-all-public-notebook-audit.md)

- 2026-11-12: 公開Mistral OOFと完了したlocal Mistral primary OOFを同一registered foldsで照合。BAは`.586048`/`.587566`、argmax一致68.58%。source provenance・OLMo再現は未解決のため公開OOFは不採用。[result](experiments/2026-11-08-public-mistral-olmo-oof-primary-screen.md)

- 2026-11-12: Heliosli v14をv13とのparameter deltaで監査。title`.683`、target mixのみ変更、session出力にOOF/LB根拠なしのため(b)試さない。[audit](experiments/2026-11-12-heliosli-v14-delta-audit.md)

- 2026-11-12: Evgen Dvorkin Notebook v28のsourceとsessionを確認。既知`.684` Clean LoRA + Qwen Embedding系譜の再構成で新しいOOF/LB根拠がないため(b)試さない。[audit](experiments/2026-11-12-evgendvorkin-v28-notebook-audit.md)

- 2026-11-12: Lin JunrenのWeek4 AV Notebook v1をsource・完了session logまで監査。AV結果は確認できたが、新60k/style-score構成のLBはpendingで、既存Open Pool SVCと重複するため(b)試さない。[audit](experiments/2026-11-12-linjunren-week4-av-audit.md)

- 2026-11-12: 固定fold-local punctuation priorのprimary screenはSpectral BA差0・予測変更0で棄却。specゲートに従いconfirmation・tuningなし、監査を(b)試さないで終了。[result](experiments/2026-11-12-spectral-punctuation-prior-screen.md)

- 2026-11-12: public full-train DeBERTa checkpointは除外し、MITの未調整Microsoft DeBERTa-v3-largeを全foldで再学習する独立候補specを作成。Host141 GPU1 pilot/resource gate通過前は開始しない。[candidate](experiments/2026-11-12-deberta-v3-large-candidate-selection.md) · [spec](specs/2026-11-12-deberta-v3-large-official-prompt-grouped-spec.md)

- 2026-11-12: v12の初CV-LB対応後、保留していたXiangqi Zhang`.681`とJaime Oliver`.742+`を再判定。preview/leakage・score provenance/OOFの問題が残り、両監査とも(b)試さないで終了。[Xiangqi](experiments/2026-11-10-xiangqizhang-0681-notebook-audit.md) · [Jaime](experiments/2026-11-10-jaime-oliver-deberta-0742-notebook-review.md)

- 2026-11-12: Discussion 749447の「paid generationなしでtop 10」自己申告を確認。再現手法や順位根拠がなく(b)試さない。[audit](experiments/2026-11-12-no-paid-data-top10-discussion-audit.md)

- 2026-11-12: Discussion 754860のQwen3-14B単独`.657`投稿を確認。CV/LB・再現根拠不明、著者Notebookなしを追加確認し(b)試さない。[audit](experiments/2026-11-12-qwen14b-0657-single-model-discussion-audit.md)

- 2026-11-12: `ntl-v30-apex-0700`のタイトルscore`.700`はsource冒頭の`.684`再現説明で裏づけられず、巨大stackの独立OOFもないため(b)試さない。[audit](experiments/2026-11-12-apex-0700-notebook-audit.md)
- 2026-11-12: baseline v12 ref`58261829`の採点完了、Public`.541`。初のCV-LB対応点として[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)に記録。
- 2026-11-12: 改訂specに沿って「現在の状況」を現best・benchmark v7の未解決点・次のpoll・host再開条件に整理。資材検証、旧Notebook失敗、候補数値、公式確認の詳細は日付付きexperimentsログにまとめる。
- 2026-11-12: v7はTesla T4に割り当てられQwen8B SDPA probeでOOM。現行Kaggle CLI docsに`NvidiaL4X1`はなく`NvidiaTeslaT4`はT4×2と記載。v7診断、v6との違い、Host141の空き状況を[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)へ保存。
- 2026-11-12: specの運用改訂に合わせ、「現在の状況」を現best・基準blend提出gate・認証blocker・host再開先に整理。詳細な候補結果、checksum、時刻・資源情報は既存の日付付きexperimentsログに保持。
- 2026-11-12: 公式Leaderboard首位`.765`・チーム数5,496、提出上限・Code Requirementsを確認。metadataとTimelineでFinal Submission Deadlineが1日ずれている点、CLI未認証で提出残数を取得できない点を[日付ログ](experiments/2026-11-12-official-competition-status.md)に記録。private assetのremote upload・Notebook push・Submissionは未実施。
- 2026-11-12: Host141のcandidate11/12/13 primary OOFをCPU bestと比較し、固定equal-weight additionも2,000回prompt-paired bootstrapでscreen。現行blendを改善せず、追加候補にはしない。結果とHost141 idle状態を[日付ログ](experiments/2026-11-12-host141-candidate-addition-screen.md)へ保存。基準BAの旧記載`.586431`を現行artifact summaryの`.586408`へ訂正。
- 2026-11-12: Host142の静的alias `142`でQwen8B watcher終了とGPU1 idleを確認。Candidate09の停止中watcherが残るため、候補14はspecのterminal条件に従い未投入。[poll記録](experiments/2026-11-12-host-continuation-poll.md)。
- 2026-11-12: Kaggle CLIの`.env`認証が通り、private asset Dataset version 1の`Ready`・privacyを確認。benchmark push前に公式rules/timeline/code requirements/leaderboard、5,508チーム、提出枠5・提出履歴0を再確認。[公式状況ログ](experiments/2026-11-12-official-competition-status.md)。
- 2026-11-12: benchmark-only Notebook v1はL4指定に対し実環境がT4を割り当てたため、GPU名assertで約62秒後に失敗。blend構成と4,000行runtime projectionは維持し、GPU名を記録する修正後のprivate v2をpush。[実験ログ](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: Host142の01:51 JST pollはSSH host key verificationで失敗。alias解決先とknown_hostsを読み取り確認したが一致する登録なし。安全な鍵確認までHost142の現況は未確認として扱う。[継続ログ](experiments/2026-11-12-host-continuation-poll.md)。
- 2026-11-12: benchmark v2は実GPU/T4でCUDA確認後、競技データpathのassertで約43秒後に停止。公式Code Requirementsの`/kaggle/input/competitions/name-that-llm`へ修正しprivate v3をpush。次回pollは02:42 JST。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: v3は公式競技pathを通過後、private Dataset mount rootの想定違いで約67秒後に停止。remote sourceとhead fileの存在を確認し、標準path variantsからrootを解決するprivate v4をpush。公開首位は`.768`に更新。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: v4はasset mount解決後、artifact要求scikit-learn 1.9.1に対しKaggle runtime 1.6.1のため約48秒後に停止。local 1.9.1で作った64×18 SVC decision referenceと比較するgateを追加したprivate v5をpush。公開首位`.768`、5,532チーム。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: v5でSVC cross-version gateはmax abs差0.0で通過。非量子化QwenへのPEFT LoRA loadがKaggleのtorchao 0.10.0で失敗する既知issueを確認し、optional TorchAO dispatchのみ無効化するprivate v6をpush。remote privacy・GPU・offline・inputsを確認。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: v6でSVC互換性とPEFT LoRA loadは通過したが、実割当てT4の14.56 GiB GPUでQwen8 SDPA inference probeがOOM。9時間runtime gateは未測定。baseline変更前に報告し、構成は維持。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: Kaggle official CLI docsの`NvidiaL4X1` acceleratorでv7をpush（blend/inference code不変）。remote pullはprivate/L4X1を示した一方`enable_gpu=false`で、CLI metadataと実行設定が不一致の可能性。次回scheduled statusで確認。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-12: Kaggle検索でAreeb Aliの0.684 public Notebook mirrorを発見。version/sourceとscore帰属に不一致があり、現leader`.765`も下回るため(c)保留。baseline CV-LB確認後にsource/version・OOF complementarityを照合する。[audit](experiments/2026-11-12-public-0684-notebook-audit.md)。
- 2026-11-12: “The Prompt Is Not the Author” v32は直近weight変更が未採点で、同著者のModernBERT追加もpublic scoreを低下させたとの報告。自前の同系候補screenとも一致するため(b)試さない。[audit](experiments/2026-11-12-prompt-is-not-author-audit.md)。
- 2026-11-12: benchmark Notebookのruntime projectionがinteractiveの3行をhidden全件として扱う問題を修正。公式Data Descriptionの約4,000行を下限にし、v1のprobe値は正しい4,000行へ再計算して使う。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)。
- 2026-11-11: README整理時に抜けた完了済みマイルストーン5件を復元し、履歴アーカイブの相対リンクと監査・継続ログの重複を修正。
- 2026-11-11: 当日公式情報を再確認し、leaderboard/top/team count、締切差異、提出条件を[日付ログ](experiments/2026-11-11-official-competition-status.md)に保存。
- 2026-11-11: Qwen3-1.7B final fitのexit 0、採用ゲート通過、GPU0解放とbundle checksum一致、およびMistral03 fold3/4 checkpoint・fold4完了・confirmation error・Qwen8B pilot通過とfinal-fit進捗を[継続ログ](experiments/2026-11-11-host-continuation-poll.md)に記録。「現在の状況」を20行以内に整理し、過去の詳細は日付履歴に保持。
- 2026-11-11: Qwen3-8B final fit完了後、source bundle checksumを確認し、Qwen8/Qwen17/SVCとaggregate asset manifestを`sha256sum -c`で検証してprivate Notebook assetsへstaging。Qwen17 manifestの`./` prefixを相対パスへ正規化。Kaggle upload/submitは未実施。次は同一構成Notebookのruntime gate。
- 2026-11-11: Kaggle CLIにcredentialがなく、Kaggle MCPの`datasets.get`も拒否され、private asset Datasetを作成できないことを確認。認証情報自体は調べず、環境変数・標準credential fileの有無だけを確認。remote upload/push/submissionは未実施。詳細・再開先は[継続ログ](experiments/2026-11-11-host-continuation-poll.md)。
- 2026-11-10: 承認済み運用改訂に合わせ、現在の状況を現best・基準blend提出方針・host状態・blockerに整理。過去の時刻・PID・資源状況は[継続ログ](experiments/2026-11-10-host-continuation-poll.md)と[状況履歴](experiments/2026-11-10-readme-current-situation-history.md)に保持。
- 詳細な更新履歴は[2026-11-10アーカイブ](experiments/2026-11-10-readme-update-history.md)に保存。
- 現在の状況の旧記録は[状況履歴](experiments/2026-11-10-readme-current-situation-history.md)、共同作業の旧引き継ぎは[引き継ぎ履歴](experiments/2026-11-10-readme-handoff-history.md)を参照。
- 2026-11-12: specの改訂節を優先し、「現在の状況」を20行以内の現best・実行中benchmark・次の確認に更新。v8 push前公式確認、remote設定、初回状態を日付付きexperimentsログへ追記し、詳細なhost診断は継続ログへ保持。
- 2026-11-12: 改訂specに従い「現在の状況」を現best・基準blend再提出の採点待ち・次のpollへ整理。旧提出失敗とv10診断の詳細はbenchmark logに保持。
- 2026-11-12: 基準blend v9の2提出がhidden rerunで同じunhandled errorとなり、どちらもscoreなし。Kaggle公開kernel logとartifact取得可否を確認し、stack trace未取得・hidden入力整合を第一仮説として記録。構成は未変更。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)
- 2026-11-12: official data descriptionに沿って、hidden testのID/行数を出力の正本にするprivate Notebook v11を作成・synthetic 4,000行で検証してpush。kernelは`RUNNING`、次回statusは30分後。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)
- 2026-11-12: 公開Leaderboard首位の公開NotebookをKaggle CLIで検索。コンペfilter付きuser queryは`Not found`で、再現可能sourceがないため(b)試さないと索引化。[監査](experiments/2026-11-12-current-leader-public-notebook-search.md)
- 2026-11-12: private path-only control v2 ref`58259844`はhidden scoring完了、constant-class diagnostic public score`.055`。train/template・path仮説を踏まえてbaseline v12ではモデルとblendを維持し入力依存のみ修正。[benchmark log](experiments/2026-11-12-baseline-benchmark-push.md)
- 2026-11-12: Mistral固定1/4追加＋凍結Spectralのprimary screenがBA`.689791`でCI・class-retention gateを通過。primary-onlyのため独立confirmationを次段階とし、候補化・提出は未実施。[screen log](experiments/2026-11-12-mistral-spectral-complementarity-screen.md)
- 2026-11-12: Mistral＋Spectralのprimary-only small-prompt shape screenを20 seedsで実施。uniform m=2/3とも平均deltaが正で、positive replicate率は`.80`/`1.00`。shape flagを通過し、独立確認候補として優先度を上げたが、Host142 gateとconfirmation前の採用・提出はなし。[screen](experiments/2026-11-12-mistral-spectral-small-prompt-shape-screen.md)
- 2026-11-12: DeBERTa primary OOFの定刻pollでfold4 epoch2完了を確認。GPU2の別compute processはそのまま、次pollは21:24 JST。[run log](experiments/2026-11-12-deberta-v3-large-pilot-primary.md)
- 2026-11-12: DeBERTa独立確認用の登録fold、baseline OOF、Spectral OOFが2,699 IDs/150 promptsで整列し、prompt漏洩なしと読み取り確認。DeBERTa primary通過後の入力待ちを解消。[run log](experiments/2026-11-12-deberta-v3-large-pilot-primary.md)
- 2026-11-12: Toyns Freg ModernBERT v2 validation Notebookを静的監査。単一grouped holdoutと実行出力のないsourceのため(b)試さない。[audit](experiments/2026-11-12-toynsfreg-modernbert-v2-audit.md)
- 2026-11-12: Zhihao HuanのNTL 0663 V31 ATLAS20をmetadata確認。title`.663`と大規模外部依存のため(b)試さない。[audit](experiments/2026-11-12-zhihaohuan-0663-v31-atlas20-audit.md)
- 2026-11-12: Discussion 754860のQwen3-14B-Base `.620` Public / `.622` CV報告を追跡。評価・学習provenance不明でNotebook検索も該当sourceなしのため(b)試さない。[audit](experiments/2026-11-12-osakanateishoku-qwen14b-base-audit.md)
- 2026-11-12: primary-only Mistral+Spectral composition向けに、既存のshuffle GroupKFold confirmation split・固定transform・gateを明記した独立確認specを追加。実行はMistral confirmation OOFとHost142 GPU1 gate通過後。[spec](specs/2026-11-12-mistral-spectral-complementarity-confirmation-spec.md)
- 2026-11-12: Kirill Tymchishin v18 close-pair ruleを固定条件でscreenし、適格pair1組・予測変更なし・BA差0で棄却。公開監査を(b)試さないで完了。[audit](experiments/2026-11-12-kirill-close-pair-audit.md)
- 2026-11-12: “From 0.684 toward top 1%” Discussionを監査し、再現可能な候補手法がないため(b)試さない。監査時点では基準v12のruntime gateと採点提出で確認中だったが、その後15:51 JSTに採点成功（Public`.541`）を確認。[audit](experiments/2026-11-12-top1-validation-discussion-audit.md)
- 2026-11-12: Host141 GPU2 owner process advanced to PID 3148080 (`ogata`, `token_aux/sample_text_only.py`), 6,093 MiB/100%; left untouched. Host142 strict host-key verification still fails.[host log](experiments/2026-11-12-host-continuation-poll.md)
- 2026-11-12: 固定Qwen3-8B 1/4追加＋Spectralをprimary/independent confirmationでscreen。両方deltaは正だがpaired CI下限が0以下で候補を棄却。source checksum一致、CPU出力のみ。[screen](experiments/2026-11-12-qwen8b-spectral-complementarity-screen.md)
- 2026-11-12: 固定Qwen3-1.7B 1/4追加＋Spectralをprimary/independent confirmationでscreen。両splitでdeltaが負、CIも0未満のため棄却。source checksum一致、CPU出力のみ。[screen](experiments/2026-11-12-qwen17b-spectral-complementarity-screen.md)
- 2026-11-12: 固定4-view SVC 1/4追加＋Spectralをprimary/independent confirmationでscreen。両splitで正のdeltaだがpaired CI下限が0以下のため棄却。source checksum一致、CPU出力のみ。[screen](experiments/2026-11-12-4view-svc-spectral-complementarity-screen.md)
- 2026-11-12: 固定Prompt-centered Twin SVC 1/4追加＋Spectralをprimary/independent confirmationでscreen。両splitで正のdeltaだがpaired CI下限が0以下で棄却。source checksum一致、CPU出力のみ。[screen](experiments/2026-11-12-prompt-centered-twin-spectral-complementarity-screen.md)
- 2026-11-12: CHEN HanのWeMM4 fivefold LoRA componentを監査。公開OOF参照はBA`.621`だが現在の登録splitと一致せず、元dataset/licenseと外部pool provenanceも取得できないため(c)保留。再学習・利用は開始しない。[audit](experiments/2026-11-12-wemm4-expanded-lora-component-audit.md)
- 2026-11-12: RanJeetのWEMM ensemble Notebookを静的監査。Kaggle session COMPLETEは3行FAST_COMMITでconstant出力とsmokeのみ。OOF/scoreの根拠がなく、full stackは(b)試さない。[audit](experiments/2026-11-12-ranjeet-nov12-wemm-notebook-audit.md)
- 2026-11-12: DeBERTa primary OOFのHost141定刻pollでfold1への進行を確認。GPU2の別ユーザーjobには触れず、次のpollを19:54 JSTに設定。[run log](experiments/2026-11-12-deberta-v3-large-pilot-primary.md)
- 2026-11-12: DeBERTa primary OOFの定刻pollでfold2 epoch1を確認。GPU2の別ユーザーjobには触れず、次のpollを20:24 JSTに設定。[run log](experiments/2026-11-12-deberta-v3-large-pilot-primary.md)
