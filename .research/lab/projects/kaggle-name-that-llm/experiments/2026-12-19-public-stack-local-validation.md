---
date: 2026-12-19
project: kaggle-name-that-llm
spec: ../specs/2026-12-19-public-stack-local-validation-spec.md
tags: [public-stack, local-validation, prompt-grouped, dennis-v42]
---

# Dennis v42 後段の手元検証環境

## 目的と固定条件

- 基準は公開 `dennis6886/name-that-llm-glm-review-and-sibling-odds` v42、当チーム採点 ref `59940647`（Public `.744`）。公開版追跡と提出を主作業に保ち、その待ち時間に段階1として公開中間スコアから最終予測までの後段を手元で再現する。
- 評価は official train の登録済み prompt-grouped primary / independent confirmation 分割で balanced accuracy を測る。重い段の公開済み prefit cache・OOF・Datasetを優先し、入手できない部分だけ Host142 GPUでtrainの一部を計算する。公開版の重い段を再学習しない。
- 再現度の比較方法は、入力・予測の対応資産を確定したあと計測前に記録する。後段を外した値も同じfoldで計算し、不一致は原因と段階2への利用可否を残す。

## 開始時点の状態（2026-12-19 15:00 JST）

- rate guard: `codex_rate_limit.py --guard 15` pass、5h 94%、weekly 87%。Host142 (`142-X10DAi`) の MemAvailable は約207 GiB。GPU0 は15 MiB / 16 GiB、GPU1 は174 MiB / 32 GiB、どちらも使用率0%。今回はまだGPU jobを起動していない。
- Kaggle提出一覧の15:00 JST定例確認: vkmxoa ref `60095525` は `PENDING`。同じ版の再提出はしない。private preview slug `ntl-private-vkmxoa-0773-nosinkhorn-clean-20261219` は14:50 JSTのpush後、最終確認で `RUNNING`。既存jobを止めない。提出一覧のほかのrefはこの確認で状態変化なし。
- 同日公式確認済みのPublic bestは `.844`、当チームの採点済みbestは `.744`（ref `59940647`）。公式情報は提出前・次の日次確認まで再取得しない。
- Dennis v42 private replayの保存Notebookは `/tmp/ntl-dennis-v42-readback/` にあり、metadataは35個のKaggle input（13 Dataset、20 Model、1 public kernel output、competition）を参照。ログ上、完全推論は2xT4設計だがhidden runの段別実時間は未測定。ローカル作業用の持続的なコピーは未作成。
- 手元で利用可能性を確認した公開キャッシュ候補: `teddybrown414/glm53-user-prefix-likelihood-ntl-train` (score NPZ×2、特徴CSV×3、計約10 MB)、`lumibee/ntl-prefixb-full-115` (特徴CSV×2・paired parquet)、`siddhantrajhans/name-that-llm-pipeline-code` (OOF NPZ、stack設定、特徴parquet等)、`harshitakumari256/ntl-atlas-bundle` (`oof_all.parquet` 599 KB)。各ファイルの行ID・label・fold provenanceは未検証。
- 公開入力には `Other` / `Unknown` の出所・ライセンス残余リスクがある。12/16ログのRules 6(a)監査どおり、公開かつ無償で利用できるものに限り、使う入力とリスクを特定して残す。有料API・有料データ・非公開データは使わない。

## 次の手順

1. 上記の公開キャッシュだけを一時領域へ取得し、列・行数・official train ID coverage・label一致・prompt-foldの適用範囲・OOF leakageの有無を読む。データ取得元とversion、必要なファイルだけのsource manifestを作る。
2. v42 Notebookの後段入力契約（base logits、GLM/Kimi/ATLAS関連特徴、sibling/tie-break/postprocess）をセル単位で対応付け、比較可能な最大範囲を決める。取得できたファイルだけで段階1が再現できない場合は不足部品を一段ずつ明示し、GPU計算はその不足分だけに限定する。
3. 各split/foldのデータ・特徴標準化・後処理がheld-out promptを参照しないことを検査し、同一IDのベース予測と後段出力の一致率およびBA評価方法を記録してから評価を実行する。
4. OOF予測と評価出力は実装repoの`artifacts/public-stack-local-validation-v1/`に保存する。12/23までに公開 `.746` 超候補が出なければ、主specの判断どおり段階2へ進む。

## リスク・判断

- 既存公開cacheがfull OOFでなく一部foldまたはtrain-fit値なら、そのままvalidationに流用せず、対象foldのheld-out leakageを先に確認する。出所やfold provenanceが確認できないscoreはBA根拠に使わない。
- 採点済みvkmxoa ref `60095525` の30分pollは15:00に実施済み。次の外部job状態確認は運用間隔に従う。

## 段階1の実施（2026-12-19 15:24–15:36 JST）

- 公開Notebook v42の正確なcell source（54 cells）をprivate replayと照合し、取得済みcacheだけで下流を動かす評価器 `scripts/evaluate_public_stack_postprocessing.py` を作成した。環境は別venvのPython 3.12.3、scikit-learn 1.10.0、LightGBM 4.7.0、pandas 3.1.2、NumPy 2.5.5（全依存は実装repoの `artifacts/public-stack-local-validation-v1/environment.txt`）。
- 使用入力は `siddhantrajhans/name-that-llm-pipeline-code` v1（Apache 2.0）内の `oof__q14_gfl__stage1_on_train.npz`, `oof__q14_seth__stage1_on_train.npz`, `oof__q25_v5e2__stage1_on_train.npz`, `oof__q38r4__oof.npz`, `pb_train_int4_d9.parquet`。Dataset説明はq14/q25がofficial train外学習、q38r4が5-fold prompt-grouped OOFと明記。全4 OOFの2699 IDs・18 label順・finite値を照合し、PB115も2699 IDs・115列・finite値を照合した。競技train.csvとfold parquetもID/順序一致。
- primary/confirmationの全5 foldで各foldのtrain/held-out prompt集合の交差が空であることをassertした。各fold内でtext residualとPB115 scaler/LR/3 LightGBMをtrain部分だけでfit。v42 postprocessorからfamily-wise mass-preserving residualを再現し、`infer.py`のSinkhorn（target mix .35、weight .30）も実装。BAは各splitのOOF連結全2699行でbalanced accuracyを算出。
- primary pooled BA: public OOF logitsの単純平均proxy `.6761` → v42 residual `.6768` → Sinkhorn `.6809`; PB115 standalone `.2594`。confirmation: `.6761` → `.6765` → `.6813`; PB115 standalone `.2638`。fold別結果と予測は `artifacts/public-stack-local-validation-v1/report.json`, `oof_predictions.parquet`, `run.log`。
- **制限**: これはDennis v42の正確なbase blend/最終予測ではない。v42のhidden-run `final-logits.npz`に相当するOOF cacheが見つからず、代わりに4つの公開OOF logitsの単純平均をproxyにした。またv1のselected-row coverage/ramp、同じ行を使う正確なcalibration設定、Kimi置換とATLAS/sibling連鎖は未再現。よってBA値を `.744` LBの再現値や改善見込みに外挿しない。
- 判断: fold-safe評価器と残差/Sinkhorn経路は動き、後処理差分を同じprompt-fold上で比べる足場として有用。現段階のベースBAが低いため、これはStage 2候補の採否には使わず、まずv42 base logitsに近い公開OOF cacheまたは正確なv42 calibration/coverage情報を追加できるか調べる。重み推論は不要だったのでHost142 GPUは使っていない。
- Kaggle status: private preview `ntl-private-vkmxoa-0773-nosinkhorn-clean-20261219` は15:24 JST `COMPLETE`; hidden scoring ref `60095525` は15:30 JST `PENDING`。30分pollは継続し、重複提出しない。rate guardは15:37 JST pass（5h 90%、weekly 87%）。
- hash運用: cache同一性を調べる場合は `sha256sum -c` を使用し、ログには「一致」とコマンドおよびhash先頭8桁のみ記す。今回のID/shape確認ではhashを書いていない。

## Proxy入力の追加screen（2026-12-19 16:07 JST）

- `oof__q38_mix__stage1_on_train.npz` と `oof__q8_mix__stage1_on_train.npz` もDataset説明どおり5 prompt-foldをまたいだOOFで、train順2699 IDs・18 labels・finite値を確認。単体BAはq38 mix `.6216`、q8 mix `.6138`。
- 追加2 readerを均等平均すると4-reader baseline BA`.6761`から`.6720`へ低下。既定proxyには加えない。これはmeanだけの診断で、fold内fitするmeta-stackerや正確なv42 blendの反証ではない。次にstackerを使う場合はnested fold内でfitし、validation labelsの漏洩を避ける。

## 評価器の再実行と環境整合（2026-12-19 16:23 JST）

- 公開v42後段コードと評価器を照合したところ、`LogisticRegression(alpha=...)` は通常のscikit-learn APIで無効と判明。評価器をv42相当の`C=.03`、PB115 logisticの`C=.025`へ修正し、任意のPB115 standalone学習を`--skip-pb115`で外せるようにした。
- Host142上の既存オフライン環境（Python 3.12.3、scikit-learn 1.9.1、pandas 3.1.1、pyarrow 26.0.1）で再実行。評価は正常終了し、primary pooled BAは4-reader平均`.676083`→residual`.676823`→Sinkhorn`.680902`、独立confirmationは`.676083`→`.676453`→`.681273`。実行時間約10.8秒。foldごとのprompt分離assertを通過した。
- 今回はCPUのみで、Host142 GPU0/1は使っていない。現環境にLightGBMがないためPB115 standaloneは再計算しておらず、前回reportにあった同スコア`.2594`/`.2638`は未検証として扱う。正確なv42 base blendのOOFがない制約と、Kimi/ATLAS後段の未再現は残るため、このBAをLB予測や段階2の採用根拠に使わない。
- リスク・判断: sklearn APIと既存環境の齟齬を修正しコア評価を再現したが、入力base logitsは4-reader proxyのまま。段階1は評価器の再開可能な足場として有用、v42完全再現としては未合格。

## ATLAS OOF後段の追加（2026-12-19 16:30 JST）

- 公開v42の`atlas_rules.py` / `duel_apply.py`から、top-2候補選択・保護条件・500k token-position上限・pair calibration/likelihood比較を対応付けた。train OOF pair calibrationは各foldのtraining promptsだけでfitし、held-out promptsはQwen3-4B tokenizer（384上限/EOS加算）でscoreする。
- `harshitakumari256/ntl-atlas-bundle`公開OOFの`atlas_config.json`と`oof_all.parquet`はNotebook内の固定値と一致（`sha256sum -c /tmp/ntl-atlas-cache-check.sha256`）。prefixはconfig`7fc2a480`・OOF`59088858`。ライセンスはCC BY-SA 4.0。
- 4-reader proxy→residual→Sinkhorn→ATLASのpooled BAはprimary`.6761→.6768→.6809→.6865`、独立confirmation`.6761→.6765→.6813→.6865`。ATLASは各foldで42件/37件の予測を変更。fold assignmentsは異なり、2,699行中414行だけfold番号が一致し、両方とも150 promptを分割せず保持。
- ATLAS OOF尤度と校正は公開版と揃えたが、基準logitsは4-reader単純平均proxy。V1選択/ramp、Kimi probe・sibling補正、V1 GLM posterior経路は未再現。よって`.6865`は完全なv42再現値でもLB予測でもなく、段階2の採否判断にはまだ使わない。実装repoの後続meta-stack更新はcommit`50f36b4`。
- 主作業の定刻poll: ref`60095525`は16:30 JSTも`PENDING`。状態変化なしのため候補ログ追記・再提出はなし。次の確認は17:00 JST以降。

## fold-fitted base stackerで再評価（2026-12-19 16:39 JST）

- `s1set4_C0.1_stack.json`の5 reader（q14_seth/q38_mix/q25_v5e2/q14_gfl/q8_mix）に対応する全OOFを検証し、4-reader単純平均とは別に、5-reader平均をfold内StandardScaler＋`LogisticRegression(C=0.1)`で再fitしたmeta-stackを作った。リークを避けるため公開済みfull-train係数は使っていない。公開stackerのngram OOFは取得できておらず、meta-stackは完全一致ではない。
- pooled BA: 5-reader平均`.6564`、fold-fitted meta-stack primary`.6891`/confirmation`.6898`。meta-stack→residualは`.6906`/`.6921`、Sinkhornは`.6902`/`.6932`、ATLAS後段は`.6958`/`.6954`。ATLASはprimaryで70件中33件修正/18件悪化、confirmationで71件中28件修正/22件悪化（正解数の差し引きは+15/+6）。pair calibrationは各training foldだけでfit。
- 追加でGLM-5.3 / Flash prefix cacheを確認。各NPZの2,699 IDsはofficial train順に一致、29–30 prefix/文章、finite。対応する160/256/384 feature CSVも2,699 IDsを網羅する。115次元PB115特徴（公開`spec.json`）をfold内StandardScaler＋V1ソースと同じLR `C=.025`で学習した単体screenはBA primary`.2216`/confirmation`.2327`。GLM-5.3 / Flashのrecallは`.747/.747`、`.727/.747`だが、metastackより全体BAが低く、meta-only正解が1,479/1,442行、PB115-only正解が217/208行。単体採用せず、v42 V1のtop-k選択/ramp・paired likelihood calibration経路にはまだ接続しない。
- Kimi score cache/model weightsはHost142とローカルcacheに見つからない。公開`kimi_stage.py`は1.19 TBの重み読み出し・2 GPU reader・約1,800秒/pass設計で、少数行pilotでも重い全層経路が必要。評価器/主Kaggle作業を優先し、今回GPU推論は起動しない。Kimi後段は未再現として残す。
- 判断: fold-fitted stackerとATLASは両prompt-grouped splitでproxyを上げるが、ngram、v42 exact base blend、V1/GLM/Kimi correctionの欠落が残る。これは下流差分を比べる作業環境の進展であり、Dennis v42再現・LB予測・段階2採用基準にはしない。

## 入力の永続化と再現確認（2026-12-19 17:06 JST）

