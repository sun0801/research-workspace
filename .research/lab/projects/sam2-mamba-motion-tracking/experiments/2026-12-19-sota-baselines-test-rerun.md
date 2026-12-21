---
date: 2026-12-19
project: sam2-mamba-motion-tracking
type: experiment
status: done
tags: [experiment, master-thesis, experiment2, sota, sambamotr, motip, dancetrack, test]
---

# 比較手法（SambaMOTR・MOTIP）を手元で DanceTrack test に推論する 実験ログ

- spec：[2026-12-19-sota-baselines-dancetrack-test-rerun-spec.md](../specs/2026-12-19-sota-baselines-dancetrack-test-rerun-spec.md)（12/19 承認。段階0〜3を汎用ws の CLI が担当し、段階4の提出はユーザーが行う）。
- 依頼の経緯：12/19 16:50、VS Code のセッション「比較手法」から汎用ws に依頼が届いた。spec の frontmatter にユーザーの承認が書かれていることを確かめてから始めた。
- 置き場所：`/mnt/HDD10TB-2/aburatani/2026_12_aburatani_sota_baselines/`（以下 `B/`）

## 段階0：環境

### 0-1 clone と重み（12/19 16:52）

| | コミット（固定） | 重み | サイズ | sha256 |
|---|---|---|---|---|
| SambaMOTR | `f1c139a653c00a55c0873a64d7c59a67d7dbad44`（main、2025-03-31） | `B/pretrained/sambamotr_dancetrack.pth`（HF `mattiasegu/sambamotr` の `sambamotr_pretrained/dancetrack/def_detr/`） | 514,392,213 | `b24e881d81027da524670d32e3372d37efbe4da20538c7a66a3899c080a67330` |
| MOTIP | `ffc0e905ac196a603027eca8d18fb0dff48c8bcc`（main、2026-07-30） | `B/pretrained/r50_deformable_detr_motip_dancetrack.pth`（GitHub Releases v0.1） | 709,007,050 | `c642793c1f3d526aa8537d59bc6a3d201b44b16099076519ffad5ec379050800` |

- 重みのサイズは、HF の API と GitHub Releases の表示のサイズと一致した。
- SambaMOTR の作者の test 出力（HF の `.../def_detr/test/tracker/`）を `B/runs/sambamotr_author_test/tracker/` に取得した（35ファイル）。段階3の照合と、段階4の提出1に使う。

### 0-3 データ（12/19 16:55）

- `B/data/DanceTrack/{train,val,test}/<系列>` は、`/mnt/HDD10TB-2/aburatani/dataset/DanceTrack` の系列ごとのシンボリックリンク。
  - train は `train1/train1`・`train2/train2` を合わせて40系列。
  - val は `val/val` の25系列。
  - test は `test1/test1`（20系列）・`test2/test2`（15系列）を合わせて35系列。
- seqmap は SambaMOTR の `data/gen_seqmap.py` で作った（`B/data/DanceTrack/{train,val,test}_seqmap.txt`）。MOTIP の想定する構成も同じ（`docs/DATASET.md`）。

### 0-2 conda 環境（12/19 16:52〜）

- conda の libmamba solver が壊れている（`libfmt.so.9` がない）ので、`--solver classic` を使った。
- PyTorch は README の venv 版の手順と同じく、pip の cu121 の wheel で入れた。nvcc は `nvidia/label/cuda-12.1.1` の `cuda-toolkit` を環境に入れた。
- スクリプトとログ：`B/runs/setup/make_env.sh`、`env_sambamotr.log`、`env_motip.log`。
- 作り直しの経緯（最終的に 17:2x に完成）：
  - 1回目：2つの環境を同時に作ったため、conda の共有キャッシュ（`~/anaconda3/pkgs`）を取り合って失敗した（`InvalidArchiveError`）。
  - 2回目：共有キャッシュにもとからあった壊れたパッケージ（`libnsl-2.0.1-hb9d3cd8_1`、2025-06-26 の日付）で止まった。以後、`CONDA_PKGS_DIRS=B/runs/setup/conda_pkgs` で専用のキャッシュを使い、共有キャッシュには触らない。失敗で残った空の環境フォルダ（`envs/sambamotr`・`envs/motip`、どちらも今日作ったもの）は消して作り直した。
  - 3回目：2つ目の pip（accelerate など）が torch を 2.16 に上げた。torch・torchvision・torchaudio を制約ファイルで固定して作り直した。
  - 1回目の同時実行で、共有キャッシュに `.partial` のファイルが2つ（libgomp・setuptools）残っている。
