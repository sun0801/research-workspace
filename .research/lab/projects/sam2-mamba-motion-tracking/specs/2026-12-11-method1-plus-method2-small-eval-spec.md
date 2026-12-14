---
date: 2026-12-11
project: sam2-mamba-motion-tracking
source: brainstorm
status: approved
tags: [spec, experiment, method1, method2, dancetrack, small]
---

# 手法1＋手法2を SAM2.1 small で DanceTrack val に当てる評価 Spec

- **承認（12/11 17:30ごろ、ユーザー）**：第4版で承認。astra の最終レビュー（第3回）は Codex の利用上限で回らず、行っていない。実行は CLI の Claude に任せる。
- 第4版（12/11）：ユーザーの判断で、手法1の動き予測を FP32 で回し（診断用のラッパー。repo は変えない）、P-KFM2 を足して6行（SAMURAI の中で KF/Mamba × 手法2 あり/なし の 2×2）にした。
- 第3版（12/11）：[第2回のレビュー](2026-12-11-method1-plus-method2-small-eval-spec-review.md)（サブエージェント）を反映した。完了の判定に `_run.json` の中身とログの照合を足し、V1 を5行すべてに、見積もりを 142 の GPU の実際に合わせて直し、検出できる差の目安を書いた。
- 第2版（12/11）：[独立レビュー](2026-12-11-method1-plus-method2-small-eval-spec-review.md)（Codex gpt-6.2-astra、要修正7件）をすべて反映した。完了の判定、出力先、V1〜V3、仮説の書き方、判断の基準を直した。

「手法1・手法2」は修論の章立ての意味（手法1＝Mamba の動き予測で候補マスクを選ぶ、ViEW の本体。手法2＝SAM2 の中の temporal Mamba）。11/6 以前の資料の「手法①・②」とは別。

## 目的

修論の実験1（手法1・手法2の比較）の表に、手法1と手法2を両方入れた行を足す。6行を同じ土台（P0 = 公式 SAM2.1 small）・同じ設定で回し直し、組み合わせで上がるかを系列ごとの差で見る。学習はしない（推論だけ）。

## 背景

- 12/11 MTG で先生から「両方入れたらどうなるか」（[議事録](../meetings/2026-12-11-mtg.md)）。
- 実験1は small にそろえる（12/11 ユーザー承認、[進め方の整理](../../../../secretary/notes/brainstorm/2026-12-11-post-mtg-task-plan.md)の「土台のサイズ」）。ViEW の表（tiny）は参考扱い。
- これまでの small の DanceTrack 評価は F0（small を MOSE で全体を追加学習）の上の A-b（[実験ログ](../experiments/2026-11-25-method2-dancetrack-prelim-eval.md)、閾値0・後処理ありで S-F0 58.83、S-Ab 58.92）。今後の開発の土台は P0 なので、今回は P0 の上で回す（12/11 ユーザー判断）。
- 手法2の checkpoint は **P0 の基準案**（12/11 ユーザー判断）：`runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/checkpoints/checkpoint_10.pt`（sha256 `e6892462…`）。ViEW の手法2（tiny の基準案）と同じ方式。P0 の上の4本（対応なし・A-b・基準案・学習ベース）は MOSE でどれも P0 との差の区間が0をまたぐので、MOSE の値ではなく方式で選んだ（[実験ログ](../experiments/2026-12-09-alignment-p0-training.md)）。
- 物体スコアの閾値は 0、穴埋めの後処理あり（`sam2/_C.so` が読めることを確かめる。9/01〜12/09 の predictor の run は後処理が抜けていた）。

### コードで確かめたこと（12/11、SAM2 repo `dev` `7c18048` と `_dt` `9419a8f`、読み取りだけ）

