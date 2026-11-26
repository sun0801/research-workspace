---
date: 2026-11-25
project: sam2-mamba-motion-tracking
type: experiment
status: done
spec: ../specs/2026-11-25-method2-dancetrack-prelim-eval-spec.md
tags: [experiment, temporal-mamba, sam2, dancetrack, view-poster]
---

# 手法2（A-b）の DanceTrack での予備評価 実験ログ

[spec](../specs/2026-11-25-method2-dancetrack-prelim-eval-spec.md)（11/25 承認）。MOSE で学習した手法2（A-b、checkpoint_22）を、DanceTrack val 25系列にそのまま当てる。基準は同じ SAM2（MOSE で追加学習した F0、Hiera-small）で Mamba なし。

## 実装（2026-11-25）

SAM2 repo の worktree `2025_03_aburatani_sam2_dt`（ブランチ `feat/method2-dancetrack-eval`、`dev` の `26268cd` から。未コミット。差分は `results/m2_dancetrack_20261125/worktree.diff`）。

- `sam2/modeling/temporal_adapters.py`：`per_object_state`（既定 False）。True のとき、ID ごとに state・最後のフレーム番号・更新回数を持つ。`per_object_counts()` で ID ごとの更新回数を返す。
- `scripts/main_inference_mot.py`：`--sam2_checkpoint`・`--trainer_checkpoint`・`--autocast_dtype`・`--no_video`。`--trainer_checkpoint` は `training/mose_adapter_eval.load_trainer_checkpoint` で読み、Mamba を `per_object_state=True` にする。指定したときは系列ごとに `<seq>_run.json`（重みの sha256、GPU 名、ID ごとの Mamba の更新回数）を書く。

## 検証（2026-11-25、Claude）

| 項目 | 結果 |
|---|---|
| V1 オプションなしの実行が変更前と一致 | 合格。tiny・sam2 mode・dancetrack0043 の出力 txt がバイト単位で一致（RTX A4000） |
| V2 F0 の読み込み・A-b の SAM2 部分 | 合格。F0 は `configs/sam2.1/sam2.1_hiera_s.yaml` に strict で読み込める（欠け・余り 0）。checkpoint_22 の SAM2 部分 519 個は F0 とすべて一致（Mamba は 46 個） |
| V3 ID ごとの state | 合格。実際の A-b の重みで、2 ID を交互に流した出力が単独で流した出力と完全に一致（差 0）。state を持ち越すと出力が変わる（t=3 で最大 0.125）。既定のままでは2つ目の ID でエラー、ID ごとのフレームの順の検査も働く |
| V4 パイロット（dancetrack0043、183フレーム、14 ID、RTX PRO 4500） | 合格。エラー・NaN なし。Mamba の更新回数は各 ID の初出から最後まで（例：初出 0 の 9 ID は 183 回）で、全 ID・全フレームを通った。S-Ab 182.8 秒、S-F0 122.9 秒（読み込み込み）。出力 1,970 行のうち 1,872 行が S-F0 と違う |

- 見積もり：val 全体の「ID×フレーム」は 245,291（パイロットは 1,970）。PRO 4500 で S-F0 約 4.2 時間、S-Ab 約 6.3 時間（1 GPU で順に回した場合）。系列を GPU ごとに分け（PRO 4500：15系列・147,092、A4000：10系列・98,199）、各 GPU で2条件を同時に回す。終わるのは 5〜6.5 時間後の見込み（A4000 の速さは未計測で、PRO 4500 の 1.5 倍遅いと仮定）。spec の中止の基準（11/26 10:00）の内。
- パイロットの出力は `results/m2pilot_{F0,Ab}/`、V1 は `results/m2check_v1_{orig,new}/`（本番には使わない）。

### GPU をそろえる（2026-11-25 19:40ごろ）

ユーザーの指摘（GPU で結果が変わる）を受け、A4000 だけで回すことにした（141 の3枚＋142 の1枚）。