- 最終の版：
  - `sambamotr`：Python 3.11、torch 2.5.1+cu121、torchvision 0.20.1+cu121、numpy 2.4.6、accelerate 1.15.0、nvcc 12.1.105。
  - `motip`：Python 3.12、torch 2.4.0+cu121、torchvision 0.19.0+cu121、numpy 2.5.5、accelerate 1.15.0、nvcc 12.1.105。
- Deformable Attention の部品：
  - システムの gcc 13 は CUDA 12.1 の nvcc が受け付けない（`gcc versions later than 12 are not supported`）。そのため、`CC=/usr/bin/gcc-12 CXX=/usr/bin/g++-12 NVCC_PREPEND_FLAGS="-ccbin /usr/bin/gcc-12" TORCH_CUDA_ARCH_LIST=8.6` で `setup.py build install` した（ログ `ops_build_*.log`）。外部リポジトリのコードは変えていない。
  - `test.py`（A4000）：順伝播の一致（double・float）と、チャンネル数 30・32・64・71・1025 の数値勾配の確認は、両手法とも True だった。2048 の確認は、倍精度の数値微分が 16 GB に収まらず、メモリ不足で止まった（ログ `ops_test_*.log`）。推論で使うのは 256 チャンネルなので、部品は使えると判断した。

## 段階1：val

### 1-1 1系列を2回（dancetrack0004、1,203 フレーム、A4000、12/19 17:2x〜17:38）

- 1系列だけの data root（`B/data_1seq/DanceTrack/val/dancetrack0004`）で、各手法を2回推論した。
- SambaMOTR：`main.py --mode submit`（submit の設定は `B/runs/sambamotr/train/config.yaml`＝リポジトリの `train_residual_masking_sync_longer.yaml` の写し、重みはリンク）。
  - 2回の出力は**バイト単位で一致**した（md5 `4b039c76…`、4,470 行）。
  - 約3分、6.6 フレーム/秒。重みは `load_state_dict`（strict）で読み込まれた。
- MOTIP：`accelerate launch --num_processes=1 submit_and_evaluate.py --inference-mode submit`（FP32）。
  - 2回の出力は**バイト単位で一致**した（md5 `a732af29…`、4,716 行）。
  - 7.91 FPS。重みは strict の分岐（`detr.` で始まるキー、719 個）で読み込まれた。
- したがって、同じ環境・同じ GPU なら、test の1回の値は推論の揺れを含まない。

### 1-2・段階2-1 の起動（12/19 17:39）

- tmux `sota_baselines`（142 GPU0、RTX A4000）で、`B/runs/run_all.sh` を `tee B/runs/run_all.log` 付きで起動した。
  - 順番は、SambaMOTR val → MOTIP val → SambaMOTR test → MOTIP test。
  - GPU メモリは10秒ごとに `B/runs/gpu_mem.csv` に記録する。各ジョブは `/usr/bin/time -v` を通す。
- val の採点の照合（1-2）は、test の推論中に行う。一致しなければ test の結果は使わない。
- フレーム数は val 25,508、test 38,551。1-1 の速度から見積もると、全体で約5時間（22:45 ごろ）。
- 出力：
  - SambaMOTR：`B/runs/sambamotr/{val,test}/full/tracker/`
  - MOTIP：`B/runs/motip/full/submit/default/DanceTrack/{val,test}/r50_deformable_detr_motip_dancetrack/tracker/`

### 1-2 val の採点の照合

#### SambaMOTR（12/19 18:36 推論終了、18:40 採点）

- 推論：17:39:49〜18:36:22（56分33秒）、exit 0、25ファイル。最大 RSS 1.87 GB（`B/runs/sambamotr/val_full.log` の `time -v`）。
- 2つの採点の結果（25系列の COMBINED）：

