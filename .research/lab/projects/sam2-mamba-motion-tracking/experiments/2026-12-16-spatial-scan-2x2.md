---
date: 2026-12-16
project: sam2-mamba-motion-tracking
type: experiment-log
spec: ../specs/2026-12-16-spatial-scan-2x2-spec.md
status: done
tags: [experiment, temporal-mamba, sam2, mose, spatial-scan]
---

# 空間スキャン案：時間方向（V3）の有無 × 空間スキャンの有無の 2×2

[spec（第3版、12/16 承認）](../specs/2026-12-16-spatial-scan-2x2-spec.md)。「空間スキャン案」のセッションからの依頼（ユーザーの依頼の転送）で、別のセッションが実装と実行を担当した。

- ①：P0＋空間スキャン（`adapter_type: scan`、`SpatialScanAdapter`）。
- ②：V3＋空間スキャン（`adapter_type: v3_scan`、`SpatialScanPyramidAdapter`）。
- P0 と対応なし(10ep) は 12/09 の結果を使う（[12/09 の実験ログ](2026-12-09-alignment-p0-training.md)）。

## 作業場所

- 142：worktree `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_scan`（`feat/spatial-scan`、`dev` の `7c18048` から）を 12/16 17:16 に作った。
- 141：worktree `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_scan`（同じ名前のブランチ、`7c18048` から）を 12/16 17:27 に作った。コミット後に `git bundle` で `feat/spatial-scan` を取り込み（`refs/remotes/from142/feat-spatial-scan`）、`8067772` にそろえた。
- どちらの worktree にも、`checkpoints/sam2.1_hiera_small.pt` と `runs/mose_temporal_mamba_20260930` を、そのサーバーの本体へのリンクとして置いた（git では ignore される）。評価入口は run の設定にある土台のパスを repo からの相対で読むので、これがないと土台が見つからない。
- 実行は本体のディレクトリから、本体の `.venv-sam2` で、`PYTHONPATH` を worktree にして worktree のスクリプトを指定する。`sam2`・`training` が worktree から読まれることを確かめた。`sam2/_C.so` は本体のビルドが読める（142・141 とも）。
- 141 の本体の `runs/` へ、12/09 の参照ファイル21個を 142 から写した（md5 一致）：対応なし(10ep) の `checkpoint_10.pt`・manifest・設定、`NONE10`・`NONE10-reset1` と `P0-thr0` の `objects.jsonl`・`obj_scores.jsonl`・`summary.json`・manifest、対応なしの pilot の manifest・設定・`val_history.jsonl`・`samples.jsonl`・`val/`。
- GPU：141 の GPU1・GPU2（A4000）。ユーザーが指定した。142 の A4000 は pointer 案のセッションが使っていた。

## 実装（`8067772`、`feat/spatial-scan`）

- `sam2/modeling/temporal_adapters.py`：スキャンの部品（`scan_dirs.{fwd,bwd}.mamba`、`norms.scan`、`outs.scan`、`alphas.scan`）、① と ② のクラス、factory の `scan`・`v3_scan`・`scan_seed`。部品は `torch.random.fork_rng(devices=[])` の中で `scan_seed`（設定の `scratch.seed`＝123）から作り、作った直後に CPU 上にあることを assert する。初期値の hash（スキャンの部品・それ以外）を作ったときに持つ。`set_checkpointing` を上書きし、勾配が有効なときは LN から `W_out` の手前までを `checkpoint(use_reentrant=False)` で包む。記録のキーは `pscan`。
- `training/mose_adapter_eval.py`：`load_scan_adapter` を足した。種類は run の manifest のクラス名、なければ `config_resolved.yaml` の `adapter_type` から決め、`scan_dirs.*` の鍵の有無と食い違えば止める。① は段なし、② は 64・128・256 の3段だけを受け付ける。既存の種類の分岐は変えていない。
- `training/mose_adapter_train.py`：`param_group_name` に `scan_dirs` を足した（`scan_dirs.fwd`・`scan_dirs.bwd` に分かれる）。
- `training/short_clip_trainer.py`：manifest の `adapter` に `scan_seed`・`init_param_sha256`・`scan_param_count` を足した（spec 7 の照合に使う。依頼の変更対象の一覧になかったので、コミット前にユーザーに伝えた）。
- 設定：`P0_scan_f8_e10.yaml`（`levels: null`）、`P0_v3scan_f8_e10.yaml`、それぞれの pilot（`stop_after_steps: 20`）。
- 単体確認：`training/check_spatial_scan.py`。

