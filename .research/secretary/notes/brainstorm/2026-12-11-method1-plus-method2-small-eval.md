---
date: 2026-12-11
project: sam2-mamba-motion-tracking
source_todo: 手法1と手法2を両方入れたパターンを試す（12/11 MTG）
topic: 手法1＋手法2を SAM2.1 small で DanceTrack val に当てる評価
status: exploratory
tags: [brainstorm, research]
---

# 手法1＋手法2を SAM2.1 small で DanceTrack val に当てる評価

## 読み込んだ文脈

- [12/11 MTG 議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-11-mtg.md)（先生「両方入れたらどうなるか」）
- [12/11 MTG 後の進め方](2026-12-11-post-mtg-task-plan.md)（土台のサイズ：開発・実験1は small、P0 = 公式 SAM2.1 small）
- [small の手法2の評価](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-25-method2-dancetrack-prelim-eval.md)（F0 の上、閾値0・後処理ありで S-F0 58.83、S-Ab 58.92）
- [tiny の基準案](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-01-view-blockshift-tiny.md)
- [P0 の上の位置合わせ4本](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md)（MOSE tuning の J&F、4本とも P0 との差の区間は0をまたぐ）

## 問い

手法1（候補マスクを Mamba の動き予測で選ぶ）と手法2（memory attention と mask decoder の間の temporal Mamba）を同時に入れると、それぞれ単独より上がるか。

## コードを読んで分かったこと（SAM2 repo `dev` `7c18048`、読み取りだけ）

- **コードの変更なしで両立する**。`scripts/main_inference_mot.py` の `--mode samurai_mamba_stateful` と `--trainer_checkpoint` は同時に指定できる。
  - 手法2は `SAM2Base._track_step` で memory attention の後・`_forward_sam_heads` の前に `pix_feat` を変える。`samurai_mode` で分岐しない（`sam2_base.py:1181`）。
  - 手法1は `_forward_sam_heads` の中で、decoder が出した3候補から動き予測で選ぶ（`sam2_base.py:551`）。手法2で変わった特徴から出た候補を、手法1が選ぶ順になる。
  - 手法1の動き予測（`MambaStatefulMotionFilter`）は `nn.Module` ではないので、`--trainer_checkpoint` の strict な読み込み（`load_trainer_checkpoint`）とぶつからない。
- `samurai*` の設定は memory attention の RoPE の `feat_sizes` が [32,32]（`sam2.1` は [64,64]）。RoPE は実際のトークン数で作り直すので、出力は同じ（CPU で 32 と 64 を比べて差 0.0、self・cross とも）。
- `samurai*` の設定の閾値は −1。閾値 0 は、これまでと同じ `eval_thr_mot.py`（`_forward_sam_heads` の前で `min_obj_score_logits` を上書き）でそろえる。SAMURAI の戻り値も8要素で、`out[6]` が物体スコア。
- 手法1は SAMURAI の memory の選び方（予測 IoU > 0.5・物体スコア > 0・KF の IoU > 0）も含む。手法2は連続したフレームの memory で学習したので、手法1＋2では memory の並びが学習時と変わる。
- 手法1の Mamba（`mamba_stateful_dancetrack/epoch100.pth`、DanceTrack train で学習）と `kf_score_weight: 0.25` は tiny と small の設定で同じ。
- `9419a8f`（`_dt` worktree、これまでの DanceTrack の手法2の評価のコード）から `dev` までで、推論の経路（`sam2_base.py`・`sam2_video_predictor.py`・`main_inference_mot.py`）は変わっていない。変わったのは `temporal_adapters.py`・`latent_correspondence.py`（learned_joint の追加だけ）と `mose_adapter_eval.py`。
- 手法2は ID ごとの state で 1 ID あたり約 576 MB を GPU に持つ。0041・0094 は A4000 に載らないので、これまでどおり PRO 4500 で回す。

## 手法2の checkpoint の候補