| 採点 | HOTA | DetA | AssA | MOTA | IDF1 | IDSW |
|---|---|---|---|---|---|---|
| リポジトリ付属（`SparseTrackEval/scripts/run_mot_challenge.py`、`eval_engine.py` と同じ引数） | 61.102 | 72.377 | 51.839 | 81.546 | 64.539 | 2120 |
| これまでの TrackEval（`sam2mot_repro/scripts/eval_trackeval.py`） | 61.10245 | 72.37740 | 51.83949 | 81.54636 | 64.53885 | 2120 |

- HOTA の差は 0.001 未満で、一致した（基準は 0.01 未満）。DetA・AssA・MOTA・IDF1・IDSW も一致した。
- リポジトリ付属の採点は `pedestrian_summary.txt` を tracker のフォルダに書くので、出力のフォルダを汚さないよう、txt を `B/runs/eval/sambamotr_val_repo/` に写して採点した（ログ `B/runs/eval/sambamotr_val_repo.log`）。これまでの TrackEval の結果は `B/runs/eval/sambamotr_val_trackeval.{json,log}`。
- これまでの TrackEval のスクリプトは、出力を `/mnt/HDD10TB-2/aburatani/TrackEval/data/trackers/dancetrack/val/sota_sambamotr_val/` に写して採点する（いつもと同じ動き）。

### 1-3 論文・issue の val の値（参考、判定には使わない。12/19 18:45 に Web で確認）

- SambaMOTR：論文（arXiv 2410.01806 v1、付録を含む）に DanceTrack val の値はない。split が書かれた表はすべて test。README も test の値だけ。GitHub の issue はタイトルだけ見て、val の値は見当たらなかった（本文は #1 以外未読）。
- MOTIP：
  - 論文の ablation（val、Table 4・Table 6 の最終の行）：HOTA 62.2 / DetA 75.3 / AssA 51.5 / MOTA 85.2 / IDF1 64.8。ただし T=19 などの ablation の設定で、公開重みとは別のモデル（issue #76 で作者が説明）。
  - 公開重みの val：作者が issue #92（2026-07-27）で「約 64.1 HOTA」と書いている。issue #84 で利用者が報告した値は、HOTA 64.07 / DetA 75.41 / AssA 54.69 / MOTA 85.56 / IDF1 69.11（同じ設定ファイル）。作者は、DanceTrack ではこの程度（最大で HOTA 1.0 ほど）の揺れは普通と答えている。

#### MOTIP（12/19 19:31 推論終了、19:35 採点）

- 推論：18:36:22〜19:31:45（55分23秒）、exit 0、25ファイル、7.6〜7.8 FPS。最大 RSS 1.99 GB（`B/runs/motip/val_full.log`）。
- リポジトリ付属の採点は、`submit_and_evaluate.py` の evaluate の分岐と同じ引数で `MOTIP/TrackEval/scripts/run_mot_challenge.py` を直接呼んだ（evaluate モードは推論からやり直すため）。txt は `B/runs/eval/motip_val_repo/` に写した。

| 採点 | HOTA | DetA | AssA | MOTA | IDF1 | IDSW |
|---|---|---|---|---|---|---|
| リポジトリ付属（MOTIP 同梱の TrackEval） | 64.07 | 75.41 | 54.689 | 85.564 | 69.106 | 2688 |
| これまでの TrackEval | 64.06970 | 75.41022 | 54.68919 | 85.56372 | 69.10569 | 2688 |
| 参考：issue #84 の利用者の値（公開重み） | 64.07 | 75.41 | 54.69 | 85.56 | 69.11 | |

- HOTA の差は 0.001 未満で、一致した。
- 公開重みの val について issue #84 に報告された値と、5つの指標が小数2桁まで一致した。作者が #92 で書いた「約 64.1」とも合う。手元の環境で、公開重みの性能が出ている。
- 結果：`B/runs/eval/motip_val_repo.log`、`B/runs/eval/motip_val_trackeval.{json,log}`。

#### 1-2 の判定

- 2つの手法とも、2つの採点が一致した。中止の条件（2つの採点が合わない）には当たらないので、test の結果を使う。

### 段階3・2-2 の準備（12/19 19:40〜、test の推論中）

