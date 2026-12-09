---
date: 2026-12-09
project: sam2-mamba-motion-tracking
source: brainstorm
status: completed
tags: [spec, sam2mot, method1, motion, dancetrack]
---

# SAM2MOT に手法1（動き予測の Mamba）を入れる Spec

> 2026-12-09 第2版をユーザーが承認。実行は研究ws に任せる（「作業の任せ方」）。
>
> 2026-12-09 完了：G・smoke-K・smoke-M 合格、K・M 完走。K（KF）は R2 より HOTA +1.20 で改善、M（Mamba）は R2 との差・K との差とも揺れと区別できない。`feat/method1-motion` を `dev` にマージ（`00d2412`）。結果は[実験ログ](../experiments/2026-12-09-sam2mot-method1-motion.md)。
>
> 第2版：[独立レビュー](2026-12-09-sam2mot-method1-motion-spec-review.md)（第1回）を反映した。主な変更は、Q-R の補正エントリを K・M でも記憶に使えるようにしたこと（ユーザー決定）、smoke-M で Mamba が実際に予測に使われたことを確かめること、G・smoke・K・M の合否を起動スクリプトの終了コードに頼らず明示すること、判定表を対称にしたこと、マージ条件に両 smoke の合格を入れたこと。
>
> 土台の spec（[2026-12-08-sam2mot-mamba-integration-base-spec](2026-12-08-sam2mot-mamba-integration-base-spec.md)）で、SAM2MOT の追跡部分を dev の SAM2 に合わせ、R2（HOTA 68.86）を基準に採用した（12/9）。その続き。

## 目的

11/27 MTG の「Mamba を SAM2MOT に組み込み、ベースラインを上げる」の2段目として、手法1（SAMURAI のカルマンフィルタを state carry 型の bbox Mamba に置き換えた動き予測）を SAM2MOT（S4、Hiera-large）に入れ、DanceTrack val で次の3本を比べる。

| 名前 | 中身 |
|---|---|
| R2（既存、回し直さない） | SAM2MOT（S4）。動き予測なし |
| K | R2 ＋ SAMURAI の動き予測（カルマンフィルタ） |
| M | R2 ＋ 手法1（`mamba_stateful`） |

範囲外：手法2（temporal Mamba）、物体スコアの閾値 0、SAM2 の大きさ（small）、穴埋めの後処理（`fill_hole_area`）、Q-R・CoI と動き予測の状態の連携（「決めたこと」の2）。

## 背景

- 参考値（tiny・DanceTrack val、SAMURAI の追跡で SAM2MOT なし、重み 0.25）：SAM2 52.71（7/23、穴埋めあり）→ SAMURAI(KF) 54.11（5/20 のポスター用の run。12/8 に今のコードで回し直すと 54.07、穴埋めなし）→ 手法1 55.52（7/23、穴埋めあり）。KF と Mamba がそれぞれ約 +1.4。run の時期と条件がそろっていないので、目安にとどめる。
- SAM2MOT にはカルマンフィルタによる候補の選び直しがない。SAMURAI のモードは、(a) 3つの候補マスクから、動き予測の box との IoU と SAM の予測 IoU の重み付きで1つを選ぶ（固定 worktree の `sam2_base.py:551–669`）、(b) 保存済みのエントリのうち、各推論で読む空間の記憶を、予測 IoU・物体スコア・動き予測のスコアで選ぶ（`:898–925`）、の2つで効く。object pointer の参照フレームは通常どおり時刻順で選ばれるが、pointer の中身は選んだ候補で決まる。
- 今の SAM2MOT の追跡コード（`dev` `54998b3`）がそのままでは動き予測を使えない理由（ソースで確認済み）
  - 動き予測の状態は、モデル全体の `motion_states` に `obj_id` をキーとして入る（`sam2_base.py:151`、`:534`。`kf_states` は同じ辞書への別名、`:156`）。SAM2MOT は全トラックを `obj_id=0` で登録する（`tracker.py` の `init_from_detections`・`_add_track_midframe`・`_reprompt_keyframe`）ので、全トラックが1つの状態を取り合う。
  - トラック除去で `reset_state()` を呼ぶ（`tracker.py:1012`）。dev の `reset_state()` は `reset_motion_states()` でモデル全体の状態を消す（`sam2_video_predictor.py:683–686`、`sam2_base.py:311`）ので、1トラックの除去で全トラックの動き予測が初期化される。
  - `build_predictor()` は `samurai_mode=True` を拒否している（土台の spec の3条件）。