| 候補 | 土台 | 中身 | 評価 |
|---|---|---|---|
| F0 の A-b（11/05 学習、`checkpoint_22`） | F0（small を MOSE で全体を追加学習） | softmax の対応付け、22 epoch | SAM2・手法2の行は 12/10 の回し直しをそのまま使える。表の「SAM2」が公式の SAM2 でなくなる。今後の開発の土台（P0）と違う |
| P0 の 対応なし（`64cf00ee…`） | P0（公式 small） | state を運ばない | MOSE 77.71 |
| P0 の A-b（`9f706e3f…`） | P0 | softmax の対応付け、10 epoch | MOSE 77.51。F0 の A-b と同じ方式 |
| P0 の 基準案（`e6892462…`） | P0 | 9×9 の平行移動（ViEW の手法2と同じ方式） | MOSE 77.33。tiny の ViEW の表と方式がそろう |
| P0 の 学習ベース（簡易版、`7fdb08cc…`） | P0 | u₀＋Δu。ヘッドが上限に張り付いた | MOSE 77.92。MOT の経路では未実行 |

- P0 の4本は、MOSE で P0 との差の区間がどれも0をまたぐ。MOSE の値で選ぶと雑音で選ぶことになるので、方式の定義で選ぶ。

## 未解決の問い

- 手法2の checkpoint（ユーザー判断）
- コードを固定する場所（他のチャットが `dev` を触る。1系列ごとに Python を起動するので、途中でコードが変わると後の系列に効く）
- 最終の手法2（object pointer・空間スキャン）が決まったら、この表は回し直しになる

## 関連ファイル

- spec 案（承認後に `specs/2026-12-11-method1-plus-method2-small-eval-spec.md`）

---

## 追記 16:40：ユーザーの判断と spec 案

### 決まったこと（ユーザー 12/11）

- 手法2の checkpoint は **P0 の基準案**（`runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/checkpoints/checkpoint_10.pt`、sha256 `e6892462…`）。5行とも P0（公式 SAM2.1 small、`checkpoints/sam2.1_hiera_small.pt`、`6d1aa6f3…`）の上で回す
- コードは既存の `_dt` worktree（`9419a8f`）で固定する。新しい worktree は作らない
  - `_dt` で P0 の基準案の manifest が読めること（blockshift・k=9・bilinear）、読み込みの関数が `dev` と同じこと、`sam2._C` が読めること（本体の `sam2/_C.cpython-312-x86_64-linux-gnu.so`）を確認した（16:35）

### spec 案（承認されたら `specs/2026-12-11-method1-plus-method2-small-eval-spec.md` に保存）

#### 目的

修論の実験1の表に、手法1と手法2を両方入れた行を足す。5行を同じ土台（P0）・同じ設定で回し直し、組み合わせで上がるかを系列ごとの差で見る。学習はしない。

#### 仮説

- H1（上乗せ）：手法2は特徴を変えて物体スコアを下げ、別の人に乗る重複の出力を減らす（tiny の基準案の分析）。手法1は3候補の中から動き予測で選ぶ。働く場所が違うので、手法1＋2は手法1・手法2のどちらよりも上がる
- 反対の見込み：
  - 手法2は候補に正解を入れる方向には効いていない（候補マスクの分析）。両方とも「誤った出力を減らす」側に効くなら、伸びは重なって足し算にならない
  - SAMURAI の memory の選び方は物体スコア > 0 を条件にする。手法2が物体スコアを下げると memory に入るフレームが減り、手法2が学習したときの memory の並び（連続したフレーム）からも離れる

#### 表の行（略称）

| 略称 | 由来 | 中身 | `--mode` | 重みの指定 |
|---|---|---|---|---|
| P-SAM2 | P0 の SAM2 | 公式 small そのまま | `sam2` | なし（`checkpoints/sam2.1_hiera_small.pt`） |
| P-KF | P0 の SAMURAI（カルマンフィルタ） | 候補を KF で選ぶ＋SAMURAI の memory の選び方 | `samurai` | なし |
| P-M1 | P0 の手法1 | KF を state carry 型の Mamba（`mamba_stateful_dancetrack/epoch100.pth`）に置き換え | `samurai_mamba_stateful` | なし |
| P-M2 | P0 の手法2 | P0 を固定し、基準案の temporal Mamba を足す | `sam2` | `--trainer_checkpoint` P0 の基準案 |
| P-M12 | P0 の手法1＋手法2 | P-M1 に P-M2 の temporal Mamba を足す | `samurai_mamba_stateful` | `--trainer_checkpoint` P0 の基準案 |

