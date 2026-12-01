# 引き継ぎ：T-BS（基準案・Hiera-tiny）の本学習の見守りから DanceTrack の評価・集計まで

あなたは、sam2-mamba-motion-tracking の「段階1-ViEW」の続きを、ユーザーが寝ている間に止まらずに進める担当です。12/2 の朝に値がそろっていることがゴールです。ユーザーへの報告は日本語で書いてください。

## 最初に読むもの

1. spec の「段階1-ViEW」の節（12/1 承認済み）：`.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-11-17-alignment-correspondence-adapter-spec.md`
2. 今回の実験ログ（V1・V2 は合格済み）：`.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-01-view-blockshift-tiny.md`
3. 手順の手本（T-Ab の評価・TrackEval・bootstrap）：`.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-26-method2-tiny-retrain.md`
4. 11/27 の評価スクリプト：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_20261126/run_lane.sh`（T0 以外は `tab_ckpt.txt` を読むので、**そのまま使わない**）

## ユーザーが許可したこと（12/1）

- 本学習の見守りと、そのあとの V3・本評価（DanceTrack val 25系列）・TrackEval・集計を、あなたが起動して進めてよい（普段の「本評価はユーザーが tmux で回す」の、今回だけの例外）。
- 長いジョブは tmux のセッションで起動する（あなたのセッションが止まってもジョブが続くように）。待つときは、終了を待つバックグラウンドのコマンドや Monitor を使う。
- 使ってよい GPU：142 の RTX A4000（nvidia-smi の 0）、141 の RTX A4000（GPU 2。GPU 0・1 は、メモリ 500 MB 未満かつ使用率 0% のときだけ）、142 の RTX PRO 4500（nvidia-smi の 1。**本学習が終わってから**、dancetrack0041・0094 だけ）。143・145 は使わない（145 は別の作業で使う）。`CUDA_DEVICE_ORDER=PCI_BUS_ID` を必ず付け、起動の直後にデバイス名を確かめる（PyTorch と nvidia-smi で番号の並びが逆になる）。
- GPU を使い始めたら gpu-monitor の `gpu_claim`、終わったら `gpu_release` を呼ぶ（使える場合）。

## してはいけないこと

- SAM2 repo（`2025_03_aburatani_sam2`・`2025_03_aburatani_sam2_dt`）の既存のコードを編集しない。新しく作るのは `results/m2_tiny_20261126/` の下のファイル（列の一覧、T-BS 用の評価スクリプト、検証用のラッパー、集計）だけ。
- git のコミット・push はしない。README と日次 TODO は編集しない（別のチャットで更新する）。spec の判定の条件を変えない。
- 結果を見て設定・checkpoint・系列を選び直さない。良くても悪くても、そのまま記録する。
- 判断に迷う想定外のこと（下の「止まる条件」以外も含む）が起きたら、推測で進めずに、状況を実験ログに書いてそこで止まる。

## 手順

### 1. 本学習を見守る

- run は `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/BS_tiny_nockpt/20261201T142711+0900_26268cd/`（ユーザーが 142 の tmux `sam2` で `CUDA_VISIBLE_DEVICES=1 experiments/short_clip/train.sh BS_tiny_nockpt` を 12/1 14:27 に起動。約9.1時間）。最初に manifest の GPU 名・condition・adapter を確かめ、実験ログの「本学習」に開始を記録する。
- 学習の見込みの終了は 12/1 の23時半〜24時ごろ。待っている間に、手順 3 の「再利用の確認」と手順 4 の列の準備を済ませておく（GPU を使う確認は、学習と別の GPU で）。
- 止まる条件（spec）：loss が有限でない、固定した重みが変わる、プロセスが落ちる。どれかが起きたら、評価に進まず実験ログに書いて止まる。val-25 の J&F の下がりでは止めない。
- 終わったら：`experiments/short_clip/check_run_done.py` で正常終了を確かめる。`experiments/figures/2026-12-01-view-blockshift-tiny/compare_samples.py <run>`（SAM2 repo の直下で venv の python で実行）で、全更新の入力が T-Ab と一致することを確かめる（loss の一致は求めない）。`checkpoint_22.pt` の sha256 を記録する。

### 2. checkpoint を各ホストにそろえる

- 評価のローダーは `.pt` の2つ上の `manifest.json` から blockshift の設定を読む。141 にも同じパス（`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/BS_tiny_nockpt/<run>/`）に `checkpoints/checkpoint_22.pt`・`manifest.json`・`config_resolved.yaml` を複製し、sha256 を照合する。

### 3. V3 と、既存の出力の再利用の確認（spec の V3）

- 検証用のラッパー（新しいファイル）で、本番と同じ組み立てと `--trainer_checkpoint` の読み込みの直後に、次を確かめて記録する：adapter が `v3_corr`・blockshift・image・窓15・k=9・bilinear・3段・`per_object_state=True`、SAM2 の部分が公式の tiny と一致、`min_obj_score_logits == -1`、`pred_obj_scores` が真、`samurai_mode` が偽。
- dancetrack0043 を本番と同じコマンドで 142 の A4000 で回す：`--video_folder ./data/DanceTrack/val/val/ --sequence dancetrack0043 --model_name tiny --mode sam2 --autocast_dtype bfloat16 --no_video --exp_name m2_tiny_20261126/TBS --trainer_checkpoint <checkpoint_22>`（`PYTHONPATH=<worktree>`、worktree の直下で）。14 ID・183フレーム、各 ID の Mamba の更新回数が `TAb/sam2_tiny/dancetrack0043_run.json` と同じなら、この出力を本番に使う。
- 再利用の確認：142・141 で実際に import する worktree の `.py`（`demo/` を除く）・tiny の推論の YAML の md5 が両ホストで一致し、11/27 の評価のあとに変わっていない（mtime）こと、`M2_ADAPTER_STATE_OFFLOAD` が未設定であることを確かめる。確かめきれなければ、A4000 で T-Ab の dancetrack0043 を `--exp_name` を別にして回し直し、保存済みの `TAb/sam2_tiny/dancetrack0043.txt` とバイト単位で比べる（約4分。1系列での確認と記録する）。

### 4. 本評価

- T-BS 用の評価スクリプトを `run_lane.sh` を元に新しく作る（例：`run_lane_tbs.sh`）。checkpoint は `tbs_ckpt.txt` から読み、出力は `TBS/sam2_tiny/`（A4000）と `TBS_pro4500/sam2_tiny/`（PRO 4500）。A4000・PRO 4500 でなければ止まる、空きメモリ 50 GB 待ち、は元のまま。**`_run.json` があるだけで済んだとはみなさない**（途中で落ちても書かれる）。済んだかは `last_yielded == num_frames - 1` で判定する。
- 列の分け方は T-Ab と同じでよい（0043 は V3 で済み）：
  - 142 の A4000：0081・0019・0030・0097・0004
  - 141 の A4000：0079・0077・0073・0010・0005 ／ 0014・0058・0007・0063・0035 ／ 0018・0090・0034・0047・0025（GPU 2 のほか、空いていれば GPU 0・1。空いていなければ GPU 2 で順に）
  - 0026・0065 は空いた列に足す
  - 0041・0094：142 の PRO 4500 で、学習が終わってから1列で順に
- 手法2は ID ごとの state を GPU に持つので、1枚の GPU に1プロセス。
- 141 の出力は 142 の `results/m2_tiny_20261126/from141/` に複製し、ファイル名が重ならないことを確かめる。

### 5. 完走の照合と集計

- 集計の前に、25系列の名前、終了コード、checkpoint の sha256、方式（blockshift）、GPU、`last_yielded == num_frames - 1` を照合する。満たさない系列は回し直す。
- `trackeval25/tiny_TBS/data/` に25系列をリンクでそろえ（0041・0094 は `TBS_pro4500` から）、11/27 と同じ設定で TrackEval（`trackeval25/trackeval.log` の Eval Config と同じ。HOTA・CLEAR・Identity、閾値 0.5、`.trackeval_env`）。
- 比べ方（spec で固定）：
  - **主な比較は HOTA の T-BS − T-Ab**。T-BS − T-0 は手法全体の比較として並べる。
  - 絶対値と差は、TrackEval で25系列をまとめた値（HOTA・DetA・AssA・IDF1・IDSW）。
  - 区間は「系列ごとの差の平均 [95%区間]」。25系列の ID を3条件で共通に引き直す paired bootstrap（10,000回、seed 123）。何系列で上がったかも書く。
  - 書き方は spec の「書き方」のとおり（条件を結論と同じ行に書く。ポスターの 51.27 ではなく T-0 53.51 と比べる）。

### 6. 記録

- 実験ログ `experiments/2026-12-01-view-blockshift-tiny.md` に、本学習・V3・再利用の確認・本評価・結果の表・読み取りを、これまでの書き方に合わせて追記する。`status` を done にする。
- AGENTS.md の「次回MTG資料への記録」に従い、`meeting-materials` スキルの記録モードで `materials/entries/2026-12-02-view-blockshift-tiny.md` を作る（日付は作る日に合わせる）。
- 最後に、ユーザー向けの短い報告（結果の表、主な比較の区間、ポスターに書く値の候補、気になること）を書いて終える。