## 単体確認（spec 5）

結果は本体の `runs/short_clip/spatial_scan_checks/`（CPU：142 の `cpu_20261216T1723`、GPU：141 の `gpu_20261216`）。GPU のものは 141 GPU1・GPU2（A4000）。

| 確認 | 結果 | 中身 |
|---|---|---|
| 1 学習前の出力 | 合格 | FP32 と bf16 の4フレームで、① の出力は入力（＝P0）とビット単位で一致し、state は `{}`。② は同じ seed の V3 と3段の出力・V3 の state がビット単位で一致。スキャンの `W_out` の手前は有限、残差は特徴の dtype でちょうど0 |
| 2 初期値（学習と同じ道） | 合格 | `set_seeds` の後に hydra で3つの設定から作った。② の V3 部分は対応なしとビット単位で一致、① と ② のスキャンの部品も一致。作った後の CPU の乱数の状態は、② は対応なし、① は adapter なしと一致。初期値の hash：スキャン `eee8d033…`、② の V3 部分 `adc39ea6…`（対応なしと同じ）。設定の差は `adapter_type`・`levels`・`scan_seed`・`condition`・`spec` だけ |
| 3 方向 | 合格 | 0でない `W_out`、4か所の摂動で、順方向だけのとき摂動より前のトークン、逆方向だけのとき後ろのトークンがすべて不変、近くの届く側は変化。位置の番号を値にした入力で、行優先の並びと反転の軸を確かめた |
| 4 学習の経路と streaming | 合格 | 0でない `W_out`、① と ②、FP32 と bf16 の5フレームで `forward` と `stream_step` の出力が一致 |
| 5 checkpointing と勾配 | 合格（2回目） | 下に書く |
| 6a 既存の adapter | 合格 | v1・v3・v3（2段）・v3_spatial・v3_state_mix(_l1)・v3_corr（softmax・blockshift・learned_joint）で、`7c18048` のコードと初期値・乱数の状態・4フレームの出力と state がビット単位で一致 |
| 6b 評価入口 | 合格 | tuning の先頭の動画（`03c21af7`、4物体）で、P0・NONE10・NONE10-reset1 の物体ごと・フレームごとの J/F、プロンプト、物体スコアの logit が 12/09 と一致 |
| 7 weight decay | 合格 | 公式の `construct_optimizer` と `ShortClipTrainer._check_optimizer` が通り、スキャンの部品の除外の有無が spec の一覧どおり。学習するパラメータは ① 941,825、② 1,512,388 |
| 8 ① の state | 合格（2回目） | 学習の経路（マスク：7回、box：8回の呼び出し、8フレーム）と評価の経路（2物体、計72回）で、`reset_every_frame` の有無で出力と呼び出し回数が一致 |