- 設定ファイルの違い：dev の `configs/samurai/sam2.1_hiera_l.yaml` と `configs/samurai_mamba_stateful/sam2.1_hiera_l.yaml` は、R2 が使う `configs/sam2.1/sam2.1_hiera_l.yaml` と比べて、SAMURAI・動き予測のキーのほかに `feat_sizes` が2か所 `[32, 32]`（R2 は `[64, 64]`）。このまま使うと、動き予測以外の差が混ざる。
- **Q-R の補正エントリと SAMURAI の記憶の選び方（レビューで指摘、ソースで確認済み）**：Q-R の box 入力は単一マスクの出力なので、動き予測は更新されず、出力の `kf_score` は 0.0 になる（`sam2_base.py:673–676`、`:1309`）。SAMURAI の記憶の選び方は `kf_score > 0.0` を求める（`:907–914`）ので、補正したフレーム `f` は、`f+1` では直前のフレームとして強制的に読まれるが、`f+2` 以降は空間の記憶に選ばれない。R2 では Q-R が 25系列で 23,843 回起きているので、何もしないと K・M では Q-R がほぼ効かなくなる（→ 決めたこと4）。
- CoI で消したフレームは、記憶の選び方では「無い」として飛ばされる（`:917–920`、`:970–971`）。`KeyError` や条件フレームとの二重参照は起きない（レビューで確認）。
- R2 を回した後に、`.venv-sam2` で `sam2/_C.so` が読めるように作り直された（12/9、[候補マスクの分析の追記](../experiments/2026-12-08-candidate-gt-coverage.md)）。追跡コードは `fill_hole_area = 0` を明示しているので影響はない見込みだが、下の回帰確認（G）で確かめる。

## 検証したい問い

1. SAM2MOT に動き予測を入れると、R2 より良くなるか（K − R2、M − R2）。
2. SAM2MOT の上でも、Mamba は KF より良いか（M − K）。

## 仮説

- tiny の SAMURAI と同じく、候補の選び直しで、人が重なる場面での乗り移りが減り、AssA・IDF1 が上がる。
- ただし、large は候補の質が tiny より高く、SAM2MOT は CoI・Q-R で乗り移りの一部をすでに直しているので、上がり幅は tiny（各 +1.4）より小さい可能性がある。

## 決めたこと（2026-12-09 ユーザー）

1. 比べるのは R2／K／M の3本（KF を入れて「Mamba は KF より良いか」まで見る）。
2. Q-R・CoI が起きても、動き予測の状態には触らない。動き予測は SAMURAI と同じく、自分が選んだ候補だけで更新する。Q-R・CoI が起きた件数は記録する。効きが弱ければ、連携は次の spec で扱う。
3. 動き予測の重み `kf_score_weight` は 0.15（SAMURAI の large の設定。tiny の手法1・ViEW は 0.25）。K と M で同じ値。
4. （レビュー後）K・M でも Q-R の補正エントリを記憶に使えるようにする。追跡コードの側で、Q-R の補正エントリから動き予測のスコアを外し、記憶の選び方では予測 IoU と物体スコアだけで判定されるようにする。動き予測の状態には触らないので、2とは矛盾しない。SAM2 側は変えない。

ほかの設定は R2 と同じにする：Hiera-large、物体スコアの閾値 −1、`fill_hole_area = 0`、o365tococo の検出、S4（`--qr-as-refinement`）、`.venv-sam2`、SAM2 は dev `3409907` の固定 worktree（`2025_03_aburatani_sam2_sam2mot_pin`）。SAMURAI のほかの値（`stable_frames_threshold: 1`、`stable_ious_threshold: 0.3`、`min_obj_score_logits: -1`、記憶の選び方の閾値 0.5／0.0／0.0）と、Mamba の値（checkpoint `mamba_stateful_dancetrack/epoch100.pth`、`motion_enable_time_thresh: 5`、`motion_max_window: 12`、`motion_d_model: 256` ほか `motion_*` 一式）は、dev の `configs/samurai_mamba_stateful/sam2.1_hiera_l.yaml` の値に固定する。

## 実験・実装内容

### ブランチ

再現リポジトリ（`2026_05_aburatani_sam2mot`）の `dev`（`54998b3`）から `feat/method1-motion` を切る。`2025_03_aburatani_sam2` は変えない（変える必要が出たら止めて相談）。

