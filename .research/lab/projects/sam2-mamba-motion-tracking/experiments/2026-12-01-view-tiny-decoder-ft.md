---
date: 2026-12-01
project: sam2-mamba-motion-tracking
type: experiment
status: done
spec: ../specs/2026-12-01-view-tiny-decoder-ft-spec.md
tags: [experiment, temporal-mamba, sam2, dancetrack, view-poster, decoder-finetune]
---

# Hiera-tiny で SAM2 のデコーダも学習した手法2（ViEW 用） 実験ログ

[spec](../specs/2026-12-01-view-tiny-decoder-ft-spec.md)（12/1 承認。[独立レビュー](../specs/2026-12-01-view-tiny-decoder-ft-spec-review.md)を反映、学習のホストは 150、評価は 141・142）。公式の SAM2.1 Hiera-tiny から、TB-dec（デコーダだけを学習）と TC-dec（A-b の Mamba とデコーダを学習）を MOSE で学習し、DanceTrack val 25系列で T-0・T-Ab と比べる。フルファインチューンではない（画像エンコーダは固定）。

## 準備（2026-12-01、Claude）

- ホスト：145 を予定していたが借りられず、150（RTX PRO 4500 ×1、RTX A4500 ×2、ドライバ 620.70.10、RAM 251 GB、64 コア）に替えた。145 に写したものは消した。
- 設定ファイル（SAM2 repo `dev`、`26268cd`、142 の作業ツリー、未コミット。sha256 の先頭8桁）
  - `B_decoder_tiny.yaml`（`f7d267ea`）：`B_decoder` を継承、Hiera-tiny の構成・初期の重み tiny・`min_obj_score_logits: -1.0`・condition・spec。
  - `C_corr_decoder_tiny_nockpt.yaml`（`892d7ad0`）：`A_corr_tiny_nockpt` を継承、`trainable_modules: [temporal_mamba_adapter, sam_mask_decoder]`・`min_obj_score_logits: -1.0`・condition・spec。
  - 150 用 `B_decoder_tiny_150.yaml`（`7fee69ab`）・`C_corr_decoder_tiny_nockpt_150.yaml`（`edda9216`）：データの場所（`/mnt/SSD4TB/aburatani/dataset/...`）と val-25 の索引だけを上書き。
  - パイロット用 `pilot_B_decoder_tiny_150.yaml`（`3e128016`）・`pilot_C_corr_decoder_tiny_nockpt_150.yaml`（`400b86dc`）：`stop_after_steps: 30` だけを足したもの。
- 150 用の val-25 の索引 `runs/mose_temporal_mamba_20260930/tuning_trajectories_150.json`（md5 `60331028…`）：元の索引の文字列 `/mnt/HDD10TB-2/aburatani/dataset/` を `/mnt/SSD4TB/aburatani/dataset/` に置き換えただけ（43,838か所、ほかに `/mnt/HDD10TB-2` は残っていない。行の順は同じ）。
- 150 への写し（`/mnt/SSD4TB/aburatani/`）：SAM2 repo（`runs/`・`results/`・`data/`・`visualization/` などを除く。venv と `.git` を含む）、tiny の重み、元と 150 用の索引、MOSE の公式 train 全体（tuning の動画を含む）。150 の `git status` は、写さなかったファイルが「削除」に見えるので、run の manifest では dirty になる（学習に関わるファイルは下の md5 で一致を確かめた）。
- 最初の写しで `--exclude=data` などを repo の直下に限らずに書いたため、venv の `torch/utils/data` まで抜けた（145 で気づいた）。除く対象を直下だけにして写し直した。

## V0（150 の環境、12/1 15時ごろ）

- venv の PyTorch 2.10.0+cu128 が、150 の 3枚（`CUDA_DEVICE_ORDER=PCI_BUS_ID` で 0 = RTX PRO 4500 Blackwell、1・2 = RTX A4500）で動く。`PYTHONPATH=<150 の repo>` を付けると、`sam2`・`training` は 150 の写しから import される。
- 学習に関わるファイル（`sam2/`・`training/`・`experiments/short_clip/` の `.py`・`.yaml`・`.sh`・`.json`・`.txt`、tiny の重み、元の索引）の md5 の一覧が 142 と一致。150 用の索引の md5 も一致。
- RAM の空き 224 GB、`/dev/shm` 126 GB。