- 141 に worktree のコード（`.py` の md5 が 142 と一致）と DanceTrack val（25系列、4.1 GB）を `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt` に複製した。F0・checkpoint_22・Hiera-small の sha256 は 141 と 142 で一致。141 の本体の repo（`2f90e77`、未コミットの変更あり）には触れていない。
- S-Ab のパイロット（dancetrack0043）を 141 の A4000（GPU 1）と 142 の A4000（GPU 0）で同時に回した：出力はバイト単位で一致。PRO 4500 の出力とは 1,970 行中 964 行が違った。A4000 は 216〜234 秒（PRO 4500 の約 1.2 倍）。
- 上の見積もりの前提（A4000 は 1.5 倍遅い）は、1.2 倍に置き換える。

## 本番

- 出力：各ホストの `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_dancetrack_20261125/{F0,Ab}/sam2_small/`（142 は本体の `results/` へのリンク）。系列の分け方は `seqs_{142g0,141g0,141g1,141g2}.txt`（ID×フレームが各 6.1〜6.2 万になるよう分けた）、実行は `run.sh <組> <GPU>`（ユーザーが tmux で実行。A4000 でなければ止まる）。

### 本番の経過（2026-11-25 19:30 開始 〜 11/26 06:50 確認）

- 4つの組を Claude が tmux で起動した（ユーザーの依頼）。
- 142（`m2_142g0`、7系列）：21:24 に正常終了。
- 141（3組、1枚の GPU で2条件を同時に、計6プロセス）：最初の数系列（〜20:03）は普通の速さで進んだが、その後ほぼ止まった（tqdm で 1フレーム 3,600〜7,400 秒）。`log_F0` の1つは「強制終了」（SIGKILL）で終わり、tmux のサーバーも 11/26 06:01 に終わっていた。06:48 の時点でプロセスは残っていない。原因は未確認（141 の RAM は 125 GB で、6 プロセスが状態を CPU に置くため、メモリ不足を疑っている。142 は 220 GB で2プロセス）。ログは `logs_141/` に写した。
- 完了した系列（両条件とも最後のフレームまで、すべて RTX A4000）：10系列（0004・0005・0010・0018・0025・0034・0035・0043・0077・0081）。F0 だけ完了：0007・0014・0026。残り 12系列は両条件とも未実行。

### 10系列での途中結果（11/26 06:55）

TrackEval（HOTA・CLEAR・Identity、既存と同じ設定、`--SEQ_INFO` で10系列）。出力 `trackeval10/`。系列は無作為に選んだものではなく、組分けと終わった順で決まったもの。

| | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| S-F0（基準、10系列） | 63.08 | 57.18 | 69.75 | 73.71 | 318 |
| S-Ab（手法2、10系列） | 64.27 | 58.20 | 71.13 | 74.95 | 287 |

- 系列ごとの差の平均（paired bootstrap 10,000回・seed 123、95%区間）：HOTA +1.87 [−0.92, +5.05]（10系列中6系列で上）、DetA +3.80 [−1.23, +8.88]、AssA +0.03 [−2.80, +2.89]、IDF1 +2.53 [−0.57, +6.14]、IDSW −3.1 [−9.3, +3.1]。どれも区間は0を含む。
- HOTA の系列ごとの差は −5.39〜+13.65 で、平均の上げ幅の多くは dancetrack0005（+13.65）による。

### 残りの系列の再実行（11/26 06:58 開始）

