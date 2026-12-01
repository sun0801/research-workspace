---
date: 2026-12-01
project: sam2-mamba-motion-tracking
type: experiment
status: in-progress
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