## V1（12/1 14時台、142 の CPU）

スクリプトと出力：[figures/2026-12-01-view-tiny-decoder-ft/](figures/2026-12-01-view-tiny-decoder-ft/)（`v1_dec.py`、`v1_dec.json`）。

| 項目 | 結果 |
|---|---|
| TC-dec と T-Ab の run の設定の違い | `min_obj_score_logits: -1.0`（追加）、`trainable_modules` に `sam_mask_decoder` を追加、condition・spec だけ（出力先のパスを除く）。adapter は softmax・image・窓15・τ=0.02、checkpointing なし |
| TB-dec と `B_decoder`（今の作業ツリーで組んだもの）の違い | 初期の重み（F0 → tiny）、Hiera の stages・global attention（tiny）、`min_obj_score_logits: -1.0`、condition・spec だけ |
| 150 用・パイロット用の違い | 150 用はデータの場所（4項目）と val-25 の `data_root`・`tuning_index` だけ。パイロットは `stop_after_steps: 30` だけ |
| TB-dec のモデル | tiny の重みが欠けも余りもなく読める。学習するのはデコーダの 131 テンソル（4,215,109 要素）だけ。画像エンコーダは固定、Hiera 26.849M |
| TC-dec のモデル | 欠けは Mamba の 46 個だけ。学習するのはデコーダ 131 ＋ Mamba 46（名前と形が T-Ab の checkpoint_22 と一致）。ほかに学習するものはない |
| 閾値など | 両方とも `min_obj_score_logits` −1.0、`samurai_mode` 偽 |

判定：合格（学習率・weight decay の群は、パイロットの manifest で確かめる）。

## V2 パイロット（12/1 14:57〜15:12、150、2本同時、Claude が実行）

- 150 の tmux `pilot_TB`（`CUDA_VISIBLE_DEVICES=1` = RTX A4500）と `pilot_TC`（`CUDA_VISIBLE_DEVICES=0` = RTX PRO 4500 Blackwell）で、`PYTHONPATH=<150 の repo>`・`CUDA_DEVICE_ORDER=PCI_BUS_ID` を付けて `experiments/short_clip/train.sh pilot_B_decoder_tiny_150`・`pilot_C_corr_decoder_tiny_nockpt_150` を同時に起動（起動直後のデバイス名で GPU を確認）。ログは 150 の `logs_150/`。run は 150 の `runs/short_clip/pilot_{B_decoder_tiny,C_corr_decoder_tiny_nockpt}_150/20261201T145737+0900_26268cd`（本番には使わない）。
- 両方とも学習前の val-25 → 30更新まで、エラー・NaN なしで終了（exit 0）。終わりに `terminate called without an active exception` が出る（142 のパイロットでは出ていない。終了の後で、結果には関係しないと見ている。本番の `check_run_done.py` で確かめる）。

| 項目 | TB-dec（A4500） | TC-dec（PRO 4500） |
|---|---|---|
| 学習前の val-25 | 25動画・64対象、J&F 0.7001（13.6分） | 25動画・64対象、J&F 0.7000（12.8分。T-Ab の学習前と同じ値） |
| optimizer の群（学習するもの） | デコーダ：lr 5e-6・decay 0.1 が 58、decay 0 が 73 | デコーダ：同じ 58・73。Mamba：lr 3e-4・decay 0.1 が 20、decay 0 が 26（10/27 の C と同じ分け方） |
| 学習するパラメータ | 4,215,109（デコーダ） | 4,785,672（デコーダ＋Mamba 570,563） |
| 1更新（ログの Batch Time、データ待ちを含む） | 定常 約0.65秒（平均 0.95秒） | 定常 約0.92秒（平均 1.19秒） |
| GPU メモリ | 4〜5 GB | 20〜23 GB |
| T-Ab 本番の先頭30更新との照合 | 動画・物体・フレーム・プロンプトの種類・修正するフレームは一致。画像の和は最後の桁だけ違う（GPU での足し算の順の違い。画像は同じ）。**クリックの点が30中9更新で違う**（box の点は一致） | すべて一致（クリックの点も一致）。loss は30中1つ一致 |