- 評価入口の sha256：新 `96e0f2ae…`（12/09 は `bd40d9f1…`）、共通の evaluator `9033be28…`（変わらず）、index `1cef53ce…`、土台 `6d1aa6f3…`、閾値 0（P0 は引数、対応なしは run の `config_resolved.yaml`）。確認6b が通ったので、P0 と対応なし(10ep) は 12/09 の評価を使う。
- 確認8 の1回目は、評価の経路の呼び出し回数が0と出て不合格だった。`stream_step` は `self.forward` を直接呼ぶので forward hook では数えられない、という確認スクリプトの誤りだった（出力の J は P0 から変わっていた）。`_forward_impl` の呼び出しを数えるように直して回し直し、合格した（1回目の結果は `c8_first_run_counter_bug.json`）。
- 確認5 の1回目は、① で不合格だった。許容幅は「checkpointing なしを2回回した揺れの2倍」（3.1e-4）で、勾配の差は x_proj の重みで 3.9e-4 だった（どれも相対値）。そこで、checkpointing の有無それぞれ6回ずつ回して測り直した（`c5_jitter_diag.txt`）。
  - forward の出力は、checkpointing の有無でビット単位で一致した。
  - ① の勾配の揺れは、なしどうしで最大 4.0e-4、ありどうしで 6.9e-4。有無の間の差は最大 6.9e-4 だった。② でも同じ程度で、スキャンを含まない V3 の `cells.64` も 5.6e-4 揺れていた。
  - 勾配の差は `selective_scan` の backward の非決定性による揺れと同じ大きさで、2回では揺れを小さく見積もっていた、と判断した。
- ユーザーの判断（12/16）で、確認5 は「checkpointing なしを6回回したときの揺れの最大の2倍を許容幅にし、forward のビット一致も条件にする」に直して回し直した。結果は合格（1回目の結果は `c5_first_run_2runs_jitter.json`）。
  - ①：揺れ 7.0e-4、許容幅 1.4e-3、有無の差 6.8e-4。
  - ②：揺れ 7.4e-4、許容幅 1.5e-3、有無の差 7.0e-4。
  - 両方向のスキャンのパラメータの勾配は有限で0でない。② では V3 の側へ戻る勾配（スキャンの入力での勾配から恒等の経路の分を引いたもの）も有限で0でない（ノルム 25.9）。
  - ピークメモリ（[1,4096,256]、2フレーム）：① 213 → 257 MiB、② 5,119 → 2,961 MiB（checkpointing なし → あり）。

## pilot（spec 7）

| run | GPU | tmux（141） | 状態 |
|---|---|---|---|
| ① `runs/short_clip/pilot_P0_scan_f8_e10/20261216T173517+0900_8067772` | 141 GPU1（A4000） | `scan_pilot_scan` | 済（17:35〜18:00）。照合はすべて合格 |
| ② `runs/short_clip/pilot_P0_v3scan_f8_e10/20261216T173517+0900_8067772`（初回） | 141 GPU2（A4000） | `scan_pilot_v3scan` | 済（17:35〜18:01）。学習前の val-25 だけ不一致（下に書く） |
| ② `runs/short_clip/pilot_P0_v3scan_f8_e10/20261216T180710+0900_8067772`（再実行） | 141 GPU2（A4000） | `scan_pilot_rerun_v3scan` | 済（18:07〜18:29）。照合はすべて合格 |
| 対照：対応なしの pilot の再実行 `runs/short_clip/pilot_P0_none_f8_e10/20261216T180710+0900_8067772` | 141 GPU1 | `scan_pilot_rerun_none` | 起動直後に止めた（GPU1 で18:05からほかの人のジョブが動いていたため）。途中の run のディレクトリが残っている |

