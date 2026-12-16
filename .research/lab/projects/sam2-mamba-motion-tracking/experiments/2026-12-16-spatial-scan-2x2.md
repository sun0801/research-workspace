---
date: 2026-12-16
project: sam2-mamba-motion-tracking
type: experiment-log
spec: ../specs/2026-12-16-spatial-scan-2x2-spec.md
status: running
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
| ② 本学習 → 持ち越し（`V3SCAN10`）→ reset1（`V3SCAN10-reset1`） | 141 GPU2（A4000） | `scan_train_v3scan`（141） | `runs/short_clip/P0_v3scan_f8_e10/20261216T183556+0900_8067772` | 学習 12/16 18:35〜12/17 02:34（8.0 時間）、評価中 |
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
