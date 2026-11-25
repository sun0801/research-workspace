---
date: 2026-11-25
project: sam2-mamba-motion-tracking
source: chat
status: approved
approved: 2026-11-25（ユーザーが「その形でspec作って進めて」と承認。チャットで示した形：ID ごとの状態、2条件の比較、Mambaを外したときの一致の確認、1系列の試しで間に合わなければ中止）
tags: [spec, experiment, temporal-mamba, sam2, dancetrack, view-poster]
---

# 手法2（A-b）の DanceTrack での予備評価 Spec

## 目的

ViEW のポスター（最終締切 2026-11-26）の実験結果の表に、手法2の DanceTrack の結果を載せられるかを判断する。手法2は、SAM2 のデコーダの手前に temporal Mamba を入れる手法で、今の版は A-b（潜在特徴の対応で state を運ぶ）である。これまでは MOSE（J&F）でしか評価していない。

- これは予備評価である。MOSE で学習したモデルを、DanceTrack では学習せずにそのまま当てる。学習は1回だけ（単一 seed）。
- 結果が良くても悪くても、そのまま記録する。ポスターに載せるかは、結果を見てユーザーと先生が決める。

## 比べる条件（2つ）

どちらも SAM2.1 Hiera-small、入力 1024、`--mode sam2`（カルマンフィルタ・動き予測なし）で動かす。

| 条件 | SAM2 の重み | temporal Mamba |
|---|---|---|
| S-F0（基準） | F0：MOSE で SAM2 全体を追加学習した重み（`runs/mose_temporal_mamba_20260930/F0_step_002789.pt`） | なし |
| S-Ab（手法2） | 同じ F0（A-b の学習では SAM2 を固定したので、checkpoint の SAM2 部分は F0 と同じはず。検証 V2 で確かめる） | A-b：`runs/short_clip/A_corr_ckpt/20261105T123304+0900_354e415/checkpoints/checkpoint_22.pt`（MOSE の評価で使った最終の重み。softmax・画像エンコーダ特徴・窓15・τ=0.02） |

- 手法2の効果は S-Ab − S-F0 で見る。ポスターの表の SAM2 の行（Hiera-tiny、追加学習なし、51.27）とは、モデルの大きさも重みも違うので直接比べない。
- autocast は2条件とも bfloat16 にする（MOSE の評価と同じ）。既存の MOT 推論の既定は float16 なので、オプションで切り替える。
- 初期化は既存と同じで、各 ID の初出フレームの GT の bbox を与える。

## 実装の変更（SAM2 repo、worktree で行う）

`dev`（`26268cd`）から worktree とブランチ `feat/method2-dancetrack-eval` を切って作業する。`data/`・`checkpoints/`・`results/` は本体へのシンボリックリンクにする。コミットはユーザーの依頼があってから行う。

1. `sam2/modeling/temporal_adapters.py`：`TemporalAdapterBase` の推論時の state を、ID ごとに持てるようにする（`per_object_state` フラグ。既定は False で、今の動作は変えない）。MOT では同じフレームで複数の ID を順に処理するので、ID ごとに state・最後のフレーム番号・更新回数を持つ。フレームの順の検査は ID ごとに行う。
2. `scripts/main_inference_mot.py`：次のオプションを足す。どれも指定しなければ今の動作と同じ。
   - `--sam2_checkpoint`：SAM2 の重みを差し替える（F0 の `payload["model"]` を strict で読み込む）
   - `--trainer_checkpoint`：学習の checkpoint から SAM2 と temporal Mamba をまとめて読み込む（`training/mose_adapter_eval.py` の `load_trainer_checkpoint` と同じ規則）。読み込んだ Mamba は `per_object_state=True` にする
   - `--autocast_dtype {float16,bfloat16}`（既定 float16）
   - 系列の一覧はファイルで渡せる（`--testing_set`、既存）。

## 検証（本番の前に Claude が行う）

- V1：オプションを付けない既存の実行（tiny・sam2 mode・最短の系列 dancetrack0043）の出力 txt が、変更前のコードの出力とバイト単位で一致する。
- V2：F0 が推論用の SAM2（`configs/sam2.1/sam2.1_hiera_s.yaml`）に strict で読み込める。checkpoint_22 の SAM2 部分（`temporal_mamba_adapter.` 以外）が F0 と一致する。
- V3：ID ごとの state の単体テスト。小さな入力で、2つの ID を交互に流した出力が、ID ごとに単独で流した出力と一致する。`per_object_state=False` では今までどおり2つ目の ID でエラーになる。
- V4：S-Ab で dancetrack0043 を本番と同じコマンドで最後まで流す（パイロット）。NaN・エラーがないこと、Mamba が全 ID・全フレームで呼ばれていること（更新回数）を確かめ、1フレームあたりの時間を測る。S-F0 も同じ系列で流して時間を測る。

## 本番

- DanceTrack val 25系列（25,508フレーム）× 2条件。
- 系列を4つの組に分け、組ごとに1枚の GPU で2条件とも回す。GPU は RTX A4000 だけを使う（141 の3枚と 142 の1枚）。`CUDA_DEVICE_ORDER=PCI_BUS_ID` を付け、開始時にデバイス名を確かめる。
  - （2026-11-25 変更）当初は 142 の A4000 と PRO 4500 に分ける予定だったが、ユーザーの指摘（GPU で結果が変わる）を受けて A4000 にそろえた。パイロットで、141 と 142 の A4000 の出力がバイト単位で一致し、PRO 4500 とは 1,970 行中 964 行が違うことを確かめた。
- 本番はユーザーが tmux で実行する。Claude はコマンドを渡す。
- **中止の基準**：V4 で測った時間から見積もり、25系列×2条件が 11/26 の 10:00 までに終わらない場合は本番を回さない。ポスターは「評価中」のままにする。

## 評価

- TrackEval（HOTA・DetA・AssA・IDF1・IDSW）。既存の `run_mot_challenge.py` と同じ設定。
- 主な比較：S-Ab − S-F0 の HOTA。系列単位の paired bootstrap（25系列、10,000回、seed 123）で95%区間を出す。DetA・AssA・IDF1・IDSW は参考。
- 書き方：「MOSE で学習した手法2を DanceTrack にそのまま当てた予備評価、単一 seed」と、条件を結論と同じ行に書く。

## しないこと

- DanceTrack での学習、閾値・ハイパーパラメータの調整（val の結果を見て設定を変えない）。
- 動き予測（手法1）との組み合わせ。
- test への提出。