- クリックの点の違い：TB-dec は A4500、T-Ab と TC-dec は PRO 4500 で、正解マスクから最初のクリックを選ぶところが GPU の機種で変わったと見ている（未確認）。TB-dec と TC-dec は、クリックのプロンプトの約3割で違う点から学習することになる。

判定：合格。クリックの点の違いは、ユーザーと相談して「このまま別々の GPU で回し、限界として書く」と決めた（12/1。同じ PRO 4500 に2本を同居させる案は、終わるのが3〜5時ごろになるので選ばなかった）。

## 本学習（12/1 15:19 開始、150、Claude が起動）

- TB-dec：150 の tmux `train_TB`（RTX A4500、`CUDA_VISIBLE_DEVICES=1`）、`experiments/short_clip/train.sh B_decoder_tiny_150`、run `runs/short_clip/B_decoder_tiny_150/20261201T151913+0900_26268cd`。
- TC-dec：150 の tmux `train_TC`（RTX PRO 4500 Blackwell、`CUDA_VISIBLE_DEVICES=0`）、`experiments/short_clip/train.sh C_corr_decoder_tiny_nockpt_150`、run `runs/short_clip/C_corr_decoder_tiny_nockpt_150/20261201T151913+0900_26268cd`。
- どちらも `PYTHONPATH=<150 の repo>`・`CUDA_DEVICE_ORDER=PCI_BUS_ID`、起動直後のデバイス名で GPU を確認。ログは 150 の `logs_150/train_T{B,C}.log`。
- ここから先（見守り・評価・集計・記録）は、142 の Claude CLI「汎用ws」（tmux `general_cli`、Remote Control）に引き継いだ：[引き継ぎ文](figures/2026-12-01-view-tiny-decoder-ft/handoff_cli_prompt.md)。
- 15:23 に確認（汎用ws）：manifest は、TB-dec が RTX A4500・`CUDA_VISIBLE_DEVICES=1`・condition `B_decoder_tiny`・adapter なし・学習するパラメータ 4,215,109、TC-dec が RTX PRO 4500 Blackwell・`CUDA_VISIBLE_DEVICES=0`・condition `C_corr_decoder_tiny`・4,785,672。どちらも `CUDA_DEVICE_ORDER=PCI_BUS_ID`、24,662更新、初期の重み tiny（sha256 `7402e0d8…`）、学習の一覧の sha256 `72691999…`、固定したパラメータの sha256 `bceaa514…`（両方で同じ）、`resumed_at_step` 0。学習前の val-25 の途中。

## 評価の準備（12/1 15:20〜15:32、汎用ws）

出力のフォルダ：142 の `2025_03_aburatani_sam2_dt/results/m2_tiny_dec_20261201/`（142 では本体の `results/` へのリンク。141 も同じパス）。SAM2 repo のコードは編集していない。新しく作ったファイル：

