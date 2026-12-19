---
date: 2026-12-19
project: sam2-mamba-motion-tracking
source: meeting（12/18 MTG の次やること）
status: draft
tags: [spec, experiment, object-pointer, sam2, dancetrack, mose, inference-only]
---

# pointer の枠を増やす：16枠より多くの object pointer を読ませたときの追跡性能 Spec

呼び方：「枠拡張」と呼ぶ。12/17 の「pointer案」（ID ごとの Mamba、[spec](2026-12-17-pointer-mamba-long-memory-spec.md)）とは別で、学習はしない（推論だけ）。

## 目的

SAM2 が memory attention で読む object pointer の枠（`max_obj_ptrs_in_encoder`、今は16 ＝ 条件フレーム＋直近15フレーム）を増やし、DanceTrack の HOTA と、16フレーム以上隠れた後の ID の回復が変わるかを見る（12/18 MTG：「まず pointer の枠を増やす。30前後・60前後など」）。

## 背景

### コードで確かめたこと（SAM2 repo `dev`、`8067772`）

- 枠の数：`max_obj_ptrs_in_encoder=16` は `SAM2Base.__init__` の既定値（`sam2/modeling/sam2_base.py:78`、代入 `:177`）。`sam2.1_hiera_s.yaml` には書かれていない（既定値のまま）。
- 集め方（`sam2_base.py:986-1050`）：
  - `max_obj_ptrs_in_encoder = min(num_frames, self.max_obj_ptrs_in_encoder)`（`:988`）
  - 条件フレームの pointer（評価では過去のものだけ、`only_obj_ptrs_in_the_past_for_eval: true`）と、`t_diff = 1 … max_obj_ptrs_in_encoder−1` の非条件フレームの pointer（`:1012`）。`no_obj_ptr` に置き換わったフレームも枠を使う。
  - 時間の位置：`get_1d_sine_pe(obj_pos / t_diff_max)`、`t_diff_max = max_obj_ptrs_in_encoder − 1`（`:1029`、`:1034`）→ `obj_ptr_tpos_proj`（Linear 256→64）。signed。
  - 1個の pointer（256次元）を 64次元×4トークンに分け、RoPE から外すトークン数は `obj_ptrs.shape[0]` から自然に決まる（`:1039-1044`）。
- 古い `non_cond_frame_outputs` は推論中に捨てられない（`clear_non_cond_mem_around_input` は既定 False、`sam2_video_predictor.py:29`）。枠を増やせば、そのまま古い pointer が読まれる。
- SAMURAI モード（`:898-925`）も `max_obj_ptrs_in_encoder − 1` を使うが、`--mode sam2` では通らない。
- DanceTrack の P0（12/17）を回した `9419a8f` から HEAD までの差は、学習の config と `temporal_adapters.py`・`latent_correspondence.py` だけ。推論の経路（`sam2_base.py`・`sam2_video_predictor.py`・`scripts/main_inference_mot.py`）は変わっていない。

### トークン数とメモリ

- 枠 N の pointer は最大 `(N−1)＋条件フレーム数` 個 × 4トークン。N=64 で約256トークン。マスク記憶（7フレーム × 4,096 = 28,672トークン）の1%前後なので、時間とメモリはほぼ変わらないと見ている（未計測。pilot で測る）。

### 前提の見積もり（GT のみ、CPU、[ログ](../experiments/2026-12-19-pointer-slot-coverage.md)）

再出現の直前の「最後に GT が見えたフレーム」が窓に入るのは L ≤ N−2（L は見えない長さ）。DanceTrack val、GT の枠がない区間で L ≥ 16 の **226区間**（12/17 の ID の回復と同じ集合）のうち、窓に入る割合：

| N | 16（今） | 32 | 48 | 64 | 128 |
|---|---|---|---|---|---|
| 割合 | 0% | 50.9% | 70.8% | 81.9% | 95.1% |

（系列単位の bootstrap の95%区間はログを参照。他の GT に半分以上覆われる区間も含めると N=32 で 46.9%、N=64 で 75.9%。）

### 関係する既存の結果

