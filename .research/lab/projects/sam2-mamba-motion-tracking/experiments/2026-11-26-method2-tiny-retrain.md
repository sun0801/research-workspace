---
date: 2026-11-26
project: sam2-mamba-motion-tracking
type: experiment
status: done
spec: ../specs/2026-11-26-method2-tiny-retrain-spec.md
tags: [experiment, temporal-mamba, sam2, dancetrack, view-poster]
---

# 手法2（A-b）を Hiera-tiny で学習し直す 実験ログ

[spec](../specs/2026-11-26-method2-tiny-retrain-spec.md)（11/26 承認）。ViEW のポスターの表（すべて Hiera-tiny・追加学習なし）と並べられるように、公式の SAM2.1 Hiera-tiny を固定して A-b を学習し、DanceTrack val 25系列で同じ tiny の SAM2 と比べる。

## 準備（2026-11-26、Claude）

- 学習の設定：SAM2 repo（`dev`、`26268cd`、未コミット）に `sam2/configs/sam2.1_training/short_clip/A_corr_tiny_nockpt.yaml` と `pilot_A_corr_tiny_nockpt.yaml`（30更新で止める）を追加した。`A_corr_ckpt` との差は、Hiera の stages [1, 2, 7, 2]・global attention [5, 7, 9]、初期の重み `checkpoints/sam2.1_hiera_tiny.pt`、activation checkpointing なしの3点。
- `dev` と A-b を学習したコミット `354e415` の差は blockshift の追加だけで、softmax の経路は変わっていない（差分で確認）。
- 評価の準備：141 の worktree（`2025_03_aburatani_sam2_dt`）の推論コードを 142 に合わせた（11/26 朝に足した、state を CPU に置くオプションの分だけ違っていた。既定では使わない）。`.py` の md5 は `demo/` を除いて一致。tiny の重みを 141 の worktree に複製した（sha256 `7402e0d8…`、142 と一致）。（12/10 追記：141 の `_sam2_dt` は worktree ではなく git のないコピーだった。12/10 に消し、142 にない結果は 142 の本体の `results/` へ写した。詳細は [11/25 のログ](2026-11-25-method2-dancetrack-prelim-eval.md)。）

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
- 11/27 07:22 に全列が終了。T-Ab 23系列（0043 を含む）は RTX A4000、0041・0094 は T-Ab・T-0 とも RTX PRO 4500 Blackwell で、すべて最後のフレームまで（`_run.json` の `last_yielded`）。ログのエラーは SAM2 の拡張モジュールの既知の警告だけ。tmux は閉じた。

## 基準 T-0 の評価（11/26 19:24 開始）

- 公式の SAM2.1 Hiera-tiny、Mamba なし、`--mode sam2`、bf16。出力 `results/m2_tiny_20261126/T0/sam2_tiny/`（各ホストの worktree の下。142 は本体の `results/` へのリンク）。
- 23系列を 142 の A4000（GPU 0）と 141 の A4000（GPU 2）に2列ずつ、計4列で回す（`lane_T0_{142a,142b,141a,141b}.txt`、ID×フレームが各 5.1〜5.4 万）。tmux `tiny_142a`・`tiny_142b`（142）、`tiny_141a`・`tiny_141b`（141）。Claude が起動。
- dancetrack0041・0094 は、手法2と同じ RTX PRO 4500 で、学習が終わってから回す（`lane_T0_pro.txt`）。
- 4列とも 11/26 20:23〜20:34 に終了（1時間ほど）。23系列すべて最後のフレームまで（`_run.json` の `last_yielded`）、すべて RTX A4000（142 に12系列、141 に11系列）。tmux は閉じた。

## 結果（11/27）

141 の出力を 142 の `results/m2_tiny_20261126/from141/` に複製し（ファイル名の重なりなし）、25系列を `trackeval25/tiny_{T0,TAb}/data/` にリンクで揃えた（0041・0094 は `*_pro4500` から）。TrackEval（`.trackeval_env`、HOTA・CLEAR・Identity、閾値 0.5、11/25 の予備評価と同じ設定）。

| DanceTrack val 25系列 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| T-0（tiny の SAM2、Mamba なし） | 53.51 | 48.09 | 59.92 | 61.15 | 1580 |
| T-Ab（手法2、A-b-tiny） | 53.26 | 47.63 | 59.85 | 60.98 | 1510 |
| 差 | −0.25 | −0.45 | −0.07 | −0.17 | −70 |