| ファイル | 役割 |
|---|---|
| `prep_dec.py <TBdec\|TCdec>`（142 の tmux `decprep_TB`・`decprep_TC`） | 150 のログの `EXIT` を待つ（10分ごとに loss が有限か、tmux が生きているかを確かめる）→ 150 で `check_run_done.py` → `checkpoint_22.pt`・`manifest.json`・`config_resolved.yaml`（と `samples.jsonl` などの履歴）を 142・141 の `runs/short_clip/<同じ名前>/<同じ run>/` に写して sha256 を 150 と照合、checkpoint の step が 24662 → `compare_samples.py` で T-Ab と照合（TC-dec は全項目の一致、TB-dec は動画・物体・フレーム・プロンプトの種類・修正するフレームの一致を求め、クリックの点の違いは数える）→ `<cond>_ckpt.txt` を書いて `ready`。どこかで失敗したら `prep_<cond>.status` に `STOP:` を書いて止まる |
| `sched_dec.py`（142 の tmux `decsched`） | GPU の割り振り。条件ごとに、各ホストで最初に V3 → dancetrack0043（T-0 と同じ 14 ID・183フレーム、TC-dec は Mamba の更新回数が T-Ab と同じ、重みの sha256、A4000）→ 残りの系列。T-BS の評価の列がすべて終わるまでは 141 の GPU 0・1 だけを使う。T-BS の学習の最後の600更新から `chain_tbs.sh` が列を起動するまでは、141 の GPU 0・1 でも新しく起動しない（T-BS の列が空いた GPU を取れるように）。GPU は、1分おきの2回続けて「メモリ 500 MB 未満・使用率 0%・ほかのセッションの gpu-monitor の claim なし」のときだけ使う。失敗した系列は1回だけ回し直す |
| `run_job.sh` | 1ジョブ（V3 または1系列）を tmux で回す。GPU の機種の確認、空きメモリ 50 GB 待ち、`M2_ADAPTER_STATE_OFFLOAD` を外す。TB-dec は `--sam2_checkpoint`、TC-dec は `--trainer_checkpoint`。`last_yielded == num_frames − 1` のときだけ `complete` |
| `v3_check_dec.py` | spec の V3（本番と同じ組み立てと `load_extra_weights` の直後に確かめる） |
| `verify_dec.py` | 集計の前の完走の照合（50件）と TrackEval 用のリンク |

- 試運転（141 の A4000 ×2、15:27〜15:31。パイロットの `checkpoint_stopped.pt`（30更新）を `pilot_test/` に写して実行。本番には使わない）：V3 は、デコーダ 131 テンソルが checkpoint と全件一致し、公式の tiny から 131 テンソルすべてが変わっている（最大の変化 1.2e-4）。デコーダ以外の SAM2 の 340 テンソルは公式の tiny と一致。TC-dec の adapter は `v3_corr`・softmax・image・窓15・τ=0.02・64/128/256・`per_object_state=True`、46 テンソルが checkpoint と一致。`min_obj_score_logits` −1、`pred_obj_scores` 真、`samurai_mode` 偽。判定は「checkpoint の step が 24662 でない」ことだけで FAIL（パイロットなので想定どおり）。dancetrack0043 は両方とも 183 フレームを最後まで、14 ID（T-0 と同じ ID の集合）、TB-dec 2.5分・TC-dec 3.7分。TC-dec の Mamba の更新回数は T-Ab の `dancetrack0043_run.json` と同じ。
- 15:32 に `prep_dec.py` ×2 と `sched_dec.py` を起動した。

## TB-dec の学習の終了と V3（12/1 22:02〜22:09、汎用ws）

- 学習中は 10分ごとに確認し、loss は全更新で有限、tmux は生きていた。22:01 に `EXIT 0`。150 の `check_run_done.py` で正常終了（全更新の loss が有限、最後の checkpoint、最後の val-25、固定したパラメータが変わっていない）。
- `checkpoint_22.pt`：step 24662・epoch 22、sha256 `9fd34cf4531658dd2ef3fcb8ca99e4f01541cac24a43a629304141d874bbd28a`。142・141 の `runs/short_clip/B_decoder_tiny_150/20261201T151913+0900_26268cd/` に `manifest.json`・`config_resolved.yaml`・`checkpoints/checkpoint_22.pt` を写し、sha256 が 150 と一致（`TBdec_sha256.txt`）。
- val-25 の J&F（学習前 0.700）：0.737 → 0.723 → 0.727 → 0.725 → 0.718 → 0.730 → 0.738 → 0.725 → 0.726 → 0.725 → 最後 0.726（2 epoch ごと）。T-Ab は学習前 0.700 → 最後 0.714。
- T-Ab 本番との入力の照合（`TBdec_compare_samples.txt`、24,662更新）：動画・物体・フレーム・プロンプトの種類・修正するフレームはすべて一致。**クリックの点は、クリックのプロンプト 6,197更新のうち 6,032更新（97%）で違う**（mask 12,363・box 6,102 更新は点が一致または点なし）。画像の和は 8,193 更新で最後の桁が違う（GPU での足し算の順の違い）。本番の先頭30更新ではクリック 8更新のすべてで点が違う（V2 のパイロットの記録は「30更新中9更新」。1更新の違いは調べていない）。manifest の初期の重み・学習の一覧・`resumed_at_step`・更新数は T-Ab と同じ。
- V3（141 の A4000、`v3_check_TBdec_141-X9DAi.json`）：合格。デコーダ 131 テンソルが checkpoint と全件一致し、公式の tiny から 131 テンソルすべてが変わっている（最大の変化 0.0108）。デコーダ以外の SAM2 の 340 テンソルは公式の tiny と一致。adapter なし。`min_obj_score_logits` −1、`pred_obj_scores` 真、`samurai_mode` 偽。
- dancetrack0043（141 の A4000、3.0分、`check_0043_TBdec.json`）：183フレームを最後まで、14 ID（T-0 と同じ ID の集合）、重みの sha256 が上と一致。本番の出力として使う。
- 22:09 から残りの系列を 141 の GPU 0・1 で回している。