- **「Mamba なし」（lastvis、12/17）**：モデルが最後に「いる」と判定したときの pointer を、距離の制限なしで1個（4トークン）足した。時間の位置は /15 の正規化のまま15を超える値も入れた（下の (a) と同じ扱い）。DanceTrack HOTA 系列平均 +0.51（0 をまたぐ）、COMBINED 53.85 → 54.60、ID の回復 48 → 49/226。MOSE J&F −0.46 pp [−1.16, +0.11]。
  - 枠拡張は、この「最後にいると判定した pointer」に加えて、その前後の pointer（`no_obj_ptr` や乗り移り中の別人の pointer を含む）も入る点が違う。
- **①・履歴15（12/18〜19）**：同じ重みで Mamba の履歴を15フレームに切ると、①の崩れ（HOTA 系列平均 18.06）がほぼ消えた（55.00、P0 は 56.14）。長い系列で、長い履歴の入力が時間とともに効きを崩した例。
- **再出現の分岐の診断（MOSE、tuning 20・fit 174区間）**：r の1回の読み出しで、古い履歴を含む state を15フレームの作り直しに替えても、戻れたかどうかはほぼ変わらなかった（fit で戻れた 58 → 59）。
- **消えている間の P0 の状態**：DanceTrack の226区間のうち162区間（71.7%）で、消えている間に予測 A が他の GT に付いた。MOSE fit の174区間では、95区間（54.6%、95%区間 46.4〜63.2%）で消えている間「いない」判定が続いた（DanceTrack では測っていない）。
- **本人の古い pointer を見せた上限の目安（12/16）**：MOSE で戻れなかった111区間に、本人の古い pointer を見せても、戻れたのは 2.7%・4.5%・1.8%。

→ 見積もりの割合は「GT で見えていたフレームの pointer が窓に入る」上限で、それが本人の正しい pointer とは限らない。lastvis と上限の目安から、効きは小さいと見ている。一方、lastvis は1個しか足さないので、「直前の数十フレーム分の本人の pointer の列」が効くかはまだ測っていない。これが今回測るもの。

## 検証したい問い

1. 枠を増やすと DanceTrack の HOTA が上がるか。
2. 16フレーム以上隠れた後の ID の回復（226区間）が増えるか。窓に入る区間（L ≤ N−2）と入らない区間で分けて見る。
3. 長い系列で時間とともに崩れないか（①は崩れた）。

## 仮説

- H1：N=64 − P0 の HOTA（系列平均）＞ 0。
- H2（副次的）：ID の回復の差は、窓に入る区間に集中する。
- 反対の予想：乗り移り中の別人の pointer も増えるので、ID の回復は増えないか、乗り移りが長く続く。また、学習で見ていない時間の位置が入るので、崩れる可能性がある。

## 条件

### 枠の数 N

| 行 | N | 由来 |
|---|---|---|
| P0 | 16 | 今の SAM2 |
| S32 | 32 | MTG の「30前後」。226区間の約半分が窓に入る |
| S64 | 64 | MTG の「60前後」。約8割が窓に入る |
| （任意）S128 | 128 | 約95%。崩れ方を見るため。GPU の余裕があれば |

### 時間の位置の正規化（2択、未決）

| | (a) /15 のまま | (b) /(N−1) |
|---|---|---|
| 中身 | `obj_pos / 15`。t_diff 1〜15 の埋め込みは今と同じ。16以上は 1 を超える値になる | `obj_pos / (N−1)`。入力は 0〜1 に収まるが、全部の枠の埋め込みが今と変わる（N=64 なら t_diff=15 が 0.24） |
| 今と同じ枠 | **t_diff 1〜15 はビット単位で今と同じ**。差は「足した枠」だけに帰せる | 今ある15枠の見え方も変わるので、差の原因が「枠が増えた」と「位置の目盛りが変わった」に分かれない |
| 学習で見た範囲 | 1 を超える値は学習で見ていない（外挿） | 範囲は学習と同じ 0〜1。ただし目盛りの細かさが学習（/7、推論 /15）と違う。SAM2 自身も16フレーム未満の動画では /(num_frames−1) にする |
| 前例 | lastvis・①は15を超える距離をこの形で入れた（lastvis は崩れなかった） | なし |