- 一時cacheから使った9ファイル（6 OOF NPZ、PB115 parquet、ATLAS config/OOF）を実装repoのignored `artifacts/public-stack-local-validation-v1/inputs/` にコピーした。`sha256sum -c /tmp/ntl-local-source-check.sha256` は全件「一致」。source manifestにDataset/version/license、相対保存先、検証コマンドとhash先頭8桁を記録した（64桁hashは転記していない）。
- 評価器を永続化したcache pathから再実行。primary pooled BAはbase4 `.676083` / metastack `.689098` / residual `.690577` / Sinkhorn `.690206` / ATLAS `.695769`、独立confirmationは `.676083` / `.689843` / `.692068` / `.693179` / `.695414`。以前の結果と丸め誤差内で一致し、`/tmp` cacheを使わずに再実行できた。
- コマンドは実装repoの`.venv/bin/python scripts/evaluate_public_stack_postprocessing.py`に、`--cache artifacts/public-stack-local-validation-v1/inputs/pipeline-code`、`--atlas-cache artifacts/public-stack-local-validation-v1/inputs/atlas`、既存tokenizer、`--skip-pb115`を渡した。実行は約15秒、GPU不使用。
- 判断・リスク: 検証環境の入力再現性は確保したが、baseは公開readerのproxyでありDennis v42の最終出力比較資産はない。したがって段階1の合格条件（同一stack出力との比較）は未達のまま、BAをLBや段階2採用へ外挿しない。
- 主作業: ref `60095525` は17:00 JSTの定刻pollでも `PENDING`。変化がないため提出・候補ログの追加はせず、同版を再提出しない。

## v42 公開セッション出力の比較可能性確認（2026-12-19 18:09 JST）

- Kaggle MCPで `dennis6886/name-that-llm-glm-review-and-sibling-odds` の `V42` sessionを直接照会。状態は `COMPLETE` だが、ログは `Exact public format preview: True` と `Verified rows 3` を示し、公開出力は3行のpreview submissionだった。出力一覧にもtrain OOFや `final-logits.npz` はない。
- したがって、現在入手できるv42セッション出力はfull train/hidden推論との行単位比較に使えない。既存のprompt-grouped BA（primary `.6958` / independent confirmation `.6954`、OOF proxy）をv42完全再現とは扱わない。段階1は「後段proxyをfold-safeに評価できる環境が稼働、同一入力のfull-stack一致条件は未達」とする。
- Host142の今回の資源観測ではGPU0にユーザーの別研究プロセス（約958 MiB、利用率74%）が稼働中。GPU1は約176 MiB使用・利用率0%、Host MemAvailableは約205 GiB。新規重み推論は不要であり、ユーザーのrunを避けてCPU上の既存cache/評価器だけを使った。
- 判断・リスク: v42に近い中間OOFが揃わず exact-base blendも未提供なのでproxy BAをLBや段階2採用へ外挿しない。今後同じ照会は、v42の新しい完全実行出力または対応OOF artifactが見つかったときだけ行う。

## Host142再確認・v42中間スコア入手性（2026-12-19 18:40 JST）

- 主specの「進め方 5」と本specを再読し、段階1の範囲・12/23判断日・記録先を確認。rate guardは18:40 JSTにpass（5h 73%、weekly 84%）。
- Host142 (`142-X10DAi`) をSSHなしで確認。MemAvailableは約204.7 GiB。GPU0 (RTX A4000, UUID `GPU-135ac6e4-8006-058e-ae74-0bb708d0f143`, 1119/16376 MiB、利用率70%) は既存の別研究 PID 1188301 (`submit_and_evaluate.py`, MOTIP/DanceTrack) が使用中なので触れていない。GPU1 (RTX PRO 4500 Blackwell, UUID `GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`, 174/32623 MiB、利用率0%) は空きに見えるが、新しいGPU処理は起動していない。段階1評価器と入力cacheはHost142の実装repoにあり、CPUだけで再実行可能。
- v42 replay notebookの公開コードを確認。基準blendは `ntl-handwriting-blend` の `core/svc4`, `core/tfidf`, `core/distort` readoutを含む。一方、実装repoと `artifacts/public-stack-local-validation-v1/inputs/` には同Datasetのモデル資産、これらのfold OOF、v42 `final-logits.npz` は見つからない。公開V42の読出し済み出力は別記のとおり3行previewのみ。full-fit readoutをprompt-grouped foldに流用するとheld-out label情報の漏れになるため使用しない。
- 判断: 既存のprompt-fold評価器はproxy入力で後段BA差を測る環境として動くが、Dennis v42の同一中間スコアとの比較は依然できず、段階1の完全再現合格とは扱わない。重み推論も新しいGPU処理も不要。段階2の性能根拠には使わず、exact OOFまたは比較可能なfull v42出力が新たに入手できた場合だけ再評価する。


## 公開OOF資産の出所照合（2026-12-19 18:56 JST）

- `lightningv08/ntl-olmo2-native24-final-inference-assets` の公開一覧から、v42が使う `ntl666-prefit` 5 shard（合計107,625,395 bytes）だけを `/tmp` に取得し、結合ZIPは22 filesで `zipfile.testzip()` が `None`。`provenance.json` はcore readoutがofficial train 2,699行・matched-clean 24,443行・Open Pool v13由来を含むと記録し、svc4ではpool 166,145行も使用。これはfull-fitで、prompt-fold OOFではないためheld-out BAには流用しない。
- 同asset collection内の別cache `lightningv08/ntl-oof-validation-cache` v2（Apache 2.0）もmanifestとsource metadataを照合。説明はQwen + LoRA Ensemble向けのprompt-fold predictionsとし、v42のfull-fit LoRA/UltraBERTに照合済みOOFはないと明記。現行v42のintermediate logitsとの同一性も示されないため、Stage 1のexact comparison資産としては採用しない。
- 判断: v42の公開coreの存在は確認できたが、利用可能なfull-fit readoutと別系統OOF cacheは登録split上の比較に不適合。exact v42 matching OOF/full outputが得られない限り、proxy評価を維持し、漏洩するfull-fit readoutの直接利用はしない。

## 公開111k passageのCPU add-on screen（2026-12-19 19:20–20:14 JST）

- 承認済み[screen spec](../specs/2026-12-19-public-111k-api-passage-svc-screen-spec.md)に従い、Host142 CPUのみでAdisak CC BY 4.0 corpusを登録済み4-view SVCへ追加。flag対象1,776行を除き、18ラベルから最大2,500件/label、計42,630件をseed 42で固定抽出し、外部sample weight 0.1。official trainはfold外だけfit、primary/confirmationとも既存の独立5-fold prompt-grouped assignmentを用いた。provider-termsはprivate non-generative classifierに限定する残余リスクとして記録し、有料API呼び出し・GPU利用なし。
- primary 5/5 foldは全て収束。fold fitは194.62–203.47秒、総989.67秒、supervised process-tree peakは最大約3.81 GiB。baseline BA`.586408`、candidate standalone`.447842`。primaryのみで選んだfrozen blend weight`.50`はBA`.604551`（差`+.018143`）、prompt-paired bootstrap 2,000回の95% CIは`[+.009985,+.026294]`。
- primary時点でクラスrecall条件は未達。`gemini-3.8-flash` recallはbaseline`.65333`から`.57333`へ低下（差`−.08`、許容下限`−.05`を超過）。独立confirmationも固定weightで一度だけ評価し、次項のとおり両splitを通した採用判定は不合格。Notebook化・Kaggle統合はしない。
- 初回worker起動は未定義`--out`引数で失敗し、parserを直して再開。5 fold学習後の初回集計はOOF IDのobject dtypeが`allow_pickle=False`で拒否された。生成済み5 fold artifactのID配列をUnicodeへ正規化し、保存側も`to_numpy(dtype=str)`に直して再集計した。モデルfitの再実行は不要だった。
- confirmation 5/5 foldも収束し、fit総時間986.20秒、最大fold process-tree peak RSS約3.78 GiB。frozen weight`.50`のBAはbaseline`.567870`→`.585280`（差`+.017410`）、prompt-paired bootstrap 2,000回の95% CI`[+.008519,+.026296]`。`gemini-3.8-flash` recallは`.54667→.42667`（差`−.12`）。全体の`adopt_for_integration_check=false`で、CPU screenを不採用として終了。
- 初回teeは起動時に未作成の`confirmation/`へのopenに失敗したが、fold outputs・summaryは保存済みだった。20:11 JSTにtmux sessionが既に終了し、5 fold成果を確認。親処理を`--resume`で集計し直して`confirmation/run.log`を復元した（モデルfitなし）。peak RSS summaryの誤った`cumulative`名も`max_fold_peak_tree_rss_bytes`へ修正。

## Codex再開時の状態とStage 1環境（2026-12-19 23:21 JST）

- 主spec「方針の改訂（2026-12-19）」進め方5と本specを再読。公開版追跡・提出を主のまま保ち、12/23までの待ち時間にStage 1を進める。12/23までにPublic `.746`超の公開版がなければStage 2へ切り替える。
- rate guardは23:21 JSTにpass（5h 85%、weekly 82%）。Host142 (`142-X10DAi`) をSSHなしで確認。GPU0 RTX A4000 15/16,376 MiB・0%、GPU1 RTX PRO 4500 Blackwell 174/32,623 MiB・0%、MemAvailable 218,319,072 kB。現在動いているユーザーGPU jobは見当たらず、tmuxには既存のcodex/research/SAM2各sessionがあるが停止・変更していない。
- Stage 1の再開可能なCPU環境は `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/scripts/evaluate_public_stack_postprocessing.py` と `.venv`、入力cache `artifacts/public-stack-local-validation-v1/inputs/` にある。primary/confirmationの5-fold prompt-grouped評価器と後段比較出力は同artifactの`report.json`・`oof_predictions.parquet`・`run.log`に保存済み。既存結果はbase proxy→meta-stack→residual→Sinkhorn→ATLASでprimary `.676083→.689098→.690577→.690206→.695769`、confirmation `.676083→.689843→.692068→.693179→.695414`。
- **合格範囲の限定**: prompt-grouped BAを反復測定できる環境は稼働している。一方、正確なDennis v42中間スコア/OOFはなく、v42と同一入力の出力一致は未確認。したがって段階1の完全再現条件は未達、proxy BAはLBやStage 2の採用根拠にしない。現状ではGPU推論を要する不足部品が特定できていないため、新規GPU jobは起動していない。
- 主作業の採点ref `60117685` は23:19 JST初回確認で`PENDING`。30分監視規則により、次の提出状態確認は23:49 JST以降とし、今回の確認は行っていない。

## V42実コードと不足OOFの突合（2026-12-19 23:32 JST）

- Kaggle公式MCPで `dennis6886/name-that-llm-glm-review-and-sibling-odds` の `V42` を直接照会。公開Notebook version 42、54 cells、T4、internet off。保存済みprivate replayの冒頭と同じく、V42本文は `lightningv08` V65のATLAS/Kimi系から派生したと明記する。V42の後段はV1 GLM posterior、Kimi/GPT reader、Sinkhorn、ATLAS等で、評価器が再現する残差/Sinkhorn/ATLASより広い。
- V42は `/kaggle/temp/final-logits.npz` を後段runnerに渡すが、full scoring sessionの出力は既確認の3-row previewのみでtrain OOFはない。`siddhantrajhans/name-that-llm-pipeline-code` v1内の `s1set4_C0.1_stack.json` / `infer_ngram.py` は別系統のcacheで、V42 code pathには現れない（`ngram`文字列はFAST_COMMIT用の小さなchar-TFIDF smoke testだけ）。よってそのn-gram readerをV42再現へ誤って追加しない。
- `nishantdahal/ntl-handwriting-blend` のV42 mount manifestはQwen adapter/head・DeBERTa encoder/head・`pool_v4.parquet`で、prompt-fold logitsは含まない。手元の6個のQwen OOFは別pipeline由来、ATLAS OOFだけが一致する公開OOF。V42の `final-logits.npz` と同一基準入力は引き続き不在。
- 判断: 現行環境は後段の一部をproxy OOFでprompt-fold評価する足場として維持する。V42全後段を実測したとは言わず、正確なbase OOFまたは同一入力の保存結果を得るまで段階1の一致gateは未達、Stage 2採用にも使わない。次はsource上のV1/reader経路と入手可能なOOFの対応範囲を絞り、実際にfold-safeで再現できる追加部品だけを測る。

## V42 V1 GLM補正の計測方法固定（2026-12-19 23:39 JST）

- 対象: V42 `v1_stage.py` / `paired_reader.py` のGLM correction。入力は公開pipeline-code v1 `pb_train_int4_d9.parquet`（2699 IDs、115特徴、V42ソース内のdigest固定値と一致する保存manifest）と同DatasetのQwen OOF群。ライセンスはDataset記載Apache 2.0。
- primary/confirmation各5-foldで、登録splitのpromptをheld-outにする。baseは既存5-reader OOFをfold-train内のStandardScaler + LogisticRegression(C=.1)でstackしたlog-probability。GLM headはfold-trainだけでfitし、V42設定どおりStandardScaler + LogisticRegression(C=.025)とLightGBM 3 seeds (42/1042/2042, 220 trees, lr .03) を0.55/0.45で混合する。
- validationへの補正対象はV42のqueueを模し、GLM 2 classのmass順で上位30%を候補、`flash:n_tok`を最大512 tokenにclipし、累積`length+1`が184,000 tokenに収まる先頭行だけ（最低50行）。Kimi共有priorityは使えないため無効化する。V1のhybrid alpha `.20`、marginal weight `1.2`、marginal entropy `.90`、position ramp 30–40%、変更率上限25%を固定する。
- label leakage防止のため、validation logitsは一切fit/calibrationに使わず、公開 `ll_model.json` の全train由来 `entropy_ref=.56923` も使わない。V1の基準entropyは各held-out fold全体のproxy baseline log-probabilityからラベルなしで算出、重み`W=1.5`のみsource既定値を固定して使う。baseはV42 exact `final-logits` ではなく前記OOF proxyであるため、結果もproxyの局所screenとして解釈する。

## V42 V1 GLM補正のprompt-grouped結果（2026-12-19 23:49 JST）

