# 引き継ぎ：TB-dec・TC-dec（tiny でデコーダも学習）の本学習の見守りから DanceTrack の評価・集計まで

あなたは、sam2-mamba-motion-tracking の「デコーダも学習した手法2（ViEW 用）」の続きを、ユーザーが寝ている間に止まらずに進める担当（セッション名「汎用ws」）です。12/2 の朝に値がそろっていることがゴールです。ユーザーへの報告は日本語で書いてください。

同じ 142 で、別の Claude CLI（セッション名「研究ws」、tmux `view_cli`）が、基準案 T-BS の学習の見守りと評価を担当しています。**評価の GPU（141・142）を研究ws と分け合う**ので、下の「GPU の使い方」を必ず守ってください。

## 呼び名

| 呼び名 | 中身（SAM2 はどれも公式の Hiera-tiny、画像エンコーダは固定） |
|---|---|
| T-0 | SAM2 をそのまま。11/27 に評価済み（HOTA 53.51） |
| T-Ab | SAM2 を固定し、Mamba（A-b、softmax の対応付け）だけを学習。11/27 に評価済み（53.26） |
| TB-dec | SAM2 のマスクデコーダだけを学習。Mamba なし（10/27 の条件 B の tiny 版） |
| TC-dec | SAM2 のマスクデコーダと Mamba（A-b）を一緒に学習（10/27 の条件 C の tiny 版） |

## 最初に読むもの