**推奨：(a) を本線にする。** 今の15枠が変わらないので、P0 との差を「足した枠」の効果として読める。lastvis で同じ扱いが崩れなかった前例もある。(b) は、(a) で崩れたときか GPU に余裕があるときに、S64 だけ足す（未決事項）。

## 実験・実装内容

### 1. 変える場所（SAM2 repo は編集しない案）

- 推論だけなので、12/17 の `run_m1m2.py` と同じ形の wrapper を新しい図のフォルダに置き、起動時に差し替える。
  - N：`build_sam2_video_predictor` に `hydra_overrides_extra=["++model.max_obj_ptrs_in_encoder=N"]` を足す（`main_inference_mot.py:212` は `from sam2.build_sam import build_sam2_video_predictor` で読むので、import の前に `sam2.build_sam` 側を差し替える）。または build の後に `predictor.max_obj_ptrs_in_encoder = N`。
  - (a)：`t_diff_max` の分母だけを `min(num_frames, 16) − 1` に戻す。`sam2_base.py:1029` の1行なので、wrapper で `_prepare_memory_conditioned_features` を差し替えるより、repo に設定のフラグ（例：`obj_ptr_tpos_norm_frames`、既定は今と同じ）を足す方が安全かもしれない（未決事項）。
- MOSE（`training/mose_adapter_eval.py`）は `build_model`（`training/mose_fulltrack.py`）で組むので、build の後に `model.max_obj_ptrs_in_encoder = N` を入れる引数か wrapper が要る。
- どちらの形でも、実装開始の承認の後に行う。

### 2. 単体確認（CPU か GPU 1枚、短時間）

1. N=16・(a) の wrapper で DanceTrack 1系列を回し、P0 の MOT の `.txt` とバイト単位で一致する（wrapper 自体が何も変えないこと）。
2. N=64・(a) で、t_diff 1〜15 の時間の位置の埋め込みが N=16 とビット単位で一致し、読む pointer の数が `min(t, N−1)＋条件フレーム数` になる（数フレームの記録）。
3. 1系列で時間と GPU メモリのピークを N=16・64 で比べる。

### 3. 評価

- **DanceTrack val 25系列（主）**：RTX A4000 だけ。閾値0、穴埋めの後処理あり（ログに「Skipping the post-processing」が出ないこと）。P0 は 12/17 の A4000 の25系列（`results/pointer_mamba_20261217/P0/`、HOTA COMBINED 53.85・系列平均 56.14）を使い回す。使い回しの条件は単体確認1。
- **ID の回復（226区間）**：12/17 の [id_recovery.py](../experiments/figures/2026-12-17-pointer-mamba/id_recovery.py) をそのまま使う。加えて、窓に入る区間（L ≤ N−2）と入らない区間に分けた件数を出す。
- **時間とともに崩れないか**：12/17 の time_decay と同じ集計（フレーム帯ごとの、IoU 0.5 以上の予測がある GT の割合）。
- **MOSE tuning 125動画（副、任意）**：P0-thr0（J&F 76.9756）との差。MOSE は短い動画が多く、長い消失は20区間しかないので、記述だけ。
- 集計：DanceTrack は系列単位、MOSE は動画単位の paired bootstrap（10,000回、seed 123）。

## 使用データ・モデル

- SAM2.1 hiera small（`checkpoints/sam2.1_hiera_small.pt`、md5 `51713b3d…`）。学習しない。
- DanceTrack val 25系列（主）、MOSE tuning 125動画（副、任意）。

## 比較対象・ベースライン

- P0（N=16、12/17、A4000）。
- 参考：lastvis（12/17）。

## 評価指標

- TrackEval の HOTA・DetA・AssA・IDF1・IDSW。
- ID の回復（226区間）と、窓に入る／入らないの内訳。消えている間・窓の中で予測 A が他の GT に付いた件数。
- フレーム帯ごとの検出の割合。
- 1系列あたりの時間と GPU メモリのピーク。

## 成功/失敗の判断基準