- evaluator: `scripts/evaluate_v42_v1_glm_oof.py`。実行はHost142 CPUのみ（`CUDA_VISIBLE_DEVICES=''`, 4 CPU threads）、合計約200秒。実装repoの共有venvにはLightGBMがなかったため、既存lock相当の`lightgbm==4.7.0` wheelだけを隔離配置し、共有venvは変更していない。実行後に同パッケージをignored `artifacts/public-stack-local-validation-v1/python-packages/`へ保存し、再利用可能なimportを確認した（Python 3.12.3、scikit-learn 1.9.1、pandas 3.1.1、LightGBM 4.7.0）。
- primary pooled BAは5-reader proxy baseline`.689098`→V1 GLM補正`.737631`（`+.048533`）、独立confirmationは`.689843`→`.738372`（`+.048528`）。全10 foldでsourceの全行変更率上限25%を通過。選択queueはfoldごと161–162行（約29.9–30%）。各fold単体BAは一部に欠損クラスがありscikit-learn warningが出るため、比較値は全2,699行を結合したpooled BAとする。
- これは実際のV42後段パラメータと公開115特徴を使うが、base logitsはV42 exactでなくfold-fitted five-reader proxy。Kimi shared-priorityなし、full-train entropy referenceを除外してheld-out proxy entropyに置換。従って大きなCV差をV42 LB向上へ外挿せず、段階1一致gate・Stage 2採用条件は未達のまま。
- V42 tokenizerはsourceの固定hashに対し `sha256sum -c /tmp/ntl-v42-tokenizer.sha256` で「一致」（hash先頭8桁`19e77364`）。official train 2,699行のキャッシュ済みtoken数も全件一致（44–381 tokens）。出力: `artifacts/public-stack-local-validation-v1/v1-glm-fold/report.json`, `oof_predictions.parquet`, `run.log`。理由・リスク: cache-backedのV1下流をfold-safeに測る足場として有望だが、元baseとの不一致を明記してLB判断から分離する。
- OOF join診断: baselineからの予測変更はprimary 342/2699、confirmation 334/2699。GLM-5.3/Flash recallはprimary `.233/.493→.813/.813`、confirmation `.260/.513→.833/.820`。副作用としてClaude/Gemini/Qwen等のrecall低下は最大`.033`（primary Claude Opus 4.8）で、5-reader proxy上の相補性を示す一方、元V42 baseへの効果ではない。

## V42 Kimi共有キューのproxy診断（2026-12-20 00:01 JST）

- 主specの「方針の改訂（2026-12-19）」進め方5と、本specを再読。V42 `kimi_plan.py` の `shared_priority`・`extra_references` と `paired_reader.py` の分岐を追い、Kimi有効時のGLM読取順とGLM枠20,000 token予約を、手元のfold-fitted 5-reader proxy logits・公開token長だけで再現した。新しい学習・重い推論は起動していない。
- primary/confirmationの全10 foldでGLM主queueは161–162行。Kimi priority queueとの行集合Jaccardは`.917–.964`。Kimi参照候補は各fold 71–99行（少なくとも24行の分岐条件を満たす）。これは同一OOF proxy上のキュー構成診断であり、Kimi尤度もKimi posteriorもなく、V42 exact base logitsでもないためKimi込みのbalanced accuracyは測れていない。
- 元のV1 GLM OOF評価（primary pooled`.737631`、confirmation`.738372`）は通常GLM順の結果のまま。選択順変更の影響を含む再fit・OOF値に読み替えない。queue内だけのfold別BAはクラス欠落により不安定なので、効果比較には採用しない。
- 判断・リスク: Kimi分岐のqueue plumbingはCPUで再現可能と確認したが、正確な中間スコアとKimi出力の入手性がなく、段階1合格条件（公開stack同一入力での出力照合）は引き続き未達。公開候補追跡を主に保ち、proxy BAをLB予測・段階2の採用判断へ外挿しない。

## Kimi priority付きV1 GLM補正のproxy OOF（2026-12-20 00:15 JST）

- `kimi_plan.shared_priority` の0.60温度priorityと20,000-token Kimi reference予約、`extra_references`のrank≤3・margin順・17-token最小長・24行以上条件を、既存fold-fitted five-reader proxy logitsとtokenizer照合済み長さで再現した。各foldのV1 GLM headは従来どおりfold-trainだけでfitし、同じentropy/leakage回避、混合・ramp・25%変更上限を使用。CPU 4 threads、10 foldsを約202秒で完了。
- Pooled BA: 通常queue V1 GLMはprimary`.737631` / confirmation`.738372`。Kimi-priority/reservation proxyは`.738001` / `.740224`で、通常queue比`+.000370` / `+.001852`。fold選択queueは161–162行（約29.9–30%）、全10 foldでsourceの25%変更率sanity gate pass。比較baselineは`.689098` / `.689843`。
- 判断: 両splitでわずかに正方向だが、Kimi exact predictionを使わず、base logitsもV42 exactでないためqueue選択の感度確認に限る。通常より小さい差であり、LB効果・改善採用の根拠にしない。V42同一入力出力との照合条件は未達のまま。
- 再現資材: 実装repoの`name-that-llm/scripts/evaluate_v42_v1_glm_kimi_queue_oof.py`（commit`b1c6738`）とignored artifact `artifacts/public-stack-local-validation-v1/v1-glm-kimi-queue-proxy-fold/{report.json,oof_predictions.parquet}`。実行はCPUで約200秒。reportに10 foldの設定・pooled/各fold BA・deviationを保存した。

## `.754`親Notebook公開outputの追加確認（2026-12-20 00:38 JST）

- `kozykappa/lb-0-754-ntl-qwen3-8-27b-nf4-weight-2-20`を公式CLIで照会。latest sessionは`COMPLETE`だが、取得したoutputの`variant-proof.json`は`visible_preview: true`, `rows: 3`。実行logにも`Public example only`・`Verified rows 3`とあり、full hidden inference用ではない。
- 取得可能なoutputsはNotebookコード、supporting scripts、3行`submission.parquet`、proof/log。train OOF・exact `final-logits.npz`・中間reader logitsは見つからない。よってV42/`.754`系統のexact base BAを同一入力で照合する資材にはならず、Stage 1 exact-match gateは引き続き未達。
- 判断: no OOF/full-test outputを再確認したため、同じlatest session outputを再取得しない。新しいfull scoring outputか専用OOF artifactが公開された場合だけ再確認する。
- 追加確認: CLIのversion付きoutput取得で`.../1`は取得できたが内容は同じ3-row preview、`.../2`はNot Foundだった。Notebookにリンクされた`scriptVersionId`をsuffixにした照会もNot Found。現状CLIから取れるversioned outputはpreviewのみで、過去full-run artifactは取得できない。

## Kimi queue OOF reportのpooled値保存修正（2026-12-20 01:06 JST）

- reportの監査で、pooled BAは標準出力に出ていたがJSONへ保存されていなかった点を修正。評価器`evaluate_v42_v1_glm_kimi_queue_oof.py`（実装repo commit`f47605c`）はsplitごとのbaseline / V1 GLM pooled BAを`pooled_results`に書く。
- `CUDA_VISIBLE_DEVICES=''`のCPU再実行で10 foldを約202秒で完了。primary pooled baseline`.6890976883` / V1 GLM`.7380014914`、confirmation`.6898434004` / `.7402237136`。先の表示値と一致。artifact `v1-glm-kimi-queue-proxy-fold/report.json`にpooled_results・source params・deviations・10 fold結果が保存された。
- 実値・解釈は変更なし。引き続きproxy sensitivityであり、V42 exact logits/Kimi likelihood不在のためLBへの外挿・採用はしない。

## V42 GLM Kimi-priority proxyの行単位OOF保存（2026-12-20 01:32 JST）

- 段階2でモデル間の取り違えを分析できるよう、`scripts/evaluate_v42_v1_glm_kimi_queue_oof.py`を更新し、OOFに`gold_model`・補正前`baseline_model`・補正後`model`・`changed_prediction`を保存する。既存artifactは保持し、`--out`で別のignored出力先を指定できるようにした。
- 共有venvにはLightGBMがないため初回起動はimport時に終了。既存の隔離配置`artifacts/public-stack-local-validation-v1/python-packages/`を`PYTHONPATH`へ指定して再実行し、GPUを隠したHost142 CPUでprimary/confirmation各5 foldsを約199秒で完了。全10 foldでsource変更率sanity gateを通過。検証中の警告は、一部foldで予測クラスがfold内正解に現れないことによるbalanced-accuracy警告で、pooled集計は全18クラスを含む。
- 出力`artifacts/public-stack-local-validation-v1/v1-glm-kimi-queue-proxy-fold-rowpred/`は5,398行（各split 2,699行）、欠損なし。行単位から再計算したpooled BAはprimary baseline`.6890976883`→V1 GLM`.7380014914`、confirmation`.6898434004`→`.7402237136`で、report.jsonと一致。変更フラグも予測差分と全行一致。primaryでは190件を救済・58件を悪化、confirmationでは191件を救済・55件を悪化。救済は両splitでGLM-5.3/Flashが中心だった。
- 判断・リスク: これで後段proxyのクラス別混同を調べる行単位資材が揃ったが、基準はfold-fitted 5-reader proxyでV42 exact logitsでもKimi likelihoodでもない。誤り分析はStage 1のproxy診断に限り、LB効果やStage 2採用根拠にはしない。Host142 GPU0/1は実行前後とも未使用（15/174 MiB、0%）。

## V42 Kimiモデル入力のローカル準備（2026-12-20 02:23 JST）

- 公開mirror `andy2709/kimi-k3-int3-t4` の全8 variationが必要なKimi worker構成と確認。p7 version 2をKaggle CLIで取得・展開し、manifest記載の17ファイルすべてを `sha256sum -c` で検証して一致。manifest自体もPython `hashlib.sha256` と `kimi_plan.PART_HASHES[7]` の比較で一致（hash先頭8桁 `903694bc`）。合計展開サイズは23.32 GiB。
- Kaggle CLI共有venvにはPyTorchがないため、ignored artifact内に隔離envを作成（PyTorch 2.13.0+cu130、NumPy 2.5.5、pandas 3.1.2、Triton 3.7.1）。Host142の2 GPUをUUID指定した小規模CUDA演算で認識・演算完了を確認した。これは環境smoke checkであり、Kimi重みのロード・実推論はまだ行っていない。
- Kimi workerの補助ファイルがcacheにないことを確認し、公開Kaggle datasets `siddhantrajhans/name-that-llm-pipeline-code` と `...-weights` を取得。`kimi_prefix.txt`、`kint3_fusion_d9i_top3_kp69.json`、`kprobe_d9_69_c01.npz` は `sha256sum -c` で一致（hash先頭8桁: `5f7d2da7` / `d5d149fe` / `f132c238`）。weights datasetに含まれるLICENSEはApache 2.0。model variation内の `Kimi K3 License` も確認し、ローカル推論は許諾対象、課金API・Model-as-a-Serviceは使わない。NotebookコードはRules 3.6.bの公開コード共有規則を適用する。
- 残りp0〜p6 version 1を順次取得中。最初のtmux起動（02:21）はシェル変数が空展開され、Kaggle CLIが無効なvariation指定で即終了（データ転送なし）。02:25に引用済みスクリプトへ直して再開し、p0の136 GB取得を確認。専用tmux `codex-kimi-parts-20261220`、ログ `artifacts/public-stack-local-validation-v1/inputs/kimi-local/download-model-parts.log`。開始時のディスク空き5.7 TB。進行中の提出ref `60117685` は02:20 JST確認でも `PENDING`。
- 判断・リスク: Kimi K3 LicenseにModel-as-a-Serviceと規模条件があるため、検証は内部のローカル推論に限定し、外部API化・大規模商用提供はしない。全8 variationが揃うまで後段再現・同一入力照合は未達であり、proxy BAをLB効果へ外挿しない。


## Kimi fold probe用OOF logit export（2026-12-20 02:46 JST）

- 既存prompt-grouped評価器`evaluate_v42_v1_glm_kimi_queue_oof.py`へ、foldごとのbase proxy logitとGLM補正後proxy logitを`oof_logits.npz`へ保存する処理を追加。対象はスコア出力のみで、学習・予測計算式は変更していない。
- 隔離LightGBM packagesを使い、Host142 CPU 4 threadsでprimary/confirmation各5 foldsを214.7秒で再実行。5,398行×18クラス、base/refinedともfinite。全行のrefined argmaxが`oof_predictions.parquet`のモデル予測と一致。pooled BAは既存値と同一（primary`.6890976883→.7380014914`; confirmation`.6898434004→.7402237136`）。
- 出力`artifacts/public-stack-local-validation-v1/v1-glm-kimi-queue-proxy-fold-logits/{oof_logits.npz,oof_predictions.parquet,report.json}`。この配列はfold-fitted five-reader proxyであり、V42 exact scoreではない。次はprimary fold 0を使い、実Kimi probeの追加価値を同一held-out prompt上で計る。paired GLM reference cacheがないため、probe-onlyを区別して記録する。


## KProbe artifactのfold安全性監査（2026-12-20 02:50 JST）

- 公開READMEは`kprobe_d9_69_c01.npz`をKimi layer-69のlinear probeと説明するが、重みファイルに含まれるのは`mu/sd/pmean/comps/coef/icpt`で、学習行・prompt fold・OOF provenanceを示すIDやmetadataはない。
- 判断・リスク: 学習labelがheld-out promptを含む可能性を排除できないため、この公開headを使ったtrain BAはprompt-grouped OOF結果として報告しない。ライセンス確認とは別の漏洩リスク。レイヤー表現自体は推論特徴として取得可能だが、OOF評価にはfold内学習の扱いを別途設計する。


## Fold-safe Kimi probeの実行計画（2026-12-20 03:03 JST）

- KProbeのfold provenance不明に対し、公開KProbeをOOF評価へ流用せず、label-free layer-69 statesからfold-trainだけで標準化・18成分PCA・18クラスLR（C=0.1）をfitする短い計画specを作成: `specs/2026-12-20-kimi-fold-safe-probe-spec.md`。公開`plan.update`のqueue制約とprobe weight 0.10を使い、GLM contrastなしのprobe-only proxyとして評価する。
- `scripts/extract_kimi_layer69_train.py`を追加。Kimi readerの既存chunked pathでtrain全行のlayer 69までを一度だけ抽出し、UUID指定の2 GPU peak-memory・tokens/secとID整合を記録する。AST構文確認と`git diff --check`は通過。GPU実行は全model parts取得後に行い、現時点では未起動。
- リスク: feature headは公開KProbeと同じ訓練物ではなく、fold別fitのproxy head。V42 exact stackや本家KProbe再現として扱わない。12/23判断に影響する完了見込みなら範囲を絞る。

## Fold-safe Kimi runnerの準備（2026-12-20 03:07 JST）

- V42 Kimi helper（`kimi_plan.py`, `kimi_reader.py`, `kimi_worker.py`, `stream_author.py`）をignored artifact `artifacts/public-stack-local-validation-v1/inputs/kimi-local/v42-code/`へ保持し、`/tmp`消失に依存しない構成にした。出所はDennis V42 ref `59940647`、Rules 3.6.bのpublic code sharing。
- `scripts/extract_kimi_layer69_train.py` と `scripts/evaluate_kimi_fold_safe_probe_oof.py` を作成。全train rowのlayer-69 extractionを一度に行い、保存hidden stateからprompt-group fold trainのみで18-dim probeをfitする流れ。3 scriptsのAST syntax checkと`git diff --check`は通過。モデル入力p0〜p6はまだ取得中、GPU jobは未起動。

## Kimi p0 download progress（2026-12-20 03:27 JST）

- 専用tmux `codex-kimi-parts-20261220`は稼働中。p0 version 1は117/136 GB（86%）、31–33 MB/s。Host142の空きは5.6 TB。model extraction / hash verificationは未完了で、GPU推論も未起動。