- パスは 141 の本体からの相対。ログは `runs/short_clip/spatial_scan_logs/pilot_*.log`、照合の結果は同じ場所の `pilot_check_*.json`。照合スクリプトは [`figures/2026-12-16-spatial-scan-2x2/pilot_check.py`](figures/2026-12-16-spatial-scan-2x2/pilot_check.py)。参照は対応なしの pilot（`pilot_P0_none_f8_e10/20261209T232407+0900_f1fa446`）。
- 合格した照合（① と ② の再実行）
  - 学習前の val-25 が `val_J&F` 0.7885314438873465 で全桁一致し、64物体の J・F・プロンプトも一致した。
  - val-25 の後に止まらず20更新へ進み、loss と勾配はすべて有限だった。20更新すべてで、動画・物体・フレーム・拡張後の画像の和と絶対値の和・プロンプトの種類・最初のプロンプト・訂正のフレームが一致した（訂正のクリックの座標も一致）。loss は小数第2〜3位で違う（W_out が更新1から0でなくなるため）。
  - manifest：クラス名（`SpatialScanAdapter`・`SpatialScanPyramidAdapter`）、学習するパラメータ数（941,825・1,512,388）、`init_checkpoint` P0（`6d1aa6f3…`）、`resumed_at_step` 0、commit `8067772`・dirty なし、`frozen_params_sha256_at_start` が対応なしの pilot と一致、checkpointing はすべて true、`scan_seed` 123。
  - 初期値の hash は、スキャン `1cf3c926…`（① と ② で同じ）、② の V3 部分 `eb064323…`。どちらも 141 の CPU で回した確認2 の値と一致し、② の V3 部分は 141 で作った対応なしと同じ（`runs/short_clip/spatial_scan_checks/cpu141_20261216`）。
  - 勾配：`checkpoint_stopped.pt` で、両方向のスキャンの weight decay なしのパラメータ（A_log・D・conv1d.bias・dt_proj.bias。AdamW では勾配がないと動かない）が初期値から動いていた（最大 2〜5e-3）。スキャンの `W_out` は0でなくなっていた（最大 5e-3）。
  - 新しい評価入口での読み直し：`checkpoint_stopped.pt` を `load_trainer_checkpoint` で strict に読めた。復元した種類は ① `scan`、② `v3_scan`（出所はどちらも manifest）、重みは checkpoint と一致、スキャンの残差は0でない（最大 0.03）。`--limit-videos 1` の評価も最後まで通った（土台 P0、閾値 0、固定した重みは P0 と一致。結果は各 run の `eval/tuning/reload_check`）。
- 初期値の hash がサーバーで違うこと：スキャンの部品を CPU で作ると、142 と 141 で `dt_proj.bias`・`x_proj.weight` が最下位ビットだけ違う（スキャンの hash：142 `eee8d033…`、141 `1cf3c926…`。V3 部分も 142 `adc39ea6…`、141 `eb064323…`）。CPU が違うと初期化の計算が最下位ビットで変わるためと見ている。同じサーバーの中では、① と ② のスキャン、② と対応なしの V3 部分はビット単位で一致する。対応なし(10ep) は 141 で学習したので、② は 141 で学習すれば V3 部分の初期値が対応なしとビット単位で一致する。
- ② の初回の不一致：学習前の val-25 が 0.7885248939523621 で、64物体中42物体の J/F がずれた（多くは 1e-4 程度、最大は `0e4aeed9` の物体3 で J +0.023）。プロンプトは一致していた。
  - 同じ学習前の ② を、この物体で評価入口の関数から単独で回すと、P0・V3 と全桁一致し、スキャンの残差もちょうど0だった（`cudnn.benchmark` を有効にして3回繰り返しても同じ）。
  - 同じコマンドで回し直すと全桁一致した。初回のずれは、実行ごとの非決定性によるものと判断した。学習の設定は `cudnn_benchmark: True`・`cudnn_deterministic: False` なので、conv のアルゴリズムが実行ごとに選び直され、非決定的なアルゴリズムが選ばれた可能性がある（推測。原因は特定していない）。
  - 初回は ① と同時に回していた。再実行は ② だけだった。
- 時間とメモリ（1更新は、ログの更新10から20までの時刻の差を10で割った値）

| | 1更新 | 学習前の val-25 | ピーク（ログの Mem） | 本学習の見積もり |
|---|---|---|---|---|
| ① | 1.09 秒 | 1,467 秒（② と並行） | 5 GB | 約 5.8 時間 |
| ②（初回／再実行） | 1.68／1.67 秒 | 1,528／1,264 秒 | 11 GB | 約 7.4〜7.8 時間 |
| 参考：対応なしの pilot | 1.61 秒 | 1,308 秒 | 11 GB | 実績 8.1 時間 |

  - 見積もりは「11,210 × 1更新 ＋ 6 × val-25」で、保存の時間は含めない。

## 本学習と評価（spec 6・8）