### 変更対象（`sam2mot_repro/` のみ）

1. **トラックの ID を `obj_id` に渡す**：`add_new_points_or_box` の `obj_id` を、0 からトラック ID に変える（初期化・途中追加・Q-R の3か所）。初期化と途中追加では、今は box 入力の後にあるトラック ID の採番を入力の前に移す。Q-R では既存の `tr.track_id` を渡す。各 `inference_state` の物体は1つのままなので、物体の番号（`OBJ_IDX = 0`）は変わらない。
2. **トラック除去で、そのトラックの動き予測の状態だけを消す**：generator を閉じ、既存の `motion_states` 辞書から `pop(track_id, None)` で消し、そのトラックの `inference_state` を解放する。辞書を作り直さない（`kf_states` が同じ辞書を指しているため）。全部消すのは系列の境目（`close()`）だけにする。
3. **`build_predictor()` で動き予測を許す**：新しい設定 `motion` を足す（既定 `none`）。対応は次のとおりで、構築後に実体（`samurai_mode`、`motion_model_type`、`kf_score_weight`、Mamba の読み込み）と照合する。temporal adapter は引き続き拒否する。

   | `motion` | `samurai_mode` | `motion_model_type` |
   |---|---|---|
   | `none` | False | （使わない） |
   | `kf` | True | `kalman` |
   | `mamba_stateful` | True | `mamba_stateful` |

4. **設定の作り方**：K・M も R2 と同じ `configs/sam2.1/sam2.1_hiera_l.yaml` から作り、SAMURAI と動き予測のキーだけを hydra の上書き（ベースの yaml にないキーは `++model.<key>=...`）で足す。値は上の「決めたこと」。`feat_sizes` の違いを持ち込まない。
5. **Q-R の補正エントリから動き予測のスコアを外す**（`motion` が `none` 以外のときだけ）：preflight の後、そのトラックの `output_dict_per_obj[0]["non_cond_frame_outputs"][f0]` から `kf_score`（と同じ値の `kf_ious`）を除く。記憶の選び方は、スコアがないエントリを予測 IoU と物体スコアだけで判定する（`sam2_base.py:907–914`）。条件フレームと重なった Q-R は対象外（既存どおり別に数える）。
6. **記録**
   - manifest：`motion`、呼び出し側の上書きのキーと値、builder が後ろに足す分を含めた解決後のモデル設定、構築後に設定した `fill_hole_area = 0` を、それぞれ別に残す。今の `runtime_record()` は上書きなしでベースの yaml を組み直しているので、上書きを含めた設定を記録するように直す。Mamba の checkpoint のパスと SHA-256 も残す。
   - 統計：候補の選び直しで SAM の第1候補と違う候補を選んだ件数（「SAM の第1候補」は `argmax(sam_candidate_ious)`。通常の伝播で選ばれた候補と比べる。CoI の削除・Q-R の上書きの前に数え、対象の行数も残す）、動き予測の状態の数の最大、Q-R・CoI が動き予測のあるトラックで起きた件数、Q-R の補正エントリがその後の空間の記憶に選ばれた回数。M では、Mamba の cache の作り直し（offset が上限 2,048 に近づいたとき履歴から作り直す、`mamba_stateful_motion_filter.py:300–372`）の回数と対象の ID。
7. **smoke 用の検査**（既定オフ）：下の smoke の合格条件を確かめる記録。期待する ID の集合は、伝播の履歴から独立に作る。
8. **起動スクリプト**：`sam2mot_repro/scripts/` の既存のものに `motion` を渡せるようにする。K と M には別々の評価の tracker 名を付ける（評価器は同じ名前の既存のフォルダを消すため）。

`motion=none` のとき、出力は R2 と変わらないはず（`obj_id` は動き予測の状態のキーと診断の記録にしか使われない。変更対象5は `none` では動かない）。下の G で確かめる。

### 回す run

| 名前 | 内容 | 系列 |
|---|---|---|
| G（回帰確認） | 新しいコード、`motion=none` | dancetrack0026（smoke の系列）・0019（最長 2,402 フレーム、R1・R2 で大きく動いた）・0058（2番目に長い 1,601 フレーム）・0004・0014 の5系列 |
| smoke-K／smoke-M | 新しいコード、`motion=kf`／`mamba_stateful` | dancetrack0026（302 フレーム。R2 で途中追加 19・途中除去 16・Q-R 457・CoI の除外 658） |
| K | `motion=kf` | val 25系列 |
| M | `motion=mamba_stateful` | val 25系列 |

