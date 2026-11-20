---
date: 2026-11-20
project: sam2-mamba-motion-tracking
type: experiment
status: in-progress
tags: [experiment, temporal-mamba, v3, state, clip-length, mose]
---

# 学習区間を16フレームにすると、V3 の state は使われるようになるか

[spec（11/20 承認）](../specs/2026-11-20-temporal-mamba-long-clip-state-usage-spec.md) の実験記録。判定の基準は spec の「成功/失敗の判断基準」による。

## 準備（2026-11-20）

- SAM2 repo（`dev`、`26268cd`）に設定ファイルを4つ追加（未コミット）：`sam2/configs/sam2.1_training/short_clip/` の `A_v3_f16_e10.yaml`・`A_v3_f8_e10.yaml`・`pilot_A_v3_f16_e10.yaml`・`pilot_A_v3_f8_e10.yaml`。`A_v3` に、区間の長さ・epoch 数・条件名・spec へのパスだけを上書き。pilot は本番の設定のまま20更新で止める（学習前の val-25 は本番どおり）。hydra で組み立てて、値が意図どおりであることを確かめた。

## pilot（16フレーム、GPU 1 = RTX PRO 4500）

- run：`runs/short_clip/pilot_A_v3_f16_e10/20261120T010256+0900_26268cd`（01:02〜01:20、終了コード 0）。
- 学習前の val-25：J&F 0.7822。既存の A（8フレーム、同じ GPU）の学習前の値と同じ（0.78218）。残差を0から始めるので、学習前は F0 と同じ出力になる、の確認。
- 20更新：loss はすべて有限（0.76〜22.9。8フレームと同じく区間ごとのばらつきが大きい）。勾配の大きさの最大 38.1、20更新とも切りそろえが掛かった。
- 1更新あたり約1.9秒、GPU メモリ 20〜21 GB。
- 見積もり：10 epoch（11,210更新）で約6時間、val-25（1回約15分）6回を足して約7.5時間。spec の規則（16時間以内）により、A8 も A16 の後に同じ GPU 1 で回す。
- 終了時に `terminate called without an active exception` と出たが、20更新・checkpoint の保存の後で、終了コードは 0。

## 本学習と評価

実行スクリプト：[figures/2026-11-20-long-clip-state-usage/run_train_eval.sh](figures/2026-11-20-long-clip-state-usage/run_train_eval.sh)（A16 → A8 を GPU 1 で順に学習し、評価を GPU 0 で回す。A16 の評価は A8 の学習中に並行）。

### 実行状況（2026-11-20 15:40 時点、ユーザーが tmux で実行）

- 実行スクリプトは 04:32:57 に開始（PID 2929428）。
- A16（16フレーム）の学習：完了。run `runs/short_clip/A_v3_f16_e10/20261120T043257+0900_26268cd`（04:33〜12:14 ごろ、10 epoch・11,210更新、`checkpoint_10.pt` まで保存）。
- A16 の評価（tuning 125動画、`checkpoint_10.pt`、GPU 0 = RTX A4000）：完了。`eval_tuning.log` より（未判定の生の値）
    - A16（state を持ち越す）：J&F 0.7795（J 0.7426、F 0.8164）
    - A16-reset1（毎フレーム state を戻す）：J&F 0.7700（J 0.7329、F 0.8070）
    - 1回の評価は約80分（4,765秒、21,919フレーム）
- A8（8フレーム）の学習：実行中。run `runs/short_clip/A_v3_f8_e10/20261120T121455+0900_26268cd`（12:14 開始、GPU 1。15:40 に epoch 7 の 930/1121 更新、GPU メモリ 10〜11 GB）。このあと A8・A8-reset1 の評価を GPU 0 で回す。
- spec の判定は、A8 の評価がそろってから行う。

（結果と判定はここに書く）
