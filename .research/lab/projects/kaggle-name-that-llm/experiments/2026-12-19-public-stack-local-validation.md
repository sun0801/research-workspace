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