- **コードの変更なしで両立する**。`scripts/main_inference_mot.py` の `--mode samurai_mamba_stateful` と `--trainer_checkpoint` は同時に指定できる。
  - 手法2は `SAM2Base._track_step` で memory attention の後・`_forward_sam_heads` の前に `pix_feat`（と高解像度の特徴）を変える。`samurai_mode` で分岐しない（`sam2/modeling/sam2_base.py:1181`）。
  - 手法1は `_forward_sam_heads` の中で、decoder が出した3候補から動き予測で選ぶ（`sam2_base.py:551`）。手法2で変わった特徴から出た候補を、手法1が選ぶ順になる。
  - 手法1の動き予測（`MambaStatefulMotionFilter`）は `nn.Module` ではないので、`--trainer_checkpoint` の strict な読み込み（`training/mose_adapter_eval.load_trainer_checkpoint`）とぶつからない。
- `samurai*` の設定は memory attention の RoPE の `feat_sizes` が [32,32]（`sam2.1` は [64,64]）。RoPE は実際のトークン数で作り直すので出力は同じ（CPU で 32 と 64 を比べて、self・cross とも差 0.0）。
- `samurai*` の設定の閾値は −1。閾値 0 はこれまでと同じ `eval_thr_mot.py`（`_forward_sam_heads` の前に `min_obj_score_logits` を上書き）でそろえる。SAMURAI の経路でも `_forward_sam_heads` の戻り値は8要素で、`out[6]` が物体スコア。
- 手法1は SAMURAI の memory の選び方（予測 IoU > 0.5・物体スコア > 0・KF の IoU > 0）も含む。この3つの条件が掛かるのは、過去の条件のないフレームの空間 memory を選ぶところだけ。プロンプトのフレームは別に入り、直前のフレームは条件を満たさなくても入る。object pointer は別のループで取る（`sam2_base.py:888`〜`:986`）。
- 手法1の動きの状態（`motion_states[oid]`）と手法2の state（`_obj_streams[obj_id]`）は別に持つ。ただし手法2がスコアや候補を変えれば、選ばれる box、動きの状態、後の memory の入力は変わる。
- 初出のフレームでは GT の box から ID ごとに1回推論し、伝播ではその出力を使い回す。以後、temporal Mamba は ID ごと・フレームごとに `stream_step` を1回呼ぶ（`sam2_video_predictor.py:269`・`:597`、`sam2_base.py:1195`）。閾値のラッパーは SAMURAI の分岐より前の共通の head で毎回上書きする（`sam2_base.py:499`）。
- 手法1の Mamba（`2025_09_aburatani_Mamba_Trackers/ssm_tracker/saved_ckpts/mamba_stateful_dancetrack/epoch100.pth`、DanceTrack train で学習）と `kf_score_weight: 0.25` は tiny と small の設定で同じ。
- `9419a8f` から `dev` までで、推論の経路（`sam2_base.py`・`sam2_video_predictor.py`・`main_inference_mot.py`）は変わっていない。`load_trainer_checkpoint` も同じ。
- `_dt` で、P0 の基準案の manifest から blockshift・k=9・bilinear が読めること、`sam2._C`（本体の `sam2/_C.cpython-312-x86_64-linux-gnu.so`）が読めることを確かめた。`_dt` の `checkpoints/sam2.1_hiera_small.pt` は sha256 `6d1aa6f3…`（P0）。

## 検証したい問い

手法1と手法2を同時に入れると、それぞれ単独より上がるか。副の問いとして、手法2がある状態でも、動き予測を KF から Mamba に置き換えると上がるか（2×2）。

## 仮説

- H1（上乗せ）：手法2は特徴を変えて物体スコアを下げ、別の人に乗る重複の出力を減らす（tiny の基準案の分析）。手法1は3候補の中から動き予測で選ぶ。働く場所が違うので、手法1＋2は手法1・手法2のどちらよりも上がる。
- 反対の見込み：
  - 手法2は候補に正解を入れる方向には効いていない（[候補マスクの分析](../experiments/2026-12-08-candidate-gt-coverage.md)）。両方とも「誤った出力を減らす」側に効くなら、伸びは重なって足し算にならない。
  - SAMURAI の memory の選び方は、過去の条件のないフレームの空間 memory に物体スコア > 0 を求める。手法2が物体スコアを下げると、選ばれる空間 memory の元のフレームや数が変わりうる。手法2を学習したときの memory の並び（連続したフレーム）からも離れる。実際に数が減るか、それが差を説明するかは推測。

