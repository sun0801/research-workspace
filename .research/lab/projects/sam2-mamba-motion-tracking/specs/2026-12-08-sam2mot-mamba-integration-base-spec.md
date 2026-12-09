---
date: 2026-12-08
project: sam2-mamba-motion-tracking
source: brainstorm
status: completed
tags: [spec, sam2mot, integration, reproduction]
---

# SAM2MOT への Mamba 統合の土台づくり Spec

> **2026-12-08 承認**：第3版をユーザーが承認し、実装の開始も承認した。実行は tmux の Claude Code CLI セッション「研究ws」に任せる。任せる範囲は下の「作業の任せ方」の節のとおり（同日ユーザーが決定）。

> **2026-12-08 の改訂（第3版）**：第2版に [第2回の独立レビュー](2026-12-08-sam2mot-mamba-integration-base-spec-review.md#追記-第2回査読第2版が対象codex-gpt-62-astrareasoning-effort-high読み取り専用)（Codex gpt-6.2-astra、要修正5・要検討2・軽微1）を反映した。主な変更：穴埋めは構築後に `predictor.fill_hole_area = 0` で切る（hydra の上書きは後から 8 に戻されるため）。smoke の合格条件に、Q-R と CoI が次のフレームの記憶に効いたことの検査を入れた。外部 SAM2 のコミットを最初の smoke の前に固定する。完走の判定を実際に到達したフレーム数で行う。R1 の結果の読み方を事前に決めた。
>
> **第2版（同日）**：初版に [第1回の独立レビュー](2026-12-08-sam2mot-mamba-integration-base-spec-review.md) を反映した。「読み込む SAM2 を差し替えるだけで SAM2MOT の追跡コードはほぼそのまま」は誤りだった。dev の SAM2 は上流の 2024年12月の更新（物体ごとに状態を持つ新しい `SAM2VideoPredictor`）を含み、SAM2MOT 再現の追跡コードが前提にする旧形式と合わない。ユーザーの判断で、この spec では**追跡部分だけを dev の SAM2 に合わせて直し、Mamba なしでうまく動くことを確かめる**。Mamba を入れるための変更は次の spec に回す。

## 目的

11/27 MTG の「Mamba を SAM2MOT に組み込み、ベースラインを上げる。手法1・手法2の併用も試す」の最初の段として、SAM2MOT 再現の追跡部分を、手法1・2入りの SAM2（`2025_03_aburatani_sam2` の `dev`）の上で動くように直す。この spec の範囲は次の3つだけとする。

1. ブランチ構成を作る（再現の到達点を固定し、統合作業用のブランチを切る）
2. リポジトリの `CLAUDE.md` を統合作業向けに追記する
3. 追跡部分（`sam2mot_repro/sam2mot/tracker.py` ほか）を dev の新しい predictor に合わせて直し、**Mamba を使わない設定で** val の S4 の結果（HOTA 69.29）が保てるかを確かめる

範囲外（この spec の結果を見て、別の spec で決める）：

- 手法1・2を入れること。そのために要る変更（トラック ID を `obj_id` として渡す、トラック除去時に Mamba の状態をそのトラックの分だけ消す、CoI・Q-R で記憶を補正するときの Mamba の状態の扱い）
- 物体スコアの閾値を 0 にすること
- SAM2 の大きさ（large／small）の判断

## 背景

- 11/27 MTG：手法2の DanceTrack の値（59）は最近の手法（70前後）に届かない。先生「他の部品も入れて早めにベースラインを上げ、そこで戦った方がよい」。手法1と手法2を両方入れる案も出た（[議事録](../meetings/2026-11-27-mtg.md)）。
- 12/8 のチャットで決めたこと
  - SAM2MOT の再現リポジトリ（`2026_05_aburatani_sam2mot`）で作業する。手法1・2のコードは同梱の `sam2/` に書き写さず、`2025_03_aburatani_sam2` の `dev` の SAM2 を読み込む（同梱の `sam2/` は引き続き変更禁止）
  - ブランチは `master`／`dev`／feature の3層にする（下の「ブランチ構成」）
  - レビューを受けて、まず追跡部分だけを直し、うまく動きそうなら Mamba を入れる
- 互換性の問題（レビューで指摘され、Claude がソースで裏取り済み）
  - SAM2MOT の追跡コードは、トラックごとの `inference_state` を自前で旧形式の辞書として作る（`tracker.py:216` の `_derive_state()`）。dev の predictor は物体の登録で `frames_tracked_per_obj` を使う（`sam2_video_predictor.py:144`）ので、最初の box 登録で `KeyError` になる
  - スコアの取得（`_score_of()`、`tracker.py:645`）と CoI の記憶の除外（`_exclude_frame_memory()`、`tracker.py:402`）は、旧形式のトップレベルの `output_dict` を見る。dev の predictor は物体ごとの `output_dict_per_obj[obj_idx]` に書き、次のフレームの記憶（空間の記憶と object pointer）もそこから読む
  - dev には旧形式の `sam2_video_predictor_legacy.py` も残っているが、トラックの ID を `track_step` まで届けない。新形式は box・mask の入力と通常の伝播から内部の推論を経て `track_step` に ID が届く。手法1・2は ID ごとに状態を持つので、新形式に合わせる
  - Q-R の動きの違い：新形式は、追跡済みのフレームを再び通るとき、条件フレーム以外を推論し直す（旧形式は確定済みの補正を使い回す）。今の追跡コードは補正したフレーム `f` の次（`f+1`）から伝播を再開するので、この違いは避けられている見込み。smoke で確かめる
  - 実装の違い：large の設定の `feat_sizes`（同梱 `[32, 32]`、dev `[64, 64]`。同梱側は実際の大きさで RoPE を計算し直す）、attention のカーネルの選び方、torch の版（2.12 → 2.10）、dev が通常のモードでも行う候補の bbox の計算と CPU への転送。数値と速度がわずかに変わりうる

## 検証したい問い

追跡部分を dev の新しい predictor に合わせて直し、Mamba を使わない設定で動かしたとき、SAM2MOT（S4）の val 25系列の出力は再現（HOTA 69.29）と同じか。同じでないなら、差はどこから来るか。

## 仮説

各トラックの `inference_state` は物体を1つしか持たないので、新形式の物体ごとの辞書は旧形式の辞書と1対1に対応する。直し方が正しければ、追跡の判断（追加、CoI の除外、Q-R）は変わらない。ただし、上の実装の違いで数値がわずかに変わり、出力のバイト一致までは保てない可能性がある。

`obj_id=0` とトラック除去時の `reset_state()` を今回変えなくてよい根拠は、次の3条件がそろうこと（第2回レビューで確認）：1トラック＝1つの `inference_state`、`samurai_mode=False`、temporal adapter が付いていない。`reset_state()` はモデル全体の `motion_states` も消すが、この3条件では運動の状態を書き込む処理を通らない。カルマンフィルタを有効にする場合は、Mamba がなくてもこの判断を見直す。

## ブランチ構成

```text
master   再現の到達点（タグで固定）→ 確かめた最終版だけ入れる
  └ dev   統合して val で確かめる場所
     ├ feat/sam2-switch   追跡部分を dev の SAM2 に合わせる（本 spec）
     ├ feat/method1       手法1を入れる（別 spec）
     └ feat/method2       手法2を入れる（別 spec）
```

- feature ブランチは段ごとに分け、短く保つ。
- `dev` にマージする条件：Mamba を切った設定で、val の結果を本 spec の判断基準で確かめてあること。
- `master` に入れるのは、「手法1・2・併用の結果が出て、その時点の構成を論文・修論に使う」と決めた区切りだけ。そのときもタグを打つ。
- ブランチ名は `master` のまま変えない（リモートにも `master` があるため、名前ではなく運用で揃える）。
- `feat/sam2-switch` 以降は、dev の SAM2（新形式）だけで動かす。同梱の `sam2/`（旧形式）で S1〜S4 を動かすのは、タグ `repro/sam2mot-final` で行う（S1〜S3 も同じ `PerInstanceTracker` を使うため、feature 側では旧形式の動作を保証しない）。
- 外部リポジトリのタグ・ブランチ・コミット・マージは、下の「作業の任せ方」で事前に許可した範囲だけ、実行するエージェントが行う。それ以外はユーザーの指示で行う。push はしない。

## 作業の任せ方（2026-12-08 ユーザー決定）

| 操作 | 扱い |
|---|---|
| タグ `repro/sam2mot-final`、ブランチ `dev`・`feat/sam2-switch` の作成 | 判断基準で合格したら、エージェントが行ってよい |
| `dev` への `CLAUDE.md` の追記のコミット、`feat/sam2-switch` 上のコミット | エージェントが行ってよい（smoke のやり直しのたびにコミットを固定するため） |
| `feat/sam2-switch` → `dev` のマージ | R2 が「再現」ならエージェントが行ってよい。「不一致」ならユーザーが判断する |
| `master` への反映、push、`2025_03_aburatani_sam2` の変更 | 行わない |
| 研究ワークスペースのコミット | 行わない（ユーザーの指示があったときだけ） |

止まってユーザーに報告する場面：R0 の不一致、smoke で設計の変更が要るとき、R2 の不一致、完走の判定を満たさないとき、spec に書いていない判断が要るとき。

## 実験・実装内容

### 変更対象

| 対象 | 変更 | ブランチ |
|---|---|---|
| タグ | `repro/sam2mot-final` を今の `master`（`e441e77`）に打つ（R0 合格後） | — |
| `CLAUDE.md` | 統合作業の節を追記：ブランチ構成、dev の SAM2 を読み込む方針（同梱 `sam2/` は変更禁止のまま）、旧形式はタグで動かすこと、使う環境、実行時に記録するもの、`dev` へのマージ条件 | `dev` |
| `tracker.py`：状態の作り方 | `_derive_state()` を新形式のキー（`frames_tracked_per_obj` など）で作る | `feat/sam2-switch` |
| `tracker.py`：スコア | `_score_of()` を物体ごとの辞書（`output_dict_per_obj[0]`）の条件フレーム・非条件フレームから読む。取得に失敗した回数と、非有限の値の回数を、条件フレーム・非条件フレームに分けて数える | `feat/sam2-switch` |
| `tracker.py`：CoI | `_exclude_frame_memory()` で消すのは、**そのトラックの確定済みの `output_dict_per_obj[0]["non_cond_frame_outputs"][f]` だけ**にする。条件フレーム、`frames_tracked_per_obj`、他のトラックには触れない（`frames_tracked_per_obj` まで消すと、入れ直しのときにそのフレームが最初の条件フレームと判定されるため） | `feat/sam2-switch` |
| `tracker.py`：Q-R と画像特徴の共有 | 新形式でも同じ動きになるかを smoke の検査で確かめ、必要なら直す。`obj_id=0` とトラック除去時の `reset_state()` は**変えない**（上の3条件の根拠による。次の spec で扱う） | `feat/sam2-switch` |
| `tracker.py`：smoke 用の検査 | Q-R・CoI の検査（下の smoke の項目）と、件数の記録を加える。既定では無効にし、smoke でだけ有効にする | `feat/sam2-switch` |
| 穴埋めの後処理 | predictor を通常どおり構築した直後、最初の推論の前に `predictor.fill_hole_area = 0` にする。実際の値を検査して manifest に書く。hydra の上書き（`++model.fill_hole_area=0`）は使わない（dev の `build_sam.py:128-139` が呼び出し側の上書きの後ろに `=8` を足すため）。`apply_postprocessing=False` も使わない（マスクの選び方と記憶の二値化まで変わるため） | `feat/sam2-switch` |
| `s4_run_qr.py`：記録 | 追跡のプロセスの中で、読み込んだ `sam2`・predictor・tracker の実ファイルのパス、外部 SAM2 のコミット、解決した設定（`feat_sizes` など）、torch・CUDA の版、`sam2._C` の由来または読み込みの例外、穴埋めの実際の値、checkpoint の絶対パスと SHA-256 を manifest に書く。VRAM の上限（8 GiB）は predictor の構築の前に設定する | `feat/sam2-switch` |
| 起動スクリプト | Git 管理下（`sam2mot_repro/scripts/`）に置く。追跡用と評価用の Python、`PYTHONPATH`、出力先、評価の tracker 名を引数で受ける（10/13 の `run_stage.sh` は中で Python と `PYTHONPATH` を固定しているので使わない） | `feat/sam2-switch` |

`sam2/`（同梱）、`sam2mot_lite/`、`2025_03_aburatani_sam2` は変更しない。

### 比較する run

本番の run は DanceTrack val 25系列、smoke は1系列。どれも S4（`--qr-as-refinement`）、検出は保存済みの `results/detections/co_dino_l_o365tococo_val25/`、`--offload-state-to-cpu --max-vram-gib 8`。run ごとに出力先と評価の tracker 名を分ける（`--resume` は既存の出力を照合せずに飛ばすため、使い回さない）。

| run | 追跡コード | 環境 | SAM2 | 役割 |
|---|---|---|---|---|
| 既存 | `7f31d86` | `.venv-sam2mot` | 同梱 | 10/13 の結果（HOTA 69.2935、`results/tracks/s4_o365/`） |
| R0 | `e441e77`（今の `master`） | `.venv-sam2mot` | 同梱 | 今の `master` が既存と同じ出力を出すかを確かめ、タグの根拠にする |
| smoke | `feat/sam2-switch`（固定したコミット） | `.venv-sam2` | dev（固定したコミット） | `dancetrack0026` の1系列で、新形式に合わせた追跡コードが正しく動くかを見る |
| R2 | smoke に合格したのと同じ2つのコミット | `.venv-sam2` | 同上 | 本 spec の対象 |
| R1 | `e441e77` | `.venv-sam2` | 同梱（`PYTHONPATH` で優先） | R2 が既存と一致しないときだけ回す。環境を変えただけで同じ差が出るかを見る |

- **コミットの固定**：最初の smoke の前に、外部 SAM2 のコミットを決めて、そのコミットの worktree を作る（dev の作業ツリーは他の作業で変わりうるため）。smoke に合格した追跡コードのコミットと外部 SAM2 のコミットを、そのまま R2 に使う。追跡コードを直して smoke をやり直したときは、新しいコミットで固定し直す。
- **`PYTHONPATH`**：`MOT` を再現リポジトリの絶対パスとして、R1 は `$MOT/sam2:$MOT/sam2mot_repro`、smoke と R2 は `<固定した外部 SAM2 の worktree>:$MOT/sam2mot_repro`。再現リポジトリのルートは入れない（外側の `sam2/` がパッケージを遮蔽するため）。
- **`sam2._C` の由来**：`.venv-sam2` の editable finder は `sam2` を dev の作業ツリーに対応づけている。そのため、`sam2.__file__` が固定した worktree や同梱を指していても、`sam2._C`（Git 管理外）だけが dev の作業ツリーから読み込まれうる。smoke と R2 は穴埋めを 0 にするので結果には効かないが、由来は記録する。
- **R0・R1 のランナー**：`e441e77` のランナーを絶対パスで指定する。このコミットのランナーは上の記録を書かないので、起動スクリプトの側で、同じ Python と `PYTHONPATH` で `sam2` の実ファイル、`sam2._C` の読み込みの成否、穴埋めの設定値を事前に記録する。
- **評価（TrackEval）**：どの run も `.venv-sam2mot` の `eval_trackeval.py` で行う（`.venv-sam2` には `trackeval` がない。評価は出力ファイルだけを読む）。

## 使用データ・モデル

- DanceTrack val 25系列
- 検出：Co-DINO-L o365tococo（保存済み。検出器は動かさない）
- SAM2.1 Hiera-large（`sam2/checkpoints/sam2.1_hiera_large.pt`。dev 側の同名ファイルと内容が同じことはレビューで確認済み。manifest に SHA-256 を残す）
- GPU：RTX PRO 4500 Blackwell（10/13 の追跡と同じ）。`CUDA_DEVICE_ORDER=PCI_BUS_ID` を付け、開始時にデバイス名で確かめる（10/13 の起動スクリプトの番号 `0` は流用しない）

## 比較対象・ベースライン

既存の S4 val（HOTA 69.2935 / DetA 72.43 / AssA 66.46 / MOTA 77.67 / IDF1 77.12 / IDSW 914件、[実験ログ](../experiments/2026-10-13-sam2mot-o365tococo-val.md)）。

## 評価指標

- 系列ごとの MOT 出力（`.txt`）の md5 一致
- HOTA、DetA、AssA、MOTA、IDF1（TrackEval の百分率、丸める前の値）と IDSW（件数）。25系列の集計と、系列ごとの HOTA の差
- 追跡の判断の件数：初期のトラック、途中追加、CoI の除外、Q-R の発動、途中の除去（manifest の統計）
- 時間と VRAM：系列ごとの処理時間、`peak_vram_gib`（既存と同じ計測区間・指標で比べる）

## 成功/失敗の判断基準

結果を見る前に決めておく。

### 完走の判定（md5 を比べる前の前提）

固定した val の系列一覧の25件すべてで、manifest が `ok`、`last_output_frame`（実際に到達したフレーム）＝対象フレーム数＝系列の長さ、MOT 形式の検証が PASS、評価の JSON に全系列と COMBINED の指標がそろうこと。満たさない run は判定せず、原因を調べて報告する（途中の `StopIteration` はトラックの除去として扱われ、早く終わっても `ok` になりうるため）。

### smoke の合格条件

`dancetrack0026` だけ、フレーム数の制限なし（`max_frames=0`）で回し、次をすべて満たすこと。

1. 実際に到達したフレームが302、MOT 形式の検証が PASS
2. 初期のトラックと途中追加が、どちらも1件以上ある
3. スコアの取得失敗と非有限の値が、条件フレーム・非条件フレームとも0件
4. **Q-R の検査**（条件フレームと重なった補正は別に数え、下の検査からは外す）。通常の補正のすべてで、同じ (トラック, フレーム `f`) について
   - ① 補正の前のマスクを取得できている
   - ② preflight の後、一時的な出力（`temp_output_dict_per_obj`）が空
   - ③ 確定した `non_cond_frame_outputs[f]` に、補正後の `maskmem_features` と `obj_ptr` が入っている
   - ④ 次の `next(gen)` が `f+1` を返し、その記憶の構築が補正後の `f` のエントリを参照している
   - フレーム `f` の MOT の行は補正前のまま（今の仕様どおり）
5. **CoI の検査**。除外のすべてで、消す前にそのトラックの `non_cond_frame_outputs[f]` があり、消した後にない。同じフレームで Q-R によって入れ直されていない（今の設定では、CoI が印を付けたトラックの Q-R は飛ばされる）。次の記憶の構築で、空間の記憶と object pointer のどちらにも参照されない。条件フレーム、`frames_tracked_per_obj`、他のトラックは変わっていない
6. 画像特徴の共有：同じフレームの特徴が全トラックで共有されている。Q-R の preflight で backbone を計算し直していないか、記憶（`pred_masks`・`maskmem_features`）が CPU に置かれているかを記録する（数値の基準は置かず、報告する）

4・5 の検査の違反が0件なら合格。件数（途中追加20、CoI の除外760、Q-R 500、途中の除去16。既存の S4 の値）との差は、合否に使わず報告する。

### 判定表

| 判定 | 条件 | 次の行動 |
|---|---|---|
| R0 合格 | 完走し、25系列すべてで既存と md5 一致 | `master` にタグを打つ |
| R0 不合格 | 1系列でも不一致 | 止めて報告する。不一致の系列を `7f31d86`・同じ環境で回し直し、コードの差か再実行の差かを分ける。タグをどこに打つかはユーザーと決める |
| smoke 合格 | 上の合格条件をすべて満たす | 同じコミットのまま R2 に進む |
| smoke 不合格 | どれかを満たさない | 追跡コードの直し方を見直す（実装の誤りの範囲で直してよい）。設計の変更が要るならユーザーに相談する |
| R2「再現」 | 完走し、25系列すべてで既存（＝R0）と md5 一致 | `feat/sam2-switch` を `dev` にマージしてよい |
| R2「不一致」 | 1系列でも不一致 | 「ノイズの範囲」とは判定しない。最初に差が出た系列とフレームを特定し、R1 を回し、DetA・AssA・IDSW と追跡の判断の件数の差を並べて報告する。マージするか（以後の比較の基準を R2 にする）、差の原因を揃えに行くかはユーザーと決める。R2 を新しい基準として採用しても、記録は「不一致（新しい基準として採用）」とし、後から「再現」と書き換えない |

HOTA の差が小さくても、DetA と AssA が逆向きに動いて相殺している場合がある（10/14 に HOTA −0.015 で DetA −1.92・AssA ＋1.74 の例）。10/14 に見た「GPU を変えたときの HOTA の差 0.15」（正確には −0.1515）は、ランナーとメモリの退避の設定も違う1回きりの差で、元の spec でも「判定の閾値には使わない」としている。本 spec でも閾値には使わない。

### R1 の結果の読み方（系列ごと）

| パターン | 言えること |
|---|---|
| R1 ＝ R0 ≠ R2 | 環境を変えただけでは差は出ず、新しい追跡コードと dev の SAM2 の側で差が出ている |
| R0 ≠ R1 ＝ R2 | 環境を変えただけで、R2 と同じ出力の差が出ている |
| 三者とも違う | 環境の変更と、コード・SAM2 の変更の両方で差が出ている |

R1 は環境（torch の版など）全体の変更をまとめて見るもので、torch の版だけの寄与は分けられない。R1 で `sam2._C` が読み込まれて穴埋めが働いていた場合は、R0 と条件が揃わないので、環境の比較は保留とする。

## 実施手順

1. **事前確認（読み取りだけ）**
   - 再現リポジトリの `master` が clean か
   - `.venv-sam2` で、外部 SAM2 の worktree を `PYTHONPATH` の先頭にしたとき、`import sam2` がその worktree を指すか。`sam2._C` がどこから読み込まれるか
   - `7f31d86..e441e77` の差分（`tracker.py` +150/−6、`s4_run_qr.py` +68/−2、`config.py` +27/−0）が S4 の既定のフラグで追跡の判断を変えないこと（レビューでは、oracle・イベントの記録は既定で無効、CoI の Stage 2 は `variance` で、判断を変える変更は見当たらないとされた。統計と manifest の項目は増える）
2. **R0**：`e441e77` のランナーで25系列を回し、既存と md5 を比べる（約4.4時間。10/13 の系列ごとの処理時間の合計 15,730秒）
3. R0 合格なら、`master` にタグを打ち、`dev` を切って `CLAUDE.md` の追記を入れる
4. 外部 SAM2 のコミットを固定して worktree を作る。`dev` から `feat/sam2-switch` を切り、追跡コード・検査・manifest・起動スクリプトを直す
5. **smoke**（`dancetrack0026`、専用の出力先、検査を有効にする）。合格まで 4 と 5 を繰り返す（直したらコミットを固定し直す）
6. smoke に合格したのと同じ2つのコミットで、**R2** を25系列で回す（検査は無効。約4.4時間＋α）
7. 判断基準で判定する。不一致なら R1 を回し、報告する
8. 研究ワークスペースに実験ログ（`experiments/YYYY-MM-DD-sam2mot-dev-sam2-switch.md`）を書き、MTG 資料のエントリを作る。README は更新候補だけ示す

- 実行者：R0・smoke・R2・R1 は再現の検査なので、Claude が回す（本学習・本評価ではない）。長時間の実行は、再現リポジトリの `CLAUDE.md` の指定（`setsid`＋`nohup`、生成物の外に実行ログ）に従う。
- 起動の手順と実行の記録は、Git 管理下の起動スクリプトと実験ログに残す（`results/` は Git 管理外で、タグだけでは再構成できないため）。

## 期待される結果

R0 は md5 一致する。smoke は通る。R2 は、追跡の判断の件数はほぼ同じだが、数値の違いで md5 は一部の系列で一致しない可能性がある。

## リスク・懸念

- Q-R（追跡の途中での box の入れ直しと preflight）の動きが、新形式で変わる可能性がある → smoke の検査4
- 新形式の predictor が、旧形式にない処理（物体ごとの consolidate、通常のモードでの候補の bbox の計算と CPU への転送、診断情報の保持）で、時間やメモリを余計に使う可能性がある → manifest の時間と最大 VRAM を既存と比べる。速度の差にはこれらも含まれる
- 実装の違い（`feat_sizes`・RoPE、カーネル、torch の版）で md5 が一致しない可能性が高い → 判断基準どおり、自動では判定せずユーザーと決める
- GPU：RTX A4000 は他の作業で使用中（12/8 時点で 14.6 GB）。RTX PRO 4500 を使う
- 次の spec への申し送り：全トラックが `obj_id=0` で登録され、トラック除去時に `reset_state()` を呼ぶ。dev では `reset_state()` がモデル全体の Mamba・運動の状態を消すので、手法を入れる段でトラック ID ごとの状態に直す必要がある（`tracker.py:781`、dev の `sam2_base.py:311`）。カルマンフィルタだけを有効にする場合も同じ

## 未決事項（この spec の後で決める）

- 手法1・2を入れるための変更（上の申し送り）と、CoI・Q-R で記憶を補正するときの Mamba の状態の扱い
- 物体スコアの閾値を 0 にした SAM2MOT のベースライン（11/27 の方針）。論文に載せる test 70.8 は −1 で作った値なので、併記の仕方も決める
- SAM2 の大きさ（SAM2MOT を small で回したときの差を見て、開発は small・最終だけ large にするか）
- 手法1の入れ方（SAM2MOT にはカルマンフィルタによる候補の選び直しがない。比較を「SAM2MOT／＋カルマンフィルタ／＋Mamba」の3本にする案）
- 手法2の入れ方（ID ごとの状態のメモリ、1 ID あたり約0.58 GB）。手法2の DanceTrack 推論のコード（`9419a8f`）はすでに `2025_03_aburatani_sam2` の dev に入っている。SAM2MOT の追跡コードへの接続はこれから

## 関連

- [独立レビュー（12/8、第1回・第2回）](2026-12-08-sam2mot-mamba-integration-base-spec-review.md)
- [11/27 MTG 議事録](../meetings/2026-11-27-mtg.md)
- [SAM2MOT 再現 spec](2026-09-08-sam2mot-reproduction-spec.md)
- [o365tococo の val（HOTA 69.29）](../experiments/2026-10-13-sam2mot-o365tococo-val.md)
- [CoI の Stage 2 を除外に使わない案（10/14、GPU の差 0.15 の出どころ）](../experiments/2026-10-14-sam2mot-coi-stage2-skip.md)
- [12/8 主張の軸の brainstorm](../../../../secretary/notes/brainstorm/2026-12-08-mamba-claim-axis.md)（SAM2MOT の照合側に Mamba を入れる案（候補7）の置き場所）

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-08 | 初版（案B：読み込む SAM2 の差し替えだけで再現を確かめる） |
| 2026-12-08 | 第2版。第1回の独立レビューを反映し、追跡部分を dev の新しい predictor に合わせて直す形に変更（ユーザー判断：先に追跡部分だけ直し、うまく動きそうなら Mamba を入れる）。判断基準から HOTA 0.15 を外し、不一致はユーザーと判断。smoke を追加。起動スクリプトを Git 管理下へ。R0 → R2 の順に。行数・`9419a8f`・`feat_sizes` の事実を訂正 |
| 2026-12-08 | 第3版。第2回の独立レビューを反映。穴埋めは構築後に `fill_hole_area = 0`。CoI で消す対象を非条件フレームの確定済みのエントリだけに限定。smoke に Q-R・CoI・スコア・画像特徴の検査を追加。外部 SAM2 のコミットを最初の smoke の前に固定し、smoke と R2 で同じコミットを使う。完走の判定を実際に到達したフレーム数で行う。R0・R1 は `e441e77` のランナーを絶対パスで使い、記録は起動スクリプトの側で補う。R1 の読み方を事前に決定。旧形式での動作はタグで保証する範囲に限定。`obj_id=0` を変えない根拠（3条件）を明記 |