## Kimi p0 transfer completion / extraction pending（2026-12-20 03:57 JST）

- p0 version 1 tar transfer reached 136 GB / 100% after about 71 minutes. `COMPLETE part=0` marker is not present yet; Kaggle CLI extraction is still running. p0 directory uses 238 GB. Host142 disk free is 5.5 TB; dedicated tmux remains alive. No new error after the corrected launch.

## Kimi p0 integrity pass（2026-12-20 04:46 JST）

- p0 version 1 manifestとpinned `kimi_plan.PART_HASHES[0]`の比較は一致（hash先頭8桁 `6ce61fcd`）。manifest記載の全29ファイルを`sha256sum -c`で照合して一致。p0は検証済み。p1 version 1の取得はtmux内で継続中。

## Kimi p1 download progress（2026-12-20 04:57 JST）

- p1 version 1は82.3/141 GB（58%）、約36 MB/s。p0 integrity pass済み、p1 downloadは専用tmuxで継続、Host142 disk free 5.5 TB。新しいエラーなし。

## Kimi p1 download progress（2026-12-20 05:27 JST）

- p1 version 1は133/141 GB（95%）、約36–37 MB/s。p2開始・p1展開完了マーカーは未確認。Host142 disk free 5.4 TB、専用tmux稼働中。

## Kimi p1 transfer completion / extraction pending（2026-12-20 05:57 JST）

- p1 version 1 tar transfer reached 141 GB / 100%. `COMPLETE part=1` marker and p2 start are not visible yet; CLI extraction is still running. p1 directory uses 261 GB; Host142 disk free 5.3 TB. Dedicated tmux remains alive.

## Kimi p1 extraction complete / p2 downloading（2026-12-20 06:27 JST）

- p1 version 1 has advanced to the p2 stage; p2 is 39.1/141 GB（28%）. p1 directory size is 156 GB and its hash validation is starting. Host142 disk free 5.4 TB; dedicated tmux is alive.

## Kimi p1 integrity pass / p2 download progress（2026-12-20 06:50 JST）

- p1 manifest comparison: 一致（hash prefix `c440cb60`）；`sha256sum -c`で28 files: 一致。p0/p1/p7と3 support artifactsは検証済み。p2 version 1は80.5/141 GB（57%）、専用tmux稼働、Host142 disk free 5.3 TB。
- 06:50 JST rate guardはbwrap外の通常実行で成功（5h 95%、weekly 77%）。次の提出確認は30分後。

## Kimi p2 download progress（2026-12-20 06:58 JST）

- 30分間隔pollでp2 version 1は94.6/141 GB（67%）。専用tmux稼働、Host142 disk free 5.3 TB。READMEの進捗表示を更新。

## Kimi verifier coverage review（2026-12-20 07:07 JST）

- Saved `kimi_plan.verify_inputs` validates each manifest digest, required config/tokenizer digests and shard byte sizes, but does not hash every safetensors shard. Each complete model part will therefore receive an independent `sha256sum -c` before GPU inference.

## Kimi p2 download progress（2026-12-20 07:28 JST）

- 30分間隔pollでp2 version 1は137/141 GB（97%）。Transfer logには完了markerがまだなく、専用tmuxはalive。Host142 disk free 5.2 TB。p2の全shard hashは取得完了後に照合する。

## Qwen3-4B Claude class-LM pilot: reference gate failure（2026-12-20 08:08 JST）

- `yurimizuki99/ntl-claude-classlm-4b` v1 (CC0) と `qwen-lm/qwen-3/transformers/4b-base/1` をignored artifactsに取得。Adapterは`sha256sum -c <一時checksum file>`で一致（hash prefix `66de54ca`）。Qwenの3 safetensors shard headerとindex coverageも一致。Transformers 4.57.1/safetensors 0.6.2をignored local package overlayに置き、共有venvは変更していない。
- Host142 GPU0 (RTX A4000, UUID `GPU-135ac6e4-8006-058e-ae74-0bb708d0f143`)は起動前に空き15,960 MiB、compute processなし、Host `MemAvailable` 219,076,160 kBを確認。5h rate guard 93%、weekly 99%。`CUDA_DEVICE_ORDER=PCI_BUS_ID`とGPU UUIDで限定した。
- Tokenizer gateでは5 class-prefix IDsと8 reference passage token IDsが一致。LoRA 252 moduleをscale 2.0でmerge後、reference 8行はargmax 8/8一致したが、最大確率差`.063936`が`tol_p=.05`を超過。標準化feature差の最大値は`.516816`。原因未確定（feature再構成または数値経路の差を含む）。64-row throughput screenに進まず、runtime/peak VRAMは未測定。終了後GPU0使用量15 MiB、pilot process/tmuxなし。
- **(b) 試さない** — reference compatibility gate不通過のため、full-train特徴抽出・OOF・private preview・提出へ進めない。Adapter training corpusは未記載というprovenance riskも残る。Gatewood labはこのclass-LM候補OOFとblend式を公開していないため、weight 0.2は独立adaptationとしてのみ扱う。

## Kimi p2 transfer completion check（2026-12-20）

- 定刻30分pollでp2 v1の転送表示100%と`manifest.json`の存在を確認。ログに`COMPLETE part=2`はなく、展開・integrity検証は未完了。全shard hash照合・次part開始は未確認。Host142 GPUは使わず、既存download tmuxは継続中。

## Kimi p2 integrity pass（2026-12-20 08:48 JST）

- p2 v1 manifestと`kimi_plan.PART_HASHES[2]`は一致（hash prefix `d4eb9e3b`）。`sha256sum -c <temporary checksum file>`でmanifest記載の28ファイルを照合し、一致。次part p3 v1のdownload開始は08:06:47 JSTに確認済み、08:28 JST pollで27%。GPU抽出は未開始。

## Kimi p3 download progress（2026-12-20 08:58 JST）

- 定刻pollでp3 v1は68%（前回08:28は27%）。専用tmux alive、完了markerなし。p0/p1/p2/p7と3 support artifactはhash照合済み、p4〜p6は未確認。GPU抽出は未開始。

## Kimi p3 download progress（2026-12-20 09:04 JST）

- 既存download logを読み、p3 v1は107/141 GB（76%、経過58分）を確認。専用tmuxはalive、GPU抽出は未開始。p0/p1/p2/p7と3 support artifactはhash照合済み、p4〜p6は未確認。次の軽い状態確認は30分間隔に戻す。

## Kimi train token coverage gate（2026-12-20 09:14 JST）

- CPUだけで、検証済みp0 v1の`tiktoken.model`を使いofficial train 2,699行をtokenizeした。最短は44 tokens、`<=16` tokensは0行。したがってextractorが短文をskipする条件によるtrain ID欠落はなく、OOF evaluatorのexact train coverage checkと整合する。GPUは使っていない。

## Kimi fold preflight（2026-12-20 09:17 JST）

- CPUで既存primary / confirmation splitを`data/train.csv`へID・prompt順で照合。各splitは2,699行を5 foldに分け、foldごとのtrain側に18 labelすべてがあり、prompt leakageは0。OOF評価器のfold/label前提を満たすことを確認した。GPUは使っていない。

## Kimi p3 transfer 100% / extraction pending（2026-12-20 09:34 JST）

- 30分pollで既存tmux `codex-kimi-parts-20261220`はalive、p3 v1 transferは100%。logに`COMPLETE part=3`がまだなく、CLI extractionは未確定。p4〜p6は未取得確認、GPU抽出は未開始。完了markerを待つ。

## Kimi p3 resumed after chunked transfer interruption（2026-12-20 10:04 JST）

- Scheduled lightweight check found the existing `codex-kimi-parts-20261220` tmux alive. The p3 v1 transfer log reported `ChunkedEncodingError` / incomplete HTTP read and resumed from the recorded byte offset; its latest visible progress was 14.3/141 GB (10%). No `COMPLETE part=3` marker was present. This is a resumed transfer, not extraction or integrity completion.
- No GPU work was started. Existing verified parts remain p0/p1/p2/p7 plus the three support artifacts; p4–p6 are still unconfirmed. After transfer completion, verify the pinned manifest and all shard files with `sha256sum -c` before any inference.

## Kimi layer-69 runner interface preflight（2026-12-20 10:24 JST）

- Read the pinned local V42 `kimi_reader.run_groups` / `kimi_worker.restore` source used by implementation commit `7561295`. With `final=False`, `run_groups` returns one `pooled` mapping per balanced device group; `restore` consumes those groups in split order, checks each layer-69 vector has width 7,168, and restores original row order. This matches the committed extractor call and output expectation by source inspection only; no inference has run.
- GPU launch still requires all model parts and full shard checksum verification, then immediate Host142 process/UUID/VRAM/RAM gates.

## Kimi p3 transfer progress（2026-12-20 10:34 JST）

- Scheduled single-command poll found `codex-kimi-parts-20261220` alive. The resumed p3 v1 transfer reached 67.7/141 GB (48%); no `COMPLETE part=3` marker was present. p4–p6 remain unconfirmed. No GPU work started; all-part manifest and full shard checksum checks remain required.

## Host142 runtime setup and Kimi p3 integrity（2026-12-20 11:46 JST）

- Re-read the approved main spec’s 12/19 approach 5, delegation boundary, and Host142 GPU rules, plus `2026-12-19-public-stack-local-validation-spec.md`. The existing local `kimi-runtime-env` (Python 3.12.3, PyTorch 2.13.0+cu130) imports `kimi_plan`, `kimi_reader`, `kimi_worker`, and `stream_author`; two CUDA devices are visible. `transformers` is absent but is not imported by the committed layer-69 extraction path. No model inference was started. Host142’s initial local diagnostic showed both cards near idle and `MemAvailable` above 16 GiB; the full per-GPU process/UUID/resource gate must be repeated immediately before launch.
- p3 v1 reached its completion marker at 09:56 JST. Its manifest matched the pinned `kimi_plan.PART_HASHES[3]` (prefix `ee950e2a`); all 28 manifest files passed `sha256sum -c --status`.
- At the 11:34 JST scheduled poll, p4 v1 showed 141/141 GB (100%), but `COMPLETE part=4` and p5 start were not yet visible. p5–p6 remain pending. Continue the existing transfer, verify each complete part before extraction, and do not start GPU work until all required parts pass.
- A duplicated p3 checksum was caught; the second self-started check was stopped, and one tracked recheck completed with all files matching. This caused extra disk reads but did not touch the download job.

## Kimi tokenizer setup and p4 extraction state（2026-12-20 12:09 JST）

- Loader imports alone did not exercise `Tok`. Its first initialization failed because neither `tiktoken` nor the `regex` fallback was installed in the dedicated ignored venv. Installed public OSS `regex` 2026.12.19 into that venv only; `Tok.kind=python` then tokenized all 2,699 official train passages. Maximum observed length is 386 tokens. Prepared `/tmp/kimi-layer69-maxlen-pilot.csv` with the two longest rows (386 and 361 tokens) for the one-time two-GPU resource pilot. No GPU inference ran.
- At the 12:04 JST poll p4 v1 remained at 141/141 GB with no completion marker. A 12:05 local diagnostic found the same Kaggle CLI process alive (about 2h10 elapsed, 24.5% CPU) with the tar, manifest, and first shard present; extraction appears to continue. No process was stopped. p5–p6 remain unconfirmed.
- Next: wait for p4 completion, verify its pinned manifest and all files with `sha256sum -c`, then follow the existing p5/p6 transfer. Do not launch pilot/full extraction until all parts pass; repeat full Host142 GPU process/UUID/VRAM/RAM gate immediately before the two-GPU pilot.

## Parquet and visible-output comparison preflight（2026-12-20 12:20 JST）

- The committed OOF evaluator reads primary/confirmation fold parquet and writes OOF predictions as parquet, so installed `pyarrow` 26.0.1 into the dedicated ignored venv. Both fold parquet files load successfully with 2,699 rows.
- Read-only Kaggle CLI download of Alex Chilton’s public Notebook v16 output found `variant-proof.json` marked `visible_preview=true`, `rows=3`, and a 3-row `submission.parquet` with `id`/`model` columns. Its IDs exactly match the local official `test.csv` preview. The public output is a format smoke only; it does not provide full-stack test logits or hidden-scoring/runtime evidence.
- Predeclared Stage1 metric comparison: for each registered primary and confirmation prompt fold, compare the same fold’s five-reader/V1-GLM proxy baseline with the fold-train-only Kimi layer-69 logistic probe and the V42 Kimi update; report per-fold and pooled balanced accuracy plus rescued/regressed counts. This is a fold-safe proxy, not exact V42 scoring. The three-row public test preview is only an ID/schema comparator and will not be included in train BA. No model inference has started.

## Host142 RAM gate preflight（2026-12-20 12:30 JST）

- cgroup v2 is mounted. The Kimi tmux scope has `memory.max=max` and no `memory.high`; its shared `/user.slice` ancestor has a hard `memory.max` of 212,831,432,704 bytes with 159,821,365,248 bytes current (about 49.5 GiB headroom). Host `MemAvailable` is 218,939,896 kB, above the required 16 GiB.
- There is no per-run cgroup cap. At launch, recheck the user-slice headroom and monitor our process RSS, ancestor `memory.current`, and host `MemAvailable` during the two-GPU pilot; do not start if current conditions are materially lower. No GPU job was started by this check.

## Kimi p4 completion and integrity check（2026-12-20 12:34 JST）

- The scheduled single-command poll found p4 v1 at 141/141 GB with its `COMPLETE part=4` marker; the existing transfer then started p5. p5 was 37.8/141 GB (27%) at this check. p6 remains unconfirmed; the transfer was left running.
- Started one pinned-manifest and `sha256sum -c --status` verification for p4. At 12:43 JST the same checksum process remained active and had read about 71.6 GB; do not duplicate it. The verification result is pending. No GPU inference started.
- Next scheduled transfer poll: 13:04 JST. After the p4 check finishes, record its result and then verify p5/p6 only after their own completion markers. GPU launch still requires all required parts to pass integrity checks.

## Kimi p4 integrity result（2026-12-20 12:56 JST）

- The single existing p4 check completed: pinned manifest 一致; `sha256sum -c --status` 一致; all 28 files passed. Hash prefix8: `e4b38e48`. No checksum was started twice.
- p5 remains at its last scheduled observation, 37.8/141 GB (27%) at 12:34 JST; p6 is unconfirmed. Keep the transfer running and use the scheduled 13:04 JST single-command poll. No GPU inference started.

## Kimi p5 transfer progress（2026-12-20 13:04 JST）

