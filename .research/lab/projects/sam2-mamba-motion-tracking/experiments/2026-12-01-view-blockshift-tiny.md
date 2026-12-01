---
date: 2026-12-01
project: sam2-mamba-motion-tracking
type: experiment
status: in-progress
spec: ../specs/2026-11-17-alignment-correspondence-adapter-spec.md
tags: [experiment, temporal-mamba, sam2, dancetrack, view-poster, blockshift, alignment]
---

# 基準案（blockshift）を Hiera-tiny で学習し、DanceTrack で評価する（ViEW 用） 実験ログ

[spec](../specs/2026-11-17-alignment-correspondence-adapter-spec.md) の「段階1-ViEW」（12/1 改訂案、[独立レビュー](../specs/2026-12-01-view-blockshift-tiny-spec-review.md)を反映済み、spec は未承認）。公式の SAM2.1 Hiera-tiny を固定し、T-Ab（[tiny の A-b](2026-11-26-method2-tiny-retrain.md)）と対応付けだけを替えた T-BS を学習して、DanceTrack val 25系列で T-0・T-Ab と比べる。SAM2 は tiny、フルファインチューン版は ViEW の後（12/1 ユーザー決定）。

## 準備（2026-12-01、Claude）

- ユーザーの指示（「設定ファイル作って V1 まで進めて」）で、設定ファイルの作成と V1 を行った。パイロット・本学習は spec の承認の後。
- SAM2 repo（`dev`、`26268cd`、未コミット）に追加：
  - `sam2/configs/sam2.1_training/short_clip/BS_tiny_nockpt.yaml`（sha256 `a084c78a…`）：`defaults: [A_corr_tiny_nockpt, _self_]`。`trainer.model.min_obj_score_logits: -1.0`、`trainer.model.temporal_adapter` に `corr_method: blockshift`・`corr_block_k: 9`・`corr_block_transport: bilinear`、`trainer.short_clip` の `condition: BS_tiny`・`spec`。
  - `pilot_BS_tiny_nockpt.yaml`（sha256 `4ee4bfa5…`）：上に `stop_after_steps: 30` だけを足したもの。
- コードは変えていない。

## V1（12/1 13:50ごろ、CPU だけ）

スクリプトと出力：[figures/2026-12-01-view-blockshift-tiny/](figures/2026-12-01-view-blockshift-tiny/)（`v1_check.py`、`v1.json`）。学習と同じく Hydra で設定を組み、`trainer.model` をそのまま組み立てた。

| 項目 | 結果 |
|---|---|
| T-Ab の run の `config_resolved.yaml` との違い | 出力先のパス（4項目）のほかは、`min_obj_score_logits: -1.0`（追加）、`corr_method` softmax → blockshift、`corr_block_k: 9`・`corr_block_transport: bilinear`（追加）、`condition`・`spec` だけ。optimizer・lr・weight decay・データ・seed・epoch 数・val の設定は同じ。今の作業ツリーで組んだ A_corr_tiny_nockpt も、run の記録と（出力先のパスを除いて）一致 |
| パイロットの設定 | BS_tiny_nockpt との違いは `stop_after_steps: 30` だけ |
| 初期の重み | `checkpoints/sam2.1_hiera_tiny.pt`（sha256 `7402e0d8…`、11/26 と同じ）。SAM2 の 471 個が読み込め、欠けは Mamba の 46 個だけ、余りなし。Hiera 26.849M |
| 学習するもの | 46 テンソル・570,563 要素、すべて `temporal_mamba_adapter.*`。名前と形が T-Ab の checkpoint_22 と一致（T-Ab も 570,563 要素）。画像エンコーダはすべて固定、`trainable_modules` は `temporal_mamba_adapter` だけ |
| T-Ab の SAM2 部分 | T-Ab の checkpoint_22 の SAM2 部分は公式の tiny とすべて一致（同じ固定の SAM2 から始まる） |
| adapter | `CorrespondencePyramidAdapter`、`corr_method` blockshift、`corr_feature` image、`corr_window` 15、`corr_block_k` 9、`corr_block_transport` bilinear（`corr_tau` 0.02 は継承されるが blockshift では使わない） |
| 閾値など | `min_obj_score_logits` −1.0、`pred_obj_scores` 真、`samurai_mode` 偽 |