結果を見る前に決める（下は案。未決事項）。

| 比較 | 指標 | 扱い |
|---|---|---|
| 1（主）S64 − P0 | DanceTrack HOTA（系列平均） | 下限 > 0 で「上がった」、上限 < 0 で「下がった」、それ以外は「判定できなかった」 |
| 2 S32 − P0 | HOTA | 副次的な推定 |
| 3 S64 − P0、S32 − P0 | ID の回復率（窓に入る区間／入らない区間） | 副次的な推定 |
| 4 S64 − lastvis | HOTA・ID の回復 | 記述（「1個足す」より列が良いか） |

- 意味のある最小の差は、12/17 と同じ **+1.0 HOTA ポイント**（仮）。「判定できなかった」ときの書き方は 12/17 の spec と同じにする（上限が +1.0 未満なら「1ポイント以上の改善は見られなかった」、以上なら「判定できず、+1.0 ポイントの改善も否定できない」）。
- 主の比較を S64 にするのは、窓に入る割合が8割を超え、MTG で挙がった値でもあるため。S32 を主にする場合は、承認の前に入れ替える。

## 実施手順

1. spec の承認。実装開始の承認。wrapper か repo のフラグかの決定。
2. wrapper（またはフラグ）の実装と単体確認（2.）。
3. GPU の空きを確認し、ユーザーに聞いてから DanceTrack S64 → S32 を回す。
4. 集計。実験ログ `experiments/YYYY-MM-DD-pointer-slot-extension.md` に記録する。
5. MTG 資料のエントリを作る。

## 所要時間の見積もり

- 実装と単体確認：半日以内（wrapper なら数十行）。
- DanceTrack 25系列：1条件あたり、A4000 の3レーンで約1時間40分（12/17 の P0 が 05:41〜07:21）、1枚なら約4.5時間（③が 08:08〜12:42）。枠が増えても大きくは変わらない見込み（単体確認3で測る）。
- S32・S64 の2条件：3レーンで約3.5時間、1枚なら約9時間。
- MOSE tuning：1条件あたり約1時間10分（lastvis が 08:40〜09:49）。
- 12/19 時点で GPU の空きは確認できていない（gpu-monitor が 139 に接続できなかった）。始める前に確認する。

## 期待される結果

- lastvis（+0.51、0 をまたぐ）と上限の目安（2〜5%）から、HOTA の差は小さく、判定できない可能性が高いと見ている。
- 乗り移り中（226区間中162）の別人の pointer が増えるので、窓に入る区間で回復が増えるとは限らない。

## リスク・懸念

- (a) では、学習で見ていない 1 を超える時間の位置が多数の枠に入る。lastvis は1個だけだったので、数十個で同じく崩れないとは言えない。
- (b) では、今ある15枠の見え方も変わるので、差の原因を切り分けられない。
- 単一の設定・推論だけ。学習（短い clip）では長い枠は出てこないので、枠を増やした状態の学習は今回の範囲外。
- 12/17 の P0 の出力を使い回すので、単体確認1で一致しなければ、P0 も回し直す（3レーンで約1時間40分を足す）。

## 未決事項

- 正規化は (a) だけか、(b) も S64 で足すか。
- N の組（S32・S64 で足りるか、S128 も回すか）と、主の比較を S64 にするか。
- 実装を wrapper だけでやるか、SAM2 repo に設定のフラグを足すか。
- MOSE tuning を回すか（DanceTrack だけで足りるか）。
- 判断基準（+1.0 HOTA ポイント）を 12/17 と同じにするか。
- 中間発表（12/21）と 12/23 MTG に、どこまでの結果を載せるか（GPU の空き次第）。
- 手法1・手法2をつないだファインチューニングと GPU をどう分けるか。

## 関連

- [12/18 MTG 議事録](../meetings/2026-12-18-mtg.md)
- [前提の見積もり（12/19）](../experiments/2026-12-19-pointer-slot-coverage.md)
- [pointer案の spec（12/17）](2026-12-17-pointer-mamba-long-memory-spec.md)、[実験ログ](../experiments/2026-12-17-pointer-mamba.md)
