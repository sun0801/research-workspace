---
date: 2026-12-01
project: sam2-mamba-motion-tracking
source: chat
status: approved
revision: 2026-12-01（独立レビューを反映、学習のホストを 150 に、評価を 141・142 に変更。同日ユーザーが承認）
tags: [spec, experiment, temporal-mamba, sam2, dancetrack, view-poster, decoder-finetune]
---

# Hiera-tiny で SAM2 のデコーダも学習した手法2（ViEW 用） Spec

> **2026-12-01 の改訂（ユーザーが「進めて」と承認、同日）**：初版（14時半ごろ）に、[独立レビュー](2026-12-01-view-tiny-decoder-ft-spec-review.md)（Codex gpt-6.2-astra、要修正6・要検討3・軽微1）を反映した。主な変更：val-25 の索引もホスト用に作り直す、TB-dec は `--sam2_checkpoint` で評価する、評価の worktree の写し方、GPU の照合を T-0 と T-Ab の両方にする、評価できないときの代わりの GPU、V1 の期待値、パイロットで壁時計の時間を測る、完走の判定、主な比較の書き方（small と同じ差ではない）。
>
> **ホストの変更（12/1 15時ごろ）**：145 は借りられなかったので、学習を **150**（RTX PRO 4500 ×1、RTX A4500 ×2、ドライバ 620.70.10、データは `/mnt/SSD4TB/aburatani`）に替えた。PRO 4500 が1枚しかないので、TB-dec は A4500 で学習する（下の表）。評価は、ユーザーの指示で **141・142 の空いている GPU**（11/27 の T-0・T-Ab と同じ機械）で回す。T-BS の評価と時間帯がずれるので両立できる。ホストの置き換えなので、レビューはやり直していない。

## 目的

11/27 MTG で先生が「tiny でも全部ファインチューンしたら 59 ぐらい出るか」と質問した。small の手法2（S-Ab 59.81、S-F0 57.51）は、MOSE で SAM2 全体を追加学習した F0 の上の値で、tiny の手法2（T-Ab 53.26、T-0 53.51）は追加学習なしの SAM2 の上の値だった。ViEW（12/3・12/4）の前に、tiny で **SAM2 のデコーダも MOSE で学習**したときに、Mamba の有無で差が出るかを見る。

- 12/1 にユーザーが選んだ（フルファインチューン版を ViEW の後にする決定のあと、「今夜 145 が借りられるなら回す」に変えた）。
- **フルファインチューンではない**。画像エンコーダは固定のまま（短い区間の学習の設定 `base.yaml` は画像エンコーダを固定する）。書くときは「デコーダも学習した版」と呼ぶ。F0 と同じ作り方（SAM2 全体を軌跡全体で追加学習）は ViEW の後に別に決める。
- 基準案（T-BS、[spec](2026-11-17-alignment-correspondence-adapter-spec.md) の段階1-ViEW）とは別の実験。T-BS は 142 で学習中で、その評価は 142 の Claude CLI（「研究ws」）が担当する。この実験は学習に 150 を使い、評価は 141・142 で T-BS の評価と GPU を取り合わないように回す（「評価」の節）。
- 結果が良くても悪くても、そのまま記録する。ポスターに書くかはユーザーが決める。

## 学習するモデル（2本）

10/27 の短い区間の学習の条件 B（デコーダだけ）・C（V3 とデコーダ）を、tiny と A-b の対応付けに置き換える。

| | TB-dec（B 型） | TC-dec（C 型） |
|---|---|---|
| SAM2 の初期の重み | 公式の SAM2.1 Hiera-tiny（`checkpoints/sam2.1_hiera_tiny.pt`） | 同じ |
| 学習するもの | SAM のマスクデコーダ（`sam_mask_decoder`）だけ。Mamba なし | temporal Mamba（v3_corr：softmax・画像エンコーダ特徴・窓15・τ=0.02、3段 64/128/256。T-Ab と同じ）＋ SAM のマスクデコーダ |
| 学習率 | デコーダ 5e-6 → 5e-7（cosine） | Mamba 3e-4 → 3e-5、デコーダ 5e-6 → 5e-7（cosine） |
| weight decay | 0.1。bias と `torch.nn.LayerNorm` は 0 | 0.1。bias・`torch.nn.LayerNorm`・adapter の `alphas`・`A_log`・`mamba.D` は 0 |
| 固定 | デコーダ以外すべて（画像エンコーダ、メモリアテンション、メモリエンコーダ、プロンプトエンコーダなど） | Mamba とデコーダ以外すべて |
| データ・回数 | MOSE fit 1,121 動画、8フレーム、22 epoch（24,662更新）、seed 123、val-25 は学習前と2 epoch ごと | 同じ |
| 物体スコアの閾値 | −1（設定ファイルに明記。T-0・T-Ab・T-BS とそろえる） | 同じ |
| GPU | 150 の RTX A4500（19 GB。デコーダだけの学習は約4 GB で足りる） | 150 の RTX PRO 4500、checkpointing なし（19〜23 GB 使うので A4500 には載らない） |