## TC-dec の学習の終了（12/1 23:38、汎用ws）

- 学習中の loss は全更新で有限。23:38 に `EXIT 0`。150 の `check_run_done.py` で正常終了。
- `checkpoint_22.pt`：step 24662・epoch 22、sha256 `d51fa8ff0f74c3ed847133ab53e092c25e3a584d6d5a2cbd1bb2e3770b7d3154`。142・141 の `runs/short_clip/C_corr_decoder_tiny_nockpt_150/20261201T151913+0900_26268cd/` に同じ配置で写し、sha256 が 150 と一致（`TCdec_sha256.txt`）。
- val-25 の J&F：0.700 → 0.727 → 0.728 → 0.685 → 0.668 → 0.714 → 0.733 → 0.723 → 0.716 → 0.684 → 0.719 → 最後 0.722。
- T-Ab 本番との入力の照合（`TCdec_compare_samples.txt`）：24,662更新のすべてで、動画・物体・フレーム・プロンプト・クリックの点・修正するフレーム・画像の和が一致。manifest の adapter は softmax・image・窓15・τ=0.02・64/128/256・checkpointing なし。
- TB-dec の評価は 23:32 までに 13系列（0043 を含む）を起動。T-BS の学習が最後の600更新に入ったので（23:37ごろ）、`sched_dec.py` は 141 の GPU 0・1 でも新しいジョブを止め、`chain_tbs.sh` が T-BS の列を起動するのを待つ。

## T-BS の列の待ちと評価の再開（12/2 00:07〜01:43、汎用ws）

- TB-dec は 23:41 までに 16系列（0043 を含む）が complete。00:07 に `chain_tbs.sh` が T-BS の列を起動し（141 の GPU 0・1 も使う、設計どおり）、汎用ws はそのあいだ新しいジョブを起動しなかった。研究ws の claim（141 の GPU 0〜2、142 の GPU 0・1）があるあいだも使わなかった。
- 01:41:57 に T-BS の最後の列（141 の GPU 0、0026）が終わり、01:42 に研究ws の claim が外れたのを確かめてから、141 の GPU 0〜2 と 142 の GPU 0・1 を claim（汎用ws_eval_dec_141・142）し、01:43 に評価を再開した。

## TC-dec の V3 と dancetrack0043（12/2 01:44〜02:00、汎用ws）

