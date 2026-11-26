---
date: 2026-11-26
project: sam2-mamba-motion-tracking
type: experiment
status: running
spec: ../specs/2026-11-26-method2-tiny-retrain-spec.md
tags: [experiment, temporal-mamba, sam2, dancetrack, view-poster]
---

# 手法2（A-b）を Hiera-tiny で学習し直す 実験ログ

[spec](../specs/2026-11-26-method2-tiny-retrain-spec.md)（11/26 承認）。ViEW のポスターの表（すべて Hiera-tiny・追加学習なし）と並べられるように、公式の SAM2.1 Hiera-tiny を固定して A-b を学習し、DanceTrack val 25系列で同じ tiny の SAM2 と比べる。

## 準備（2026-11-26、Claude）

- 学習の設定：SAM2 repo（`dev`、`26268cd`、未コミット）に `sam2/configs/sam2.1_training/short_clip/A_corr_tiny_nockpt.yaml` と `pilot_A_corr_tiny_nockpt.yaml`（30更新で止める）を追加した。`A_corr_ckpt` との差は、Hiera の stages [1, 2, 7, 2]・global attention [5, 7, 9]、初期の重み `checkpoints/sam2.1_hiera_tiny.pt`、activation checkpointing なしの3点。
- `dev` と A-b を学習したコミット `354e415` の差は blockshift の追加だけで、softmax の経路は変わっていない（差分で確認）。
- 評価の準備：141 の worktree（`2025_03_aburatani_sam2_dt`）の推論コードを 142 に合わせた（11/26 朝に足した、state を CPU に置くオプションの分だけ違っていた。既定では使わない）。`.py` の md5 は `demo/` を除いて一致。tiny の重みを 141 の worktree に複製した（sha256 `7402e0d8…`、142 と一致）。

## 検証

| 項目 | 結果 |
|---|---|
| V1 重みの読み込み・学習するもの | 合格。設定から組んだモデルに公式の tiny の重みが読み込める（SAM2 の 471 個がすべて一致、欠け・余りなし）。Hiera のパラメータは 26.85M。学習するパラメータは temporal Mamba の 46 個だけで、名前と形が A-b の checkpoint_22 と一致。adapter は softmax・τ=0.02・窓15 |
| V2 パイロット（142 の PRO 4500、`train.sh pilot_A_corr_tiny_nockpt`、19:23〜19:40） | 合格。学習前の val-25 → 30更新まで、エラー・NaN なしで最後まで進み、val の後にも止まらなかった。run `runs/short_clip/pilot_A_corr_tiny_nockpt/20261126T192311+0900_26268cd`（本番には使わない） |

- 学習前の val-25（MOSE val の25動画）の J&F：0.700（A-b の学習前は 0.781。SAM2 が tiny・追加学習なしなので低い）。val-25 1回に 15.5 分。
- 1更新 0.9〜1.1 秒（最初の数回を除く）、GPU メモリ 19〜23 GB。22 epoch（24,662更新）で約7時間、val-25（12回）で約3時間、計約10時間の見込み。
- 2回目の更新（動画 `ed81c485`、クリックの prompt）の loss が 1393 と飛び抜けて大きい（ほかの更新は 0.2〜7.7）。同じ seed の A-b（small）でも同じクリップで、この更新が最初の5回で最大だった（14.5）。追加学習していない tiny の SAM2 がこのクリップを大きく外していると見ている（未確認）。勾配は 0.1 に切られるので（全更新で同じ）、1回の大きな loss で重みが大きく動くことはない。本番では loss の推移を見て、spec の中止の基準で判断する。

## 本番の学習（11/26 20:21 開始）