- 学習の GPU の機種が TB と TC で違う。学習の GPU だけを変えた差は、11/4 の A（PRO 4500）と A'（A4000）で F0 との差が 0.63pp 違った（目安）。主な比較 TC-dec − TB-dec には、この程度の GPU の違いが混ざりうることを限界として書く。両方を PRO 4500 にそろえると1本ずつ順になり、12/2 の朝に間に合わないので、そろえない（12/1 ユーザーと決定）。

- 設定ファイル（SAM2 repo `dev`、`26268cd`、142 の作業ツリーに作って 150 に写す。コミットはユーザーの依頼があってから。コードは変えない）
  - `short_clip/B_decoder_tiny.yaml`：`B_decoder` だけを継承し（`A_v3` は混ざらない）、Hiera-tiny の構成（stages [1, 2, 7, 2]、global attention [5, 7, 9]）、初期の重み tiny、`trainer.model.min_obj_score_logits: -1.0`、condition・spec を上書き。
  - `short_clip/C_corr_decoder_tiny_nockpt.yaml`：`A_corr_tiny_nockpt` を継承し、`trainable_modules: [temporal_mamba_adapter, sam_mask_decoder]`、`min_obj_score_logits: -1.0`、condition・spec（10/27 の `C_v3_decoder` と同じ足し方。デコーダは既定の学習率の群、adapter は専用の群に入る）。
  - 150 用 `B_decoder_tiny_150.yaml`・`C_corr_decoder_tiny_nockpt_150.yaml`（実際に起動するのはこれ）：150 には `/mnt/HDD10TB-2` がないので、次だけを上書きする。
    - `dataset.img_folder`・`dataset.gt_folder`・`trainer.short_clip.val.data_root` を `/mnt/SSD4TB/aburatani/dataset/MOSE-v1-data/MOSE_release/...` に。
    - `trainer.short_clip.val.tuning_index` を 150 用の索引に（下）。
  - 150 用の val-25 の索引：`runs/mose_temporal_mamba_20260930/tuning_trajectories.json` の `image_paths`・`mask_paths` は 142 の絶対パスを持ち、評価器はそれを直接開く（`data_root` を変えても効かない）。行の順を変えずに、旧ルート `/mnt/HDD10TB-2/aburatani/dataset/` だけを `/mnt/SSD4TB/aburatani/dataset/` に置き換えた写しを、150 の `runs/mose_temporal_mamba_20260930/tuning_trajectories_150.json` に作る（val-25 の動画の選び方と seed は索引の中の順番で決まるので、順を変えない）。
  - パイロット用：それぞれ `*_150.yaml` を継承し、`trainer.short_clip.stop_after_steps: 30` だけを足したもの（共通の `pilot.yaml` は val を切って200更新にするので使わない）。
- 起動（150）：学習の repo（`/mnt/SSD4TB/aburatani/2025_03_aburatani_sam2`）の直下で、`PYTHONPATH=<その repo の絶対パス>` を付けて `experiments/short_clip/train.sh <設定>`（venv の sam2 は editable install で 142 のパスを指しているので、`PYTHONPATH` で 150 の写しを優先させる）。`CUDA_DEVICE_ORDER=PCI_BUS_ID`、起動の直後にデバイス名を確かめる。
- 使う重み：最後の `checkpoint_22`（val-25 でも DanceTrack でも選ばない）。学習の後、`check_run_done.py` と、使う `checkpoint_22.pt` 自体の step・sha256 を確かめる。

## 検証（本番の前に Claude が行う）

- V0（150 の環境）
  - 145 では済んでいた（PyTorch 2.10.0+cu128 が PRO 4500・ドライバ 620.70.10 で動く、`_C` が読めないのは 142 と同じ既知の状態）。150 でも同じ確認をする：PRO 4500 と A4500 で動き、`sam2` が 150 の写しから import される。SAM2 の拡張モジュール `_C` が読めないのは 142 と同じ既知の状態。学習に関わる `.py`・`.yaml`・`.sh`・`.json`・`.txt`（`sam2/`・`training/`・`experiments/short_clip/`）と tiny の重みと索引の md5 の一覧が 142 と一致。MOSE train（公式の train 全体、tuning の動画も含む）は大きさの比較で差なし。`training/assets/` の3つの一覧もある。
  - 150 用の索引で val-25 の25動画・64対象の画像・マスクがすべて開けること。`sam2`・`training`・評価のローダーの import 元が 145 の写しであること。RAM・`/dev/shm`・ディスクの空きと、145 のほかの利用者の GPU の使い方。