- V3（142 の PRO 4500 `v3_check_TCdec_142-X10DAi.json`、141 の A4000 `v3_check_TCdec_141-X9DAi.json`）：両方とも合格。checkpoint の step 24662・epoch 22。デコーダ 131 テンソルが checkpoint と全件一致し、公式の tiny から 131 テンソルすべてが変わっている（最大の変化 0.0114）。デコーダ以外の SAM2 の 340 テンソルは公式の tiny と一致。adapter は `CorrespondencePyramidAdapter`（`v3_corr`）・softmax・image・窓15・τ=0.02・64/128/256・`per_object_state=True`、46 テンソルが checkpoint と一致、state offload なし。`min_obj_score_logits` −1、`pred_obj_scores` 真、`samurai_mode` 偽。
- TB-dec の V3 も 142（A4000、`v3_check_TBdec_142-X10DAi.json`）で合格（141 と同じ値）。
- dancetrack0043（141 の A4000、4.1分、`check_0043_TCdec.json`）：183フレームを最後まで、14 ID（T-0 と同じ ID の集合）、Mamba の更新回数が T-Ab と同じ、重みの sha256 が上と一致。本番の出力として使う。
- TC-dec の1系列は 10〜31分で、TB-dec（5〜16分）のおよそ2倍かかる。

## 本評価（12/1 22:05〜12/2 03:37、汎用ws）

- `sched_dec.py` が 50件（25系列×2条件）をすべて `0 complete` で終えた（03:37 `all finished`、失敗・回し直しなし）。
  - TB-dec：23系列を A4000（141 に 21系列、142 に 2系列）、0041・0094 を 142 の PRO 4500（`TBdec_pro4500`）。1系列 5〜16分。
  - TC-dec：23系列を A4000（141 に 17系列、142 に 6系列）、0041・0094 を 142 の PRO 4500（`TCdec_pro4500`）。1系列 8〜31分。
- 141 の出力を 142 の `results/m2_tiny_dec_20261201/from141/{TBdec,TCdec,status}/` に複製した（142 の出力とのファイル名の重なりなし、全ファイルの sha256 が 141 と一致）。03:40 に GPU の claim を外した。
- 完走の照合（`verify_dec.py`、`verify_dec.txt`）：50件すべてで、出力が1か所だけ、ジョブの状態が `0 complete`、フレーム数が 11/27 の T-0 と同じ、`last_yielded == num_frames − 1`、GPU（A4000、0041・0094 は PRO 4500）、重みの sha256（TB は `sam2_checkpoint_sha256`、TC は `trainer_checkpoint_sha256`）、state offload なし、Mamba の有無（TC だけ更新回数あり）。問題 0件。
- `trackeval25/tiny_{T0,TAb}/data` は 11/27 と同じリンク先（25系列すべて照合）、`tiny_{TBdec,TCdec}/data` は今回の出力（0041・0094 は `*_pro4500`）。TrackEval は 11/27 と同じ設定（`trackeval.log` の Eval Config が、評価するフォルダと条件の名前を除いて 11/27 と一致）。**T-0・T-Ab の `pedestrian_summary.txt`・`pedestrian_detailed.csv` は 11/27 とまったく同じ**（HOTA 53.51・53.26）。
- paired bootstrap は 11/27 の `paired_boot3.py` をそのまま写して、5つのペアを1回で回した（全ペアで同じ引き直し、`trackeval25/paired_boot.txt`）。T-Ab − T-0 の行は 11/27 の値を再現した。

## 結果（12/2）

tiny の SAM2（画像エンコーダは固定）のデコーダと Mamba を MOSE で学習し、DanceTrack にそのまま当てた結果、単一 seed、閾値 −1。

| DanceTrack val 25系列 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| T-0（tiny の SAM2、学習なし） | 53.51 | 48.09 | 59.92 | 61.15 | 1580 |
| T-Ab（SAM2 を固定し Mamba だけを学習） | 53.26 | 47.63 | 59.85 | 60.98 | 1510 |
| TB-dec（デコーダだけを学習） | **55.95** | 49.93 | 63.00 | 63.80 | 1387 |
| TC-dec（デコーダと Mamba を学習） | 54.62 | 48.88 | 61.34 | 63.22 | 1487 |

TrackEval でまとめた値の差：

| 差 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| **TC-dec − TB-dec（主な比較）** | **−1.33** | −1.06 | −1.66 | −0.58 | +100 |
| TB-dec − T-0 | +2.44 | +1.85 | +3.08 | +2.66 | −193 |
| TC-dec − T-Ab | +1.36 | +1.24 | +1.49 | +2.24 | −23 |
| （参考）TC-dec − T-0 | +1.11 | +0.79 | +1.42 | +2.08 | −93 |