判定：合格。

## V2 パイロット（12/1 13:55〜14:12、142 の RTX PRO 4500、Claude が実行）

spec は 12/1 14時ごろにユーザーが承認（段階1-ViEW の節だけ）。`CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 experiments/short_clip/train.sh pilot_BS_tiny_nockpt`（開始前に `torch.cuda.get_device_name(0)` が RTX PRO 4500 Blackwell であることを確認）。run `runs/short_clip/pilot_BS_tiny_nockpt/20261201T135535+0900_26268cd`（本番には使わない）。照合スクリプト：[compare_samples.py](figures/2026-12-01-view-blockshift-tiny/compare_samples.py)。

| 項目 | 結果 |
|---|---|
| 実行 | 学習前の val-25 → 30更新まで、エラー・NaN なしで終了（exit 0、`checkpoint_stopped.pt`） |
| manifest | `CorrespondencePyramidAdapter`、`corr_method: blockshift`、`corr_block_k: 9`、`corr_block_transport: bilinear`、GPU は RTX PRO 4500 Blackwell・`CUDA_VISIBLE_DEVICES=1`・PCI_BUS_ID |
| T-Ab 本番との照合（manifest） | 初期の重み・train list・固定した重みの sha256、`resumed_at_step`、学習するパラメータの名前と数、固定したパラメータの数、optimizer の群、weight decay を外すパラメータ、予定の更新数（24,662）がすべて同じ |
| T-Ab 本番との照合（`samples.jsonl` の先頭30更新） | 動画・物体・フレーム・プロンプトの種類と点・修正するフレーム・画像の和がすべて一致。loss は30中1つだけ一致（step 0。spec のとおり合格条件にしない） |
| 学習前の val-25 | J&F 0.7000（T-Ab の学習前と同じ。adapter の出力は学習前は0なので、対応付けによらず同じになる）。1回 15.4分 |
| 速さ・メモリ | 1更新 中央値 0.81秒・平均 0.88秒（step 5以降）、GPU メモリ 19〜23 GB（T-Ab と同じ程度） |
| loss | 全て有限、最大 62.6（step 1、動画 `ed81c485`。T-Ab 本番でも step 1 が 62.58） |

判定：合格。

- 見積もり：24,662更新 × 約0.88秒 ≈ 6.0時間 ＋ val-25 12回 × 15.4分 ≈ 3.1時間 → 約9.1時間（T-Ab の実績 9時間23分とほぼ同じ）。

## 本学習（12/1 14:27 開始）

- ユーザーが tmux `sam2`（142）で `CUDA_VISIBLE_DEVICES=1 experiments/short_clip/train.sh BS_tiny_nockpt` を実行した。run `runs/short_clip/BS_tiny_nockpt/20261201T142711+0900_26268cd`。
- 見守り・V3・本評価・TrackEval・集計は、12/1 のユーザーの許可で Claude（別のセッション）が進める（普段の「本評価はユーザーが tmux で回す」の、今回だけの例外）。
- 14:31 に確認：manifest は RTX PRO 4500 Blackwell・`CUDA_VISIBLE_DEVICES=1`・PCI_BUS_ID、condition `BS_tiny`、`CorrespondencePyramidAdapter`・`corr_method: blockshift`・`corr_block_k: 9`・`corr_block_transport: bilinear`・窓15・image、24,662更新、`resumed_at_step` 0、初期の重みの sha256 `7402e0d8…`。学習前の val-25 の途中。終わるのは 12/1 の23時半〜24時ごろの見込み。

## 評価の準備（12/1 14:30〜14:40、Claude）

SAM2 repo のコードは編集していない。新しく作ったのは `2025_03_aburatani_sam2_dt/results/m2_tiny_20261126/` の下のファイルだけ（141 にも同じパスで複製）。