- G → smoke → K・M の順。K と M は同じ GPU（RTX PRO 4500）で並走してよい（R0 は並走でも md5 が一致した）。
- 出力は run ごとに別のフォルダ。`--resume` は使い回さない。
- G は、比べる相手（`REF`）に R2 の出力の絶対パス（`/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/sam2switch_r2_59cd3ea_pin3409907/`）を指定し、系列（`SEQS`）を上の5つに固定し、評価はしない（`NO_EVAL=1`）。今の起動スクリプトの `REF` の既定は旧 `s4_o365` で、評価は25系列がそろうことを前提にしている。
- 今の起動スクリプトは、md5 の検査が失敗しても最後に `done` と出して終わる（R2 のログも `check exited 1` の後に `done`）。逆に K・M は md5 が変わって当然なので、検査の終了コード1は失敗ではない。合否は下の判断基準で、ログと出力から明示的に判定する。

## 成功/失敗の判断基準

### G（回帰確認）

5系列すべてで、最後のフレームまで到達し、形式の検証が PASS で、出力が R2 と md5 一致すること。結論は「指定した5系列の MOT 出力がバイト一致」と書く（残りの20系列の一致までは示さない）。1系列でも違えば止めて報告する（smoke・K・M に進まない）。そのとき、同じ今の環境で旧 `59cd3ea` を不一致の系列だけ回して R2 と比べれば、環境の変化（`_C.so` など）と今回の編集を切り分けられる（ユーザーと相談してから回す）。

### smoke の合格条件（smoke-K・smoke-M の両方）

完走し、形式の検証が PASS で、次をすべて満たすこと。

1. 次の時点で、`motion_states` のキーが、期待する ID の集合（そのとき生きていて、動き予測を一度でも更新したトラック）と一致する：途中追加の直後、初めての通常の伝播の後、途中除去の前と後、`close()` の直後（空になる）。キー 0 や除去済みの ID が残らない。
2. トラック除去の前後で、ほかのトラックの状態が同じオブジェクトのまま残り、中身も変わらない。
3. 2つ以上のトラックが同じ状態のオブジェクトを共有しない。
4. Q-R の前後で、そのトラックの動き予測の状態（観測の履歴と offset）が進まない。
5. Q-R の補正エントリに動き予測のスコアが残っておらず、`f+2` 以降の空間の記憶に選ばれた回数が 0 より多い。
6. 候補の選び直しで、SAM の第1候補と違う候補を選んだ件数が 0 より多い（動き予測が実際に効いている）。
7. smoke-M だけ：Mamba の checkpoint を strict に読み込み、候補の記録の全行で fallback がない。さらに、同じ ID で「予測の前に `pending_delta` があり、その予測で3つの候補を採点した」件数が 1 以上（5観測に達する前は直前の box をそのまま予測に使うので、fallback がないだけでは学習済みの Mamba を使った証拠にならない。候補の記録は更新後の状態を載せるので、予測の前の状態で数える）。件数と対象の行数を残す。
8. 土台の spec の smoke の検査（Q-R①〜④、CoI、スコアの取得失敗 0、画像特徴の共有）の違反が 0。あわせて、途中除去・途中追加・通常の Q-R・CoI の除外の検査件数がそれぞれ 0 より多い（起きていないので違反が 0、を合格にしない）。

設計の変更が要る失敗なら止めて報告する。

### K・M の完走

25/25 系列で最後のフレームまで到達し、形式の検証が PASS で、評価の JSON がそろうこと。

### K・M の判定

評価は R2 と同じ TrackEval の設定。HOTA・DetA・AssA・MOTA・IDF1・IDSW を出す。

比べる組（K − R2、M − R2、M − K）ごとに、2つの量を出す。

- 全体の差：TrackEval の `COMBINED`（25系列の TP などを合算して計算し直した値）の差
- 系列平均の差と区間：25系列を名前で対応させた HOTA の差の、等しい重みの平均と、paired bootstrap の 95% 区間（10,000 回・seed 123、2.5・97.5 百分位、11/26 の手法2の評価と同じやり方）。3つの組で同じ再標本を使い、丸める前の値で計算する

事前に次のように読む。