系列ごとの差の平均 [95%区間]（paired bootstrap 10,000回・seed 123、25系列、全ペアで同じ引き直し）と、B が上（IDSW は減）だった系列の数：

| 差 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| **TC-dec − TB-dec** | **−0.94 [−3.04, +1.15]**（9/25） | −0.88 [−3.36, +1.56]（10/25） | −1.15 [−3.40, +1.10]（10/25） | −0.11 [−2.76, +2.44]（11/25） | +4.0 [−0.9, +9.0]（減 10/25、増 14/25） |
| TB-dec − T-0 | +2.25 [+0.57, +4.00]（20/25） | +1.80 [+0.11, +3.51]（18/25） | +2.64 [+0.54, +5.01]（18/25） | +2.20 [+0.20, +4.28]（19/25） | −7.7 [−13.1, −2.9]（減 20/25、増 3/25） |
| TC-dec − T-Ab | +1.59 [−0.45, +3.74]（17/25） | +1.22 [−0.69, +3.13]（13/25） | +1.83 [−1.20, +5.15]（16/25） | +2.29 [+0.01, +4.57]（18/25） | −0.9 [−6.9, +5.8]（減 15/25、増 10/25） |
| （参考）TC-dec − T-0 | +1.31 [−1.09, +3.61]（16/25） | +0.92 [−1.74, +3.62]（15/25） | +1.49 [−1.25, +4.23]（14/25） | +2.09 [−0.97, +5.02]（16/25） | −3.7 [−9.8, +1.9]（減 14/25、増 9/25） |

- 系列ごとの HOTA の差（TC-dec − TB-dec）は −15.98（0010）〜 +13.62（0035）。0010 は T-Ab − T-0 でもいちばん下がった系列（−9.99）、TC-dec − T-0 でも −13.51。
- MOSE の val-25 の J&F（最後）：TB-dec 0.726、TC-dec 0.722、T-Ab 0.714（学習前はどれも 0.700）。

## 読み取り

- **主な比較（TC-dec − TB-dec）**：HOTA −1.33（系列平均 −0.94 [−3.04, +1.15]、上がったのは 25系列中 9系列）。区間は0を含み、デコーダを学習する条件で Mamba も一緒に学習しても HOTA は上がらなかった。点推定はマイナスで、DetA・AssA・IDF1 も同じ向き（どれも区間は0を含む）。
- **TB-dec − T-0**：デコーダだけを MOSE で追加学習すると HOTA +2.44（系列平均 +2.25 [+0.57, +4.00]、20/25 系列で上）。5つの指標すべてで区間が0を含まない。今回の4条件で差がはっきりしたのはこの比較だけ。
- **TC-dec − T-Ab**：HOTA +1.36（+1.59 [−0.45, +3.74]、17/25）。Mamba の学習のときにデコーダも更新できるようにすると上がる向きだが、区間は0を含む（IDF1 だけ区間の下端が +0.01）。
- 11/27 の先生の質問（tiny でも全部学習したら 59 ぐらいか）に対しては、デコーダまでの学習では TB-dec 55.95・TC-dec 54.62 で、small の S-Ab 59.81 には届かない。ただし今回は画像エンコーダを固定しており、F0 の作り方（SAM2 全体を軌跡全体で追加学習）とは違うので、「全部学習したら」の答えにはならない。
- tiny では、Mamba を足した効果（T-Ab − T-0 −0.25、TC-dec − TB-dec −1.33）はどちらも上がらず、上がったのはデコーダの学習の分だった。small の S-Ab − S-F0（+2.30）とは比較の作りが違う（small は両条件で SAM2 が同じ F0、TB と TC の最後のデコーダは同じではない）ので、並べて「tiny では効かない」とまでは言えない。

## 限界