- ユーザーが tmux `sam2`（142）で `CUDA_VISIBLE_DEVICES=1 experiments/short_clip/train.sh A_corr_tiny_nockpt` を実行した。run `runs/short_clip/A_corr_tiny_nockpt/20261126T202140+0900_26268cd`。
- 20:22 に確認：manifest は RTX PRO 4500 Blackwell・`CUDA_VISIBLE_DEVICES=1`・条件 A_corr_tiny・24,662更新。`config_resolved.yaml` は stages [1, 2, 7, 2]・global attention [5, 7, 9]・初期の重み tiny・checkpointing なし・τ=0.02。manifest の dirty は true（追加した設定ファイルが未追跡のため。設定は `config_resolved.yaml` に残る）。学習前の val-25 の途中。
- 終わるのは 11/27 の朝6〜7時ごろの見込み。
- 11/27 05:10 に確認：23,458 更新（epoch 20）まで、loss は全更新で有限。epoch ごとの loss の中央値は 1.45〜1.71 で横ばい。loss が 100 を超える更新が 99 回あり、最大 5,130（A-b（small）でも 114 回、最大 4,869 で、この学習の設定で普通に起きている）。
- val-25 の J&F（学習前 0.700）：0.705 → 0.652 → 0.677 → 0.702 → 0.698 → 0.722 → 0.720 → 0.719 → 0.728 → 0.710（2 epoch ごと、step 22,420 まで）。A-b（small）は学習前 0.781、最後 0.782 で、途中は 0.750〜0.784。val-25 は25動画だけなので揺れが大きい。

- 11/27 05:44 に終了。`check_run_done.py` で正常終了（全更新の loss が有限、最後の checkpoint、最後の val-25、固定したパラメータが変わっていない）。最後の val-25 の J&F は 0.714（学習前 0.700）。使う重みは checkpoint_22（sha256 `528b672a…`）。141 の同じパスへ複製し、sha256 の一致を確認した。

## 検証 V3（11/27 05:45〜05:49）

- checkpoint_22 の SAM2 部分（471個）は公式の tiny とすべて一致し、Mamba は 46 個。
- dancetrack0043 を本番と同じスクリプトで回した（142 の A4000、232秒）：`model_cfg` は `sam2.1_hiera_t.yaml`、重みの sha256 は上と一致、softmax・τ=0.02・窓15・bf16。Mamba の更新回数は各 ID の初出から最後まで（初出 0 の 9 ID は 183 回）。NaN・エラーなし。出力 1,965 行のうち 1,943 行が T-0 と違う。この出力は本番の結果としてそのまま使う。

## 手法2 T-Ab の評価（11/27 05:49 開始）

- 残り22系列を A4000 4枚に1列ずつ（142 の GPU 0、141 の GPU 0〜2。ID×フレームが各 5.0〜5.4 万）。tmux `tiny_tab_142`（142）、`tiny_tab_141g{0,1,2}`（141）。手法2は ID ごとの state を GPU に持つので、1枚の GPU に1プロセスにした。
- dancetrack0041・0094 は RTX PRO 4500 で、T-Ab（`tiny_pro1`）と T-0（`tiny_pro2`）を回す。T-Ab 2つが同時に載らないよう、T-Ab は1列で順に回す。出力は `{T0,TAb}_pro4500/`。

## 基準 T-0 の評価（11/26 19:24 開始）

- 公式の SAM2.1 Hiera-tiny、Mamba なし、`--mode sam2`、bf16。出力 `results/m2_tiny_20261126/T0/sam2_tiny/`（各ホストの worktree の下。142 は本体の `results/` へのリンク）。
- 23系列を 142 の A4000（GPU 0）と 141 の A4000（GPU 2）に2列ずつ、計4列で回す（`lane_T0_{142a,142b,141a,141b}.txt`、ID×フレームが各 5.1〜5.4 万）。tmux `tiny_142a`・`tiny_142b`（142）、`tiny_141a`・`tiny_141b`（141）。Claude が起動。
- dancetrack0041・0094 は、手法2と同じ RTX PRO 4500 で、学習が終わってから回す（`lane_T0_pro.txt`）。
- 4列とも 11/26 20:23〜20:34 に終了（1時間ほど）。23系列すべて最後のフレームまで（`_run.json` の `last_yielded`）、すべて RTX A4000（142 に12系列、141 に11系列）。tmux は閉じた。