- V1：設定から組んだモデルに tiny の重みが読み込める（TC-dec の欠けは Mamba の 46 個だけ）。学習するパラメータが、TB-dec はデコーダの 131 テンソルだけ、TC-dec はデコーダ 131 ＋ Mamba 46（T-Ab と同じ名前と形）。学習率・weight decay の群が上の表のとおり（10/27 の C の実績：デコーダは decay あり 58・なし 73、adapter はあり 20・なし 26 テンソル）。`min_obj_score_logits` が −1、`samurai_mode` が偽。T-Ab の `config_resolved.yaml`、10/27 の C の `config_resolved.yaml`、B（142 の run には `config_resolved.yaml` がないので、141 の原本か、`B_decoder` を今の作業ツリーで組み直したもの）と比べ、違いが上の表のとおり。
- V2：本番と同じコマンドで、学習前の val-25 を含む30更新のパイロットを、**2本同時に**（TB-dec は 150 の A4500、TC-dec は 150 の PRO 4500）回す。
  - エラー・NaN がない、val の後に止まらない。
  - val-25 が25動画・64対象で、学習前の J&F が T-Ab の学習前（0.7000、MOSE の val-25）と同じ（デコーダも Mamba もまだ学習していないので、同じになるはず）。
  - `samples.jsonl` の動画・物体・フレーム・最初のプロンプト・修正するフレーム・画像の和が T-Ab 本番の先頭30更新と一致（データのパスを変えても同じ標本）。loss と、予測に依存する修正のクリックの座標は一致を求めない。
  - 2本同時での1更新の壁時計の時間（データ待ちを含む。`samples.jsonl` の `seconds` はデータを受け取ったあとから測るので、ログの時刻で測る）、val-25 1回の時間、GPU メモリのピーク、`MemAvailable`、ディスクの I/O を測り、所要時間を見積もり直す。
  - パイロットの `checkpoint_stopped.pt` で、評価の入口の読み込みを先に確かめる（下の V3 と同じ項目）。

## 評価

- DanceTrack val 25系列 × 2条件（TB-dec、TC-dec）。T-0・T-Ab は 11/27 の出力を使う。推論は 11/27 と同じ（worktree `2025_03_aburatani_sam2_dt`、ID ごとの state、入力 1024、`--mode sam2`、bf16、各 ID の初出フレームの GT の bbox で初期化、閾値 −1、`M2_ADAPTER_STATE_OFFLOAD` は未設定）。
- 重みの渡し方
  - **TB-dec は `--sam2_checkpoint <TB の checkpoint_22.pt>`**（adapter のない checkpoint を `--trainer_checkpoint` で渡すと、評価のスクリプトが「adapter がない」で止まる。`--sam2_checkpoint` は checkpoint の `model` 全体を strict で読むので、学習したデコーダが入る）。
  - **TC-dec は `--trainer_checkpoint <TC の checkpoint_22.pt>`**。評価のローダーは `.pt` の2つ上の `manifest.json`（なければ `config_resolved.yaml`）から v3_corr の設定を読む。`.pt` だけを写すと、普通の V3 として読み込めてしまうので、評価するホストでも `<run>/{manifest.json,config_resolved.yaml,checkpoints/checkpoint_22.pt}` の配置を保つ。