## 実験・実装内容

SAM2 repo のコードは変えない。推論の入口とフラグの組み合わせだけで6行を回す。新しく書くのは、列のスクリプト・ラッパー（閾値 0 の上書きと動き予測の FP32。V3 用に alphas を0にする診断）・集計スクリプト（repo の外か `results/` の下）だけ。

### 表の行（略称）

| 略称 | 由来 | 中身 | `--mode` | 重みの指定 |
|---|---|---|---|---|
| P-SAM2 | P0 の SAM2 | 公式 small そのまま | `sam2` | なし（`checkpoints/sam2.1_hiera_small.pt`） |
| P-KF | P0 の SAMURAI（カルマンフィルタ） | 候補を KF で選ぶ＋SAMURAI の memory の選び方 | `samurai` | なし |
| P-M1 | P0 の手法1 | P-KF の KF を state carry 型の Mamba に置き換え | `samurai_mamba_stateful` | なし |
| P-M2 | P0 の手法2 | P0 を固定し、基準案の temporal Mamba を足す | `sam2` | `--trainer_checkpoint` P0 の基準案 |
| P-KFM2 | P0 の SAMURAI（KF）＋手法2 | P-KF に P-M2 の temporal Mamba を足す（2×2 を作るための行） | `samurai` | `--trainer_checkpoint` P0 の基準案 |
| P-M12 | P0 の手法1＋手法2 | P-M1 に P-M2 の temporal Mamba を足す | `samurai_mamba_stateful` | `--trainer_checkpoint` P0 の基準案 |

共通：`--model_name small`、`--autocast_dtype bfloat16`（ただし手法1の動き予測の Mamba だけは FP32。下記）、`--no_video`、`--save_candidate_debug`、`--video_folder ./data/DanceTrack/val/val/`、物体スコアの閾値 0（`eval_thr_mot.py` で上書き）、穴埋めの後処理あり（`fill_hole_area` 8）、`M2_ADAPTER_STATE_OFFLOAD` は外す。`kf_score_weight` 0.25 と memory の選び方の閾値は設定ファイルの値のまま（P-KF・P-M1・P-M12 で同じ）。small の設定ファイルの違いは、`sam2.1` → `samurai` が RoPE の `feat_sizes` と SAMURAI の設定、`samurai` → `samurai_mamba_stateful` が動き予測の設定だけ。

- 手法1の動き予測の精度（12/11 ユーザー判断）：推論は bf16 の autocast の中で動き、`MambaStatefulMotionFilter` は autocast を外していないので、そのままでは box の座標が bf16 に丸められる（1024 換算で 2〜4 px 刻み。KF は numpy なので影響なし）。診断用のラッパー（`eval_thr_mot.py` と同じやり方。repo は変えない）で、`MambaStatefulMotionFilter` の中で `self.model` を呼ぶところ（`_rebuild_state_from_history`・`_advance_state`）だけ `torch.autocast(enabled=False)` にして FP32 で回す。閾値 0 の上書きと1つのラッパーにまとめ、6行すべてを同じラッパーで回す（動き予測のない行では何もしない）。

- どの行も、各 ID は GT の初出の box で初期化する（修論の表に条件として書く）。
- 出力先は行ごとに `--exp_name m1m2_small_20261211/<略称>` とし、出力は `results/m1m2_small_20261211/<略称>/<mode>_small/`（`<mode>` は `--mode` の値）。同じ mode の2行（P-SAM2 と P-M2、P-KF と P-KFM2、P-M1 と P-M12）が上書きし合わないようにする。

## 使用データ・モデル

- データ：DanceTrack val 25系列
- SAM2：P0（`checkpoints/sam2.1_hiera_small.pt`、sha256 `6d1aa6f3…`）
- 手法2：P0 の基準案 `checkpoint_10.pt`（sha256 `e6892462…`）
- 手法1：`mamba_stateful_dancetrack/epoch100.pth`（設定ファイル `sam2/configs/samurai_mamba_stateful/sam2.1_hiera_s.yaml` が指す）
- コード：既存の `_dt` worktree（`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt`、`9419a8f`）で固定する（12/11 ユーザー判断）。本体の `dev` は他のチャットが触り、評価は1系列ごとに Python を起動するので、途中で変わると後の系列に効くため