- conda 環境を `B/runs/setup/conda_env_export_{sambamotr,motip}.yml` に書き出した。
- 照合のスクリプト `B/runs/scripts/compare_with_author.py`：
  - 系列ごとに、行数、ID の数、フレームごとの Hungarian の対応付け（IoU≥0.5 を一致とする）を出す。
  - 一致の割合は、自分の行に対する割合と作者の行に対する割合の2つ。
  - 対応した組の IoU の分布（平均・5%点・0.95以上の割合）と、ID の対応の一貫性も出す。一貫性は、自分の ID ごとに最も多く組んだ作者の ID の割合。
- スクリプトの確かめ：
  - 作者の出力どうし（dancetrack0003）では、すべての値が 1.0 になった。
  - 別の手法どうし（val の SambaMOTR と MOTIP）での目安：一致の割合 0.968 / 0.914、IoU の平均 0.917、IoU≥0.99 の割合 0.081、ID の一貫性 0.781。
- 提出の形式（10月の `test_s4_o365/tracker.zip`）：zip の中は `tracker/` のフォルダと、その下の35個の txt。各行は `frame,id,x,y,w,h,score,-1,-1,-1` の10列。
  - SambaMOTR・MOTIP の出力も同じ10列。ただし ID は 0 から始まる（10月は 1 から）。作者の公開出力も 0 から始まり、val の採点も 0 始まりのまま通っているので、そのまま使う。

## 段階2・3：SambaMOTR の test（12/19 20:57 推論終了）

- 推論：19:31:45〜20:57:38（1時間25分52秒）、exit 0、35ファイル、273,378 行。最大 RSS 1.76 GB。

### 段階3 作者の公開 test 出力との照合（`B/runs/eval/sambamotr_test_vs_author.csv`）

- 全体：
  - 行数は、自分 273,378、作者 273,847（−0.17%）。
  - IoU≥0.5 で対応した box の割合は、自分の行の 99.03%、作者の行の 98.86%。
  - 対応した組の IoU は平均 0.998、5%点 0.994、0.99 以上が 96.9%。
  - ID の対応の一貫性は 0.932。
- バイト単位で同じ系列はない。ただし 16/35 系列は、行数・ID の数が作者と同じで、一致の割合と ID の一貫性も 1.000。
  - 違いは box の座標の下の桁だけだった。例えば dancetrack0011 の1行目は y が 712.837890625 と 712.8379516601562 で、差は 1e-4 px ほど。系列全体でも最大 2 px。
  - GPU・ライブラリの違いによる数値の誤差と見ている（未確認：作者の環境は不明）。
- 残りの 19 系列は、途中から作者の出力と分かれる。例えば dancetrack0022 は、1,202 フレーム中の 508 フレーム目で初めて行の並び（frame・ID）が変わる。
  - 一貫性が低いのは 0022（0.60）、0050（0.76）、0028（0.77）、0085（0.78）など。ID の付き方が途中から変わっている。
  - 小さな数値の誤差が、検出の閾値や対応付けの判断をまたいで、軌跡の分かれ目になったと見ている（未確認）。
- 目安との比較：別の手法どうし（val の SambaMOTR と MOTIP）では、IoU≥0.99 は 8.1%、一貫性は 0.781 だった。今回は 96.9%・0.932 で、作者の出力にずっと近い。
- 判断：設定や重みの違いのような系統的なずれは見られない。そのため、提出前に原因を調べる「大きなずれ」には当たらないと判断した。ID の付き方が分かれた系列があるので、AssA・HOTA が作者の出力と多少ずれる可能性はある。その差は、段階4の提出1（作者の出力）と提出2（自分の出力）の比較で分かる。

### 2-2 提出用 zip（SambaMOTR）

- 置き場所は `B/submissions/<名前>/tracker.zip`。10月の zip と同じく、`tracker/` の下に35個の txt を入れた。各フォルダに `md5sums.txt` も作った。
  - `sambamotr_mine/tracker.zip`：自分の出力。35ファイル、273,378 行、7,604,709 bytes。
  - `sambamotr_author/tracker.zip`：作者の公開出力。35ファイル、273,847 行、7,619,412 bytes。
- どちらも全行が10列で、系列名は10月の zip の35系列と一致した。

## 段階2：MOTIP の test（12/19 22:20 推論終了）