| 結果 | 読み |
|---|---|
| 全体の差 > 0 かつ 区間の下限 > 0 | 改善 |
| 全体の差 < 0 かつ 区間の上限 < 0 | 悪化 |
| 区間が 0 を含む | 揺れと区別できない |
| 区間は 0 を含まないが、全体の差と符号が食い違う | 符号の食い違い（別に記す） |

- 主張は組ごとに別々に報告する。「手法1で SAM2MOT が上がった」と書くのは M − R2 が「改善」のとき、「SAM2MOT の上で Mamba が KF より良い」と書くのは M − K が「改善」のときだけ。
- AssA・IDF1・IDSW の向きも並べて書く。
- 参考として、R2 − R1 を同じ列の形で並べる（全体 +0.0320、系列平均 +0.1493、系列ごとの差の標準偏差 1.9777）。これは追跡コードと SAM2 の実装を切り替えたことに対する感度の参考で、同じ設定を繰り返したときの揺れではない（同じ環境では出力が決定的で、繰り返しでは揺れを測れない）。改善の閾値には使わない。
- 結果が「改善」でなくても、追加の設定変更（重み、Q-R・CoI と動き予測の連携など）はこの spec の中ではしない。結果を報告し、次の手はユーザーと決める。
- この3本で分かるのは、SAMURAI のモードを入れた構成全体の差と、その構成の中での M − K。候補の選び直しと記憶の選び方のどちらが効いたかは分けられない。

### マージ

同じ追跡コードのコミットと同じ SAM2 の固定コミットで、G 合格・smoke-K と smoke-M の合格・K と M の完走と評価がそろったら、`feat/method1-motion` を `dev` にマージしてよい。性能の結果はマージの条件にしない（`motion` の既定は `none` なので、R2 の動作は変わらない）。

## 使用データ・モデル

- DanceTrack val 25系列、o365tococo の検出（R2 と同じ）
- SAM2.1 Hiera-large（R2 と同じ checkpoint）
- 手法1の Mamba：`/mnt/HDD10TB-2/aburatani/2025_09_aburatani_Mamba_Trackers/ssm_tracker/saved_ckpts/mamba_stateful_dancetrack/epoch100.pth`（DanceTrack の bbox で学習。tiny の手法1・ViEW と同じ checkpoint）

## 比較対象・ベースライン

R2（HOTA 68.86、DetA 72.81、AssA 65.28、MOTA 77.94、IDF1 76.65、IDSW 875。`59cd3ea` ＋ SAM2 dev `3409907`、`.venv-sam2`）。出力は `/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/sam2switch_r2_59cd3ea_pin3409907/`。

## 実施手順

1. `feat/method1-motion` を切り、変更対象 1〜8 を実装する。
2. G を回し、判断基準どおりに判定する。
3. smoke-K・smoke-M を回し、合格条件を確かめる。
4. K・M を 25系列で回し、完走を確かめて評価する。
5. 判定表を作り、実験ログ（`experiments/2026-12-09-sam2mot-method1-motion.md`）と MTG エントリに記録する。
6. マージの条件を満たせば `dev` にマージする。

## 作業の任せ方（2026-12-09 ユーザー決定）

実装と run は研究ws（tmux の Claude Code）に任せる。

| | 内容 |
|---|---|
| してよい | `dev` から `feat/method1-motion` を切る（worktree でよい）。その上で変更対象 1〜8 を実装してコミットする。G・smoke・K・M を回して評価する。マージの条件を満たしたら `feat/method1-motion` を `dev` にマージする。研究ワークスペースの実験ログと MTG エントリを書く（コミットはしない） |
| しない | `master` の変更、push、`2025_03_aburatani_sam2` の変更（固定 worktree `3409907` を読むだけ）、研究ワークスペースのコミット、spec にない設定変更・追加の run |
| 止めて報告する | G の不一致、smoke の不合格で設計の変更が要るとき、K・M の完走の失敗、SAM2 側の変更が要るとき、GPU が位置合わせの学習（最優先）とぶつかるとき、spec にない判断が要るとき |

## 期待される結果

G は md5 一致。K・M は完走し、M − R2 と M − K は小さな正の値。ただし large・SAM2MOT の上では、区間が 0 を含む可能性も十分ある。

## リスク・懸念