## 比較対象・ベースライン

- 主：P-M12 − P-M1（手法1に手法2を足した分）、P-M12 − P-M2（手法2に、動き予測による選び方と SAMURAI の memory の選び方を合わせて足した分）
- 副：P-M12 − P-KFM2（手法2がある状態での、動き予測の KF → Mamba の置き換え）、P-M1 − P-KF（手法2がない状態での同じ置き換え）、P-KFM2 − P-KF、P-M2 − P-SAM2、P-KF − P-SAM2、P-M1 − P-SAM2、P-M12 − P-SAM2
- 副（探索的）：交互作用。SAMURAI の中の 2×2 では `(P-M12 − P-KFM2) − (P-M1 − P-KF)`（手法2の有無で、Mamba と KF の差が変わるか）。もう1つは `P-M12 − P-M1 − P-M2 + P-SAM2`。どちらも同じ引き直しで出し、相乗・打ち消しを論じるときだけ使う

## 評価指標

- HOTA（主）、DetA、AssA、IDF1、IDSW。TrackEval はこれまでと同じ設定（HOTA・CLEAR・Identity）
- 系列ごとの差の平均（系列を等しく重み付け）と 95%区間（paired bootstrap 10,000回・seed 123、全比較・全指標で同じ引き直し）、上がった系列の数
- TrackEval の COMBINED の値も並べる。COMBINED の差と系列平均の差は別の量で、符号が変わることがある（旧 small の S-Ab − S-F0 は COMBINED +0.09、系列平均 −0.12）。判断には系列平均を使う
- 補助：出力の数・TP・FP（CLEAR）、物体スコアの logit の分布（`eval_thr_mot.py` の集計）

## 成功/失敗の判断基準

主の主張は1つに固定する：「この重み・この評価条件で、P-M12 の系列平均の HOTA が、P-M1 と P-M2 の両方を上回る」。主の2つの比較の両方の区間が0より上のときだけ、この主張が成り立つとする（2つ同時に求める1つの主張なので、多重比較の補正はしない）。

各比較の区間は、ほかと独立に3つに分けて記録する。

| 区間 | 書き方 |
|---|---|
| 0より上 | その比較で上がったのを確認 |
| 0を含む | 差は見えない |
| 0より下 | その単独の手法より下がった |

- 主の2つがどちらも「0より上」：上乗せあり。修論で「両方入れると、どちらか片方だけより上がる」と書ける
- それ以外：2つの比較の結果をそのまま書く（例：P-M12 − P-M1 だけ0より上なら、「手法1に手法2を足すと上がったが、手法2に手法1を足した分は見えない」）
- 相乗・打ち消しは交互作用の区間で論じる（探索的）。memory の選び方との関係を調べるなら別の spec にする

検出できる差の目安：同じ設定の前回の比較（S-Ab − S-F0、small、閾値0・後処理あり）では、HOTA の系列平均の差の 95%区間の幅が約 ±1.8、系列ごとの差は −10.9〜+10.9。主の2つの差がどちらもおよそ 2 HOTA より小さいと、主の主張は成り立ちにくい。そのときは「この評価の精度（系列 25本・単一 seed）では、組み合わせの差は見えない」と書く。

修論の表には TrackEval の COMBINED の値を載せ、本文の比較には系列平均の差と区間を使う。2つの符号が逆になったときは、表の差の向きと本文の結論が食い違って見えるので、本文にそのことと両方の値を書く。

単一 seed。副の比較は探索的に読み、補正はしない。これは評価で、手法の調整（重み・閾値の探索）はしない。

## 実施手順

### 1. 確認（本番の前）