pilot の後、141 の GPU0・GPU1 では 18:05 からほかの人のジョブが動き始めた。A4000 で空いていたのは 141 GPU2 だけだったので、ユーザーの判断で 143 を借りた。② は 141 GPU2（V3 部分の初期値が対応なしとビット単位で一致するため）、① は 143 GPU0 で回した。

| ジョブ | ホスト・GPU | tmux | run | 状態 |
|---|---|---|---|---|
| ② 本学習 → 持ち越し（`V3SCAN10`）→ reset1（`V3SCAN10-reset1`） | 141 GPU2（A4000） | `scan_train_v3scan`（141） | `runs/short_clip/P0_v3scan_f8_e10/20261216T183556+0900_8067772` | 学習 12/16 18:35〜12/17 02:34（8.0 時間）、持ち越し 02:34〜04:17、reset1 04:17〜05:59。済 |
| ① 本学習 → 持ち越し（`SCAN10`） | 143 GPU0（A4000） | `scan_train_scan`（143） | `runs/short_clip/P0_scan_f8_e10/20261216T185907+0900_8067772` | 学習 12/16 18:59〜23:20（4.4 時間）、評価 23:20〜12/17 00:30。済 |

- どちらも [`run_chain.sh`](figures/2026-12-16-spatial-scan-2x2/run_chain.sh) で回した。GPU が A4000 であること、コードが `8067772` で dirty でないことを確かめてから学習し、学習の終了コード 0、`checkpoint_10.pt` があること、val の行が6つあること、ログに Traceback がないことを確かめてから評価に進む。評価は `--sam2-checkpoint checkpoints/sam2.1_hiera_small.pt --min-obj-score-logits 0` を付けて run の設定と照合し、持ち越しは `--save-predictions`。ログは各サーバーの本体の `runs/short_clip/spatial_scan_logs/`（`chain_*.log`・`train_*.log`・`eval_*.log`）。
- ① の確認（142 へ写した後）：学習は 11,210 更新、loss と勾配はすべて有限。manifest は commit `8067772`・dirty なし・`SpatialScanAdapter`・checkpointing true・初期値の hash `eee8d033…`（143 で作った値）。評価は 125 動画・313 物体、A4000、評価入口 `96e0f2ae…`、復元した種類 `scan`、予測の PNG は 125 動画分。
- 143 の準備（12/16 18:37〜18:59）：143 には SAM2 の repo・venv・データがなかった。
  - `feat/spatial-scan` の全履歴を `git bundle` にして、`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2` に clone した（`8067772`）。
  - 142 から rsync で写したもの：`.venv-sam2`（11 GB）、`sam2/_C.so`、`checkpoints/sam2.1_hiera_small.pt`、`runs/mose_temporal_mamba_20260930/tuning_trajectories.json`、MOSE の `train/`（23 GB、378,514 ファイル）と `meta_train.json`（`/mnt/HDD10TB-2/aburatani/dataset/MOSE-v1-data/MOSE_release/`）。
  - venv の元の Python（`/usr/bin/python3.12`）は 143（Ubuntu 22.04）になく、142 のものは GLIBC 2.38 を要るので動かない。そこで uv の standalone の CPython 3.12.3 を `~/.local/share/uv/python/cpython-3.12.3-linux-x86_64-gnu` に置き、143 の venv の `bin/python3` と `pyvenv.cfg` をそこへ向けた。コンパイル済みの拡張（`selective_scan_cuda`・`_C`）は GLIBC 2.32 までしか要らないので、そのまま動いた。
  - 143 で単体確認 1〜4 が合格（`runs/short_clip/spatial_scan_checks/env143_20261216`）。初期値の hash は 142 と同じだった（スキャン `eee8d033…`、V3 部分 `adc39ea6…`）。