- 推論：20:57:38〜22:20:32（1時間22分53秒）、exit 0、35ファイル、283,414 行。最大 RSS 1.84 GB。
- 段階3（作者の出力との照合）は、MOTIP には公開の出力がないので行わない（spec どおり）。
- 提出用 zip：`B/submissions/motip_mine/tracker.zip`。35ファイル、8,359,130 bytes。全行が10列、空のファイルはなく、系列名は SambaMOTR の zip と同じ35系列。

## 1-4 時間と GPU メモリ（RTX A4000、FP32、バッチ1）

| ジョブ | フレーム数 | 時間 | 速さ | GPU メモリの最大 | GPU 使用率の中央値 |
|---|---|---|---|---|---|
| SambaMOTR val | 25,508 | 56分33秒 | 7.5 fps | 981 MiB | 70% |
| MOTIP val | 25,508 | 55分23秒 | 7.7 fps | 1,123 MiB | 72% |
| SambaMOTR test | 38,551 | 1時間25分52秒 | 7.5 fps | 975 MiB | 69% |
| MOTIP test | 38,551 | 1時間22分53秒 | 7.8 fps | 1,123 MiB | 74% |

- GPU メモリは `nvidia-smi` で10秒ごとに記録した値の最大（`B/runs/gpu_mem.csv`）。1系列あたりは、val で約2.2分。
- 全体は 17:39〜22:20 の4時間41分で、見積もり（約5時間）より少し短かった。

## 片付け（12/19 22:2x）

- tmux `sota_baselines` は、`run_all.sh` が終わった時点でセッションごと閉じていた（`tmux ls` に残っていない）。GPU メモリを記録する `nvidia-smi` も止まっていて、GPU0 は 15 MiB・0% に戻った。結果とログはすべて `B/runs/` にある。
- gpu-monitor の登録（142:0 `sota_baselines`）を外した。
- worktree は作っていない。

## まとめと次（段階4はユーザー）

- 提出用 zip（3件）：
  1. `B/submissions/sambamotr_author/tracker.zip`（作者の公開出力）
  2. `B/submissions/sambamotr_mine/tracker.zip`（自分の出力）
  3. `B/submissions/motip_mine/tracker.zip`（自分の出力）
- val の確認：どちらの手法も、2つの採点の HOTA が 0.001 未満の差で一致した。MOTIP は、公開重みの val について issue で報告された値と一致した。
- 照合：SambaMOTR の自分の test 出力は作者の出力に近い。ただし 19/35 系列で、途中から軌跡が分かれる。
- 段階4（CodaBench への提出）はユーザーが行う。Submission ID と、採点ログの COMBINED 行を記録する。
- 残っているもの：
  - 共有の conda キャッシュの `.partial` 2つ（libgomp・setuptools）。
  - これまでの TrackEval のフォルダに写した `sota_sambamotr_val`・`sota_motip_val`。
  - 2つの conda 環境（提出の結果が出るまで残す）。

## 段階4：CodaBench への提出（12/21 20:12、ユーザーが提出）

- 提出先：<https://www.codabench.org/competitions/14885/>。3件とも同じ時刻に提出し、Finished になった。
- Score は CodaBench の一覧の値（10月の提出で、詳細画面の HOTA と同じ値だと確かめている）。DetA・AssA・MOTA・IDF1 と採点ログの COMBINED 行は未記録。

| 提出 | Submission ID | Score（HOTA） | 論文・README の値 | 差 |
|---|---|---|---|---|
| SambaMOTR 作者の公開出力（`sambamotr_author`） | 1138868 | 67.20 | 67.2 | 0.0 |
| SambaMOTR 自分の出力（`sambamotr_mine`） | 1138865 | 67.00 | 67.2 | −0.2 |
| MOTIP 自分の出力（`motip_mine`） | 1138873 | 70.10 | 69.6 | +0.5 |

- 読み方（spec の「記録」のとおり）：
  - SambaMOTR の「作者の出力の採点 − 論文」は 0.0 で、採点側の違いはない。
  - 「自分の環境 − 作者の出力」は −0.2。段階3で見た、19/35 系列で途中から ID の付き方が分かれたことによると考えられる（未確認）。
  - MOTIP は「自分の環境 − README」が +0.5。採点側と環境の違いは分けられない。作者は DanceTrack で HOTA 1.0 ほどの揺れは普通と書いている（issue #84）。