- TB-dec は RTX A4500、TC-dec は RTX PRO 4500 で学習した（150 の PRO 4500 が1枚だけのため）。
- TB-dec はクリックのプロンプトの点が T-Ab・TC-dec と違う（クリックの 6,197更新のうち 6,032更新。動画・物体・フレーム・プロンプトの種類・修正するフレームは一致）。主な比較の差には、Mamba の有無のほかにこの違いも入っている。
- small の S-Ab − S-F0（+2.30）とは同じ差ではない。
- 単一 seed。区間は1つの学習 seed での系列間のばらつきだけを表す。
- 0041・0094 は PRO 4500、ほかの 23系列は A4000 で推論した（T-0・T-Ab と同じ分け方）。

## 後処理ありで回し直した結果（12/10）

上の結果は閾値 −1・穴埋めの後処理なし（`sam2/_C.so` が読めなかった期間の run）。MTG の数字をそろえるため、4条件を閾値 0・後処理ありで回し直した（手順と確かめは[候補マスクの分析ログ](2026-12-08-candidate-gt-coverage.md)の 12/09〜12/10 の節。0041・0094 は 150 の PRO 4500）。MTG ではこちらの数字を使う。

| DanceTrack val 25系列（閾値 0、後処理あり） | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| T-0（tiny の SAM2、学習なし） | 53.90 | 48.28 | 60.50 | 61.85 | 1485 |
| T-Ab（SAM2 を固定し Mamba だけを学習） | 53.52 | 47.76 | 60.27 | 61.45 | 1437 |
| TB-dec（デコーダだけを学習） | **56.05** | 50.00 | 63.14 | 64.28 | 1319 |
| TC-dec（デコーダと Mamba を学習） | 55.22 | 49.67 | 61.66 | 63.88 | 1387 |

| 差 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| **TC-dec − TB-dec（主な比較）** | **−0.84** | −0.33 | −1.48 | −0.40 | +68 |
| TB-dec − T-0 | +2.15 | +1.73 | +2.64 | +2.43 | −166 |
| TC-dec − T-Ab | +1.70 | +1.91 | +1.40 | +2.44 | −50 |
| （参考）TC-dec − T-0 | +1.32 | +1.40 | +1.16 | +2.04 | −98 |

系列ごとの差の平均 [95%区間]（`paired_boot3.py` をそのまま使用、10,000回・seed 123、全ペアで同じ引き直し。`figures/2026-12-02-tbs-gain-analysis/paired_boot_fill.txt`）：

| 差 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| **TC-dec − TB-dec** | **−0.32 [−1.96, +1.42]**（上 10/25） | +0.32 [−1.58, +2.40] | −1.01 [−2.90, +0.96] | +0.11 [−2.07, +2.39] | +2.72 [−1.96, +7.60] |
| TB-dec − T-0 | +1.98 [+0.21, +3.71]（上 17/25） | +1.69 [−0.20, +3.56] | +2.27 [+0.11, +4.75] | +2.34 [+0.23, +4.39] | −6.64 [−12.28, −0.96] |
| TC-dec − T-Ab | +1.84 [−0.27, +3.95]（上 16/25） | +1.74 [−0.32, +3.95] | +1.82 [−1.27, +5.14] | +2.36 [+0.16, +4.50] | −2.00 [−8.20, +5.16] |
| （参考）TC-dec − T-0 | +1.65 [−0.19, +3.53]（上 15/25） | +2.01 [−0.19, +4.43] | +1.26 [−0.83, +3.46] | +2.45 [+0.05, +4.89] | −3.92 [−9.00, +1.64] |

- 読み取りは閾値 −1・後処理なしのときと同じ：上がったのはデコーダを学習した分で（TB-dec − T-0 は HOTA・AssA・IDF1・IDSW で区間が0を含まない）、Mamba を足しても上がらない（TC-dec − TB-dec は区間が0を含み、点推定はマイナス）。
- 主な比較の差は −1.33 → −0.84 に縮んだ。1回ずつの run なので、後処理による差かは分からない。
- 系列ごとの HOTA の差（TC-dec − TB-dec）は −9.06（0010）〜 +13.84（0035）。0010 がいちばん下がるのは変わらない。
- MOSE の val-25 の J&F は後処理の影響を受けない（MOSE の評価は logit を 0 で切るだけ）ので、上の値のまま。