- ① と ② のスキャンの部品の初期値は、最下位ビットで違う（① は 143 の `eee8d033…`、② は 141 の `1cf3c926…`）。spec の「① と ② の空間スキャンの初期値を同じにする」は、この点で満たしていない。ただし `selective_scan` の backward は非決定的（確認5）なので、同じ初期値から始めても学習は最初の更新から最下位ビットでずれる。影響は実質ないと見ている。
- ① の run・ログ・143 の単体確認の結果は、142 の本体の同じ相対パスへ写した（ログは `runs/short_clip/spatial_scan_logs/from143/`、21,643 ファイル、md5 一致）。
- ② の確認（142 へ写した後）：学習は 11,210 更新、loss と勾配はすべて有限。manifest は commit `8067772`・dirty なし・`SpatialScanPyramidAdapter`・学習するパラメータ 1,512,388・`scan_seed` 123・`resumed_at_step` 0・初期値の hash（スキャン `1cf3c926…`、V3 部分 `eb064323…`。141 の確認2 と同じ）。評価は持ち越し・reset1 とも 125 動画・313 物体、A4000、評価入口 `96e0f2ae…`、復元した種類 `v3_scan`、ログに Traceback なし。run・141 のログ（`runs/short_clip/spatial_scan_logs/`、19 ファイル）・141 の単体確認の結果（`runs/short_clip/spatial_scan_checks/`、35 ファイル）を 142 の本体の同じ相対パスへ写した（run は 21,641 ファイル、すべて md5 一致）。
- val-25（学習前と2 epoch ごと、`val_J&F`）：① 0.7885 → 0.7843 → 0.7632 → 0.7562 → 0.7832 → 0.7477、② 0.7885 → 0.7784 → 0.7830 → 0.7322 → 0.7332 → 0.7834（参考：対応なし(10ep) 0.7885 → 0.7866 → 0.7687 → 0.7802 → 0.7616 → 0.7901）。spec どおり最後の `checkpoint_10.pt` を評価した。

## 結果（spec 8）

集計は [`compare_2x2.py`](figures/2026-12-16-spatial-scan-2x2/compare_2x2.py)（入力 [`models.json`](figures/2026-12-16-spatial-scan-2x2/models.json)、出力 [`compare_result.json`](figures/2026-12-16-spatial-scan-2x2/compare_result.json)）。6つの評価で、125 動画・313 物体の ID の並びが一致することを確かめた。土台 `6d1aa6f3…`、evaluator `9033be28…`、index `1cef53ce…`、閾値 0、GPU はすべて A4000。評価入口は P0・対応なしが 12/09 の `bd40d9f1…`、①・② が新しい `96e0f2ae…`（確認6b で一致を確かめた）。

### 各モデルの J&F（tuning 125 動画、動画平均、%）

| モデル | 持ち越し J&F（J / F） | reset1 J&F | R ＝ 持ち越し − reset1（pp、95% 区間） |
|---|---|---|---|
| P0（Mamba なし） | 76.98（73.32 / 80.63） | — | — |
| ①（P0＋空間スキャン） | 76.14（72.42 / 79.86） | — | — |
| 対応なし(10ep)（V3） | 77.71（74.00 / 81.41） | 77.65 | +0.06 [−0.66, +0.82] |
| ②（V3＋空間スキャン） | 77.56（73.84 / 81.28） | 77.02 | +0.54 [−0.35, +1.58] |

### 比較（pp、動画単位の paired bootstrap 10,000 回・seed 123 の 95% 区間）