| ファイル | 中身 |
|---|---|
| `check_reuse.py` | 評価と同じく推論スクリプトを読み込み、tiny を組んで `--trainer_checkpoint` を読む（CPU）。実際に import した worktree のファイルの md5・mtime、`samurai_mode`、閾値、`M2_ADAPTER_STATE_OFFLOAD` を書き出す（`reuse_142.json`、`reuse_141.json`） |
| `v3_check_tbs.py` | V3 の検証用のラッパー。推論スクリプトと同じ組み立て（`configs/sam2.1/sam2.1_hiera_t.yaml`、cuda:0）と `load_extra_weights` の直後に、adapter の設定・SAM2 部分と公式の tiny の一致・閾値・`pred_obj_scores`・`samurai_mode` を確かめる。T-Ab の重みで試し、softmax の所だけで不合格になることを確認した |
| `run_lane_tbs.sh` | `run_lane.sh` を元にした T-BS 用の列のスクリプト。checkpoint は `tbs_ckpt.txt` から読み、出力は `TBS/`（A4000）・`TBS_pro4500/`（PRO 4500）。A4000・PRO 4500 でなければ止まる、空きメモリ 50 GB 待ちは元のまま。済んだかは `_run.json` の `last_yielded == num_frames − 1` で判定し、`M2_ADAPTER_STATE_OFFLOAD` を外してから回す |
| `lane_TBS_*.txt` | 142 の A4000：0081・0019・0030・0097・0004。141 の A4000：0079・0077・0073・0010・0005・0026 ／ 0014・0058・0007・0063・0035・0065 ／ 0018・0090・0034・0047・0025。PRO 4500：0094・0041。0043 は V3（`lane_TBS_check.txt`）。合わせて val の 25 系列と一致 |
| `chain_tbs.sh` | 142 の tmux `tbs_chain` で、学習の終了を待ち、下の確認を順に行って、どれかが通らなければそこで止まる：`check_run_done.py` → `compare_samples.py`（全 24,662 更新の入力と manifest の項目が T-Ab と一致）→ checkpoint_22 の sha256 → 141 への複製と sha256 の照合 → V3 のラッパー（142・141）→ dancetrack0043（14 ID・183 フレーム・更新回数が T-Ab と同じ）→ 評価の列を tmux で起動（141 の GPU 0・1 は、メモリ 500 MB 未満かつ使用率 0% のときだけ。空いていなければその列を GPU 2 の後ろにつなぐ） |
| `trackeval25/paired_boot3.py` | 系列の paired bootstrap（10,000回、seed 123、全比較・全指標で同じ引き直し）。`random.Random(123)` で、11/27 の `paired_boot.txt`（T-Ab − T-0）の値をすべて再現した |

既存の出力の再利用の確認（spec の V3、12/1 14:35）：

| 項目 | 結果 |
|---|---|
| 両ホストで実際に import する worktree のファイル | 43 個（`sam2/`・`training/`・`scripts/main_inference_mot.py`）。`demo/` を除き、md5 が 142・141 ですべて一致。forward の中で遅れて import される `sam2/modeling/latent_correspondence.py` も一致（学習に使った本体の repo とも一致） |
| tiny の推論の YAML・重み | `sam2/configs/sam2.1/sam2.1_hiera_t.yaml` と `checkpoints/sam2.1_hiera_tiny.pt` の md5 が両ホストで一致 |
| 11/27 の評価のあとの変更 | 上のファイルの mtime はすべて 11/27 05:45（T-Ab の V3 の開始）より前。venv の site-packages にも 11/27 05:45 より新しいファイルはない（両ホスト）。torch 2.10.0+cu128、mamba_ssm 2.3.1 |
| worktree の外の `sam2`・`training` の import | なし |
| `M2_ADAPTER_STATE_OFFLOAD` | 両ホストで未設定（列のスクリプトでも外す） |
| 組んだ予測器（T-Ab の重みで） | `samurai_mode` 偽、`min_obj_score_logits` −1 |

判定：合格。11/27 の T-0・T-Ab の出力をそのまま使う（T-Ab の dancetrack0043 の回し直しはしない）。