| 項目 | 合格の条件 |
|---|---|
| V1 組み立て（CPU か GPU、0043 の前） | P-SAM2：`samurai_mode` 偽、`motion_filter` なし、adapter なし。P-KF：`samurai_mode` 真、`motion_model_type` が `kalman`、adapter なし。P-M1：`samurai_mode` 真、`motion_model_type` が `mamba_stateful`、動き予測の重みが読み込み済み、adapter なし。P-M2：`samurai_mode` 偽、`motion_filter` なし。P-KFM2：P-KF と同じ（`kalman`）。P-M12：P-M1 と同じ動き予測。P-M1・P-M12：ラッパーを通したとき、動き予測の `self.model` の出力が float32（forward hook で確かめる）。P-M2・P-KFM2・P-M12：adapter が `v3_corr`・`image`・窓15・blockshift・k=9・bilinear、3段（64・128・256）、`per_object_state` 真、checkpoint の sha256 `e6892462…`、読み込んだ後の SAM2 の部分（519 テンソル）が P0 のファイルと一致。動き予測の重みの sha256 を記録（142 は `ee3e2b70…`） |
| V2 パイロット（dancetrack0043、A4000、6行。本番と同じ列のスクリプト・完了の判定で回す） | 下の「完了の判定」をすべて満たす（0043 の期待値：14 ID、ID ごとに初出のフレーム f から最後まで `N − f + 1` 個、合計 1,970、`attr_values_seen == {"0.0": 3940}`、`last_yielded` 182。更新回数は既存の S-Ab の 0043 の `_run.json` とも照合）。P-M1・P-M12：候補の CSV で、直前の reset から5回以上受け入れた後の行では `used_true_state_carry` が真、`kf_candidate_ious`・`weighted_scores` が空でなく `selected_idx == argmax(weighted_scores)`。V2 の出力はそのまま本番の 0043 に使う |
| V3 つなぎ方の確認（0043、同じ GPU・同じ環境、診断用のラッパー。repo は変えない） | ラッパーは `eval_thr_mot.py` の閾値 0 の上書きと重ねる。checkpoint を読んだ後に3段の `alphas` を0にし、0になったことを確かめる。初出と伝播の両方で、3段の入出力の dtype・shape が同じ、出力が有限、`torch.equal(出力, 入力)`。そのうえで、0 にした P-M12 の MOT `.txt` が P-M1 と、0 にした P-KFM2 が P-KF と、0 にした P-M2 が P-SAM2 とバイト単位で一致。違えば、最初にずれた ID・フレームを特定し、`adapter.bypass=True`（入力をそのまま返す）の場合と比べる |

- 観察（合格の条件にしない）：P-M12 の 0043 の出力が P-M1・P-M2 のどちらとも違うか。

### 2. 本番

- 割り当て：0041・0094 は6行とも RTX PRO 4500（手法2の state が 16 GB に載らないため）。ほかの系列は RTX A4000 を基本とし、時間を縮めるために系列を丸ごと PRO 4500 に移してもよい。1つの系列の6行は、必ず同じ GPU の機種・同じソフトウェアの環境で回し、系列ごとの GPU の割り当てを表で残す。
- 列のスクリプトは、ジョブごとに GPU 名・dtype・後処理の設定・`sam2._C.__file__` とその sha256・終了コード（そのジョブのコマンドの直後に取る）をログに書く。`_run.json` を書かない3行（P-SAM2・P-KF・P-M1）の GPU 名もこのログで残す。
- 完了の判定（1つのジョブのログ・閾値の集計・候補の CSV・MOT の `.txt`・`_run.json` を一組として見る。再実行のときも同じ）：
  - どの行も：終了コード 0、正常に最後まで回ったログ、後処理を飛ばした警告なし、ログの `[INFO] mode=…, config=…`・`predictor.samurai_mode=`・`SAMURAI mode: …, motion_model_type: …` が行と合う、閾値の集計で `calls == logits_total ==` その系列の期待される ID×フレーム数で `attr_values_seen` が `"0.0"` だけ、候補の CSV の (フレーム, ID) が期待どおり、MOT の `.txt` があり形式が正しい。空のマスクは MOT の行を出さないので、MOT の最後の行を完走の証拠にしない
  - P-SAM2・P-KF・P-M1：`_run.json` が無い。P-M1・P-M12：ログに動き予測が FP32 で回ったこと（ラッパーの記録）がある
  - P-M2・P-KFM2・P-M12：`_run.json` の `adapter_type == "v3_corr"`、`corr_method == "blockshift"`、`corr_block_k == 9`、`corr_block_transport == "bilinear"`、`trainer_checkpoint_sha256` が `e6892462…`、`model_cfg` が行と合う、`autocast_dtype`、`device_name`、`last_yielded == num_frames − 1`、ID ごとの更新回数が `N − f + 1`。manifest の写し忘れで通常の V3 として読まれた run をここで落とす
  - 6行 × 25系列がすべてそろったのを照合してから TrackEval に渡す（val 全体の ID×フレームは 245,291）