系列ごとの差の平均（T-Ab − T-0、paired bootstrap 10,000回・seed 123、95%区間、25系列。`trackeval25/paired_boot.txt`）：

- HOTA −0.28 [−2.44, +1.81]（25系列中13系列で上）
- DetA −0.30 [−2.70, +2.05]（12系列で上）
- AssA −0.34 [−3.43, +2.78]（13系列で上）
- IDF1 −0.20 [−2.36, +1.87]（13系列で上）
- IDSW −2.8 [−8.8, +3.1]（14系列で減、8系列で増、3系列で同じ）
- 系列ごとの HOTA の差は −9.99（0010）〜 +8.15（0026）

読み取り：

- tiny の SAM2（追加学習なし）を固定して MOSE で学習した手法2を DanceTrack にそのまま当てた結果（単一 seed）では、HOTA は上がらなかった（−0.25、区間は0を含む）。どの指標も区間が0を含み、差は見えない。
- 同じ手順の small（F0 の上、11/25 の予備評価）では HOTA +2.30（系列平均 +2.01 [+0.18, +3.81]）だった。違いは SAM2 の大きさと MOSE での追加学習の有無の2つが同時に変わっているので、どちらが効いたかはこの結果からは分けられない。
- MOSE の val-25 でも、tiny は学習前 0.700 → 最後 0.714（+1.4pt）、small は 0.781 → 0.782 で、MOSE の上では tiny の方が上がっている。MOSE での伸びが DanceTrack に移らなかった理由は未確認。
- ポスターの「SAM2 51.27」（tiny、fp16）に対し、今回の T-0 は 53.51（+2.24）。spec どおりポスターの値は使わず、参考として記録する。差の原因（autocast の違い、10/12 に見つかった出力の不一致など）は調べていない。

## 追記：ポスター・原稿の「SAM2 51.27」との食い違いの診断（11/27、dancetrack0004 の1系列だけ）

ユーザーの質問（原稿・ポスターの SAM2 の値と今回の T-0 が食い違っていないか）を受けた読み取りと再推論。SAM2 repo は編集していない（4月のコードは `git archive 5cd7ef8` で scratchpad に展開し、診断用のラッパーで設定を差し替えた）。すべて 142 の RTX A4000。

- ポスター・原稿の SAM2 の行（HOTA 51.27）の出力は `TrackEval/data/trackers/dancetrack/val/my_sam2_model/data`（4/16 作成）。このときの SAM2 repo は `5cd7ef8`（4/14）。SAMURAI の行（`my_samurai_model`）は 5/20、手法1 は 7/23 の出力。
- `5cd7ef8` の `sam2_base.py` は `samurai_mode: bool = True` が初期値で、`configs/sam2.1/sam2.1_hiera_t.yaml` は `samurai_mode` を書いていない（`configs/samurai/` は true）。予測器は `obj_id` を渡しているので、`--mode sam2` でも SAMURAI のカルマンフィルタによる候補の選び直しが動く。4/22 の `e5e4306` で初期値が False になった。
- dancetrack0004 での照合（4,696〜4,801 行。行は「ID × フレーム」の出力）：

| 出力 | 4月の出力との一致 | 今のコード（閾値 −1・fp16）との一致 |
|---|---|---|
| 4月のコードそのまま | 行の集合が一致（4月の出力が欠いていた 105 行も同じく欠く）、箱 4,030/4,696 が同じ | — |
| 4月のコード、`samurai_mode` だけ False | 105 行多い、箱 1,168/4,694 | 行数ほぼ同じ（4,799 vs 4,801）、箱 4,720/4,799 が同じ |
| 今回の T-0（閾値 −1・bf16） | 105 行多い、箱 1,044/4,696 | — |

- 読み取り（1系列での確認）：ポスター・原稿の「SAM2」の行は、SAMURAI の候補の選び直し（4月の固定値：kf_score_weight 0.5・stable_frames 3・stable_ious 0.5）が入った状態で出していた可能性が高い。`samurai_mode` を切ると、4月のコードの出力は今のコードの SAM2 の出力とほぼ同じになる。25系列で HOTA を出し直してはいない。
- 物体スコアの閾値（4月は実質 0、5/19 以降 −1）だけを 0 にした今のコードでは、4月の出力の欠けは再現しなかった（行 4,799）。fp16/bf16 の違いは箱の一部を変えるだけで、行の集合は変えない。
- 参考：同じ tiny の SAM2 の出力でも、7/23 の `results/sam2/sam2_tiny`（閾値 −1・fp16）は 52.71、今回の T-0（閾値 −1・bf16）は 53.51。