| 比較 | 扱い | 指標 | 差 | 95% 区間 | 上がった／下がった動画 | 判定 |
|---|---|---|---|---|---|---|
| 1（H1）② − 対応なし(10ep) | 確証的 | 持ち越し | −0.15 | [−0.92, +0.57] | 72 / 51 | **判定できなかった** |
| 2（H2）R(②) − R(対応なし) | 副次的 | R | +0.48 | [−0.42, +1.50] | 77 / 48 | — |
| 　同じ組の持ち越しどうし | 副次的 | 持ち越し | −0.15 | [−0.92, +0.57] | 72 / 51 | — |
| 　同じ組の reset1 どうし | 副次的 | reset1 | −0.62 | [−1.57, +0.24] | 63 / 62 | — |
| 3（H3）① − P0 | 副次的 | 持ち越し | −0.84 | [−2.83, +0.74] | 77 / 48 | — |
| 4 交互作用 (② − 対応なし) − (① − P0) | 探索的 | 持ち越し | +0.69 | [−0.95, +2.71] | 52 / 73 | — |
| 参考 ② − ① | 記述 | 持ち越し | +1.43 | [+0.01, +3.35] | 71 / 52 | — |
| 参考 対応なし − P0 | 記述 | 持ち越し | +0.73 | [−0.22, +1.62] | 86 / 39 | — |
| 参考 ② − P0 | 記述 | 持ち越し | +0.59 | [−0.49, +1.62] | 90 / 35 | — |

- 比較2〜4 は多重比較の補正をしない副次的・探索的な推定、参考の行は記述だけ。区間は tuning 125 動画の動画間のばらつきで、学習の seed による違いを含まない（単一 seed）。
- **H1 の判定（spec の判断基準どおり）**：比較1 は区間が0を含むので「判定できなかった」。修論のアブレーションには「この seed・構成・評価集合では、V3 への空間スキャンの追加による上積みを確認できなかった」と書き、差と区間を載せる。spec に従い、seed は足さず、設定を変えて回し直さない。B（11/5）とは土台・epoch・入れる場所が違うので、B と合わせて「空間情報は不要」「長期記憶が必要」とは一般化しない。
- 比較2：R の差は正の側に寄るが区間は0を含む。持ち越しどうしは −0.15、reset1 どうしは −0.62 で、R の差は主に reset1 の側が下がったことから来ている（12/09 の A-b と同じ形）。「state を使うようになった」とは書かない。
- 比較3：点推定は負で、区間は0を含む。
- 比較4：区間は0を含む。探索的な扱いなので、V3 の有無で空間スキャンの効果が変わるとは言わない。
- 平均と動画の数の向きが逆の比較がある（比較1：上がった動画 72・下がった動画 51 で平均 −0.15、比較3：77・48 で平均 −0.84）。少数の動画の大きな低下が平均を引き下げている。比較1 の動画ごとの差の中央値は +0.03pp、大きく下がった動画は `198021ad` −22.9、`616ad8ec` −19.5、`49eb0315` −15.0。比較3 の中央値は +0.41pp、大きく下がった動画は `ff77a145` −88.7、`b0c5459f` −32.1、`198021ad` −21.7（記述。外れの動画を除いた集計は判定に使わない）。

### 内訳分析（持ち越し、副の指標・探索的）

12/09 の [`breakdown.py`](figures/2026-12-09-alignment-p0/breakdown.py)（①・② の持ち越しの予測から、それぞれ 48〜49 秒）と [`secondary_table.py`](figures/2026-12-09-alignment-p0/secondary_table.py) を流用した。全表は [`secondary_table.md`](figures/2026-12-16-spatial-scan-2x2/secondary_table.md)・[`secondary.json`](figures/2026-12-16-spatial-scan-2x2/secondary.json)。

| モデル | ok | swap | bad | miss | ghost_other | ghost | silent |
|---|---|---|---|---|---|---|---|
| P0 | 71.25% | 3.12% | 10.62% | 1.78% | 0.23% | 3.02% | 9.98% |
| ① | 71.09% | 3.25% | 9.06% | 3.37% | 0.09% | 2.53% | 10.61% |
| 対応なし(10ep) | 71.94% | 2.51% | 9.31% | 3.01% | 0.19% | 2.87% | 10.16% |
| ② | 71.33% | 3.13% | 9.03% | 3.29% | 0.09% | 2.44% | 10.70% |