- The scheduled single-command tmux poll found the existing transfer alive. p5 v1 reached 91.4/141 GB (65%); no completion marker or p6 start is visible yet. No job was stopped or restarted.
- p4 remains verified: pinned manifest and all 28 files passed `sha256sum -c --status` (prefix8 `e4b38e48`). No GPU inference started. Next transfer poll is due 13:34 JST; verify p5 and p6 only after their completion markers.

## Kimi p5 downloaded bytes（2026-12-20 13:34 JST）

- The scheduled single-command poll showed p5 v1 at 141/141 GB (100%), but no `COMPLETE part=5` marker or p6 start line was yet visible. Treat p5 as unconfirmed and leave the transfer running; do not start its checksum until the completion marker appears.
- p4 remains verified and GPU inference has not started. Next transfer poll: 14:04 JST.

## Kimi p5 integrity and p6 progress（2026-12-20 15:04 JST）

- p5 v1 passed its pinned manifest digest and file-size checks; all 28 entries passed `sha256sum -c --status`. Hash prefix8: `56a2830f`.
- The scheduled single-command poll found p6 v1 at 108/141 GB (76%) with no completion marker yet. Leave transfer running; verify p6 only after its marker. No GPU inference started.

## Kimi p6 downloaded bytes（2026-12-20 15:34 JST）

- The scheduled single-command poll showed p6 v1 at 141/141 GB (100%), but no `COMPLETE part=6` marker yet. Keep the existing transfer running; do not checksum it until completion is explicit.
- p5 remains verified (all 28 files, `sha256sum -c --status`, prefix8 `56a2830f`). GPU inference has not started. Next transfer poll: 16:04 JST.

## Host142 two-row pilot and shared-RAM gate（2026-12-20 16:31 JST）

- p6 reached `COMPLETE` in the persistent transfer log at 15:58:39 JST. Its pinned manifest matched and all 28 files passed `sha256sum -c --status` (prefix8 `deb07444`). All p0–p7 parts and the three support artifacts now pass their pinned checks.
- Rate guard passed at 16:24 JST: 5h remaining 89%, weekly remaining 95%. The immediate Host142 gate found GPU0 A4000 and GPU1 RTX PRO 4500 idle (VRAM free 15,960 / 31,927 MiB), `MemAvailable` 219,238,108 kB, and shared `user.slice` memory 182,902,792,192 / 212,831,432,704 bytes.
- Started the approved two-row pilot in an agent-owned tmux session, pinning both GPU UUIDs and teeing to the persistent artifact log. It prepared 2 rows / 749 token positions (split 387/362) and reached layer 0. `kimi_worker` caught an `AssertionError` in the compiled dequantizer and followed its built-in plain-PyTorch fallback; this message was not itself fatal.
- During the pilot, shared cgroup usage rose to 208,592,465,920 / 212,831,432,704 bytes (about 4 GiB headroom), below the conservative 16 GiB shared headroom reserve. Host `MemAvailable` remained above 200 GiB and GPU use was about 2.9 / 3.1 GiB; cgroup OOM counters were zero. Stopped only this pilot with Ctrl-C because the shared cgroup reserve was breached. The tmux session and process disappeared, GPUs returned to 15 / 174 MiB use, and no output NPZ was created. The wrapper was removed; the tee log remains. Ctrl-C prevented an explicit `EXIT=` line.
- Risk and decision: shared hard cgroup cap could constrain unrelated user processes despite ample host-wide free RAM, so do not retry while `user.slice` headroom is below 16 GiB. Pilot speed and BA remain unmeasured; retry the same two-row pilot after headroom recovers, then recheck rate/GPU/RAM immediately before the full extraction.

## Host142 Kimi layer69 pilot completed（2026-12-20 18:14 JST）

- The first attempt above was stopped conservatively when shared `user.slice` headroom reached about 4 GiB, despite host `MemAvailable` above 200 GiB and zero OOM events. After verifying no process had the Kimi files open, `POSIX_FADV_DONTNEED` was used only as a page-cache eviction hint; the source files were not modified. This released shared memory and the same 2-row pilot was retried once.
- The retry used Host142 GPU0 A4000 and GPU1 RTX PRO 4500 Blackwell with both UUIDs pinned, `CUDA_DEVICE_ORDER=PCI_BUS_ID`, and a persistent tee log. It completed normally (`EXIT=0`) at 18:12 JST. Exact-tokenizer input was 2 rows / 749 positions (387/362 split); output was finite hidden states of shape `(2, 7168)` for layer 69. Elapsed time was 5,628.9 seconds, or 0.13 token/s. Peak allocated/reserved memory was 2,606/2,656 MiB on GPU0 and 2,582/2,634 MiB on GPU1. The compiled-dequantizer `AssertionError` was caught and the built-in plain-PyTorch fallback ran successfully.
- At completion the agent-created tmux session and extraction process were gone, GPU use returned to 15/174 MiB, and `oom`/`oom_kill` remained zero. During the run shared cgroup `memory.current` reached its cap and `max` events increased, but `memory.stat` showed the growth was predominantly reclaimable file cache; host `MemAvailable` stayed above 200 GiB. This is evidence for allowing clean-cache reclaim when the host RAM and OOM gates remain healthy, not a reason to ignore the host safety gates.
- The exact tokenizer counted 399,732 usable token positions across all 2,699 train rows. A simple extrapolation from the 749-position pilot is about 835 hours; the estimate is intentionally labeled rough because model-weight loading and batching may not scale linearly. No full-train Kimi extraction was started. The measured pilot validates loader compatibility and GPU memory use but does not produce a fold-safe BA.
- Existing prompt-grouped OOF reports remain the available local downstream screen: the five-reader proxy baseline averages BA `.68948` across primary and confirmation folds; V1 GLM with simulated Kimi priority/reservation averages `.73915`. The reports explicitly exclude exact Dennis v42 base logits and actual Kimi likelihoods. The public v42 version 16 output is still only a three-row visible preview, so exact stack-output agreement and the Stage1 pass condition remain unverified.
- Decision and risk: use the existing fold-safe caches for continued downstream analysis and do not spend Host142 GPU time on the infeasible full Kimi extraction. Report Stage1 as partial (proxy OOF and loader pilot only), not as an exact v42 reproduction. Public version tracking remains primary; re-evaluate the 12/23 Stage2 switch against whether a public version above `.746` has appeared.

## Host142 32-prompt runtime pilot started（2026-12-20 18:45 JST）

- After the two-row layer-69 pilot showed very low throughput but could not separate fixed model/read cost from token scaling, started one 32-row runtime-only sample with one row from each of 32 distinct `prompt_id` groups, stratified by prompt-group median text length. Input: `/tmp/ntl-kimi-runtime-32-prompts-20261220.csv`, 5,633 tokenizer positions (balanced 2,818/2,815). This is a timing sample only; it is not OOF and cannot establish BA.
- Host142 GPUs were idle at launch: GPU0 A4000 UUID `GPU-135ac6e4-8006-058e-ae74-0bb708d0f143`, GPU1 RTX PRO 4500 UUID `GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`; `CUDA_DEVICE_ORDER=PCI_BUS_ID` and UUID visibility were fixed. Host `MemAvailable` was 221,478,864 kB. The shared `user.slice` had only about 2.5 GiB free before a page-cache eviction hint; no process had the Kimi input directory open. The hint changed no file contents and restored about 132 GiB of cgroup headroom (80.7/212.8 GB current).
- Agent-owned tmux `codex-kimi-32pilot-20261220` started with a persistent log at `artifacts/public-stack-local-validation-v1/logs/kimi-layer69-32group-runtime-20261220.log`; output target is `artifacts/public-stack-local-validation-v1/kimi-local/kimi-layer69-32group-runtime-20261220.npz`. At 18:50 JST it had passed layer 0; GPU use was about 6.1/6.4 GiB, host `MemAvailable` 217.8 GiB, and cgroup OOM counters remained zero. Completion time, actual speed, and output validation are pending. Leave the run in place and check at the next 30-minute interval.
- 30-minute check at 19:15 JST: passed layer 20; the process was alive at about 117% CPU and 3.6 GiB RSS. GPUs remained around 6.1/6.4 GiB and host `MemAvailable` was 217.6 GiB. `user.slice` reached 212.6/212.8 GB, but `memory.stat` showed about 199.2 GB inactive file cache and 7.4 GB anonymous memory; `oom`, `oom_kill`, and `high` remained zero. Continue under the existing host-RAM and OOM gates; the cgroup growth is currently reclaimable cache rather than a matching rise in process RSS.
- 60-minute check at 19:45 JST: passed layer 40. Process remained active at about 117% CPU and 3.5 GiB RSS; GPU use stayed around 6.1/6.4 GiB. Host `MemAvailable` was 217.6 GiB. Shared cgroup was 211.7/212.8 GB, including 198.8 GB inactive file cache and 7.6 GB anonymous memory; OOM/high counters remained zero. Continue.
- 90-minute check at 20:16 JST: passed layer 60. Process remained active at about 119% CPU and 3.6 GiB RSS; GPU use was around 6.1/6.4 GiB. Host `MemAvailable` was 217.3 GiB. Shared cgroup was 212.5/212.8 GB, including 198.2 GB inactive file cache and 7.7 GB anonymous memory; `high`, `oom`, and `oom_kill` remained zero. Rate guard passed at 20:16 JST (5h 93%, weekly 93%).

## Host142 32-prompt runtime pilot complete（2026-12-20 20:56 JST）

- The process wrote its output at 20:21:18 JST; start was recorded at 18:45 JST (about 96 minutes wall time). `run_groups` itself measured 5,641.9 seconds for 32 distinct prompt groups / 5,633 positions, or 1.00 position/s. Output validation passed: 32 IDs in sampled order, 32 groups, shape `(32, 7168)`, finite layer-69 states; `sequence_lengths` matched the 32-row sample and summed to 5,633. The output is 424,939 bytes. It is a runtime sample only, not BA/OOF.
- Peak allocated/reserved GPU memory was 5,870/5,978 MiB on Host142 GPU0 A4000 and 5,968/6,058 MiB on GPU1 RTX PRO 4500. At 20:54 JST the extraction process was gone, both GPUs were back to 15/174 MiB used, host `MemAvailable` was 221.5 GiB, and OOM/high counters were zero. The agent-created tmux session had ended with the job; output and persistent Python log were present.
- Updating the prior two-row extrapolation: exact tokenizer coverage is 399,732 positions for all 2,699 train rows. Linear scaling from this longer sample gives about 111 hours for one full layer-69 extraction, before setup/serialization and any non-linear batch effects. This is still a runtime estimate, not a full-train run or OOF result. Risk/decision: no all-train Kimi extraction is started because the measured projection is ~111 hours and would not supply an exact V42 base-logit comparison; retain Stage1 as partial proxy validation and use public OOF caches for the downstream BA screen. The prior ~850-hour figure was a two-row rough estimate and is superseded by this measurement.
- Rate guard passed at 20:56 JST: 5h remaining 92%, weekly remaining 93%.

## ATLAS pair-score loader pilot（2026-12-20 21:20–21:43 JST）

- Purpose: verify that the exact public Cross-Family ATLAS pair scorer can run with local assets before attempting any fold-level score comparison. This is a loader/runtime compatibility pilot only, not BA or OOF evidence.
- Inputs: two train rows from distinct `prompt_id`s; public `harshitakumari256/ntl-atlas-bundle` v1 (`CC BY-SA 4.0`, 518,827,851 bytes) and the already cached Qwen3-4B-Base. Use the bundle's `atlas_core.py` and `atlas_trainable.safetensors` without modifying model code or weights.
- Method: on one UUID-pinned Host142 GPU, call `atlas_core.py infer` with `texts_per_batch=1`; verify both IDs, `S`/`LL` shapes `(2, 18)`, finite values, and output creation; record wall time and peak allocated/reserved VRAM. Do not interpret comparisons against the bundle's OOF archive as equality, because the archive is fold-trained while this pilot loads the released full-train adapter.
- If the gate passes, the next OOF method will fit ATLAS pair calibration only on training prompts in each primary/confirmation fold and score held-out prompts using the exact paired likelihoods. The base/refined/post arrays remain the existing proxy, so any BA delta will be labeled proxy and will not establish exact Dennis v42 reproduction or predict LB.
- Before starting, Kimi model files had no open process descriptors. A `POSIX_FADV_DONTNEED` hint on those files alone reduced shared `user.slice` memory from about 210.9 GB to 49.9 GB; it changed no file contents. Host `MemAvailable` remained above 221 GiB and cgroup OOM/high counters were zero.
- First invocation stopped before model loading (`EXIT=1`): the existing Kimi runtime venv lacks `safetensors`. No GPU memory was allocated. The retry used the already-present `claude-runtime-packages` directory as a read-only `PYTHONPATH` overlay (`safetensors 0.6.2`); no network install or venv change.
- The two-row retry completed (`EXIT=0`) in 55.25 s for two medium-length rows from distinct prompts. Output rows were `[0,1]`, `S`/`LL` shape `(2,18)`, all finite; GPU1 returned to 174 MiB used and Host142 `MemAvailable` stayed above 221 GiB. The CLI did not capture peak GPU counters.
- An instrumented wrapper found the longest train passage is 382 tokens (the configured cap is 384). It scored all 18 labels in 2.30 s, with finite `(1,18)` `S`/`LL`; peak allocated/reserved VRAM was 8,713/9,882 MiB on Host142 GPU1. After completion GPU1 returned to 174 MiB used; host `MemAvailable` was 221.4 GiB and `user.slice` was 22.6/212.8 GB. This is loader/runtime evidence only, not OOF/BA.
- The ATLAS training archive `oof_all.parquet` is 2,699×38 with per-label `LL` scores but no fold-ID column. It claims 5-fold prompt-grouped OOF; until its fold assignment is recovered, fitting a fold-safe pair calibrator against this archive could leak outer-fold prompts. Do not report a Cross-Family BA delta until the assignment is verified or label the analysis as a secondary proxy. The exact V42 base/refined/post inputs are also still unavailable, so Stage1 remains incomplete.

## ATLAS archived OOF score check（2026-12-20 21:46 JST）

