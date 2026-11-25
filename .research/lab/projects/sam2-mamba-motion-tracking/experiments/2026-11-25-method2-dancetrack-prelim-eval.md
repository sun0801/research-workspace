---
date: 2026-11-25
project: sam2-mamba-motion-tracking
type: experiment
status: running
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
