---
date: 2026-12-01
project: sam2-mamba-motion-tracking
type: experiment
status: done
spec: ../specs/2026-11-17-alignment-correspondence-adapter-spec.md
tags: [experiment, temporal-mamba, sam2, dancetrack, view-poster, blockshift, alignment]
---

# 基準案（blockshift）を Hiera-tiny で学習し、DanceTrack で評価する（ViEW 用） 実験ログ

[spec](../specs/2026-11-17-alignment-correspondence-adapter-spec.md) の「段階1-ViEW」（12/1 改訂、[独立レビュー](../specs/2026-12-01-view-blockshift-tiny-spec-review.md)を反映済み、12/1 14時ごろ承認）。公式の SAM2.1 Hiera-tiny を固定し、T-Ab（[tiny の A-b](2026-11-26-method2-tiny-retrain.md)）と対応付けだけを替えた T-BS を学習して、DanceTrack val 25系列で T-0・T-Ab と比べる。SAM2 は tiny、フルファインチューン版は ViEW の後（12/1 ユーザー決定）。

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

## 本学習の終了（12/2 00:02）

- 12/2 00:02 に終了（9時間35分。T-Ab は 9時間23分）。`check_run_done.py` で正常終了（全 24,662 更新の loss が有限、最後の checkpoint、最後の val-25、固定したパラメータが変わっていない）。
- `compare_samples.py`：全 24,662 更新で、動画・物体・フレーム・プロンプトの種類と点・修正するフレーム・画像の和が T-Ab と一致。manifest の初期の重み・train list・固定した重みの sha256、`resumed_at_step`、学習するパラメータの名前と数、固定したパラメータの数、optimizer の群、weight decay を外すパラメータ、予定の更新数も一致。loss が一致したのは 1 更新だけ（step 0。合格条件にしない）。
- loss：epoch ごとの中央値 1.43〜1.71 で横ばい（T-Ab は 1.45〜1.71）。100 を超える更新が 98 回（T-Ab は 99 回）、最大 9,873（step 6,183。T-Ab の最大は 5,130）。
- val-25 の J&F（学習前 0.700）：0.729 → 0.694 → 0.670 → 0.695 → 0.688 → 0.712 → 0.717 → 0.718 → 0.709 → 0.709 → 最後 0.709（2 epoch ごと）。T-Ab は最後 0.714。
- 使う重み：`checkpoint_22.pt`（sha256 `3c2da62b068d8703663d56bf0fe5a8c52ce4e505a26b621491d2d82a02f4fb86`）。141 の同じパスへ `manifest.json`・`config_resolved.yaml` と一緒に複製し、3つの sha256 の一致を確認した（00:02）。

## V3（12/2 00:02〜00:07、`chain_tbs.sh`）

- 検証用のラッパー（`v3_check_tbs.py`、142・141 の A4000 とも合格。`v3_check_tbs_{142,141}.json`）：

| 項目 | 結果 |
|---|---|
| adapter | `CorrespondencePyramidAdapter`（ローダーの判定 `v3_corr`）、`blockshift`・image・窓15・k=9・bilinear、`corr_override` なし、3段（64・128・256）、`per_object_state=True`、state を CPU に置く設定なし、eval モード。46 テンソル・570,563 要素 |
| SAM2 の部分 | 471 個がすべて公式の tiny と一致（欠け・余りなし） |
| 閾値など | `min_obj_score_logits` −1、`pred_obj_scores` 真、`samurai_mode` 偽 |

- dancetrack0043 を本番と同じスクリプト（`run_lane_tbs.sh`、142 の A4000、4分）：183 フレームの最後まで（`last_yielded` 182）、14 ID、各 ID の Mamba の更新回数は T-Ab の `_run.json` とすべて同じ（初出 0 の 9 ID は 183 回）。`_run.json` に blockshift・k=9・bilinear・bf16・`sam2.1_hiera_t.yaml`・上の sha256 が入る。エラー・NaN なし。この出力を本番に使う。
- 0043 の出力は 1,813 行で、T-Ab（1,965 行）・T-0（1,966 行）より 152 行少ない（物体スコアが閾値を下回って出力しない ID×フレームが増えた）。T-Ab と共通の行もほとんどが違う値。

## 手法2 T-BS の評価（12/2 00:07 開始）