- ユーザーの判断で、25系列すべての絶対値を出すために、残り（手法2：15系列、基準：12系列）を再実行した。Claude が tmux で起動。
- 1プロセス＝1系列×1条件のジョブにし、5本の列で順に回す：142 の A4000 に2本（`m2r_142a`・`m2r_142b`）、141 の A4000 3枚に1本ずつ（`m2r_141g0〜2`）。各列の所要時間の見積もりは約100分（2条件を同時に回したときの速さから）。
- メモリ対策：各ジョブの前に、空きメモリが 50 GB 以上になるまで待つ（`run_lane.sh`）。最も長い dancetrack0019（2,402フレーム）は、RAM の多い 142 に置いた。
- 同時に回しても結果は変わらないことを確かめた：本番の dancetrack0043 の手法2（142 で2条件を同時に実行）は、単独で回したパイロットとバイト単位で一致。
- **GPU のメモリ不足（08:00ごろ判明）**：手法2は ID ごとに Mamba の state を GPU に持つ（1 ID あたり 576 MB。fp32 の SSM state が大半）。ID の多い系列は 16 GB の A4000 に載らず、CUDA の out of memory で落ちた：dancetrack0094（25 ID、単独でも 32 フレーム目で）、dancetrack0041（22 ID、379 フレーム目）、dancetrack0014（12 ID、142 で基準と同時に回したため）。`run_lane.sh` の「end … exit」の終了コードは `$(date)` の後に取ったため常に 0 で、失敗を表していなかった（完了の判定は `_run.json` の `last_yielded` で行う）。昨夜の 141 の停滞もこれと関係があるかは未確認。
- 落ちた系列の扱い（ユーザーの判断）：0041・0094 は、32 GB の RTX PRO 4500 で基準・手法2の両方を回す（出力 `{F0,Ab}_pro4500/`、08:09 開始）。25系列のうちこの2系列だけ GPU が違うことを、結果に書き添える。0014 は 142 の A4000 で、他のジョブが終わってから単独で回す。
- state を CPU に退避する案（`M2_ADAPTER_STATE_OFFLOAD`、値は変わらない）も実装したが、dancetrack0043 で1フレーム約 5.6 秒と遅く、確認の途中で止めた（結果には使わない）。

## 結果（25系列、2026-11-26 09:00）

すべての系列・条件が最後のフレームまで完了（`_run.json` の `last_yielded` で確認）。23系列は RTX A4000、dancetrack0041・0094 の2系列は両条件とも RTX PRO 4500。TrackEval は既存と同じ設定（出力 `trackeval25/`）。

| 条件（SAM2.1 Hiera-small、MOSE で追加学習、`--mode sam2`、bf16） | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| S-F0（基準、Mamba なし） | 57.51 | 51.08 | 65.01 | 66.48 | 1501 |
| S-Ab（手法2、A-b） | **59.81** | **53.22** | **67.46** | **68.65** | **1303** |
| 差 | +2.30 | +2.14 | +2.45 | +2.17 | −198 |

系列ごとの差の平均（paired bootstrap 10,000回・seed 123、95%区間、25系列）：

- HOTA +2.01 [+0.18, +3.81]（25系列中17系列で上）
- DetA +2.92 [+0.31, +5.60]（18系列で上）
- AssA +1.02 [−1.01, +3.15]（13系列で上）
- IDF1 +2.23 [+0.36, +4.19]（16系列で上）
- IDSW −7.9 [−13.6, −2.9]（20系列で減。上がったのは5系列）

読み取り：

- MOSE で学習した手法2を DanceTrack にそのまま当てても、同じ SAM2 の基準より HOTA・DetA・IDF1 が上がり、IDSW が減った。区間は0を含まない。AssA の区間は0を含む。単一 seed、1つの学習済み重みでの結果。
- 系列ごとの差は −10.95（dancetrack0065）〜 +13.65（dancetrack0005）とばらつく。
- 10系列の途中結果（HOTA +1.87 [−0.92, +5.05]）と向きは同じ。
- ポスターの表の SAM2（Hiera-tiny、追加学習なし）51.27・SAMURAI 54.11・手法1 55.52 とは、モデルの大きさ（small）と MOSE での追加学習が違うので、直接は比べられない。基準の S-F0 だけで既に 57.51 ある。