共通：`--model_name small`、`--autocast_dtype bfloat16`、`--no_video`、`--save_candidate_debug`、物体スコアの閾値 0（`eval_thr_mot.py` で上書き）、穴埋めの後処理あり、DanceTrack val 25系列、`_dt`（`9419a8f`）。KF の重み `kf_score_weight` 0.25 と memory の選び方の閾値は設定ファイルの値のまま（P-KF・P-M1・P-M12 で同じ）。

#### 比べるもの

- 主：P-M12 − P-M1（手法1に手法2を足した分）、P-M12 − P-M2（手法2に手法1を足した分）
- 副：P-M1 − P-KF、P-M2 − P-SAM2、P-KF − P-SAM2、P-M1 − P-SAM2、P-M12 − P-SAM2
- 指標：HOTA（主）、DetA、AssA、IDF1、IDSW。TrackEval はこれまでと同じ設定
- 系列ごとの差の平均と 95%区間（paired bootstrap 10,000回・seed 123、全比較・全指標で同じ引き直し）、上がった系列の数
- 補助：出力の数・TP・FP（CLEAR）、物体スコアの logit の分布（`eval_thr_mot.py` の集計）

#### 判断の基準（主の2つの HOTA）

| 結果 | 読み方 |
|---|---|
| 2つとも区間が0より上 | 上乗せあり。修論で「両方入れると上がる」と書ける |
| 片方だけ0より上 | 足した側の手法だけが効いている |
| 2つとも区間が0をまたぐ | 組み合わせの差は見えない。そのまま書く |
| P-M12 が片方より下で区間が0をまたがない | 打ち消し。memory の選び方との関係を別の spec で調べる |

単一 seed、多重比較の補正なし。これは評価で、手法の調整（重み・閾値の探索）はしない。

#### 確認（本番の前）

| 項目 | 合格の条件 |
|---|---|
| V1 組み立て（P-M2・P-M12） | `samurai_mode`（P-M12 だけ真）、動き予測が `mamba_stateful` で読み込み済み、adapter が blockshift・k=9・bilinear・`per_object_state` 真、SAM2 の部分が P0 のファイルと一致、閾値 0 が実際に使われる |
| V2 パイロット（dancetrack0043、A4000、5行） | 最後のフレームまで完了、後処理を飛ばした警告なし、候補の CSV あり。P-M12 の ID ごとの Mamba の更新回数が P-M2 と同じ。P-M12 の出力が P-M1・P-M2 のどちらとも違う |
| V3 つなぎ方の確認（0043、診断用のラッパー。repo は変えない） | temporal Mamba の出力（`alphas`）を 0 にした P-M12 が P-M1 とバイト単位で一致、同じく 0 にした P-M2 が P-SAM2 と一致 |

#### 回し方

- これまでと同じ割り当て：23系列は RTX A4000、0041・0094 は5行とも RTX PRO 4500（手法2の state が 16 GB に載らないため）
- 列のスクリプト・ログ・集計はワークスペース `experiments/figures/2026-12-11-method1-plus-method2-small/`、出力は SAM2 repo `results/m1m2_small_20261211/`
- GPU は使う前に空きを確かめ、ユーザーに聞く。tmux で回すかコマンドを渡すかもそのとき確認する
- 見積もり：A4000 で合計約30時間分（P-M2・P-M12 が重い）。142 の2枚だけなら15時間前後、141 の A4000 も使えば半日弱。141 で回すには 141 にも `9419a8f` のコードが要る（そのとき worktree を作るか確認する）
- 記録：実験ログ `experiments/2026-12-11-method1-plus-method2-small-eval.md`