- `chain_tbs.sh` が tmux で5列を起動した：142 の A4000（`tbs_142`）、141 の A4000 GPU 0・1・2（`tbs_141g0`・`tbs_141g1`・`tbs_141g2`。GPU 0・1 は起動の時点で空いていた）、142 の PRO 4500 で 0094・0041（`tbs_pro`、学習の終了の後）。
- 全列が 12/2 01:42 に終了（1時間35分）。列ごとのログはすべて `exit 0 complete`。T-Ab の同じ列とほぼ同じ時間だった。tmux はすべて閉じている。
- 141 の出力を 142 の `results/m2_tiny_20261126/from141/TBS/sam2_tiny/` に複製した（md5 で 34 ファイルの一致、142 の `TBS/` とファイル名の重なりなし）。列のログも `from141/` に複製。

完走の照合（集計の前、25系列すべて満たした）：

| 項目 | 結果 |
|---|---|
| 系列 | val の 25 系列がそれぞれちょうど1つの出力先にある（142 の `TBS/` 6、`from141/TBS/` 17、`TBS_pro4500/` 2） |
| 終了コード | すべて 0（列のログ） |
| 最後のフレームまで | すべて `last_yielded == num_frames − 1` |
| checkpoint | すべて sha256 `3c2da62b…`（上の checkpoint_22） |
| 方式 | すべて blockshift・k=9・bilinear、bf16、`sam2.1_hiera_t.yaml`、state を CPU に置く設定なし |
| GPU | 23 系列が RTX A4000、0041・0094 が RTX PRO 4500 Blackwell（T-0・T-Ab と同じ割り当て） |
| ログ | Traceback・OOM なし |

## 結果（12/2）

25系列を `trackeval25/tiny_TBS/data/` にリンクでそろえ（0041・0094 は `TBS_pro4500` から）、TrackEval を 11/27 と同じ設定で回した（`.trackeval_env`、HOTA・CLEAR・Identity、閾値 0.5。`trackeval_TBS.log` の Eval Config は 11/27 の `trackeval.log` と、評価する tracker の名前のほかは同じ）。T-0・T-Ab は 11/27 の出力のまま。

| DanceTrack val 25系列（tiny の SAM2 を固定、閾値 −1、単一 seed） | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| T-0（tiny の SAM2、Mamba なし） | 53.51 | 48.09 | 59.92 | 61.15 | 1580 |
| T-Ab（手法2、softmax の対応付け） | 53.26 | 47.63 | 59.85 | 60.98 | 1510 |
| T-BS（手法2、基準案の位置合わせ） | 55.16 | 49.98 | 61.16 | 63.48 | 1384 |
| 差 T-BS − T-Ab（主な比較） | +1.90 | +2.35 | +1.31 | +2.50 | −126 |
| 差 T-BS − T-0（手法全体） | +1.65 | +1.89 | +1.23 | +2.34 | −196 |

系列ごとの差の平均（系列を等しく重み付け）、paired bootstrap 10,000回・seed 123、95%区間、25系列（3条件で同じ引き直し。`trackeval25/paired_boot3.py`、出力 `paired_boot_TBS.txt`）：

| 系列平均の差 | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| T-BS − T-Ab | +1.68 [−0.08, +3.46]（13系列で上、12系列で下） | +2.05 [−0.40, +4.53]（16で上） | +1.16 [−0.45, +2.91]（14で上） | +2.25 [+0.36, +4.18]（15で上） | −5.0 [−10.2, −0.4]（15で減、8で増） |
| T-BS − T-0 | +1.40 [−0.23, +2.99]（15で上、10で下） | +1.75 [−0.26, +3.86]（15で上） | +0.82 [−1.57, +3.36]（10で上） | +2.06 [+0.27, +3.87]（17で上） | −7.8 [−13.8, −3.0]（15で減、6で増） |
| T-Ab − T-0（11/27 の再掲） | −0.28 [−2.44, +1.81]（13で上） | −0.30 [−2.70, +2.05] | −0.34 [−3.43, +2.78] | −0.20 [−2.36, +1.87] | −2.8 [−8.8, +3.1] |

- 系列ごとの HOTA の差（T-BS − T-Ab）は −7.67（0035）〜 +11.10（0010）。T-BS − T-0 は −6.89（0047）〜 +9.98（0030）。
- 検出の数（TrackEval の CLEAR、閾値 0.5）：