- GPU は使う前に空きを確かめ、ユーザーに聞く。tmux で回すかコマンドを渡すかもそのとき確認する。
- 見積もり（前回の `m2_small_20261210_fill/lane_a4000.log` の実績から）：A4000 で23系列の `sam2` の行が約3.7時間、adapter の行が約6.2時間。6行で約30時間＋SAMURAI の分（P-KFM2 で約6時間増えた）。142 は A4000 が1枚（GPU0）と PRO 4500 が1枚（GPU1）なので、142 だけで回すなら系列の一部を丸ごと PRO 4500 に移して、半日〜1日。141 の A4000 も使えば半日弱。141 で回すには 141 にも `9419a8f` のコードと、P0 の基準案の `manifest.json`・`config_resolved.yaml`（checkpoint と一緒に）が要る（そのとき worktree を作るか確認する）。

### 3. 集計

TrackEval（COMBINED と系列ごと）、paired bootstrap（主・副・交互作用）、補助の集計。

### 4. 記録

実験ログ `experiments/2026-12-11-method1-plus-method2-small-eval.md` に記録し、MTG 資料のエントリを作る。

- 出力：SAM2 repo `results/m1m2_small_20261211/<略称>/<mode>_small/`。V3 の出力は `results/m1m2_small_20261211/v3/` の下に分ける
- 列のスクリプト・ログ・集計：ワークスペース `experiments/figures/2026-12-11-method1-plus-method2-small/`

## 期待される結果

6行の HOTA などの表と、主・副の比較の系列平均の差と区間。修論の実験1の表に入れる（tiny の ViEW の表は参考）。

## リスク・懸念

- tiny の ViEW の表（閾値 −1・後処理なし）とは土台・閾値・後処理が違うので並べない（参考扱い）。
- 最終の手法2（object pointer・空間スキャン）が決まったら、P-M2・P-M12 は回し直しになる。
- 他のチャットの学習と GPU を取り合う。
- P0 の基準案は MOSE で P0 との差が見えていない重み。P-M2 − P-SAM2 が0をまたいでも、それは今の手法2の結果として書く。
- P-M12 − P-M2 は Mamba の動き予測と SAMURAI の選び方（候補・memory）をまとめた差。P-KF − P-SAM2 が大きいと、組み合わせで効いたのが Mamba なのか SAMURAI 一般なのかを分けられない（このため P-KFM2 を足した。P-M12 − P-KFM2 で、手法2がある状態での Mamba と KF の差を見る）。
- `_dt/sam2/` に `_C.so` は無く、venv の editable finder を通して本体の `sam2/_C.so` が読まれる。評価の途中で本体の `_C.so` が作り直されると後の系列だけ変わるので、ジョブごとに読んだファイルと sha256 を記録する。

## 未決事項

- 141 を使うか（GPU の空き次第）。使うなら 141 のコードの置き場所。
- 評価のあと `_dt` を消すか（12/10 の AGENTS.md の worktree の規則）。消す前の照合には、ジョブで `_dt` の中にできる `comet_logs/` と `visualization/<mode>/small/`（`--no_video` でも作られる）も入れる。

## 関連brainstorm

- [手法1＋手法2を small で当てる評価](../../../../secretary/notes/brainstorm/2026-12-11-method1-plus-method2-small-eval.md)
- [12/11 MTG 後の進め方](../../../../secretary/notes/brainstorm/2026-12-11-post-mtg-task-plan.md)