- どちらも1回の推論の値。同じ環境での推論はバイト単位で決定的（段階1-1）。

### 詳しい指標：MOTIP（Submission 1138873、採点ログの COMBINED 行、12/21 ユーザーが貼り付け）

- 採点の設定：TrackEval の MotChallenge2DBox、BENCHMARK DanceTrack、SPLIT test、35系列、`DO_PREPROC: False`、閾値 0.5、`PRINT_ONLY_COMBINED: True`（10月と同じ）。COMBINED 行は `B/submissions/motip_mine/codabench_scoring_stdout.txt` に保存した。

| | HOTA | DetA | AssA | MOTA | IDF1 | IDSW |
|---|---|---|---|---|---|---|
| 自分の出力（test） | 70.064 | 80.37 | 61.259 | 90.673 | 75.242 | 2355 |
| 論文（CVPR 2025 Table 1）・README | 69.6 | 80.4 | 60.4 | 90.6 | 74.7 | – |
| 差 | +0.46 | −0.03 | +0.86 | +0.07 | +0.54 | |

- DetA はほぼ同じで、差は AssA（対応付け）側に出ている。論文の IDSW は未確認。

### 詳しい指標：SambaMOTR の作者の公開出力（Submission 1138868、12/21 ユーザーが貼り付け）

- 採点の設定は MOTIP と同じ。COMBINED 行は `B/submissions/sambamotr_author/codabench_scoring_stdout.txt` に保存した。

| | HOTA | DetA | AssA | MOTA | IDF1 | IDSW |
|---|---|---|---|---|---|---|
| 作者の公開出力（test） | 67.227 | 78.629 | 57.661 | 88.074 | 71.259 | 2372 |
| README（Deformable DETR 版） | 67.2 | 78.6 | 57.7 | 88.1 | 71.3 | – |

- 5つの指標とも、README の値と小数1桁で一致した。今の CodaBench の採点は、作者が論文の値を出したときの採点と同じと見てよい。

### 詳しい指標：SambaMOTR の自分の出力（Submission 1138865、12/21 ユーザーが貼り付け）

- COMBINED 行は `B/submissions/sambamotr_mine/codabench_scoring_stdout.txt` に保存した。

| | HOTA | DetA | AssA | MOTA | IDF1 | IDSW |
|---|---|---|---|---|---|---|
| 自分の出力（test） | 67.000 | 78.617 | 57.278 | 87.952 | 71.132 | 2497 |
| 作者の公開出力（test、1138868） | 67.227 | 78.629 | 57.661 | 88.074 | 71.259 | 2372 |
| 差（自分 − 作者） | −0.23 | −0.01 | −0.38 | −0.12 | −0.13 | +125 |

- DetA はほぼ同じ（−0.01）で、差は AssA（−0.38）と IDSW（+125）に出ている。段階3で見た「19/35 系列で途中から ID の付き方が分かれる」と同じ向き。手元の環境で、検出はそのまま再現でき、対応付けが少し悪い側に分かれた。

## 結果のまとめ（DanceTrack test、12/21）

| 手法 | 出力 | HOTA | DetA | AssA | MOTA | IDF1 | IDSW | 論文・README の HOTA |
|---|---|---|---|---|---|---|---|---|
| MOTIP | 自分の環境 | 70.06 | 80.37 | 61.26 | 90.67 | 75.24 | 2355 | 69.6 |
| SambaMOTR | 自分の環境 | 67.00 | 78.62 | 57.28 | 87.95 | 71.13 | 2497 | 67.2 |
| SambaMOTR | 作者の公開出力 | 67.23 | 78.63 | 57.66 | 88.07 | 71.26 | 2372 | 67.2 |

- 公開コードを手元（142 の RTX A4000、公式の環境）で推論しても、論文の値から大きくは落ちなかった（SambaMOTR −0.2、MOTIP +0.5）。
- 採点側の違いはない（SambaMOTR の作者の出力が README と一致）。
- 参考：SAM2MOT の自分の再現は test HOTA 70.8（10月、o365tococo・S4）。
- 段階0〜4はすべて終わった。残りは conda 環境2つと、TrackEval のフォルダに写した val の出力の片付け（ユーザーが判断）。