| | 出力の数 | TP | FN | FP | DetRe | DetPr |
|---|---|---|---|---|---|---|
| T-0 | 240,973 | 158,468 | 66,680 | 82,505 | 65.79 | 61.47 |
| T-Ab | 232,864 | 155,594 | 69,554 | 77,270 | 64.36 | 62.23 |
| T-BS | 228,051 | 159,332 | 65,816 | 68,719 | 65.77 | 64.93 |

読み取り：

- tiny の SAM2（追加学習なし）を固定し、基準案の位置合わせで MOSE で学習した手法2を DanceTrack にそのまま当てた結果（単一 seed、閾値 −1）では、HOTA は softmax の対応付けの T-Ab より +1.90（まとめた値）、系列平均で +1.68 [−0.08, +3.46] 上がった。区間の下限はわずかに0を下回り、上がった系列は25中13で、系列の間のばらつきが大きい。区間は1つの学習 seed での系列間のばらつきだけを表す。
- 同じ条件で、Mamba なしの T-0 と比べても HOTA +1.65（系列平均 +1.40 [−0.23, +2.99]、15系列で上）。T-Ab では T-0 から上がらなかった（−0.25）。
- 区間が0を含まないのは、IDF1（T-BS − T-Ab +2.25 [+0.36, +4.18]、T-BS − T-0 +2.06 [+0.27, +3.87]）と IDSW（それぞれ −5.0、−7.8）。これらは主な比較ではないので探索的に読む。
- 出力の数は T-0 より 12,922 少ないが、TP は 864 多く、FP は 13,786 少ない（DetRe は T-0 とほぼ同じ 65.77、DetPr は +3.46）。HOTA の伸びは、取りこぼしを増やさずに誤った出力が減った分が大きい。出力が減ったのは物体スコアが閾値 −1 を下回る ID×フレームが増えたため（0043 でも 152 行減）と見ている（未確認。物体スコアの分布は見ていない）。
- MOSE の val-25 の J&F は T-BS が最後 0.709、T-Ab が 0.714 で、MOSE の上では差が見えない。DanceTrack での差がどこから来るか（位置合わせで state の運び方が変わったことか、物体スコアの変化か）は、この結果からは分けられない。
- ポスターの「SAM2 51.27」とは比べない（spec の書き方）。ポスターに書く場合は、tiny の T-0 53.51・T-Ab 53.26 と一組で、条件（tiny の SAM2 を固定・MOSE で Mamba だけ学習・DanceTrack では学習していない・単一 seed・閾値 −1）を同じ行に書く。ポスターに書くかはユーザーが決める。

## 後処理ありで回し直した結果（12/10 追記）

上の結果は閾値 −1・穴埋めの後処理なし（`sam2/_C.so` が読めなかった期間の run。ポスター・ViEW の発表で使った 55.16 もこれ）。MTG の数字をそろえるため、T-0・T-Ab・T-BS を閾値 0・後処理ありで回し直した（手順は[候補マスクの分析ログ](2026-12-08-candidate-gt-coverage.md)の 12/09〜12/10 の節、区間と分類は[T-BS の伸びの分析ログ](2026-12-02-tbs-gain-analysis.md)の 12/10 の節）。MTG ではこちらの数字を使う。

| DanceTrack val 25系列（閾値 0、後処理あり、単一 seed） | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| T-0 | 53.90 | 48.28 | 60.50 | 61.85 | 1485 |
| T-Ab | 53.52 | 47.76 | 60.27 | 61.45 | 1437 |
| T-BS | 55.40 | 50.19 | 61.42 | 63.75 | 1344 |
| 差 T-BS − T-Ab（主な比較） | +1.88 | +2.43 | +1.15 | +2.31 | −93 |
| 差 T-BS − T-0 | +1.50 | +1.92 | +0.91 | +1.91 | −141 |

- 系列平均の差：T-BS − T-Ab は HOTA +1.06 [−1.18, +3.27]（14/25 で上）、T-BS − T-0 は +0.88 [−1.28, +2.93]（11/25 で上）。閾値 −1・後処理なしのときより区間は0側に寄り、IDF1 の区間も0を含むようになった（T-BS − T-Ab +1.45 [−1.22, +3.99]、T-BS − T-0 +1.54 [−0.42, +3.58]）。区間が0を含まないのは T-BS − T-0 の IDSW（−5.64 [−10.04, −1.56]）だけ。
- 出力の数は T-0 より 12,674 少なく、TP は +439、FP は −13,113。伸びが誤った出力の減少から来る点は同じ。