- **KF・Mamba の効き方は2つの仕組みが混ざる**：候補の選び直しと、記憶に読むフレームの選び方。K・M とも両方が変わるので、どちらが効いたかはこの3本では分けられない。
- **Q-R・CoI との食い違い**：Q-R で記憶を検出の box に入れ直しても、動き予測は前の軌跡のまま予測を続ける。誤追跡のフレームで選んだ候補も、CoI で記憶から消した後に動き予測には残る。今回は触らない（決めたこと2）。件数は記録する。
- **Q-R の補正エントリの扱いは SAMURAI からの変更**（決めたこと4）。SAMURAI には Q-R がないので、SAM2MOT に合わせるための調整として記録する。
- **重み 0.15 は large の SAMURAI の設定で、SAM2MOT の上では調べていない**。
- **Mamba の checkpoint は epoch100 固定**（7/23 の統合確認と同じ。best-HOTA の checkpoint ではない）。
- **Mamba の cache の作り直し**：offset が上限 2,048 に近づくと、履歴から cache を作り直し、続けて現在の観測を入れる（`mamba_stateful_motion_filter.py:300–372`）。0019（2,402 フレーム）で同じ ID が長く続けば起きうる。302 フレームの smoke では起きない。「観測ごとに必ず1トークン」とは書かない。起きたら固定版の動きとして回数を報告し、SAM2 側を直すかは別に判断する。
- **時間**：R2 は 25系列で約3時間10分（20:38〜23:46、R1 と並走）。SAMURAI のモードは候補ごとの bbox と動き予測の計算が増え、K・M を並走させるとそれぞれもっと延びる。
- **GPU**：RTX A4000 は他の作業で使っていることがある。RTX PRO 4500 を使い、`CUDA_DEVICE_ORDER=PCI_BUS_ID` と開始時のデバイス名を確かめる。位置合わせの学習（最優先）とぶつかるなら、先にユーザーと相談する。

## 未決事項（この spec の後で決める）

- Q-R・CoI と動き予測の状態の連携（Q-R の box で動き予測を直す、CoI で消したフレームの更新を取り消す）
- 重み・記憶の選び方の閾値を SAM2MOT の上で調べるか
- 候補の選び直しと記憶の選び方の寄与を分けるか
- 物体スコアの閾値 0、small での開発、穴埋めの後処理を効かせる確認
- 手法2の組み込みと、手法1・2の併用

## 関連

- [独立レビュー（12/9、第1回）](2026-12-09-sam2mot-method1-motion-spec-review.md)
- [土台の spec（12/8、完了）](2026-12-08-sam2mot-mamba-integration-base-spec.md)
- [土台の実験ログ（R0・smoke・R2・R1）](../experiments/2026-12-08-sam2mot-dev-sam2-switch.md)
- [11/27 MTG 議事録](../meetings/2026-11-27-mtg.md)
- [手法2を tiny で評価（11/26、系列についての bootstrap の区間）](../experiments/2026-11-26-method2-tiny-retrain.md)
- [12/8 主張の軸の brainstorm](../../../../secretary/notes/brainstorm/2026-12-08-mamba-claim-axis.md)

## 改訂履歴

| 日付 | 内容 |
|---|---|
| 2026-12-09 | 初版（draft）。比較は R2／K／M の3本、Q-R・CoI と動き予測の状態は連携させない、重み 0.15（ユーザー決定） |
| 2026-12-09 | 第2版（draft）。第1回の独立レビューを反映。Q-R の補正エントリから動き予測のスコアを外して K・M でも記憶に使えるようにした（ユーザー決定）。`motion` と `motion_model_type` の対応（`kf` → `kalman`）を明記し、構築後に照合。上書きを含めた設定の記録。除去は既存の辞書から `pop` し、全部消すのは系列の境目だけ。smoke に、ID の集合の照合の時点、Q-R の前後で動き予測が進まないこと、Q-R の補正エントリが記憶に選ばれること、Mamba の予測の使用（`pending_delta`）、各イベントの検査件数が正であることを追加。G の `REF`・`SEQS`・`NO_EVAL` と、終了コードに頼らない合否を明記。判定表を対称にし、全体の差と系列平均の区間を分け、主張ごとの条件を事前に決定。R2 − R1 は実装切り替えの感度の参考とし、閾値に使わない。マージ条件に両 smoke の合格を追加。Mamba の cache の作り直しの記録を追加。行番号（1012）、所要時間（約3時間10分）、tiny の参考値の出所を訂正 |
| 2026-12-09 | ユーザー承認（approved）。実行を研究ws に任せ、「作業の任せ方」を追加 |