- 21,606 の物体×フレームに対する割合。カテゴリの定義は 12/09 の実験ログと同じ（物体が写っているフレーム：ok＝その物体を追えている、swap＝別の物体を出している、bad＝何もないところを出している、miss＝何も出していない。写っていないフレーム：ghost_other＝別の物体を出している、ghost＝何もないところを出している、silent＝何も出していない）。
- 空間スキャンを足すと（P0 → ①、対応なし → ②）、bad・ghost・ghost_other が減り、miss・silent が増える向きだった（写っていないときに出さなくなる一方、写っているときの見逃しも増えた）。② は対応なしより swap が多い（543 → 676 件）。
- 物体が写っていないフレームで物体スコアの logit が −1 以下の割合：P0 67.7%、対応なし 74.7%、① 78.4%、② 79.0%。写っているフレームで −1 以下：P0 1.2%、対応なし 3.3%、① 3.7%、② 3.6%。空間スキャンを足すと「いない」と出しやすくなる向きで、見逃し（miss）の増加と合っている（記述。原因は確かめていない）。

### 時間とメモリ

| | 1更新（epoch 平均） | val-25 | ピーク（ログの Mem） | 学習 | 1フレームの推論（評価） |
|---|---|---|---|---|---|
| ①（143） | 0.9 秒 | 885〜896 秒 | 5 GB | 4.4 時間 | 0.19 秒 |
| ②（141） | 1.8 秒 | 1,255〜1,477 秒 | 11 GB | 8.0 時間 | 0.28 秒（reset1 も 0.28） |
| 参考：対応なし(10ep)（141） | 1.8 秒 | 1,416〜1,496 秒 | 11 GB | 8.1 時間 | 0.32 秒（reset1 0.28） |
| 参考：P0 | — | — | — | — | 0.28 秒 |

- ① だけ 143（CPU が違う）で回したので、時間は他と直接は比べられない。どれも GPU は A4000。

## 片付け

- 12/17 06:00：141 の tmux `scan_train_v3scan` は chain の終了（DONE）とともに閉じていた。143 には tmux のセッションが残っていない（`scan_train_scan` は 12/17 00:30 に終了で閉じた）。GPU の予約表示（`scan_train_v3scan`・`scan_train_scan`）は外した。
- 12/17 08:04：ユーザーの確認を得て、142 の本体で `dev` を `feat/spatial-scan` へ fast-forward した（`7c18048` → `8067772`。push はしていない。本体の作業ツリーの未コミットの変更と重なるファイルはなかった）。ブランチ `feat/spatial-scan` は 142・141 とも残している（141 の `dev` は `7c18048` のまま）。
- 12/17 08:05ごろ：142・141 の worktree `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_scan` を `git worktree remove` で消した。消す前に照合し、中にあった本体にないファイルは `comet_logs/` のログ（142 で1個、141 で6個、各 4 KB）だけだったので、それぞれのサーバーの本体の `comet_logs/` へ写した（同じ名前のファイルはなく、`cmp` で一致）。ほかは本体へのリンク2つと `__pycache__` だった。
- 12/17 08:05ごろ：ユーザーの確認を得て、141 の本体から、142 から写した 12/09 の参照ファイル21個と、途中で止めた対照の pilot の run（`pilot_P0_none_f8_e10/20261216T180710+0900_8067772`、88 KB）を消した。もとから 141 にあった `runs/short_clip/P0/eval/tuning/P0`（10/30）は残した。141 の ② の run とログは 142 に写したうえで、141 にも残している。
- 12/17 08:06：ユーザーの確認を得て、143 に置いたものを消した：SAM2 の clone（`.venv-sam2`・`_C.so`・土台の checkpoint・`tuning_trajectories.json`・① の run とログ・単体確認の結果を含む）、MOSE の `train/` と `meta_train.json`（`/mnt/HDD10TB-2/aburatani/dataset/`）、uv の CPython 3.12.3（`~/.local/share/uv/`）。消す前に、143 の ① の run・単体確認の結果・ログ（21,643 ファイル）が 142 の本体と md5 で一致することを確かめ直した。143 の `2025_04_aburatani_samurai` はこの作業のものではないので触っていない。
- DanceTrack（spec 9）は、ユーザーの判断で行わない（12/17）。