#### リスク・懸念

- tiny の ViEW の表（閾値 −1・後処理なし）とは土台・閾値・後処理が違うので並べない（参考扱い）
- 最終の手法2（object pointer・空間スキャン）が決まったら、P-M2・P-M12 は回し直しになる
- 他のチャットの学習と GPU を取り合う

## 追記 17:20：spec の保存とレビュー

- ユーザーの依頼（「作った後でもいいけど astra にレビューさせて」）で、spec を保存し、Codex gpt-6.2-astra（reasoning effort high、読み取り専用）にレビューさせた。判定は要修正7件で、すべて第2版に反映した。
- spec：[2026-12-11-method1-plus-method2-small-eval-spec.md](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-11-method1-plus-method2-small-eval-spec.md)、レビュー：[同 review](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-11-method1-plus-method2-small-eval-spec-review.md)

## 追記 18:00：第2回のレビューとユーザーの判断

- ユーザーの依頼で、サブエージェント（読み取り専用、私の結論は渡さない）に第2版をレビューさせた。要修正3件・要検討2件・軽微6件。spec の第3版・第4版に反映し、レビューのファイルに第2回として残した。
- ユーザーの判断（12/11）
  - 手法1の動き予測（Mamba）は FP32 で回す。bf16 の autocast の中で動くと box の座標が 2〜4 px 刻みに丸められるため。診断用のラッパーで動き予測の中だけ autocast を外す（repo は変えない）
  - P-KFM2（SAMURAI の KF＋手法2）を足して6行にし、SAMURAI の中で KF/Mamba × 手法2 あり/なし の 2×2 にする

## 追記 17:33：承認と CLI への依頼文

- astra の最終レビュー（第3回）は Codex の利用上限（19:18 まで）で回らなかった。ユーザーは第4版で spec を承認し、実行を CLI の Claude に任せることにした。
- CLI への依頼文（下）

```text
sam2-mamba-motion-tracking の承認済み spec を実行してほしい。
spec: .research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-11-method1-plus-method2-small-eval-spec.md（第4版、12/11 承認）
レビュー: 同じフォルダの 2026-12-11-method1-plus-method2-small-eval-spec-review.md（第1回 astra、第2回サブエージェント。第3回は未実施）
背景: .research/secretary/notes/brainstorm/2026-12-11-method1-plus-method2-small-eval.md

中身: SAM2.1 small（P0）の上で6行（P-SAM2・P-KF・P-M1・P-M2・P-KFM2・P-M12）を DanceTrack val 25系列で推論だけで評価する。学習はしない。

決まっていること
- SAM2 repo のコードは変えない。コードは既存の _dt worktree（/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt、9419a8f）で固定する
- 新しく書くのはラッパー（閾値0の上書き＋手法1の動き予測だけ FP32、V3 用の alphas=0）・列のスクリプト・集計だけ。置き場所は spec の「4. 記録」
- 手法2の checkpoint は P0 の基準案（sha256 e6892462…）

進め方
1. V1（CPU）→ V2（0043、6行、本番と同じ列のスクリプト）→ V3（つなぎ方の確認）。どれかが落ちたら止めて私に報告
2. GPU を使う前に空きを確認し、私に聞く（V2・V3 も含む）。割り当て（系列の一部を丸ごと PRO 4500 に移すか、141 の A4000 も使うか）もそのとき相談。141 で worktree を作るなら、作る前に確認
3. 本評価は CLI が tmux で起動してよい。起動したらセッション名・GPU・出力・ログの場所を実験ログに書いて私に伝える。出力は tee でログにも残す
4. 終わったら完了の判定（spec の 2. 本番）→ TrackEval・bootstrap → 実験ログ（experiments/2026-12-11-method1-plus-method2-small-eval.md）→ meeting-materials の記録モードでエントリ。tmux・作った worktree の片付けは AGENTS.md のとおり
- コミットはしない。「手法1・手法2」は修論の章立ての意味
```