- V3（評価の前）：本番と同じ組み立てと読み込みの直後に、デコーダが checkpoint と全件一致し、公式の tiny から変わっていること、デコーダ以外の SAM2 の重みが公式の tiny と一致すること、TC-dec の adapter が `v3_corr`・softmax・image・窓15・τ=0.02・3段・`per_object_state=True`、`min_obj_score_logits == -1`、`samurai_mode` が偽、を確かめて記録する。TC-dec は dancetrack0043 で各 ID の Mamba の更新回数が T-Ab の `dancetrack0043_run.json` と同じことも確かめる。
- 評価のホスト：11/27 の T-0・T-Ab と同じ 141・142。23系列は RTX A4000（142 の GPU 0、141 の GPU 0〜2）、0041・0094 は 142 の RTX PRO 4500（T-BS の 0041・0094 が終わったあと）。同じ機械・同じ機種なので、GPU の照合は要らない。150 の学習の run を、評価するホストに上の配置（`<run>/{manifest.json,config_resolved.yaml,checkpoints/checkpoint_22.pt}`）のまま写し、sha256 を照合する。評価のスクリプトは 11/27 の `run_lane.sh` を元に新しく作る（条件ごとに重みの渡し方と `--exp_name` を分ける。11/27 のものは T0 以外で T-Ab の重みを読むので使わない）。
- T-BS の評価との分け方：T-BS の学習は 12/1 の23時半ごろ、TB-dec・TC-dec の学習は 12/2 の1時半ごろに終わる見込み。T-BS の評価（約1.5〜3時間）が先に GPU を使い、TB-dec・TC-dec はその後か、そのとき空いている A4000 で回す。1枚の GPU に1プロセス、各ジョブの前に空きメモリ 50 GB を待つ（141 は RAM 125 GB で、11/25 に多重実行で止まった）。GPU の割り振りは「研究ws」とぶつからないように、どちらか一方が両方の評価をまとめて回す。
- 完走の判定：新しい50件について、系列の集合、終了コード、期待するフレーム数（11/27 の出力と同じ）、`last_yielded == num_frames − 1`、GPU、重みの sha256（TB は `sam2_checkpoint_sha256`、TC は `trainer_checkpoint_sha256`）を、集計の前と回し直しのときに照合する。推論は途中で落ちても `.txt` と `_run.json` を書くので、ファイルがあるだけでは済んだとみなさない。
- TrackEval（HOTA・CLEAR・Identity、閾値 0.5、11/27 と同じ設定）と paired bootstrap（25系列の ID を共通に引き直す、10,000回、seed 123）は T-BS と同じ書き方。
- 比べ方（先に固定）
  - **主な比較：HOTA の TC-dec − TB-dec**。中身は「公式の tiny からデコーダを学習する条件で、Mamba も一緒に学習することによる差」。TB と TC の最後のデコーダは同じではない。
  - small の S-Ab − S-F0（+2.30）とは同じ差ではない（small は両条件で SAM2 が同じ F0 に固定され、S-Ab は Mamba だけを学習した）。比較の作りが近い tiny の差は T-Ab − T-0（−0.25）。small の値は参考として並べるだけにする。
  - 並べるもの：TB-dec − T-0（デコーダだけを追加で学習した効果）、TC-dec − T-Ab（Mamba の学習のときにデコーダも更新できるようにした差）。
  - 絶対値と差は TrackEval で25系列をまとめた値、区間は「系列ごとの差の平均 [95%区間]」。区間は1つの学習 seed での系列間のばらつきだけを表す。
- 書き方：「tiny の SAM2（画像エンコーダは固定）のデコーダと Mamba を MOSE で学習し、DanceTrack にそのまま当てた結果、単一 seed、閾値 −1」。

## 中止の基準

loss が有限でない、固定した重みが変わる、プロセスが落ちる場合に止めて相談する。val-25 の J&F の下がりでは止めない（T-BS と同じ）。150 のほかの利用者の作業とぶつかる（GPU・RAM の取り合い）場合も止めて相談する。

## 時間の見込み（12/1 15時の時点。V2 の実測で見直す）

- 設定・索引・V1・パイロット（val-25 を含む）で約1時間 → 学習：T-Ab の実績（142 で Mamba だけ、9時間23分）を初期の見積もりにする。2本同時に回すときのデータ待ち、デコーダの学習の分の遅れは V2 で測る。16時に始めれば、終わるのは 12/2 の1時半ごろ。
- 評価：11/27 の T-Ab は A4000 4枚で約1時間半。TC-dec・TB-dec の2条件を A4000 4枚で回すと約2.5〜3時間（TB-dec は Mamba なしで速い）。TB-dec の学習が先に終われば、TB-dec の評価を先に始められる。
- 値が出るのは、T-BS の評価が3時ごろに終わってから回すと 12/2 の朝6時ごろ。V2 の実測と、T-BS の評価の進みしだい。

## しないこと

画像エンコーダの学習、SAM2 全体の追加学習（F0 の tiny 版）、閾値 0、DanceTrack での学習、checkpoint の選び直し、MOSE tuning 125動画での評価。

## 関連

- [独立レビュー（12/1）](2026-12-01-view-tiny-decoder-ft-spec-review.md)
- [11/27 MTG](../meetings/2026-11-27-mtg.md)、[tiny の A-b](2026-11-26-method2-tiny-retrain-spec.md)、[small の予備評価](2026-11-25-method2-dancetrack-prelim-eval-spec.md)、[短い区間の学習（B・C の元の設定）](../experiments/2026-10-27-temporal-mamba-short-clip-official-trainer.md)、[基準案 T-BS の実験ログ](../experiments/2026-12-01-view-blockshift-tiny.md)