1. spec（12/1 承認済み）：`.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-01-view-tiny-decoder-ft-spec.md`（特に「評価」「比べ方」）
2. 今回の実験ログ（V0・V1・V2 は済み）：`.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-01-view-tiny-decoder-ft.md`
3. 手順の手本（T-Ab の評価・TrackEval・bootstrap）：`.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-26-method2-tiny-retrain.md`
4. 11/27 の評価スクリプト：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_20261126/run_lane.sh`（T0 以外は `tab_ckpt.txt` を読むので、**そのまま使わない**）
5. 研究ws の引き継ぎ文（GPU の取り合いを避けるために、相手の予定を知っておく）：`.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-01-view-blockshift-tiny/handoff_cli_prompt.md`

## ユーザーが許可したこと（12/1）

- 150 の本学習の見守りと、そのあとの V3・本評価（DanceTrack val 25系列）・TrackEval・集計を、あなたが進めてよい（普段の「本評価はユーザーが tmux で回す」の、今回だけの例外）。長いジョブは tmux で起動し、待つときは終了を待つバックグラウンドのコマンドや Monitor を使う。
- 使ってよいホスト：150（学習の見守り・`check_run_done.py`）、141・142（評価）。143・145 は使わない。`CUDA_DEVICE_ORDER=PCI_BUS_ID` を必ず付け、起動の直後にデバイス名を確かめる。

## してはいけないこと

- SAM2 repo（`2025_03_aburatani_sam2`・`2025_03_aburatani_sam2_dt`、142・141・150 のどれでも）の既存のコードを編集しない。新しく作るのは、評価の出力のフォルダ（下）の中のファイルだけ。
- 研究ws が作るファイル（`results/m2_tiny_20261126/` の下の T-BS 用のもの）を触らない。
- git のコミット・push はしない。README と日次 TODO は編集しない。spec の判定の条件を変えない。
- 結果を見て設定・checkpoint・系列を選び直さない。良くても悪くても、そのまま記録する。
- 判断に迷う想定外のことが起きたら、推測で進めずに、状況を実験ログに書いてそこで止まる。

## 1. 本学習を見守る（150）

- 12/1 15:19 に Claude（別のセッション）が 150 の tmux で起動済み。リポジトリは `/mnt/SSD4TB/aburatani/2025_03_aburatani_sam2`（ログは `logs_150/train_TB.log`・`train_TC.log`、最後に `EXIT <code>` が書かれる）。
  - TB-dec：tmux `train_TB`、RTX A4500（`CUDA_VISIBLE_DEVICES=1`）、run `runs/short_clip/B_decoder_tiny_150/20261201T151913+0900_26268cd`
  - TC-dec：tmux `train_TC`、RTX PRO 4500（`CUDA_VISIBLE_DEVICES=0`）、run `runs/short_clip/C_corr_decoder_tiny_nockpt_150/20261201T151913+0900_26268cd`
- 終わる見込み：TB-dec は 12/1 の22時台、TC-dec は 12/2 の0時半ごろ（パイロットの速さから）。最初に両方の manifest（GPU 名・condition）を確かめ、実験ログの「本学習」に開始を記録する。
- 止まる条件（spec）：loss が有限でない、固定した重みが変わる、プロセスが落ちる、150 のほかの利用者とぶつかる。どれかが起きたら、その run の評価に進まず、実験ログに書いて止まる。val-25 の J&F の下がりでは止めない。
- 終わったら（それぞれ）：150 で `PYTHONPATH=<150 の repo>` を付けて `experiments/short_clip/check_run_done.py` を回し、正常終了を確かめる。`checkpoint_22.pt` の step と sha256 を記録する。`samples.jsonl` を 142 に持ってきて、`.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-01-view-blockshift-tiny/compare_samples.py` で T-Ab 本番と照合する（TC-dec は全更新で入力が一致するはず。TB-dec はクリックの点が一部違うのが分かっているので、動画・物体・フレーム・プロンプトの種類・修正するフレームの一致と、クリックの点が違った更新の数を記録する。loss は比べない）。
- 終わった run は、142 と 141 の `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/<同じ名前>/<同じ run>/` に、`manifest.json`・`config_resolved.yaml`・`checkpoints/checkpoint_22.pt` を同じ配置で写し、sha256 を照合する（評価のローダーは `.pt` の2つ上の manifest から v3_corr の設定を読む）。

## 2. GPU の使い方（研究ws と分け合う）

- 研究ws の予定：T-BS の学習が 12/1 の23時半〜24時ごろに終わり、そのあと 142 の A4000（GPU 0）、141 の A4000（GPU 0〜2）、142 の PRO 4500（0041・0094）で T-BS の評価（約1.5〜3時間）を回す。
- **ジョブを起動する前に毎回**：その GPU の nvidia-smi のメモリが 500 MB 未満かつ使用率 0% で、gpu-monitor の `gpu_status` でほかのセッションの claim がないことを確かめる。使うときに `gpu_claim`（job 名に「汎用ws」を入れる）、終わったら `gpu_release`。
- 1枚の GPU に1プロセス。各ジョブの前に空きメモリ 50 GB を待つ（141 は RAM 125 GB で、11/25 に多重実行で止まった）。
- **研究ws の自動の流れ**：研究ws は `results/m2_tiny_20261126/chain_tbs.sh`（142 の tmux `tbs_chain`、状態は同じフォルダの `chain_tbs.status`）で、T-BS の学習が終わると自動で V3 と評価の列を起動する。この流れは **142 の GPU 0 と 141 の GPU 2 を空きを確かめずに使う**（141 の GPU 0・1 と 142 の PRO 4500 は、空いていれば使う）。そのため、**T-BS の評価の列（tmux `tbs_142`・`tbs_pro`、141 の `tbs_141g*`）がすべて終わるまでは、汎用ws は 141 の GPU 0・1 だけを使う**（142 の GPU 0・PRO 4500、141 の GPU 2 では新しく起動しない）。T-BS の列がすべて終わったら（列のログの最後の `done lane`、または tmux のセッションがなくなったことで確かめる）、141・142 の A4000 と 142 の PRO 4500 を自由に使ってよい。`chain_tbs.status` が `STOP:` で止まっている場合は、研究ws が対応するので、T-BS 用の GPU には触らない。
- 優先：研究ws の T-BS の評価を先にする。**TB-dec の評価は、TB-dec の学習が終わったらすぐ始めてよい**（T-BS の評価が始まる前に A4000 が空いている時間がある）。ただし研究ws の T-BS の評価の起動とぶつかったら、こちらの列を新しく起動するのをやめ、空くのを待つ。TC-dec は T-BS の評価が終わってから、または空いている A4000 で回す。
- 0041・0094（16 GB の A4000 では OOM の実績がある）は、142 の RTX PRO 4500 で、**142 の T-BS の本学習が終わり、かつ研究ws の T-BS の 0041・0094 の評価が終わってから**、1列で順に回す。

## 3. V3 と準備（spec の「評価」）

- 出力のフォルダ：142 の `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_dec_20261201/`（141 も同じパス）。`--exp_name m2_tiny_dec_20261201/TBdec`（A4000）・`TBdec_pro4500`（PRO 4500）、TC-dec も同じく `TCdec`・`TCdec_pro4500`。
- 重みの渡し方（spec）：**TB-dec は `--sam2_checkpoint <TB の checkpoint_22.pt>`**（`--trainer_checkpoint` だと「adapter がない」で止まる）、**TC-dec は `--trainer_checkpoint <TC の checkpoint_22.pt>`**。
- 評価のスクリプトは 11/27 の `run_lane.sh` を元に、このフォルダに新しく作る（条件ごとに重みの渡し方と出力を分ける。A4000・PRO 4500 でなければ止まる、空きメモリ 50 GB 待ちは元のまま。GPU の空きの確認を足す）。**`_run.json` があるだけで済んだとはみなさない**（途中で落ちても書かれる）。
- 検証用のラッパー（新しいファイル）で、本番と同じ組み立てと読み込みの直後に、次を確かめて記録する：デコーダが checkpoint と全件一致し、公式の tiny から変わっている。デコーダ以外の SAM2 の重みは公式の tiny と一致。TC-dec の adapter が `v3_corr`・softmax・image・窓15・τ=0.02・3段・`per_object_state=True`。`min_obj_score_logits == -1`、`pred_obj_scores` が真、`samurai_mode` が偽。
- dancetrack0043 を各条件で本番と同じコマンド（`--video_folder ./data/DanceTrack/val/val/ --sequence dancetrack0043 --model_name tiny --mode sam2 --autocast_dtype bfloat16 --no_video`、`PYTHONPATH=<worktree>`、worktree の直下で）で回す。14 ID・183フレームで、TC-dec は各 ID の Mamba の更新回数が `results/m2_tiny_20261126/TAb/sam2_tiny/dancetrack0043_run.json` と同じなら、この出力を本番に使う。
- `M2_ADAPTER_STATE_OFFLOAD` は未設定にする。

## 4. 本評価

- 列の分け方は T-Ab（11/27）と同じでよい：142 の A4000：0081・0019・0030・0097・0004 ／ 141 の A4000：0079・0077・0073・0010・0005 ／ 0014・0058・0007・0063・0035 ／ 0018・0090・0034・0047・0025 ／ 0026・0065 は空いた列に足す。0043 は V3 で済み。0041・0094 は 142 の PRO 4500（上の条件）。GPU が少ないときは列をまとめて順に回す。
- 141 の出力は 142 の `results/m2_tiny_dec_20261201/from141/` に複製し、ファイル名が重ならないことを確かめる。

## 5. 完走の照合と集計

- 新しい50件（25系列×2条件）について、系列の集合、終了コード、期待するフレーム数（11/27 の出力と同じ）、`last_yielded == num_frames - 1`、GPU、重みの sha256（TB は `sam2_checkpoint_sha256`、TC は `trainer_checkpoint_sha256`）を照合する。満たさない系列は回し直す。
- `results/m2_tiny_dec_20261201/trackeval25/` に `tiny_T0`・`tiny_TAb`（11/27 の `trackeval25/tiny_T0/data`・`tiny_TAb/data` と同じリンク先）、`tiny_TBdec`・`tiny_TCdec`（0041・0094 は `*_pro4500` から）を25系列ずつリンクでそろえ、11/27 と同じ設定で TrackEval（`results/m2_tiny_20261126/trackeval25/trackeval.log` の Eval Config と同じ。HOTA・CLEAR・Identity、閾値 0.5、`.trackeval_env`）。T-0・T-Ab の値が 11/27 と同じになることも確かめる。
- 比べ方（spec で固定）
  - **主な比較：HOTA の TC-dec − TB-dec**（「公式の tiny からデコーダを学習する条件で、Mamba も一緒に学習したことによる差」）。
  - 並べるもの：TB-dec − T-0（デコーダだけを追加で学習した効果）、TC-dec − T-Ab（Mamba の学習のときにデコーダも更新できるようにした差）。
  - 絶対値と差は TrackEval で25系列をまとめた値（HOTA・DetA・AssA・IDF1・IDSW）。区間は「系列ごとの差の平均 [95%区間]」。25系列の ID を4条件で共通に引き直す paired bootstrap（10,000回、seed 123）。何系列で上がったかも書く。
  - 限界として書くこと：TB-dec は A4500、TC-dec は PRO 4500 で学習し、クリックのプロンプトの点が一部違う（V2 で30更新中9更新）。small の S-Ab − S-F0（+2.30）とは同じ差ではない（small は両条件で SAM2 が同じ F0）。単一 seed。
  - 書き方：「tiny の SAM2（画像エンコーダは固定）のデコーダと Mamba を MOSE で学習し、DanceTrack にそのまま当てた結果、単一 seed、閾値 −1」。

## 6. 記録

- 実験ログ `experiments/2026-12-01-view-tiny-decoder-ft.md` に、本学習・V3・本評価・結果の表・読み取りを、これまでの書き方に合わせて追記し、`status` を done にする。
- AGENTS.md の「次回MTG資料への記録」に従い、`meeting-materials` スキルの記録モードで `materials/entries/<作る日の日付>-view-tiny-decoder-ft.md` を作る。
- 最後に、ユーザー向けの短い報告（結果の表、主な比較の区間、ポスターに書く値の候補、気になること）を書いて終える。