- Read Kaggle dataset metadata for `harshitakumari256/ntl-atlas-bundle` v1: CC BY-SA 4.0; its description states that `oof_all.parquet` contains prompt-grouped 5-fold OOF scores for all 2,699 official train passages and reports BA `0.427`. Its published Qwen3-4B inference notebook is preview-only and does not expose the training fold IDs.
- CPU check with the existing project venv: matched all 2,699 unique archive IDs to official `data/train.csv`; all `y` values matched the configured label order and no score row was missing. Recomputed BA from `LL_*` argmax was `0.4270892369` (accuracy `0.4271952575`), exactly matching the archive config's `oof_balanced_accuracy`; `S_*` argmax BA was `0.3748794432`.
- This verifies the archive's reported pooled OOF score and gives a measured component baseline. It does not independently verify the original prompt-fold assignment or evaluate the downstream pair calibrator. Since the fold IDs are absent, no outer-fold pair-calibration delta is reported; using arbitrary outer folds over these already-folded features could leak prompts through the ATLAS adapter training. The exact Dennis v42 base/refined inputs remain unavailable, so Stage1 is still partial rather than a full v42 reproduction.
- Source: [Kaggle ATLAS bundle](https://www.kaggle.com/datasets/harshitakumari256/ntl-atlas-bundle) v1 and [Qwen3-4B inference notebook](https://www.kaggle.com/code/harshitakumari256/ntl-atlas-qwen3-4b-peft-inference). No notebook training or submission was started.

## V42 exact Kimi full-pass pilot started（2026-12-20 22:31 JST）

- Search found [`teddybrown414/kimi-k3-likelihood-name-that-llm`](https://www.kaggle.com/datasets/teddybrown414/kimi-k3-likelihood-name-that-llm) v1, CC BY 4.0, with 1,934/2,699 rows. Its archived prefix is an empty user turn, while V42 `kimi_prefix.txt` contains the fixed 150-word writing instruction; it also uses Unsloth UD-Q1_0 rather than V42 INT3 weights and caps passages at 192 instead of 512 tokens. Do not substitute these scores for V42 Kimi intermediates; retain the download only as a comparison artifact.
- The V42 code and probe inputs were verified with `kimi_plan.verify_inputs` against all eight pinned model parts and the support files. Host142 gate immediately before start: GPUs 0/1 idle (15/174 MiB used), `MemAvailable` 221 GiB, shared `user.slice` 24.4/212.8 GB, `oom=0`, `oom_kill=0`. UUIDs pinned: `GPU-135ac6e4-8006-058e-ae74-0bb708d0f143` (A4000) and `GPU-8a059266-7ede-0427-ff30-08ba7a9b5224` (RTX PRO 4500).
- A deterministic 24-row/24-prompt fixture from official train was prepared to force the real V42 Kimi “probe and contrast” path, with 3,826 tokenizer positions. The source runner is `inputs/kimi-local/v42-code/kimi_worker.py`; the test invocation uses synthetic score margins only for timing and shape validation, not for BA. First wrapper attempt exited before model use because `reset_peak_memory_stats` received an integer device; a one-line `torch.device` fix passed a no-weight CUDA reset check.
- At 22:31:29 JST the corrected agent-owned tmux session `codex-v42-kimi-fullpilot-20261220` was live with Python PID 1911349. Persistent log: `artifacts/public-stack-local-validation-v1/logs/kimi-v42-fullpass-24group-pilot-20261220.log`; expected output: `artifacts/public-stack-local-validation-v1/kimi-local/kimi-v42-fullpass-24group-pilot-20261220.npz`. First log lines confirmed `Kimi probe and contrast, 24 rows, 3826 positions`; completion time, peak memory, and output validity are pending. Next check is at the 30-minute interval. Do not restart while this session or its Python process is live.
- CPU-only queue sizing with the existing proxy OOF logits and V42 tokenizer/candidate code estimates 717 selected rows per split: primary 96,423 token positions / 208 possible contrast rows, confirmation 96,090 / 207. Both fit under the 104,000-position budget in one pass. This is only a proxy-derived runtime plan (the GLM reference was set finite for sizing); it does not establish exact V42 row selection or BA.
- At 22:52 JST, the same tmux session and Python PID 1911349 were still live; the fallback had advanced through layer 10. Reading the runner's formatter confirms that layer 10 itself took 80.4 s and the trailing `t 752s` is cumulative inference time, not the layer duration. The pinned reader asserts a 93-layer model. Current GPU allocations were 6,021/5,752 MiB, `MemAvailable` was about 207 GiB, and cgroup `oom`/`oom_kill` remained zero. No output or final timing was available yet; the run was left untouched.
- At 23:24 JST, tmux and PID 1911349 remained live and the log had advanced through layer 30 (`t 2379s` cumulative inference time). The pilot was still incomplete and no NPZ output was present in the log. Current GPU use was 6,023/5,754 MiB at 38%/6% utilization; `MemAvailable` was about 207 GiB and cgroup `oom`/`oom_kill` remained zero. The run was left untouched.
- At 23:54 JST, the same session and PID remained live and had advanced through layer 60 (`t 4906s` cumulative inference time), with no completion/output line yet. GPU use was 6,023/5,754 MiB at 35%/51% utilization; `MemAvailable` was about 207 GiB and cgroup `oom`/`oom_kill` remained zero. The run was left untouched.
- At 00:25 JST on 12/21, the same session and PID remained live and had advanced through layer 80 (`t 6655s` cumulative inference time). It had not emitted its completion/output line. GPU use was 6,023/5,754 MiB, `MemAvailable` about 207 GiB, and cgroup `oom`/`oom_kill` remained zero. The run was left untouched.
- The 24-prompt full-pass pilot completed normally at about 00:40 JST on 12/21 (`EXIT=0`), with 3,826 tokenizer positions. Elapsed inference time was 7,771.2 s (about 2 h 9 min; 0.0031 rows/s). Output `kimi-v42-fullpass-24group-pilot-20261220.npz` is 5.0 KiB and contains probe/shift arrays of shape `(24,18)`; peak allocated/reserved memory was 5,694/5,798 MiB on GPU0 and 5,202/5,618 MiB on GPU1. The prepared validator passed the 24 deterministic IDs/prompts, label order, shape and finiteness checks; it explicitly reported BA as unmeasured because the runner used synthetic input margins. At 00:44 JST the agent-owned tmux session and PID were gone, GPU use was 15/174 MiB, host `MemAvailable` was about 221 GiB, and no restart was needed. This validates the full layer path and resource footprint only; it does not satisfy exact V42 reproduction or prompt-grouped BA.
- Coarse token-linear extrapolation from 3,826 positions to the existing 96,423-position primary queue is about 54 hours for one split (and about 108 hours for two splits); this is only a planning estimate, not a measured full-queue runtime. The 24-row timing pass therefore does not support a prompt-grouped full Kimi evaluation by the 12/23 decision point.
- Read `pb_train_chatc.parquet` with the existing Kimi runtime venv: 2,699 rows, all feature columns non-null, keyed by `id`; the accompanying public dataset README states Apache-2.0. It provides `glm53:lp_mean` and `glm53:lp_tail32`, but `kimi_plan.reference_stats` requires both the all-token mean and mean from token index 16 onward. `pbfeat.py` defines `lp_tail32` as the last 32 tokens, so the cache cannot supply the exact V42 reference pair. Do not substitute it as exact input; it remains suitable only for a separately labeled approximation.
- Prepared and ran the ignored artifact helper `artifacts/public-stack-local-validation-v1/scripts/verify_kimi_v42_fullpass_pilot.py`. It checks the deterministic 24 train IDs/prompts, pinned label order, array shapes and finite values; it passed and explicitly reported BA as unmeasured because the pilot uses synthetic score margins.
- Read the pinned worker's token-budget path: `prepare_pass` caps each two-GPU pass at 104,000 positions, balances passage batches across devices, and rejects a split above 52,000 positions per device. The current proxy queue estimates (96,423 / 96,090 total positions) fit that shape gate. The worker streams all 93 layers with 16-expert chunks; full-queue runtime and peak memory remain unmeasured. The token-linear planning extrapolation above is not a full-queue measurement.
- Read the fold evaluator and worker input contracts: `oof_logits.npz` has split/fold/ID/gold/label plus fold-fitted `base` and `refined` arrays, but it does not include the `(n,2)` GLM `reference` required by `kimi_worker.compute` for the paired contrast. The worker's contrast transform consumes those GLM pair statistics. Therefore this existing proxy artifact alone cannot produce exact Kimi contrast inputs; the current zero reference is only a synthetic timing fixture.
- At 00:42 JST on 12/21, identified the cached public v1 `pb_train_chatc.parquet`; its Dataset README says it contains per-passage likelihood statistics keyed by `id`, and the Parquet footer includes `glm53:lp_mean`, `glm53:lp_tail32`, and `id`. This is a possible partial reference source, but it is not yet verified as exact: V42's Kimi fusion asks for `glm53q3` `chatc_mean` / `chatc_tail_mean` (tail from token 16), while PB115 `lp_tail32` is the last 32 tokens. Exact prefix/model mapping, row coverage and the required tail statistic still need verification. It has not been substituted into the pilot.

## Dennis公開Notebook v43 outputの確認（2026-12-20 22:01 JST）

- Read the current public session for [`dennis6886/name-that-llm-glm-review-and-sibling-odds`](https://www.kaggle.com/code/dennis6886/name-that-llm-glm-review-and-sibling-odds), version 43. API status is `COMPLETE`; read-only CLI output retrieval stored proof, parquet, and log under the ignored `.cache/public-notebooks/dennis-v42-20261216/output-v43/`.
- The proof says `visible_preview=true`, `rows=3`; `submission.parquet` is 3 rows with `id,model`, and the log says `Exact public format preview: True` / `Public example only`. This is the preview path, not a full scoring run or version-specific scored result.
- Decision: latest public output still supplies no exact V42 base/refined train intermediates or attributable scoring ref. The Stage1 exact-output agreement gate remains unmet; do not infer full-path runtime or Public score from `COMPLETE`.

## Stage1 環境再開確認（2026-12-21 02:05 JST）

- Re-read the approved main spec's 12/19 approach 5 and the 12/19 local-validation spec. The existing Host142 setup already contains the postprocessing evaluator, pinned public OOF caches, prompt-grouped fold files, saved proxy reports, and the dedicated Kimi runtime environment; no duplicate environment or GPU run was created.
- The `strong-stack-oof-v2` cache has only aggregate final `lp`, `y`, `folds`, `ids`, and `labels`; it cannot expose Dennis v42's reader-level/intermediate scores or isolate its postprocessing. Existing primary/confirmation proxy reports remain usable but are explicitly not exact v42 reproduction. The exact-output agreement gate and BA for the exact v42 stack remain unmet.
- One focused Kaggle public-Dataset search for “Name That LLM Dennis v42 OOF” returned no matching dataset; a broader reader-logit cache query returned only an unrelated result. No new exact v42 train intermediate was identified.
- Host142 local diagnostic: both GPUs were idle (15 MiB / 174 MiB used), `MemAvailable` about 211 GiB. Shared `user.slice` had about 18.4 GiB headroom against a 16 GiB reserve, so no additional heavy inference was launched. GPU UUIDs and prior pilot evidence remain in this log; repeat the full gate before any new GPU process.
- Runtime environment note: the dedicated Kimi venv reports Python 3.12.3 but does not include `scipy`; it is a model-runtime environment, while the downstream evaluator's recorded dependency set is in `environment.txt` and the existing evaluation reports already demonstrate that runner path. A read-only import check against the separate project `.venv` entered uninterruptible disk I/O (`D` state); Ctrl-C was sent and no project files were changed. Avoid repeating that import probe; use the recorded environment/dependency manifest or a more targeted read-only check if further execution is needed.
- Decision: Stage1 remains partial. Continue by looking for public intermediate/OOF inputs or using existing proxy reports; do not label aggregate `.758` OOF or proxy BA as exact Dennis v42 evidence. Risk: the 12/23 Stage2 decision may arrive without exact v42 output agreement.

## Dennis v42 version-specific output audit（2026-12-21 02:26 JST）

- Read the full file listing for [`dennis6886/name-that-llm-glm-review-and-sibling-odds/42`](https://www.kaggle.com/code/dennis6886/name-that-llm-glm-review-and-sibling-odds/42) with `kaggle kernels files ... --format json --page-size 200`. The listing contains the runner files, `submission.parquet`, `000-campaign-proof.json`, and `variant-proof.json`; it has no train OOF, per-reader logits, or downstream intermediate cache.
- Downloaded only those proof/submission artifacts and the log. `variant-proof.json` says `visible_preview=true`, `rows=3`; the run log says `Public example only. A small classifier checks the file format.` The parquet is 1,743 bytes. This is a preview output, not the artifact from the full-scoring ref `59940647` and not input for train prompt-grouped validation.
- Decision: version 42's publicly retrievable outputs do not satisfy Stage1's exact-input agreement gate. Keep the already-computed proxy BA clearly labeled; do not treat the public test preview as train OOF or claim exact stack reproduction. A full-score artifact or reader-level train cache would be needed to revisit this gate.

## Stage1 作業再開と採点poll（2026-12-21 02:40 JST）

- Re-read the approved main-spec 12/19 approach 5 and the Stage1 spec. Host142 remains `142-X10DAi`; GPU0/GPU1 were idle at 15/174 MiB and `MemAvailable` was about 221 GiB. The existing evaluator, pinned OOF/feature inputs, prompt-grouped primary/confirmation folds, and proxy reports are already in place, so no duplicate environment was created.
- The evaluator/report covers fold-safe BA on the available public OOF proxy. It is still not exact Dennis v42: the v42 listing/output has no train OOF or reader-level/intermediate scores, and its retrieved `submission.parquet` is only a 3-row visible preview. Exact output agreement therefore remains unmet. No full Kimi extraction was started because the 32-group timing pilot projects roughly 111 hours for layer 69 alone, well outside useful Stage1 scope.
- At 02:40 JST, the single scheduled CLI poll left full-scoring ref `60176252` `PENDING`; kernel preview completion remains separate from scoring. Do not resubmit this candidate. Public ref `60117685` remains the known `.754` result, already above the `.746` trigger, so 12/23 does not currently call for switching Stage2 to the primary task. Continue public-version tracking as primary and use the existing fold-safe proxy only for scoped downstream screens; label all such BA as proxy, not v42 reproduction.
- Reason/risk: avoid consuming GPU time on an infeasible exact-likelihood extraction when the exact v42 train intermediate is unavailable. This leaves Stage1's exact-agreement gate unmet and limits any Stage2 conclusion to the available proxy stack.

## Stage1 公開中間データの追加探索（2026-12-21 02:43 JST）

- Searched Kaggle Datasets for `Name That LLM v42 OOF logits`, `NTL train intermediate scores GLM Kimi`, and `Name That LLM reader OOF cache`. The first two returned no datasets; the third returned one unrelated RSNA knee dataset. No additional v42-compatible train intermediate was found.
- Re-listed the latest 25 public competition Notebooks. The newest entries are the already-audited Akib GLM v12, queue-ramp v47, Abidi replication v1, and repeated cosmorin `.754` title variants; none adds a mapped scoring ref or train intermediate that closes Stage1's exact-output gate.
- The SaveKernel 403 repair for vkmxoa is already documented in the 0773 trial log: inherited `id_no=153225847` was removed before a new-slug push, while a later clean-metadata push succeeded without reproducing the 403. The current vkmxoa metadata has no `id_no`; no duplicate push is needed.
- Decision: keep the partial Stage1 evaluator available for proxy-stack screens and do not claim exact v42 reproduction. Revisit only if a score-producing train intermediate or reader-level cache becomes available; preserve public tracking as the primary task while ref `60176252` remains pending.

## Hendrichscullen stylometry cache: strong-fold CPU screen（2026-12-21 03:18–03:23 JST）

- Source: [`hendrichscullen/name-that-llm-stylometry-eda-prior-shift-oof`](https://www.kaggle.com/code/hendrichscullen/name-that-llm-stylometry-eda-prior-shift-oof) and its `hendrichscullen/name-that-llm-18-model-forensic-stylometry-suite` Dataset v2 (CC BY-SA 4.0). The Dataset contains train-only 132-feature stylometry rows and OOF probabilities; Notebook output says 440.7 s and includes only a 3-row test preview. No score-producing ref or full hidden-test runtime was found. Details are in the 12/21 source audit.
- Reused the Dataset's 2,699×18 `oof_probs_cpu_orthogonal.npy` only as candidate predictions. Ran a CPU-only screen on Host142, aligning held-out predictions to the strong-stack v2 prompt-grouped folds. Candidate recipes were char TF-IDF (2–5 grams, 65k features, LR C=4), word TF-IDF (1–2 grams, 45k features), joint style features (scaled/clipped, LR C=3.5), and LightGBM (450 fixed trees; no validation-based early stopping). The fixed blend was `.55 joint + .30 TF-IDF + .15 LightGBM`; candidate/base mixture alphas `.02/.05/.10/.20` were exploratory.
- The first launch failed before fitting because the Kaggle project venv had no `lightgbm`. Retried with the already-present read-only runtime package overlays; no installation or GPU use. The successful run exited 0 in 266.8 s. Strong-stack proxy base BA was `.7969252`; candidate-only BA `.3493164`; at alpha `.05`, proxy BA was `.7980363` (+`.0011111`), changing 10 rows. Across the other tested alphas, BA was `.7972956` at `.02`, `.7969252` at `.10`, and `.7976659` at `.20`. These are one exploratory sweep on an optimistic public OOF cache, not independent confirmation or a Public-LB estimate.
- Artifact bundle: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/artifacts/public-stack-local-validation-v1/stylometry-strongfold-screen-20261221/` (`report.json`, `oof_predictions.npz`, `run.log`, `run_screen.py`). Risk/decision: (c) hold for submission; only consider a separately specified independent confirmation if it can use properly fold-safe source predictions. This does not close Stage1's exact v42 agreement gate. Public `.754` ref `60117685` remains above the `.746` 12/23 trigger, so public-version tracking stays primary.


## Stage1 proxy prompt-grouped evaluator rerun（2026-12-21 04:41 JST）

- Re-ran the existing evaluator on Host142 with the project `.venv`, persisted public OOF caches and fixed primary/confirmation prompt-group folds; CPU-only, no GPU process. Command: `scripts/evaluate_public_stack_postprocessing.py --repo /mnt/HDD10TB-2/aburatani/kaggle/name-that-llm --cache /tmp/ntl-public-stack-local-validation/pipeline-code --out artifacts/public-stack-local-validation-v1/rerun-20261221-0441 --skip-pb115 --atlas-cache /tmp/ntl-public-stack-local-validation/atlas --atlas-tokenizer artifacts/model-cache/qwen3-4b-base-v1/tokenizer.json`. Exit 0; evaluator-reported elapsed 15.54 s; 2,699 rows, five folds per split; prompt leakage checks passed.
- Pooled proxy BA: primary base4 `.676083` → ATLAS downstream `.695769`; independent confirmation `.676083` → `.695414`. Artifact report and fold predictions are under `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/artifacts/public-stack-local-validation-v1/rerun-20261221-0441/`.
- This revalidates the local prompt-grouped BA runner and downstream proxy calculation only. Mean reader logits are not Dennis v42's exact blend; the full V1 selection/ramp and Kimi sibling pipeline remain absent, so exact output agreement and the Stage1 exact-stack gate remain unmet. PB115 was skipped for this rerun. Risk/decision: retain as proxy evidence, do not call it v42 reproduction or use it alone to claim candidate lift.

## Stage1環境の再確認（2026-12-21 09:27 JST）

- Host142 `142-X10DAi` で既存のprompt-grouped評価環境と成果物を確認した。GPU0は15 MiB、GPU1は174 MiB使用、`MemAvailable`は約208 GiB。Stage1の複数report.jsonと入力cacheが引き続き存在し、既存CPU evaluatorでproxy BAを再現できる状態。
- この確認ではGPUジョブ・評価の再実行はしていない。正確なDennis v42 train中間値がないため、既存のfold-safe proxy結果をV42実測と解釈しない。提出ref `60176252` は09:23 JST時点でPENDING、score欄は空欄（次回30分確認は09:53 JST）。

## Valter independent OOF cross-fit screen（2026-12-21 09:42 JST）

- Kaggle Dataset `valter/ntl-merge-oof-v1` v2（CC0-1.0）を取得し、`oof_proxy.npz`、`oof_ids_classes.json`、READMEをartifact cacheへ保存した。OOF ID・class順は`tbn12321/ntl-stack-oof` v2および公式trainと一致する2,699行・150 prompts。strong-stackの5-fold割当を公式`prompt_id`と照合し、prompt leakageがないことをassertした。
- 再現スクリプト: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/artifacts/public-stack-local-validation-v1/valter-merge-oof-crossfit-20261221/screen.py`。出力: 同ディレクトリの`report.json`。各outer foldで残り4 foldsから候補weight（0–0.20、0.01刻み）を選び、held-out foldで評価した。これはCPU-onlyで、Kaggle GPUを使っていない。
- strong-stack OOF baseline BAは`.796925`。Valterの`reference`系列はstandalone`.541559`、cross-fit pooled BA`.797666`（`+.000741`）、5 foldの選択weightは`.09/.05/.10/.13/.10`。held-out fold別の差は`0/+0.00556/+0.00185/-0.00370/+0.00006`で一貫しない。`nested`と`nested_calibrated`系列のcross-fit差はそれぞれ`-0.000741`、`-0.000743`。
- 読み取れる判断: independent OOFの小さな補助信号はあるが、全体差は小さくfold間でも不安定。さらにDataset READMEのproxy BA`.466`と配列系列の説明が合わず、各系列の由来・fold対応は公開資料で未説明。stage2や提出に採用せず、Stage1 exact v42 agreementの代替にもしない。外部LB`.729`との性能差もあり、test improvementを推論しない。

## Valter cross-fit誤り遷移の記録（2026-12-21 09:56 JST）

- 同じcross-fitを再実行し、`reference` blendが変更した24/2,699予測の内訳をreportへ保存した。baseline誤りから修正11、正解から悪化9、両方誤りで予測先だけ変更4。クラス別recall差はGemini 3.6 Flash・GPT 5.5・GPT 5.6 Sol・Terraが各`+0.00667`、Gemini 3.8 Flash・Kimi K3が各`-0.00667`、残り12クラスは0。全体cross-fit BA差は`.000741`のままで、分布変化は少数クラスに限られる。

## Host142環境・中間値の再確認（2026-12-21 11:40 JST）

- Host142 `142-X10DAi` で確認：GPU0は15 MiB/16 GiB、GPU1は174 MiB/32 GiB、両方0%使用。`MemAvailable`は約206.6 GiB。関連する評価/Kimiプロセスは見つからなかった。評価環境・fold cache・既存reportは残っており、CPU proxy evaluatorは利用可能。GPU jobは起動していない。
- Stage1で使える保存済みOOFはpipeline-codeのQwen系予測系列とPB115、およびATLAS `oof_all.parquet`。どちらもDennis v42の正確なbase blend / Kimi sibling中間値ではない。V42 Notebookの出力は3行previewで、中間train値を含まない。追加の公開Dataset検索（`name that llm oof intermediate logits`、`name-that-llm Kimi K3 train OOF scores`、`Dennis v42 train predictions`）でも利用可能な該当cacheは見つからなかった（最初は無関係な結果1件、後2件は結果なし）。
- 判断：Stage1のprompt-grouped BA環境はHost142に維持され、proxy比較は再現できる。一方、V42 exact-output agreement gateは必要なintermediate cacheがないため未達のまま。Kimi layer69全train相当は既測定pilotから約111h推定で、今は実行しない。exact v42と誤認してStage2候補の採否に使わず、欠損が解消されるまでproxy評価の範囲に限定する。

## 追加Dataset file inventory（2026-12-21 11:52 JST）

- V42の添付Datasetを追加で確認。`lumibee/ntl-prefixb-full-115`には`flash_features.csv`・`glm53_features.csv`・`paired_token_features.parquet`と設定JSONがあり、Kimi train OOFは含まれない。`nishantdahal/ntl-handwriting-blend`はDeBERTa/Qwen adapter等の重みとpool parquet、`nischaydnk/ntl-27b-adapters-pub`は27B adapter重みのみ。これらからV42 Kimi中間予測を回収できない。
- このinventoryでも新しいexact train intermediateは見つからず、Stage1のexact agreement gateは変わらない。既存proxy evaluatorだけを使える状態として維持する。

## Dennis v42 output inventory（2026-12-21 11:55 JST）

- Kaggle CLIで`dennis6886/name-that-llm-glm-review-and-sibling-odds/42`の保存outputを回収。39 files（Python 34、JSON 3、Parquet 1、log 1）。Parquetは`submission.parquet`のみで、proofは`variant=paired1215_3`, `visible_preview=true`, `rows=3`。OOF/logit/score cacheは含まれない。
- したがって同Notebookの保存outputからはStage1に必要なtrain intermediateを得られないことを確認。exact gate未達の原因は引き続き中間予測の欠損で、proxy evaluatorの範囲を超える主張はしない。

## native24 Dataset全件OOF inventory（2026-12-21 12:07 JST）

- Kaggle `lightningv08/ntl-olmo2-native24-final-inference-assets` の全11ページ・1,100ファイルを確認。OOF/prediction名は301件あったが、Kimi名のファイルは0件。182ファイルの`ntl-oof-validation-cache`コンポーネントはApache 2.0で、metadataはQwen+LoRA Ensemble v1/v2向けと明記し、公開full-fit LoRAに一致するOOFは未確認としている。Qwen14/8、Qwen3.5、DeBERTa等のouter-fold cacheがあるが、V42のadapter/stackとの一致を示す根拠はない。
- 判断：大きい公開Dataset内に別stack向けOOFはあるが、V42の不足するKimi中間値やexact Qwen14v5出力には該当しない。Stage1 exact gateは未達のまま。別stackのOOFをV42の代替根拠に流用しない。
- Qwen14名の資産を追加点検。`ntl-oof-q35-heads` version 1はQwen3/Qwen3.5 ensemble（公開`.516`）のfit head・fold metadata・OOF logitsを説明するが、component内に`qwen14`名のNPZはない。`ntl-oof-validation-cache` version 2のqwen14 outer arraysは別の“Original Qwen + LoRA Ensemble”向けで、metadata自身がpublic full-fit LoRAとのmatching OOF未確認と明記。V42のq14v5 adapters/推論と同じ出力だとする根拠は得られなかった。

- `siddhantrajhans/name-that-llm-pipeline-code`も全108ファイルを確認。Kimi関連はfusion設定、prefix、`kimi_rows_top3.txt`（518 row indices）、`kimi_rows_top4.txt`（905 row indices）、reader/stage scriptsで、Kimi likelihoodの保存済みOOFはない。`kimi_stage.py`は入力テキストをKimi 94 shard modelで再推論してTSVを書き出す構成。したがってこのDatasetから直接Kimi train intermediateを取り出せない。

## Kimi入力manifestの再確認（2026-12-21 12:22 JST）

- 取得ログ末尾はKimi K3 INT3のp0〜p6を完了とし、p7 version 2もローカルに存在していた。過去の「p5/p6取得待ち」という記録は古い状態だった。
- Kimi runtime environmentから `kimi_plan.verify_inputs(root)` をCPUのみで実行。8 partのmanifest、94 unique shardのファイルサイズ・重複、config/tokenizer、support 3 artifactの一致検査が通った（ログ表記：一致）。manifest先頭8桁はp0–p7順に `6ce61fcd`, `c440cb60`, `d4eb9e3b`, `ee950e2a`, `e4b38e48`, `56a2830f`, `deb07444`, `903694bc`。support artifact先頭8桁は同順で `5f7d2da7`, `d5d149fe`, `f132c238`。
- 入力がそろっているため、次の技術ゲートは重み取得ではなく実推論。現runnerはtrain全行のlayer 69抽出で、既存pilotの外挿は約111時間。12/23の判断期限に間に合わないため全件jobは起動していない。限定subsetだけでは全体prompt-grouped BAを置き換えず、V42 exact agreementも主張しない。
- 理由・リスク：巨大な抽出が期限判断や公開版の主作業を占有するのを避ける。実測・保存済み中間値・対象範囲を変えない方法が見つかるまでStage1はproxy環境として維持し、exact gateは未達とする。

## Kimi layer69 checkpoint batch pilot（2026-12-21 12:37 JST）

- 承認済みKimi probe specに沿い、外部runner `scripts/extract_kimi_layer69_train_resumable.py` を追加した。32行ごとに重い推論を区切り、完了batchをatomic `*.partial.npz` checkpointへ保存して同じ入力・batch設定でresumeできる。最長sequenceからbatch化し、GPU使用はUUID固定。起動時にfree VRAM reserve、batch前にMemAvailable 16 GiB、batch後に各GPUの `max(4 GiB, 25%)` reserveを検査する。構文確認は成功。
- 12:35 JST rate guardは5h 71%、weekly 72%。12:37 JST Host142 `142-X10DAi` の直前gateはGPU0 A4000 UUID `GPU-135ac6e4-8006-058e-ae74-0bb708d0f143`（15 MiB使用）、GPU1 RTX PRO 4500 UUID `GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`（174 MiB使用）、計算processなし、MemAvailable 216,630,564 kB。`CUDA_DEVICE_ORDER=PCI_BUS_ID` とUUID順の `CUDA_VISIBLE_DEVICES` を指定。
- cgroup観測では`user.slice` memory.maxは212,831,432,704 bytes、memory.currentは212,223,066,112 bytes。ただし内訳はinactive file約193,345,474,560 bytesで、ホストMemAvailableは約206 GiB。再利用可能なpage cacheが主な占有と見えるが、cgroup内の空きは小さいため、開始後もMemAvailableとOOM eventを監視する。強制的なjob個別memory limitは設定していない。
- tmux `codex-kimi-layer69-resumable-20261221` で12:37 JSTに32行の最長batchだけを開始（`--max-batches 1`）。12:38 JSTにrunner PID `2328846` が稼働し、GPU使用は211/486 MiB・利用率0%、MemAvailable 214,345,780 kB。run logは `artifacts/public-stack-local-validation-v1/logs/kimi-layer69-resumable-20261221.log`。まだbatch結果・VRAM peak・checkpointは未確認で、全train extractionは未開始。
- 12:39 JSTの同じrun確認ではPID `2328846` とtmux sessionがlive。layer 0を実行中（layer elapsed 24.4s、reader log throughput 0.17 GB/s）。GPU使用は7063/7314 MiB（利用率18%/0%）、MemAvailable 212,468,136 kB。batch完了・checkpointはまだなく、ここでは同じsessionを継続。
- 12:53 JSTの定刻外確認では同じPID `2328846` とtmux sessionがliveで、layer 10まで進行（layer 10 elapsed 81.2s、累積表示776s、reader throughput 0.17 GB/s）。GPU使用7063/7314 MiB、MemAvailable 213,675,716 kB。checkpointはまだなく、次はこの同じjobを継続する。rate guardは5h残68%、weekly残72%。
- 13:23 JSTの定刻確認で同じPID `2328846` とtmuxがlive、layer 30まで進行。累積表示2,392s、reader throughput 0.16 GB/s。GPU使用7063/7314 MiB、MemAvailable 213,810,424 kB。partial/final output fileはまだ存在しないため、batch checkpointは未保存。rate guardは5h残98%、weekly残71%。layers 10→30に1,616sかかり、同ペースなら残り39 layersは約53分と推定（未完了部分の予測）。32行batchの完了・peak reserve確認後にのみ、次batchへ進む価値を再評価する。
- 13:53 JSTの定刻確認では同じtmux/PIDがliveでlayer 50まで進行（累積4,047s、reader throughput 0.16 GB/s）。layer 30→50は1,655sで、同paceなら残り約19 layersに約26分を要する見込み（未完了部分の推定）。GPU使用7065/7316 MiB、MemAvailable 213,308,084 kB。checkpointは未作成、32行batch継続中。rate guardは5h残95%、weekly残71%。
- 14:23 JSTの定刻確認で元tmux/jobは終了済み。logではlayer 60まで進行後、14:12:56 JSTにbatch 1完了・exit 0、32/2699行（10,508 positions）をatomic checkpoint `train-layer69-hidden.partial.npz`へ保存。batch時間5,707.5s、peak allocated 6,671/6,661 MiB、peak reserved 6,838/6,818 MiB。終了時GPU使用15/174 MiB、MemAvailable 217,528,536 kB。最初の最長batch時間を全remaining batchesへ線形外挿すると残り約132h（全体約133h、保守的推定。後続batchは短い可能性があり未測定）。
- 14:24 JST rate guardは5h残94%、weekly残71%。Host142直前gateはGPU0/1ともcompute processなし、使用15/174 MiB、MemAvailable 217,582,452 kB。14:25頃にtmux `codex-kimi-layer69-resumable-20261221` でbatch 2を同設定（32 rows、`--max-batches 1`）にてresume。runner PID `2398879` が起動し、checkpoint `32/2699` の再開表示を確認。次は短めのbatch paceと資源peakを計測する。全件が必要な評価であり、初回の単純外挿だけを理由に停止せず、継続判断は実測2 batch目後に行う。
- 14:33 JSTにcheckpointを読み取り専用で確認。runnerのsequence長降順に並べるとbatch 1は10,508 positions、batch 2は9,861（約6.2%減）で、batch 2の時間短縮幅は未測定。weight-read I/Oの比率が高いため、全件見込みは2 batch目の実測後に改めて算出する。
- 14:53 JSTの定刻確認ではrunner PID `2398879`・tmuxがliveでbatch 2 layer 10まで進行（累積813s）。GPU使用6783/7054 MiB、MemAvailable 213,369,808 kBで安全域内。batch 2完了前なのでcheckpointは32/2699行のまま。rate guardは5h残92%、weekly残70%。
- 15:23 JSTの定刻確認では同じPID/tmuxがliveでbatch 2 layer 40まで進行（累積3,356s）。GPU使用6785/7056 MiB、MemAvailable 213,243,968 kB。checkpointは引き続き32/2699行。rate guardは5h残90%、weekly残70%。2回目のbatch paceも初回と同程度で、全件外挿が大幅短縮する証拠はまだない。
- 15:53 JSTの定刻確認で同じPID/tmuxはlive、batch 2 layer 60まで進行（累積5,062s）。GPU使用6785/7056 MiB、MemAvailable 213,089,776 kB。checkpointは32/2699行。rate guardは5h残88%、weekly残70%。batch 2 paceも初回と同水準で、長期全件runの見込みが短縮する根拠は現時点で得られていない。
- 16:23 JSTの定刻確認でbatch 2は完了し、tmux/PIDは終了。batch時間5,883.8s、追加32行（9,861 positions）、64/2,699行をcheckpointに保存。GPU peak allocated 6,394/6,393 MiB、peak reserved 6,558/6,558 MiB。終了時GPU使用15/174 MiB、MemAvailable 217,351,056 kB。rate guardは5h残85%、weekly残69%。
- **Stage1の範囲判断（12/21）**：最初の2 batchは5,707.5sと5,883.8sで、1 batchあたり約1.6h。sequence positionsが約6.2%減った2 batch目も短縮しなかった。32-row単位の線形外挿は64行を含む全2,699行に約133hを要し、12/23までのStage1合格は見込めない。全件Kimi extractionはcheckpoint 64/2,699を保持して再開せず、既存cache/OOFを使う後段proxy検証に範囲を縮める。対象のprompt-grouped BAとKaggle出力一致はproxyに限り、exact gate未達と明記する。理由・リスク：Host142の2 GPUを数日占有する全件抽出を避け、公開候補追跡を続ける。Kimiを含む最終stackの誤りを正確に評価できないリスクが残る。
- 既存の単一pass外挿は約111h。batch分割ではモデルweight readの再反復が増えるため、初回batchの完了時間を使って再推定する。初回のreserve gateが通ることを確認してから全batchへresumeする。V42 exact stack agreementは引き続き未達。

## 公開候補差分と採点poll（2026-12-21 12:42–12:46 JST）

- 12:46 JSTにKaggle CLIで採点を確認。`.756` claimのprivate fork ref `60176252` は `COMPLETE`, Public `.740`。best ref `60117685` の `.754` を下回るため同版・同recipeは再提出しない。Lightning V22 ref `60195595` は引き続き `PENDING` で、追加提出はしない。
- 新着公開候補2件を確認。V26 Flashgateは`bigheadjr/ntl-v26-0756-flashgate`、LBW22 C9は`huanansu/ntl-lbw22-c9`。両方metadataはT4/offline、dataset source 19件・model source 1件。両Kaggle sessionは`COMPLETE`だが、保存output/logはともに3行のvisible previewだけで、版固有score refと全件runtimeを示さない。
- V26本文はLightning V22 `.756`を無変更baseとする一方、取得sourceをprivate V22 notebookとcode-cell比較するとATLAS weight `.32→.30`、voteのweight引数化、後段Flash morphology gate追加を確認。public notebookの全文比較であるため、説明と差分の不一致は候補根拠の不確実性として残す。LBW22 C9は`.741`のV51系統からKimi marginをATLAS decisionへ渡す手法で、現在の`.754` bestより古い。
- 判断：(c)保留。双方とも採点ref/scoreと9時間内完走根拠がないためprivate fork・提出へ進めない。V26は版固有のfull-score結果とruntime根拠、LBW22はさらに現bestを上回る根拠が得られた場合に再評価する。候補行は[当日監査一覧](2026-12-21-source-audit-log.md)。

## V42 Sinkhorn + V1 GLM + ATLASのprompt-grouped proxy評価（2026-12-21 18:24 JST）

- V42公開Notebook sourceの`kimi_plan.py`と`atlas_rules.py`をlocal copyに対して`sha256sum -c`で比較し、両方「一致」（先頭8桁：`4f50147f`、`adb4696f`）。Notebook sourceからSinkhorn weight`.30` / target mix`.35`を確認。
- 既存V1 GLM + Kimi-queue proxy evaluatorに、held-out foldごとにV42 `decide_scores`と同じSinkhorn変換を任意適用できるようにした。`--sinkhorn 0.30 --sinkhorn-target-mix 0.35`で再計算し、five-reader proxy上のpooled BAはprimary baseline`.690950`→V1 GLM`.740224`、confirmation`.692066`→`.741335`。
- さらにV42 helperの`decision_scores`、`atlas_rules.request/fit_pairs/compare`を使い、Kimi posteriorなしの同一OOF prompt foldsでATLAS後段を適用。ATLAS後BAはprimary`.744678`（前段比`+.004454`）、independent confirmation`.744305`（`+.002970`）。各split 5-fold・全foldでpair変更gate pass。primaryは3/5 fold、confirmationは5/5 foldでfold BAが改善。paired prompt bootstrap（2,000 resamples, seed`20261221`）95% CIはprimary`[0,+.008927]`（nonpositive率`.026`）、confirmation`[-.002585,+.008519]`（`.134`）で両方0を含むため、頑健な改善とは結論しない。
- 実装: `scripts/evaluate_v42_v1_glm_kimi_queue_oof.py`（Sinkhornオプション）と`evaluate_v42_atlas_proxy_oof.py`。評価report・OOFは`artifacts/public-stack-local-validation-v1/v1-glm-kimi-queue-proxy-fold-sinkhorn30/`、`v42-atlas-after-glm-proxy-oof/`。最初の起動は共有venvにLightGBMがなく評価前に終了。既存の隔離packageを`PYTHONPATH`で使って完了し、共有venvは変更しなかった。
- 解釈・リスク：これはV42の後段構造・Sinkhorn・ATLASルールを公開OOFで再現したprompt-grouped proxy。baseはfive-reader fold-fitted proxyであり、Kimi posteriorも欠けるため、V42 exact output agreementは未達。`.744678/.744305`をLB予測や提出判断へ直接外挿しない。

## Kimi probeのcached subset接続確認（2026-12-21 18:44 JST）

- 既存のHost142 Kimi layer-69 checkpointから`done=64/2699`のfloat16 state（64×7168）を読み、公開V42 `kimi_plan.probe_logits` と `kprobe_d9_69_c01.npz` をCPUで適用。有限な64×18 logitsが得られ、16クラスにargmaxが分布。小artifactは`artifacts/public-stack-local-validation-v1/kimi-local/kprobe64-logits.npz`。
- これはprobe入力/出力の接続smokeだけ。保存probeは1組でfold固有OOF重みではないため、この64行のBAは報告せず、prompt-grouped評価にも混ぜない。全件layer-69推論は既測定約133h見込みのまま再開しない。Kimi込みStage1 exact gateは未達。

## Kaggle側出力の比較可能範囲を確認（2026-12-21 18:59 JST）

- `.cache/public-notebooks/dennis-v42-20261216/output-v42/` と `output-v43/` の `submission.parquet` を、実行ログと `variant-proof.json` を合わせて確認。両方とも `visible_preview=true` の3行で、session logに `Public example only.` と明記され、parquet内容も一致した。これは形式確認用のpreviewであり、V42の全test推論出力・中間スコアではないため、ローカル後段との予測一致gateには使えない。
- 判断：Stage1のBA proxy比較は有効なまま、Kaggle出力とのexact agreementは未達。より広い同一入力の中間スコアまたは予測が取得できるまでは、proxyとexact再現を区別して扱う。

## 公開Kimi token-likelihood cacheのprompt coverage（2026-12-21 19:02 JST）

- 既存`inputs/kimi-public-v1/kimi_k3_train_scores.npz`を`run_report.json`と実装で照合。これはKimi-K3のtoken-level `(logprob, entropy, E[logp^2], rank)`で、V42 `probe_logits` のlayer-69 hidden-state由来18-class logitsとは別形式。IDはtrain 2,699行中1,934行に一致する。
- `prompt_id`で集計すると150群中、全18行のcacheが揃うのは2群（36行）だけ。残り148群は部分coverageで、完全prompt group assignmentのBA評価には使えない。
- 判断：この公開cacheはtoken-likelihood proxyの参考にはなるが、V42 exact intermediate scoreや全prompt Stage1 gateを置き換えない。Stage1の完全Kimi pathは引き続き未達とし、部分promptだけのBAを全体結果として報告しない。

## Stage1 gate auditとStage2への利用判断（2026-12-21 19:51 JST）

- Stage1のBA差は公開五reader OOF proxy上で算出済みだが、同一中間入力でKaggle V42の出力を照合する条件は未達。原因は、保存済みKaggle出力が3行previewだけで、公開cacheにもV42のKimi layer-69 18-class logitsがなく、全件抽出は約133h見込みであること。
- Stage2への利用判断：現proxyは誤り分析・仮説の絞り込みに限って参考にできる。baseがV42 exactではなく、独立confirmationのpaired-bootstrap区間も0を含むため、Stage2候補の採用判定やKaggle予測効果の見積もりには使わない。Stage1のexact gateを満たしたとは扱わず、新しい同一入力データがないまま大規模Kimi抽出を再開しない。12/23にこの範囲を狭めるか終了するか再判断する。

## Proxy OOFの誤り遷移screen（2026-12-22 08:20 JST）

- 既存`v42-atlas-after-glm-proxy-oof/oof_predictions.parquet`をtrain.csvへID join（2 splitに同じIDがあるためmany-to-one）して集計。primaryではATLAS前後で61/2,699件・53 promptが変化し、28件を正解化、16件を誤答化。confirmationでは69/2,699件・59 promptが変化し、31件を正解化、23件を誤答化。これらはraw flip数で、class-balanced BAへの単純加算ではない。
- 両splitで頻出する遷移は`gemini-3.7-flash→gemini-3.8-flash`（8/9件）、`gemini-3.7-flash→gemini-3.6-flash`（6/6件）、`gemini-3.6-flash→gemini-3.7-flash`（5/5件）。ATLAS変更の影響がFlash系ペアに集まるという仮説の手掛かりに限る。
- **利用範囲は誤り仮説の絞り込みまで**：OOFのbaseはV42 exactではなく、Kimi posteriorも欠ける。既報の独立confirmation区間は0を含むため、この集計からKaggle効果・採用判断・runtimeを推定しない。Stage1 exact gate未達の扱いを変えない。
