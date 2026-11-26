---
date: 2026-11-26
project: sam2-mamba-motion-tracking
source: chat
status: approved
approved: 2026-11-26（ユーザーが「spec作って進めて」と承認。チャットで示した形：tinyのSAM2を追加学習なしで固定してA-bを学習、DanceTrack val 25系列で同じ設定のtinyのSAM2と比べる、基準も回し直す、約1日）
tags: [spec, experiment, temporal-mamba, sam2, dancetrack, view-poster]
---

# 手法2（A-b）を Hiera-tiny で学習し直す Spec

## 目的

ViEW のポスターの表は、すべて SAM2.1 Hiera-tiny・追加学習なしの SAM2 の上の結果である（SAM2 51.27・SAMURAI 54.11・手法1 55.52）。手法2（A-b）の DanceTrack の結果（11/26、[予備評価](2026-11-25-method2-dancetrack-prelim-eval-spec.md)）は Hiera-small・MOSE で追加学習した SAM2（F0）の上なので、表と並べられない。そこで、同じ tiny の SAM2 の上で A-b を学習し、tiny の SAM2 に Mamba を足しただけの比較を1つ作る。

- ポスターの PDF の締切（11/26）には間に合わない。発表当日の補足や、次の MTG で使う。
- 今後の実験の基準は small にする方針（11/26 のチャット）。tiny はポスターとのつながりを示すためだけに使う。
- 結果が良くても悪くても、そのまま記録する。

## 学習

A-b（`A_corr_ckpt`、run `20261105T123304+0900_354e415`）と同じ設定で、SAM2 だけを替える。

| | A-b（既存） | A-b-tiny（今回） |
|---|---|---|
| SAM2 の重み（すべて固定） | F0（Hiera-small、MOSE で追加学習） | 公式の SAM2.1 Hiera-tiny（`checkpoints/sam2.1_hiera_tiny.pt`、追加学習なし） |
| Hiera の構成 | stages [1, 2, 11, 2]、global attention [7, 10, 13] | stages [1, 2, 7, 2]、global attention [5, 7, 9]（`sam2.1_hiera_t.yaml` と同じ） |
| 学習するもの | temporal Mamba（v3_corr：softmax・画像エンコーダ特徴・窓15・τ=0.02、3段 64/128/256） | 同じ |
| データ・回数 | MOSE train（fit）1,121 動画、8フレーム、22 epoch、seed 123 | 同じ |
| lr・weight decay・損失 | `base.yaml`・`A_v3.yaml` | 同じ |
| GPU | 141 の RTX A4000、activation checkpointing あり | 142 の RTX PRO 4500、checkpointing なし（`A_v3_nockpt` と同じ。結果は同じで約2倍速い：V3 spec の段階0c） |

- 設定ファイル：`sam2/configs/sam2.1_training/short_clip/A_corr_tiny_nockpt.yaml`（`A_corr_ckpt` を元に、上の差だけを書く）と、パイロット用の `pilot_A_corr_tiny_nockpt.yaml`。SAM2 repo の `dev`（`26268cd`）の作業ツリーに置く。コミットはユーザーの依頼があってから。
- `dev` のコードは A-b を学習したコミット（`354e415`）から、blockshift の追加だけが変わっている（softmax の経路は同じことを差分で確認済み）。
- Hiera-tiny と small は、デコーダに渡す特徴の次元（256）とエンコーダの各段のチャンネル（96〜768）が同じなので、Mamba の形も A-b と同じになる。
- 使う重み：最後の checkpoint_22（A-b と同じ。DanceTrack の結果を見て選ばない）。
- 学習はユーザーが tmux で回す（Claude がコマンドを渡す）。所要時間は約9〜10時間の見込み（A-b は A4000 で約18時間。PRO 4500・checkpointing なしで約2倍速い）。

## 検証（本番の前に Claude が行う）

- V1：設定から組んだモデルに、公式の tiny の重みが strict で読み込める（欠けは `temporal_mamba_adapter.*` だけ、余りなし）。Hiera のパラメータ数が 26.8M。学習するパラメータが temporal Mamba だけで、名前と形が A-b の checkpoint_22 の Mamba（46個）と一致する。
- V2：本番と同じコマンドで、学習前の val-25 を含めて数十回の更新まで流す（パイロット）。エラー・NaN がないこと、val の後に止まらないことを確かめ、1更新あたりの時間を測る。
- V3：学習の後、`main_inference_mot.py --model_name tiny --trainer_checkpoint …` で A-b-tiny の重みを読み込み、SAM2 の部分が公式の tiny と一致すること、Mamba が ID ごとに呼ばれることを確かめる（11/25 の予備評価の V2・V4 と同じ確かめ方）。

## 評価

DanceTrack val 25系列 × 2条件。推論のコードは 11/25 の予備評価と同じ（worktree `2025_03_aburatani_sam2_dt`、ID ごとの state）。

| 条件 | SAM2 | temporal Mamba |
|---|---|---|
| T-0（基準） | 公式の SAM2.1 Hiera-tiny | なし |
| T-Ab（手法2） | 同じ | A-b-tiny の checkpoint_22 |

- どちらも入力 1024、`--mode sam2`、bf16、各 ID の初出フレームの GT の bbox で初期化。
- 基準 T-0 は回し直す。ポスターの 51.27 は使わない（10/12 に、手元の `sam2_tiny` の出力が表の値と一致しないことが分かっている。autocast も fp16 で違う）。T-0 とポスターの 51.27 の差は参考として記録する。
- GPU：23系列は RTX A4000（141・142）、ID の多い dancetrack0041・0094 は2条件とも RTX PRO 4500（11/25 の予備評価と同じ。手法2は ID ごとの state で 16 GB に載らない）。T-0 は学習と並行して先に回してよい。
- TrackEval（HOTA・DetA・AssA・IDF1・IDSW、既存と同じ設定）。系列単位の paired bootstrap（25系列、10,000回、seed 123）で T-Ab − T-0 の95%区間を出す。
- 書き方：「tiny の SAM2（追加学習なし）を固定して MOSE で学習した手法2を、DanceTrack にそのまま当てた結果、単一 seed」と条件を結論と同じ行に書く。

## 中止の基準

- 学習中に loss が NaN になる、または val-25 の J&F が学習前より大きく下がり続ける場合は止めて、ユーザーに相談する。

## しないこと

- DanceTrack での学習、閾値・ハイパーパラメータの調整、checkpoint の選び直し。
- tiny の SAM2 の MOSE での追加学習（F0 の tiny 版）は作らない。
- SAMURAI・手法1 の回し直し（small に統一するときに別の spec で行う）。
