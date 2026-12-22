---
project: sam2-mamba-motion-tracking
status: active
summary: 12/18 MTGで現行の手法2を採用し、object pointerは参照枠数を増やす比較を優先。修論では動き予測と時系列特徴表現を2つのモジュールとして示し、アブレーションを整理して12/23に原稿を見せる。
created: 2026-07-07
last_updated: 2026-12-22
---

# Mambaによる動き予測を用いたSAM2ベースの物体追跡

## 概要

SAM2 / SAMURAIベースの物体追跡において，カルマンフィルタによる動き予測をMambaを用いた学習ベースの時系列モデルに置き換えることで追跡性能を改善する研究。

研究の中心は，Mamba tracking手法を **sliding window型**（過去数フレームを毎回入力）と **state carry型**（hidden stateをフレーム間で継続更新）に分類し，MOTにおいてstate carry型が抱える **hidden state contamination**（オクルージョン・誤associationによる内部状態の汚染）の問題を定義・可視化・抑制することにある。

SAM2/SAMURAIは研究の実験基盤として使い，Mamba motion priorを外付けする形で統合する。

## 実装コードの場所

### Mambaトラッカー学習リポジトリ
`/mnt/HDD10TB-2/aburatani/2025_09_aburatani_Mamba_Trackers`

| モデル | 種別 | 学習エントリ | 推論エントリ | チェックポイント |
|---|---|---|---|---|
| `MambaTrack` | sliding window型 | `ssm_tracker/train.py` | `ssm_tracker/track.py` | `saved_ckpts/mambatrack_dancetrack2/` (epoch1〜25) |
| `TrackSSM` | sliding window型 | `ssm_tracker/train.py` | `ssm_tracker/track.py` | `saved_ckpts/trackssm_dancetrack_sep_scale_one_dec_layer/` (epoch10〜100) |
| `MambaStateful` | **state carry型（独自実装）** | `ssm_tracker/train_stateful.py` | `ssm_tracker/track_stateful.py` | `saved_ckpts/mamba_stateful_dancetrack/` (epoch1〜100) |

**現在の制約**（2026-07-09時点）：
- `val loss` と tracking 指標ベース validation は実装済みだが，運用頻度と命名は未整理
- `best_val_loss.pth` と `best_tracking_hota.pth` は保存されるが，full val を含む長時間運用は未検証
- `MambaStateful`のLRスケジューラが`none`（固定）→ 要修正
- データセットはDanceTrack前提

**学習設定のキーパラメータ**：

| モデル | optimizer | LR scheduler | epochs | データ形式 | scale_factor |
|---|---|---|---|---|---|
| MambaTrack | SGD | transformer | 25 | bbox差分→bbox差分 | 50 |
| TrackSSM | SGD | transformer | 25 | bbox+差分→bbox | bbox:20 / diff:50 |
| MambaStateful | Adam | **none（固定）** | 100 | bbox→bbox差分 | bbox:1 / diff:50 |

---

### SAM2/SAMURAI推論・統合リポジトリ
`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2`

**ブランチの運用（2026-11-11〜）**：開発は `dev` で行い、区切りで `main` に反映する。手法1（動き予測）の旧 `mot` ブランチ、手法2の空間方向の案 B（旧②・②'、`feat/spatial-mixing-adapter`）と A-b（旧①-b、`feat/latent-correspondence`）、ViEW表2の計測スクリプト（`scripts/benchmark_mot_speed.py`）は、すべて `dev` に統合済み（マージ `411a09f` まで）。同日に `main` を `dev`（`53b890c`）まで進め、origin の `mot` ブランチとworktreeは削除した。MOTに対応する前のコード（旧 `main`、SAMURAIをSOTで動かす段階）はタグ `base/samurai-sot`（`38aee27`）で残す。並行して試すときだけ `dev` から短いブランチやworktreeを切り、終わったらすぐ `dev` にマージして消す。

**ViEW・中間発表の手法1の結果の再現**：`dev` の `samurai_mamba_stateful/sam2.1_hiera_t.yaml` で再現できる（`kf_score_weight: 0.25`、`53b890c` で0.5から戻した）。2026-11-11 に、dancetrack0005 の出力が評価runのコード（`a6253e7`＋7/23 runの `git.diff`）の出力とバイト単位で一致することを確認した（同じRTX A4000）。ただし今の `.venv-sam2`（torch 2.10）では `sam2/_C.so` が読み込めず、マスクの穴埋め（fill_hole_area）なしで動くため、7/23 当時の出力そのものとは一致しない。

| 機能 | 状態 |
|---|---|
| SAMURAI + sliding window型Mamba（`samurai_mamba_window`モード） | ✅ 実装済み |
| SAMURAI + state carry型Mamba（`samurai_mamba_stateful`モード） | ✅ 最小版統合・25系列推論・TrackEval評価済み |
| `MambaStatefulMotionFilter`の状態管理 | ✅ 元repo checkpointのstrict load・track別cache・state carryを実装済み |
| MOT推論エントリ | `scripts/main_inference_mot.py` |
| temporal Mamba（手法2）の学習・評価 | `training/short_clip_trainer.py`、`training/mose_adapter_eval.py`（V3・B・A-b は設定で選ぶ） |

---

### SAM2MOT-lite実装リポジトリ（停止中・着想元）
`/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot`

SAMURAI forkをベースにSAM2部分のみを残し、`sam2mot_lite/`を自作追加（`639751d..HEAD`で17ファイル・約2,400行）。[SAM2MOT](https://github.com/TripleJoy/SAM2MOT)論文設計の再実装で、detectorのbboxをSAM2へのbox promptとして与え、SAM2のmaskから生成したbboxをMOT形式で出力するTracking-by-Segmentationベースライン。

**位置づけ**：8/28 MTGの方針により、SAM2MOTの再現完成を目的とせず「途中検出による軌跡補正」の着想元として扱う。**2026-06-12以降停止中。**

| マイルストーン | 状態 | 実装位置 |
|---|---|---|
| M0-M3 Detection/Mask/Matching・SAM2 prompt | ✅ 実装済み | `tracker/detection.py`, `mask_utils.py`, `matching.py`, `sam2_wrapper.py` |
| M4 最小推論パイプライン | ✅ 実装済み | `scripts/run_sequence.py`, `tracker/track.py` |
| M5 Object Addition（動的追加） | ✅ 実装済み | `trajectory_manager.py:162` |
| M6 Object Removal / 状態遷移 | ⚠️ 実装済みだがフラグ不通 | `trajectory_manager.py:104` |
| M7 Quality Reconstruction | ✅ 実装済み | `trajectory_manager.py:256` |
| M8 Cross-object Interaction | ⚠️ 実装済みだが既定で無効 | `trajectory_manager.py:359-426` |
| M9 TrackEval評価接続 | ❌ 未着手（出力形式のみ適合） | — |

⚠️ **`sam2mot_lite/README.md`のMilestone表は古い**（M4以降を「設計のみ」と記載）。README最終更新`5bdcc9e`はM4〜M8実装コミットの祖先。構成図にある`cross_object_interaction.py`と`visualize.py`は全git履歴を通じて存在しない。

⚠️ **既存の推論結果はGTオラクル条件**：`scripts/run_dancetrack.py:116`が検出入力に`gt/gt.txt`（score列=1）をそのまま使っているため、detector入力の既存ベースラインとは原理的に比較不可能。DanceTrack val **15/25系列**のみ出力あり（欠損10系列は原因不明、ログ未保存）。存在する15系列は全て最終フレームまで完走。

**SAM2への関与**：`sam2/`本体は一行も未改変。非公開の`inference_state`をラッパー側から書き換えるDynamic Batch Padding方式（`sam2_wrapper.py:78`, `:125-135`）で、時間的メモリを保持したまま追跡途中のオブジェクト追加を実現している。内部API依存度が非常に高く、**SAM2デコーダー統合やSAM3移行時に再利用できない前提**で扱う。OOMの真因は`cond_frame_outputs`の無制限増加であり、`prune_horizon=48`（`non_cond`のみ削除）では救えない。

**実行環境**：`.venv-sam2mot`（Python 3.12.3, torch 2.12.0+cu130）。`cwd`=リポジトリルート・`PYTHONPATH=./sam2mot_lite`が必須（`.`を入れると`sam2/`がパッケージを遮蔽して`RuntimeError`）。`requirements.txt`・lockファイルなし、venvは`.gitignore`除外のため**venvを失うとバージョン再現不可**。

詳細な棚卸しは [`experiments/2026-09-08-sam2mot-lite-implementation-status.md`](experiments/2026-09-08-sam2mot-lite-implementation-status.md) を参照。

**再現実装 `sam2mot_repro/`（2026-09-08〜）**：同リポジトリ内に、承認済みspec [`specs/2026-09-08-sam2mot-reproduction-spec.md`](specs/2026-09-08-sam2mot-reproduction-spec.md) に基づく再現実装を新規に作成した（`sam2mot_lite/` は変更禁止・読み取り専用）。検出器はCo-DINO-L、セグメンタはSAM2.1-large per-instance。S0〜S4完了（2026-10-03）。段階実装のプロトコルは同リポジトリの `CLAUDE.md`、結果は [`experiments/2026-09-27-sam2mot-s0-s2-results.md`](experiments/2026-09-27-sam2mot-s0-s2-results.md)、[`experiments/2026-09-28-sam2mot-s3-coi-results.md`](experiments/2026-09-28-sam2mot-s3-coi-results.md) を参照。

## 現在の状況

**12/18 MTG**（[議事録](meetings/2026-12-18-mtg.md)）。DanceTrack val 25系列で、別々に学習したモジュールをつないだ手法1＋手法2の HOTA は56.87、手法2単独は58.03だった。接続後に片方を固定し、短い間隔で交互にファインチューニングする方法を調べる。修論は現行の手法2で進め、空間ラスタスキャンと object pointer への Mamba 導入による手法2の置き換えは見送る。Object pointer はまず参照枠数を増やし、古い情報の保持が追跡性能に寄与するか確かめる。修論の提案手法は動き予測と時系列特徴表現の役割が伝わる2モジュールとして整理し、実験章で各モジュールの有無と組み合わせを比較する。12/23（水）に更新した原稿を見せる。SAM2MOT への組み込みと既存手法との比較は実験章に含める案として議論した。

**12/11 MTG**（[議事録](meetings/2026-12-11-mtg.md)）：Mamba を入れる理由は「長い系列を扱える」を軸にする（GT オラクルで汚染を除いても改善せず、分析方法も微妙だったので、汚染を軸にするのはやめる）。修論の導入は、SAM2 は長い系列を扱えず ID の一貫性が弱い → SAMURAI の Kalman filter → 学習ベースの Mamba、の流れにし、データセットの遮蔽の長さを根拠にする。候補マスクの分析は手法1から手法2へ進む理由に使う。「信頼度が下がらない問題」と記憶の汚染は修論の範囲外にし、結論の章で今後の課題として書く（先生：信頼度が低いときの補正は既存手法にある。間違えたときに信頼度を下げる損失は学習の方法から変える必要がある）。位置合わせの学習ベースは、位置合わせへの損失を入れたい（資料の相談の表には結論を出していない）。位置合わせ1本に頼らず、object pointer に Mamba を入れて ID ごとの長期記憶にする案と、空間方向の Mamba（ラスタスキャン）を並行して試し、良かった方を本文に、ダメだった方をアブレーションに入れる。SAM2MOT は手法の章では扱わず、手法2を組み込んで最先端手法と比べる実験2にする（手法1を入れても KF に負け、効果は薄い）。中間発表は修論発表を想定し（本番 11分＋2分）、手法1・手法2と入れ込んだ結果を中心にする。来週が修論のレビュー。

**12/09〜12/10：手法2の state の位置合わせ（P0 の上の4本）**（[spec](specs/2026-11-17-alignment-correspondence-adapter-spec.md)、12/09 に第1・第2・実装開始の承認）：評価入口の共通実装（土台・閾値の復元と照合、物体スコアの logit・予測の保存）と、学習ベース（簡易版、`learned_joint`：基準案の移動を残差ヘッドで直し、追跡の損失だけで Mamba と一緒に学習）を実装した（SAM2 repo `dev` の `c74877e`・`f1fa446`・`9d45d12`、push していない）。単体確認・pilot・照合はすべて合格（学習前は簡易版が基準案と一致、ヘッドの勾配は2回目の更新から 0 でない、学習前の val-25 は同じ GPU の run どうしで全桁一致、既存の方式・既存の run の読み方は変わらない）。4本の本学習（基準案・簡易版は 142 PRO 4500、対応なし・A-b は 141 A4000）と、P0 を含む 9本の評価（すべて A4000）は 12/10 13:07 に終わった。持ち越しの J&F は P0 76.98、対応なし 77.71、基準案 77.33、簡易版 77.92、A-b 77.51。spec 7.4 の比較（動画の paired bootstrap）では、主の比較（簡易版 − 基準案）+0.59pp [−0.18, +1.47] を含め、比較1〜4はすべて判定できなかった（単独の R も4本とも判定できなかった）。判定がついたのは、比較5の R(基準案) − R(A-b) −0.67pp [−1.31, −0.10]（下がった。持ち越しどうし・reset1 どうしはどちらも判定できず、学習の GPU も違う）と、比較6で並べる reset1 どうしの差（A-b − 対応なし −0.85pp、下がった）だけ。副の指標では、Mamba を足した4本はどれも P0 より出力を空にする側に動き（見逃し・正常な不在判定が増え、位置推定失敗・別物体追跡が減る）、正常追跡の割合はほぼ変わらない。簡易版の Δu は 1 epoch 目から ±1 マスの上限に張り付き、画像によらずほぼ一定の「1マス下・1マス左」のずらしを覚えた（位置合わせの直しには見えない）。seed を足すか、この線を止めるかは 12/11 MTG で決める（[実験ログ](experiments/2026-12-09-alignment-p0-training.md)）。

**11/27 MTG**（[議事録](meetings/2026-11-27-mtg.md)）：物体スコアの閾値は 0（公式と同じ）にして、これまでの実験を作り直す（先生「0 でよい」。ただし Mamba の効果はさらに小さくなる見込みで、手法2の今の入れ方ではダメだった、他の工夫が要る、との見方）。手法2の DanceTrack 評価の small と tiny の差は、事前学習・ファインチューンの差と先生は理解。59 は最近の手法（70前後）に届かないので、Mamba を SAM2MOT に組み込んで早めにベースラインを上げる。手法1と手法2を両方入れる案も出た（未実施）。Mamba を入れる理由として出した ID の取り違えの集計（SAM2MOT の出力）は、その手法に依存するので根拠として弱く、問題（長い遮蔽後の再出現）とアーキテクチャ（state を持ち越すだけ）もちぐはぐ、との指摘。代わりに、データセットの傾向（再出現までの長さ、映り続ける長さ、ID ごとの on/off）を DanceTrack・MOTChallenge・SportsMOT で分析し、同じ問題意識の先行研究を調べる。Mamba を他のモデルと入れ替えて比べるのではなく、Mamba の入れ込み方（sliding window／state carry、窓の大きさ、閾値など）のアブレーションでデザインチョイスを示す（窓の大きさの探索は原稿に入れる）。候補マスクに正解が入っていない割合の分析も行う（手法2の動機）。位置合わせは、学習ベースの方がうまくいかなければなくてもよく、学習なしで一旦通す。推論時だけ入れる確認ではなく普通に学習させ、来週の ViEW までに結果を出す。ViEW の動画に手法2を追加する。今後の実験の基準は small のまま（MTG では明示的に話していない。12/1 にユーザーが確定）。

**11/26〜11/27：手法2を Hiera-tiny で学習し直して DanceTrack で評価**（[spec](specs/2026-11-26-method2-tiny-retrain-spec.md)、11/26 承認。ポスターの表（すべて tiny・追加学習なし）と並べるため）：公式の SAM2.1 Hiera-tiny を固定して A-b を MOSE で学習し（142 の PRO 4500、22 epoch、checkpoint_22）、DanceTrack val 25系列で同じ tiny の SAM2（Mamba なし）と比べた。HOTA 53.51 → 53.26、IDF1 61.15 → 60.98、IDSW 1580 → 1510。系列ごとの差の平均は HOTA −0.28 [−2.44, +1.81]（13/25系列で上）で、どの指標も区間は0を含む。単一 seed。small（F0 の上）での +2.01 [+0.18, +3.81] と違い、tiny では効きが見えない（SAM2 の大きさと MOSE での追加学習の有無が同時に違うので、原因は分けられない）。MOSE の val-25 では tiny も 0.700 → 0.714 と上がっていた。T-0 はポスターの 51.27 より 2.24 高い（ポスターの SAM2 の出力は4月のコードの初期値で SAMURAI の候補の選び直しが入っていた可能性が高い。1系列で確認）。今後の実験は small を基準にする方針（11/26 のチャットで決め、12/1 にユーザーが確定。11/27 MTG では明示的に話していない）（[実験ログ](experiments/2026-11-26-method2-tiny-retrain.md)）。

**11/25〜11/26：手法2のDanceTrackでの予備評価**（[spec](specs/2026-11-25-method2-dancetrack-prelim-eval-spec.md)、11/25 承認。ViEWポスターに載せられるかを見るため）：MOSE で学習した A-b（checkpoint_22）を DanceTrack val 25系列にそのまま当て、同じ SAM2（Hiera-small、MOSE で追加学習した F0、Mambaなし）と比べた。HOTA 57.51 → 59.81、IDF1 66.48 → 68.65、IDSW 1501 → 1303。系列ごとの差の平均は HOTA +2.01 [+0.18, +3.81]（17/25系列で上）、AssA は区間が0を含む。単一 seed。推論は ID ごとに Mamba の状態を持つよう直した（SAM2 repo worktree `2025_03_aburatani_sam2_dt`、ブランチ `feat/method2-dancetrack-eval`、未コミット）。23系列は RTX A4000、ID の多い2系列（22・25人、1人あたり状態 0.58 GB で 16 GB に載らない）は PRO 4500。ポスターの表（Hiera-tiny）とはモデルが違うので直接比べられない（[実験ログ](experiments/2026-11-25-method2-dancetrack-prelim-eval.md)）。

**11/21〜11/22：古い object pointer で再出現した人を選べるかの試験（完走・DanceTrack の判定は保留・暫定）**：本線の横で回す小さな試験（[spec](specs/2026-11-21-old-pointer-identity-probe-spec.md)、11/21 承認。結果で pointer を入力にする物体ごとの Mamba（案A）に進むかを決める。本線の手法2には影響しない）。単体確認（公式 SAM2 `2b90b9f` と差0で一致。ただし物体スコアが 0 付近の枠は作れず未照合）と、全72系列のキャッシュ作成（GT との不一致0）を完了。手順3の抜き取り検査は、Codex 判定者の利用上限で一度停止（11/21 夕、候補ごと 64〜65% 失敗）したが、回復後に再開し、全441件を Claude・Codex とも失敗0で完走した（11/22 3:24。判定の文面・画像・モデルは不変。上限時に待って再開する `judge.py` の変更は spec にない運用として記録）。DanceTrack の「隠れている」の3候補の当たり具合（保守）は A 0.0%、C 12.1%、A∩C 9.0% で、どれも採用の線 70% に届かず、spec どおり **DanceTrack の判定は保留**（判断に使う2つの数字は未算出。DanceTrack の top-1・val は意図的に計算していない）。MOT17（記述のみ、判定に使わない）は mid − first +0.0831 [0.032, 0.1154]、mid − pre −0.0166 [−0.0619, 0.0358]（n=301、7系列）。ユーザーの事後確認（候補名を伏せた60枚、`runs/2026-11-21-old-pointer-probe/user-check/`）が未実施なので **暫定**（結果を読む前に行う）。案Aへ進む／進まないはこの試験からは言えない。次の行動（判定基準・候補の見直し、保留時の扱いの相談、MTG で相談など）はユーザーが決める（[実験ログ](experiments/2026-11-21-old-pointer-identity-probe.md)）。

**11/20 MTG**（資料は使わず口頭。[議事録](meetings/2026-11-20-mtg.md)）：8フレームを超えてstateが持ち越されない件は、16フレームの学習（Mambaの逆伝播16、SAM2のメモリ8）の結果を見て判断する。先生からは、16である必要はなく10・12でもよい、論文では学習区間を手法の設定として書きアブレーションで示す程度、結果がクリティカルならその方向に舵を切るのもあり、とのコメント。Mambaのメモリ（学習区間）と動きの対応は別問題として扱い、動きの対応（物体の中のパッチ同士を対応づける学習ベースのヘッド）は待たずに実装して実験する。A-aを使う場合はSAM2とoptical flowの信頼度で切り替え、両方低い場合（遮蔽など）は今後の課題とする。ViEWのポスターは、時系列の情報を外側（マスクの段階、手法1）と内側（デコーダーの段階、手法2）に入れる2案として1つの図にまとめ、手法2は未実験と明記する（11/24朝に先生と相談、11/26）。位置合わせの基準案の判定（11/18）と前回の宿題への回答は、まだ報告していない。

**11/18〜11/19：位置合わせ付きの対応付けの段階0-方式と段階1**：spec（11/18 承認）の比較台（T1〜T5、C1・C2）と、基準案の SAM2 への実装まで進めた（[`experiments/2026-11-18-alignment-correspondence-stage0-method.md`](experiments/2026-11-18-alignment-correspondence-stage0-method.md)）。基準案は選択用の動画 S1 で 9×9・双線形補間に決めた（RAFT との差 1.24 マス、最小の 15×15 と区別できない）。関門の判定用の S2 では (a)・(c)・(d) は通ったが、(b)（動きが 0.62 マス未満の層で identity を下回れない）と (e)（全マスの IoU が A-b 0.737 に対して 0.666）で落ちたため、spec どおり基準案での Mamba の学習はせず、比較の基準として残す。どの k でも (b)・(e) を同時には満たさない。1マス未満の動きを続ける試験では、真の移動なら端数の持ち越しで位置も広がりも保てるが、推定した移動では大きく遅れる（原因は未確認）。C1（学習済み A-b のまま推論時だけ W を差し替え、tuning 125動画）は、A-b 78.53、identity 77.97、RAFT 77.99、DIS 78.04、基準案 9×9 78.21（J&F %）で、RAFT・DIS − A-b の区間は 0 をまたぐ → 「学習済みの Mamba には、並びの改善はそのままは効かない」と読む。段階1の実装（`latent_correspondence.py`・`temporal_adapters.py`・`short_clip_trainer.py` への追加と `check_blockshift.py`、未コミット）は単体確認 (1)〜(6) すべて合格（既存の c4 は 141 で確認）。次は MTG で報告し、段階2の設計値を spec の改訂で固定する。

**11/16〜11/17：位置合わせ付きの対応付けの設計**：11/13 MTG の宿題（位置合わせ付きの対応付け）を brainstorm で詰め、spec [`specs/2026-11-17-alignment-correspondence-adapter-spec.md`](specs/2026-11-17-alignment-correspondence-adapter-spec.md) を作成した（`draft`。承認前のレビュー中。実装は未着手）。平行移動のみの案は「局所ブロックごとの平行移動」にして比較の基準とし、本命は基準案の移動を直す学習ベースの対応付けにする（データセットをまたいで使えることを重視）。対応付けは「基準の移動＋直し」の2段に分け、出力は今と同じ重み W のまま。事前確認（MOSE、RAFT を参照）では、物体ごとに1つの平行移動から1マスより離れるマスは 14%（速い層 28%）で、最良の平行移動でもマスクの IoU は 0.73（A-b 0.76）だった（[`experiments/2026-11-16-translation-only-precheck.md`](experiments/2026-11-16-translation-only-precheck.md)）。動きの内訳の診断（MOSE 125動画・DanceTrack train 40系列、手法の評価ではない）では、DanceTrack は1フレームの動きが小さく（中央値 0.14 マス、MOSE 0.74 マス。0.5 マス未満の組が 86%）、1つの平行移動で合うマスは DanceTrack 95%・MOSE 76%、対応する元が分からないマスは 6%・21% だった。参照を DIS に替えると「合わない」が増えるので、部分ごとの動きの割合は幅でしか言えない（[`experiments/2026-11-16-dataset-motion-diagnosis.md`](experiments/2026-11-16-dataset-motion-diagnosis.md)）。spec の分岐は Q1〜Q3 とも「満たす」（Q1 はきわどい：DanceTrack の動きの大きい層で 12.3%、区間の下限 9.5%、88行）。DanceTrack に対応付けを当てる計測は、MTG で位置づけを確認するまで実行しない。SportsMOT は手元になく、入手できたら同じ診断を追加する。

**11/13 MTGでの方針**：A-bの対応（cos類似度）は、t−1のマスクを運んだIoUがRAFTより高く物体の外形は保つが、物体の内側の並びが崩れる（隣と1マス以上ずれる辺 A-b 33%・RAFT 4%）と報告した。先生から、可視化の正しさ（矢印の色の閾値、運んだマスクの図で対応先が数えられていない箇所・t−1の始点が表示から漏れている可能性）を確認していないこと、optical flowはデフォルト設定だと探索範囲が狭く大きな動きに追従しないのは当然で「できないものを持ってきてできないと言っている」ことを指摘され、どちらも見直す。前回の「メモリの制約」は、全マスを1つの状態ベクトルにするとメモリに載らないという意味で、今の主流はマスをシリアルに読むVision Mamba型。今のV3（マスごとの並列）とどちらにするかは、Mambaを入れる場所ごとに選ぶデザインチョイスとして検討する（画面全体はラスタースキャン、物体領域は並列などに分けてもよい）。次は位置合わせ付き（平行移動のみ、隣との位置関係を保つ）の対応付けから実装し、アダプターとして差し替えられる形にする。ViEWの原稿・ポスターには手法2もできたところまで入れる（2手法を半分ずつ、図は半分程度に）。詳細は [`meetings/2026-11-13-mtg.md`](meetings/2026-11-13-mtg.md)。

**11/6 MTGでの方針**：①-b（凍結した画像特徴のcos類似度で前フレームのstateを運ぶ）は、A'に対して依存 +0.56・寄与R +0.58・性能 +0.64 とそろって正だが、区間の下限はわずかに0を下回る（単一seed）。先生の指摘で、DanceTrackでの評価やseedの追加より先に①-bを突き詰める。類似度が一番高い位置に運ぶ方式は、ちょっとしたノイズで隣のマスがまったく違うところに行く（形が崩れる）ので、上下左右の制約などを入れる。対応付けのアルゴリズムを差し替えられる形にして高度な手法を試す（1対1のハンガリアンマッチングは多対1があるので向かない見込み）。①-a（optical flow）は「中でやるか外でやるかの違い」なので、まずflowを計算して計算量を確かめる（①-bが主体）。②・②'は当初の計画外で、固定位置の畳み込みで混ぜるだけでは研究として面白くないという評価（実装のカーネルは学習しているが、MTGでは固定カーネルとして伝わった）。説明では、7×7は49マスなど画像処理の共通の用語を使い、メモリの制約でマスごとに処理していることを最初に言う。英論文紹介は4本（MambaOut → TV3S → TS-Mamba → Memory as Dynamics）。修論は構成まで、本文はこれから。詳細は [`meetings/2026-11-06-mtg.md`](meetings/2026-11-06-mtg.md)。

**11/5 空間方向の混合（②・②'）とD2の結果**：V3の64段に、②（書き込み・読み出しのdepthwise 7×7 conv）と②'（stateを毎フレーム7×7で混ぜる）を入れ、Aと同じ設定（RTX PRO 4500、22 epoch）で学習した。stateの寄与の増加 I = (持ち越し−reset1) − (Aの同じ差) は、②が +0.01 [−1.00, +1.08]、②'が +0.07 [−0.45, +0.62] で、速さのどの層でも区間は0を含む。②'は制約なしだと300更新で発散し、L1正規化（‖K‖₁=1）で安定させたが、性能はAより低い傾向（−0.86 [−1.87, −0.04]）。SAM2のmemoryを直近1枚に絞っても、Aのstateの寄与は確認できなかった（+0.75 [−0.14, +1.91]）。空間方向の局所的な混合ではstateは使われるようにならず、潜在空間の相関で明示的にstateを運ぶ①-bに進む。詳細は [`experiments/2026-11-04-temporal-mamba-spatial-mixing.md`](experiments/2026-11-04-temporal-mamba-spatial-mixing.md)。

**10/30 MTGでの方針**：SAM2公式の学習コードで8フレームの短い区間の学習に切り替え、22 epochを約12時間で回せるようになった。MOSE val（125動画・313対象）では、F0から始めたA（V3だけ）がF0比 +1.51、P0から始めたD・EがP0比 +3.0〜3.5 で、どれも上がった。一方、Mambaの有無の差（A−B・C−B・E−D）と推論時のstateのresetの差は、すべて95%区間で0を含む。初期値を変えても、今のV3は時間方向の記憶をほぼ使っていない。先生の指摘で、開発の段階では10 epoch程度で打ち切って設計を回し、設定が決まったら30〜100 epoch回して数字を出す。当面は「Mambaだけ」を学習し、SAM2本体は固定する（研究上のメリット、例えばゼロショット性能の維持も整理する。デコーダはcross-attentionを避けて、後で細かく判断する）。次は学習設定の調整ではなくアーキテクチャの追加開発に進む。挿入位置は今のまま、空間方向（物体の動きに合わせたフレーム間の対応）の入れ込み方を考える。潜在空間での対応の先行研究と、画像空間のフロー・トラッキングを潜在空間にマッピングする案（杉本さんの取り組み）を調べる。ViEW原稿はレイジ先生に送付してクローズ。修論は構成方針OKで、手法1（動き予測）・手法2（特徴表現）のセクションに分け、数式（日本語併記）と手法ごとの図を加える。資料はAIにまとめさせた内容を自分で把握し、条件の定義を明確にする（先生の指摘）。詳細は [`meetings/2026-10-30-mtg.md`](meetings/2026-10-30-mtg.md)。

**10/23 MTGでの方針**：temporal MambaはV3（FPN的な統合）を実装し、V1・V3をSAM2本体固定でMOSEの1周（2,789更新）学習した。V1の学習中のval J&FはF0から−0.4〜+1.2ポイントで上下し、伸びる傾向はない（V3は学習途中まで同様）。V3は学習可能な部品が空間方向を混ぜない作りで、1周に十数時間かかることも課題として報告した。先生の指摘で、学習は軌跡全体を流す方式をやめ、まず8フレーム程度の短い区間で速く回し、うまくいけば16フレーム以上に延ばす（SAM2の段階的な学習にならう）。まずまともに学習できることを優先し、空間方向とSAM2MOTへの組み込みはその後。研究の手順と論文の提案の手順は混同せず、論文ではSAM2・SAMURAI・SAM2MOTのすべてにMambaを入れ、空間・時間の両方を提案する形で書く。修論は全部組み込んだ提案を2月までに。1週間で学習方法を見直して数値を報告する。SAM2MOT再現はtest HOTA約71（論文75.5、差は論文の系列別の検出閾値などの調整によると考える）を到達点として載せる。SAM3はプロンプト指定だけでトラッキングまで完結できるので、比較対象に加える。ViEW原稿は、動き予測にMambaを入れた手法を本体とし、内部状態の時系列情報の活用は今後の展望として書く。前書き（IDを維持しないと何が問題か、MOT/SOT）、SAM2と物体追跡のつながり、カルマンフィルタの記述（単純なカルマンフィルタの場合に限定）、Mambaの説明（図なし・数式）、結論を直し、10/26ごろSlackで確認してもらう。詳細は [`meetings/2026-10-23-mtg.md`](meetings/2026-10-23-mtg.md)。

**10/19 SAM2MOT再現 testをo365tococoで更新・残る差の切り分け**：o365tococoの検出でtest S1〜S4を作り直してCodaBenchに提出し、S4 HOTA 70.79 / MOTA 80.04 / IDF1 78.53（論文75.5 / 89.2 / 83.4、3x_cocoでは70.64）となった。S1は論文とほぼ一致（HOTA +0.8）し、論文との差はAddの寄与不足（HOTA −2.5）、CoI（−1.5）、Q-R（−1.6）に分かれる。CodaBenchの採点ログとvalの診断から、MOTAの差はFPの多さで生じ、CoIの後に残る主因はbox の位置ずれ（人が重なる場面でマスクが見えている部分しか覆わず、boxがGTより小さくなる）と分かった。公式コードは未公開のままで、第三者の再実装（SAM2-Animal-Tracking）を同じ検出でvalに回すとHOTA 69.10（本再現S4 69.29）と同水準で、重複のFPは減るが位置ずれは同じだけ残った。SAM2MOTの深追いを区切るかは次回相談。詳細は [`experiments/2026-10-09-sam2mot-test-runs.md`](experiments/2026-10-09-sam2mot-test-runs.md)、[`experiments/2026-10-15-sam2mot-add-fp-diagnosis.md`](experiments/2026-10-15-sam2mot-add-fp-diagnosis.md)、[`experiments/2026-10-18-sam2mot-ref-sam2-animal-tracking-val.md`](experiments/2026-10-18-sam2mot-ref-sam2-animal-tracking-val.md)。

**10/15 SAM2MOT再現の検出器を変更**：判断ルール「ノイズの範囲の差なら、論文や公式の設定に近い方を選ぶ。同じくらいなら、変更の少ない方を選ぶ」を採用し、検出器 checkpoint を3x_cocoから公式README記載のo365tococoに変更した（val S4の差はHOTA +0.05で、同設定・別GPUの差0.15より小さい）。valの主な値はS4 HOTA 69.29。testはo365tococoの検出の作り直し（約14.5時間）とS1〜S4の再実行が必要で、未実施。CoIのStage 2を除外に使わない案（val 25系列）は、AssA +1.4〜1.7とDetA・MOTAの低下が相殺してHOTAが動かず（GPU 0で−0.02、GPU 1で+0.15）、現行のStage 2を維持。詳細は [`experiments/2026-10-13-sam2mot-o365tococo-val.md`](experiments/2026-10-13-sam2mot-o365tococo-val.md)、[`experiments/2026-10-14-sam2mot-coi-stage2-skip.md`](experiments/2026-10-14-sam2mot-coi-stage2-skip.md)。

**10/14 MTGでの方針**：中間発表スライドを詳しくレビューしてもらい、再修正してもう一度見てもらうことになった。主な修正は、MOT/SOT・bounding box/マスクの用語説明を1枚にまとめる、TBDは「フレームごとの独立検出と対応付け」・TBAは「前フレームの情報を使う逐次処理」が分かる図にする、研究の目的を1枚にまとめて既存手法と提案手法を上下でパラレルに書く、比較表をチェック形式の列（MOT・SOT・指定の要否など）にする、SAMURAIの図のカルマンフィルタ部分だけをMambaに置き換えて提案手法を示し、動き予測の詳細スライドは削る、問題点のスライドにSAM2を含む全体像の図を持ってきてSAM2の中身をいじる理由につなげる、の6点。temporal MambaはV3（FPN的な統合）から始め、難しければV2・V4などに移る方針で了承され、来週までにある程度形にする。ViEWの2ページ原稿に返ってきたコメントは、優先度を付けてできる範囲で対応し、8ページ程度の原稿を書くときに反映する（コメント対応のための追加実験は多くは回さない）。SAM2MOT（10/14のCoI診断ステップ3では、判定できた誤除外は主因と言えなかった）とタイトルの統一は、MTGで扱えず未相談。詳細は [`meetings/2026-10-14-mtg.md`](meetings/2026-10-14-mtg.md)。

**10/9 MTGでの方針**：temporal MambaはMOSE追加学習でadapterが実質未学習だったことを踏まえ、探索フェーズとする。LR設定（adapter用LRの分離・減衰）を直したうえで、FPNのような階層的統合など複数の統合方法を並行して試す。SAM2MOTはDanceTrack testでS4 HOTA 70.6（論文75.5）。testは確認用に限り、検出器checkpointの公式版への差し替えとCoIの寄与不足（AssA低下）の見直しでvalを先に引き上げる。中間発表スライドは「MOTタスク → SAM2系の動機 → 動き予測がない問題 → 学習ベース動き予測＋MOT対応という目的 → Mamba」の流れに組み直し、定性評価は3手法×4パターンで成功例・失敗例の両方を示す。ViEW原稿の提出締切は10/30。詳細は [`meetings/2026-10-09-mtg.md`](meetings/2026-10-09-mtg.md)。

**10/9 MOSE結果の事後診断**：F1 checkpointのadapter alphaは学習全体で約2e-4以下にとどまり、出力層の重みもstep 500〜2789でほぼ不変だった。adapterにSAM2微調整用のLR 5e-6を使ったため、cosineで2,789 step学習してもalphaは最大約0.007しか動けない設計だった。F1は実質F0とほぼ同じモデルで、10/8の「主仮説を支持しない」はMamba効果を有効に検証できていないと解釈し直す。F0のtuning J&Fも最終stepまで単調増加（0.753→0.770）で、学習量（公式MOSE configの画像フレーム数で約1/4）が不足している。再学習ではadapter LR・alpha初期化・学習量を見直す。lockbox 200系列は使用済みのため、同じ200系列での再評価は探索的扱いになる。学習コードはSAM2 repo `dev`（tag `mose-fulltrack-lockbox-20261008`）にcommitし、成果物はSAM2 repoの`runs/mose_temporal_mamba_20260930/`へ移した。詳細は [`experiments/2026-09-30-mose-temporal-mamba-finetuning.md`](experiments/2026-09-30-mose-temporal-mamba-finetuning.md)。

**10/8 MOSE実装・評価完了**：承認済みspecに基づきF0/F1を各2,789 step学習し、tuningでF0 step 2789、F1 step 2000を選択。200動画・570対象・36,260評価frameでP0/F0/F1/F1-resetを評価し、各条件のprediction PNG・frame coverage・凍結hash・集計値を独立監査して異常なし。動画平均J&FはP0=0.70084、F0=0.73920、F1=0.74202、F1-reset=0.74265。主比較F1−F0は+0.00282、video-level paired bootstrap 95% CI=[−0.00669,+0.01157]で0を含み、specの基準では主仮説を支持しない。F1−F1-resetは−0.00063 [−0.00156,+0.00004]で、state carryの改善は確認できなかった。系列長別比較もすべて95% CIが0を含む。単一seedの結果として記録し、seedを越えた再現性は主張しない。F0−P0は+0.03837 [0.02159,0.05731]。詳細な比較・監査結果は [`experiments/2026-09-30-mose-temporal-mamba-finetuning.md`](experiments/2026-09-30-mose-temporal-mamba-finetuning.md)。

**7/2 MTG後の状況**：state carry型Mambaは100エポックで収束しかけているが、LRスケジューラがほぼ固定になっており過学習の可能性が高い。TrackSSMは入力形式の違いが発覚し実験設定の見直しが必要。public validationの設計（5エポックごとのHOTA評価）が次の実装課題。

**7/9 MTG後の状況**：`val loss` と tracking 指標ベースの validation を学習導線へ組み込む実装自体は成立した。次の課題は、TrackEval 側の関数化が単体で正しいかを切り分けること、tracking validation の命名整理、そして計算時間増加の原因を profiler で特定すること。MIRU ポスターは「SAM2 / SAMURAI の改善」を主題に据え、定量表に加えてオクルージョン時の定性的可視化も準備する。

**7/15時点**：TrackEvalのCLI/API parityを1および3 sequenceで確認し、Mamba側ではtracker推論 subprocessを維持したままTrackEval評価を直接関数呼び出しへ置換した。既存25 sequence tracker出力でCLIとadapterのsummaryが一致した。計測コードを追加し、MambaStatefulの1epoch smokeと3sequence単独計測を実施した。tracker推論は316.973秒、TrackEvalは3.490秒で、今回の条件ではtracker推論が主要コストだった。候補周期の1epoch smokeも通過したが、100epoch本学習とfull valは未実施。

**7/16 MTG後**：state carryのepoch間MOT Metrics不変について、TrackEvalの計算導線ではなくtracker推論側を切り分ける方針を決定した。小規模データへの過学習と同一データでのtracker推論を先に行い、学習・推論・評価を分離して確認する。state carryの学習では、sliding window型と異なり状態を時系列に引き継ぎながら各時刻の損失を扱う必要があるため、RNN/LSTMのteacher forcing・free runningを含む標準的な方法を調査する。MIRUポスターはSAM2/SAMURAIの改善を主軸に、課題・従来法・提案法の簡略図と大きな文字で再構成する。

**7/21 調査完了**：teacher forcing/free-runningの横断調査をBatch 4まで完了した。最優先の改善候補は、予測bboxをhard IoU matchingの主位置から外すassociation分離（P1）である。その後、confidence/match qualityによるcache freeze・reset（P2）、入力分布混合（P3）、明示的stateful unroll + TBPTT（P4）を独立に比較する。実装は未開始であり、P1だけを対象にした承認待ちとする。

**7/21 P0.5完了**：既存のDanceTrack val 25系列出力を同一TrackEval条件で比較した。HOTAはMambaTrack 33.837、TrackSSM 32.783、MambaStateful 47.293。MambaStatefulが高かったが、checkpoint provenance、入力形式、モデル構造、prediction-primary associationが未分離のため、学習方式の優位性とは解釈しない。次はP1を診断用baselineとして個別に検証する。

**10/6 MOSE学習再開**：F0は最後の復旧checkpoint `step 1400` から再開し、step 2001/2789まで進行。ログ1〜2001は連番・固定sample orderに一致し、lossはfinite。step 1500/2000 tuning候補とstep 1600/1700/1800/1900 recovery checkpointを保存。step 2000 checkpoint SHA-256は`f9c8d9e7…bf580111b`。旧step 1401〜1456は再計算済み。最長500-frame軌跡もfiniteで完走し、高loss系列のannotation確認を実験ログに記録。GPU1の別検出ジョブ終了後に残る候補評価を行う。詳細は [`experiments/2026-09-30-mose-temporal-mamba-finetuning.md`](experiments/2026-09-30-mose-temporal-mamba-finetuning.md)。

**10/7 MOSE学習再開**：F0は復旧checkpoint `step 2500`から再開し、step 2566/2789。step/sample order/lossを再監査し、不一致なし。F0 step 2500 tuning評価は97/313対象でGPU1にて進行中。ターン中断対策としてF0 recovery guardと後続pipelineをtmux detached sessionへ移行した。詳細は [`experiments/2026-09-30-mose-temporal-mamba-finetuning.md`](experiments/2026-09-30-mose-temporal-mamba-finetuning.md)。

**7/23 P1 25系列確認完了**：同一epoch100 checkpoint・detector入力・config・scale・lifecycle・state/cache更新・TrackEval条件で、prediction-primary A1とlast accepted observation A2をDanceTrack val 25系列で比較した。A1はHOTA 47.233、A2はHOTA 47.910、AssA 30.843、IDF1 47.315、IDSW 2386となり、A2はA1に対してHOTA +0.677、AssA +0.936、IDF1 +1.429、IDSW -192を示した。効果は3系列より小さく系列依存もあるが、P1仮説を25系列aggregateでも支持する。P2 cache更新制御のspec化へ進む。

**7/23 P2完了**：P1 A2を固定し、B0 self-update、B1 missing freeze、B2 trusted detector match gate、B3 prolonged-untrusted resetを3系列・25系列で診断した。25系列ではB0 HOTA 47.910に対しB1 48.035で、state非有限イベントは4,515から115へ減少した。一方、B2はHOTA 46.962、B3は46.855で、AssA/IDF1が低下しIDSWが増加した。missing freezeはcontamination抑制の根拠を与えたが、単純なquality gate/resetは採用せず、P3/P4へ自動移行しない。

**7/23 SAM2最小統合完了**：元repoのepoch100 `MambaStateful`をSAM2/SAMURAIへ移植し、DanceTrack val 25系列を推論・評価した。HOTA 55.520、AssA 62.482、IDF1 64.154、IDSW 1,535で、全candidate debug行でcheckpointロード済み、fallbackなしを確認した。これはepoch100固定の統合確認値であり、SAM2上の改善量やbest-HOTA checkpointの結果ではない。

**7/27 checkpoint比較完了**：元repoの`best_tracking_hota.pth`（metadata上epoch20）を同じSAM2条件で評価したところ、HOTA 54.606、AssA 61.691、IDF1 62.813、IDSW 1,525となった。epoch100よりHOTAは0.914低く、元repoのbest-HOTA checkpointがSAM2上でも最良とは限らないことを確認した。

**7/30 MTG後**：SAM2統合ではepoch100を暫定基準として扱い、元repoのbest-HOTA checkpointをSAM2上の最良とは断定しない方針を確認した。`kf_score_weight`の細かな探索は優先せず、MambaTrackの論文水準再現とstate carry型のrecurrent学習・TBPTTを含む学習方法の見直しへ進む。MIRUでは30 FPS動画と追跡結果可視化アプリを使い、定性候補はViewerで人手確認してから採用する。

**8/28 MTG後**：MIRUで受けた意見を踏まえ、state carry型Mambaの学習方法の見直しを最優先し、SAM2デコーダーへのMamba統合を10月中旬頃までの実装目標とした。Mamba・LSTM・Transformerは同程度GFLOPSと速度を揃えて比較する。hidden state contaminationは、まずID switchを人工的に挿入した出力軌跡のシミュレーションで定義・可視化し、SAM2MOTは再現ではなく途中検出による独自補正の着想として扱う。Viewの2ページ原稿作成とtestデータ評価も進める。

**9/18 MTG後**：unroll/TBPTTのtracker性能差は明確な単調傾向がなく、細かな探索はいったん深追いしない。YOLO＋MambaとSAM2＋Mambaの比較条件を整理し、sequence別の失敗分析、0-padding・state伝播・detach境界の実装確認、SAM2デコーダーへのMamba埋め込み調査を優先する。

研究の問い：

> MOTにおいて，state carry型Mambaのhidden stateをtrackごとに持続的に保持することは有効か？不安定な場合，その原因はhidden state contaminationなのか？それをどう検出・抑制すればよいか？

詳細は [`specs/2026-07-07-state-carry-research-direction.md`](specs/2026-07-07-state-carry-research-direction.md) を参照。

**9/2 P4a closeout / P4b初回比較完了**：P4aにL0互換train logging、train/val splitを分離したGT-only validation、horizon 1/4/8/16/32のfree rollout、checkpoint SHA256 manifestを追加した。実データepoch5でvalidation loss 0.048975、state finite rate 1.0、全rollout horizonの発散率0を確認した。P2-B1固定条件のDanceTrack val 25系列ではL0 epoch5 HOTA 53.971、P4a epoch5 HOTA 53.240で、P4aはHOTA -0.731、AssA -0.659、IDF1 -0.800、IDSW +2となった。epoch100本学習の結果とは分けて扱う。

**9/4 MTG後**：stateful unroll + TBPTTの学習コード実装と学習実行を確認した。mean lossとvalidation lossは低下している一方、内部stateログ終盤のスパイク、`detach`・state carry・resetの実際のタイミング、Mamba側とSAM2統合側の性能差は未整理である。まずコード・設定・ログ・sequence別結果を突き合わせて挙動と原因を検証し、その後にdecoder統合へ進む。

**9/1 P4a実装着手**：承認済みspecに従い、L0固定windowの明示entrypoint（`train_mamba_window.py`）を残したまま、GT-only stateful unroll dataset、微分可能state forward、TBPTT学習entrypoint、設定、smoke runnerをMamba_Trackersへ追加した。構文・dataset生成・CPU stubでのstate parity/backwardに加え、実Mamba・CUDA上のP4a/L0 smoke、checkpoint再load、legacy/stateful parityを確認済み。

**9/8 SAM2MOT-lite棚卸し完了**：停止中のSAM2MOT-lite実装リポジトリをresearch-workspace管理下へ入れ、実装実態・出力カバレッジ・残作業を確定した。M0〜M8は実装済み（M6は`enable_object_removal`が全`.py`から未参照でフラグ不通、M8は既定無効）、M9 TrackEval接続は未着手。最重要の発見は、既存のDanceTrack出力が`run_dancetrack.py:116`でGTの`gt/gt.txt`を検出入力に使うオラクル条件であり、detector入力の既存ベースラインと比較不可能な点である。val 15/25系列のみ出力があり、存在する15系列は全て完走しているが、欠損10系列の失敗原因はログ未保存のため不明。SAM2本体は未改変で、動的オブジェクト追加は非公開`inference_state`への依存が強く、SAM2デコーダー統合・SAM3移行時には再利用できない。

**9/18 shuffle条件評価完了**：`shuffle=True`で学習したP4a epoch100 checkpointをSAM2/SAMURAIへ統合し、DanceTrack val 25系列をTrackEvalで評価した。HOTA 53.944、AssA 60.701、IDF1 62.172、IDSW 1,551で、非shuffle P4a統合結果（HOTA 54.391）を下回った。単一seed・epoch100固定のため、shuffleの有効性は未確定とし、次はunroll/TBPTT長・batchサイズ・Mamba内部次元の探索で確認する。


**9/11 MTG後**：P4aの用語とstate carry/TBPTTの実挙動を整理した。loss振動は`shuffle=False`で固定されたchunk順序の影響を強く支持するため、shuffle条件のSAM2評価とハイパラ探索へ進む。padding・maskingと正規化bbox lossのpixel換算も確認する。View原稿は状態保持型MambaによるSAM2ベース物体追跡を軸に整理し、デコーダー統合は物体数変化・マスク特徴量対応・SAM2/SAMURAI/MOTの運用差を図示してから検討する。

**9/27 SAM2MOT再現 S0〜S2完了**：承認済みspecに従い、Co-DINO-L検出（val 25系列、track カバレッジ 272/273）、S1 baseline、S2 Object Addition をDanceTrack val 25系列で推論・TrackEval評価した。S1 HOTA 59.21 / MOTA 46.64 / IDF1 64.41 / IDSW 425 に対し、S2は HOTA 64.32 / MOTA 59.77 / IDF1 71.13 / IDSW 1,162（ΔHOTA +5.11、論文testのAdd寄与は+5.0）。FNが71,380減りDetAが+14.38上がった一方、AssAは−6.39、IDSWは+737となった。CoI・Q-Rは未着手で、spec の順序基準の判定はS3・S4待ち。9/25 MTGと9/27の優先順位整理により、SAM2MOT再現は期限付きの補助線、temporal Mamba統合が主線。

**9/28 SAM2MOT再現 S3完了**：Cross-object Interaction（mask IoU>0.8の衝突検出、logit差・分散による誤追跡同定、誤追跡トラックの現フレームのメモリ除外、A7低信頼フィルタ）を実装し、val 25系列で評価した。S2→S3で HOTA 64.32→67.13（+2.81）、MOTA +17.10（論文test +17.7）、IDF1 +1.60、IDSW −264。一方でAssAは−3.21、DetAは+9.19で、spec の機構署名（AssA増・DetAほぼ不変）と順序基準（CoI寄与 > Add寄与）は不成立。MOTA改善の約97%はFP減少由来で、IDSWが小さい以上、論文のΔMOTA +17.7自体がDetA不変と両立しにくいことも分かった。S4前に、A7分離run・spec機構署名の見直し・test提出のどれを行うか決める。

**9/30 S3のA7切り分け**：A7（低信頼エントリのメモリ除外）を切り、A6（CoIによる誤追跡のメモリ除外）だけでval 25系列を評価した。HOTA 68.22、AssA 64.57、IDF1 75.42、MOTA 76.88、IDSW 839。S2比でHOTA +3.90、AssA −1.16、DetA +9.17、MOTA +17.10。AssA低下−3.21のうち−2.05とIDF1低下の大半はA7由来で、DetA・MOTAの変化はすべてA6由来だった。A6のみでも、AssA増とDetA不変の署名、およびCoI寄与 > Add寄与の順序は不成立。同日、A7の既定を無効に変更し、S4の前段はA6のみrunとした（S4実装後にA7の有効・無効を再確認する）。spec機構署名の見直しはS4前に判断する。詳細は [`experiments/2026-09-30-sam2mot-s3-a7-ablation.md`](experiments/2026-09-30-sam2mot-s3-a7-ablation.md)。

**10/3 SAM2MOT再現 S4完了**：Quality Reconstruction（pendingかつAddition段で高信頼検出とマッチしたトラックに、box promptをconditioning frameとして入れ直す）を実装し、val 25系列で評価した。S3（A6のみ）→S4で HOTA 68.22→61.85（−6.37）、AssA −10.15、IDF1 −10.35、IDSW +710 と、論文の+1.7とは逆に悪化した。全段の判定では、Addは再現、CoIはMOTAのみ再現、Q-Rは逆効果で、論文Table 3の寄与構造は未再現。Q-Rのマッチ基準がIoU>0で隣の人物のboxでkeyframeを上書きしている可能性が高く（0065で衝突0→1,068、HOTA 91→49）、マッチ閾値・発動間隔・A5操作の切り分けを判断する。詳細は [`experiments/2026-10-03-sam2mot-s4-qr-results.md`](experiments/2026-10-03-sam2mot-s4-qr-results.md)。

**9/30 MOSE temporal Mamba追加学習開始**：承認済みspecに従い、SAM2専用worktreeで学習・streaming評価entrypoint、F0/F1 100軌跡pilot、更新済み評価器smokeを完了。fit 1,121動画/2,789軌跡、tuning 125動画/313軌跡、lockbox 200動画/570軌跡を固定。短・中央値・最長500-frameでTBPTT=8のfiniteを確認し、TBPTT=16はOOMで不採用。pilot checkpointの全tuningではF0 J&F=0.734545、F1=0.734542（Δ=−0.000003）。全fitを1 pass（2,789 updates）する条件を固定。10/3にF0学習をstep 800の復旧checkpointから再開し、step 1,456/2,789まで進行。step 900・1,000・1,100・1,200・1,300・1,400 checkpointを保存し、step 1〜1,456 lossは全てfinite（最大419.36、step 1,039）。F0 step 500/1,000 tuningは完了し、J&F=0.75319/0.75406。metadata対象数・除外数とprompt tensorを保存する評価器、全6候補を必須とするtuning checkpoint選択器、code/checkpoint/index hashで固定するone-time lockbox gateを実装・smoke確認した。F0 prompt tensor exporterは異なるweight checkpoint間で座標が一致することを2軌跡で確認した。F1 adapter decay groupをspecどおり限定し、augmentationの公式configとの差は明記した。実験ログは [`experiments/2026-09-30-mose-temporal-mamba-finetuning.md`](experiments/2026-09-30-mose-temporal-mamba-finetuning.md)。

**9/30 MTGでの設計整理**：temporal Mambaの現行global average pooling・1 token・空間broadcast構成は最小接続確認用とし、最終設計は未決定。空間情報を保つ特徴表現、次元削減の必要性、計算量・メモリ、設計根拠を調査する。SAM2MOTはHOTA 70以上の手法と学習・評価条件を照合する。中間発表・研究室見学の資料準備も進めるが、日程は確認中。議事録は [`meetings/2026-09-30-mtg.md`](meetings/2026-09-30-mtg.md)。

## マイルストーン

### フェーズ1：MIRU / ポスター
- [x] SAM2 / SAMURAIのMOT適用時の問題を把握する（4月完了）
- [x] Mamba tracking手法の調査・sliding window型 / state carry型の整理（5月末完了）
- [x] SAMURAI+Mambaの初期実験（HOTA: SAM2=0.46, SAMURAI=0.54, SAMURAI+Mamba=0.53）
- [x] state carry型Mambaの実装・100エポック学習（7/2時点で収束しかけ）
- [x] `val loss` と tracking 指標ベース validation の学習導線への実装・smoke test（7/9確認）
- [x] MambaTrack / TrackSSM / State carry型の公平な比較実験（P0.5 as-is比較、7/21完了）
- [x] prediction-primary associationとlast accepted observation associationの分離診断（P1、3系列、7/22完了）
- [x] missing freeze・trusted cache update・prolonged-untrusted resetの診断（P2、3系列・25系列、7/23完了）
- [x] 元MambaStatefulのSAM2最小統合と25系列TrackEval評価（epoch100、7/23完了）
- [x] MambaTrackを論文記載値に近い条件・性能まで再現し、検出入力とMOT評価を含めて比較可能性を確認する（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] 入力スケーリング（bbox vs bbox delta）の根拠整理（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] TrackEval 側の関数化導線を単体で検証し、統合時の問題を切り分ける
- [x] tracking validation の命名整理（`mot_metrics` への統一）と運用方針の明確化
- [x] **validation運用の安定化（過学習チェック用 + tracking 指標評価頻度の調整）**（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] **State carryのLRスケジューラ修正（warmup比率・decay形状の見直し）**（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] tracking validation の計算時間増加要因を profiler で特定する（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] state carryのepoch間MOT Metrics不変について、frame 6付近のNaN・matching失敗・track再生成を診断する（7/16確認）
- [x] state carryの小規模過学習と同一データでのtracker推論を確認する（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] state carry型のrecurrent学習を導入・検討し、TBPTTを含む学習設計を整理する（9/4完了：stateful unroll + TBPTTを実装。11/24整理）
- [x] stateful unroll + TBPTTの学習コードを実装する（9/4確認）
- [x] stateful unroll + TBPTTのdetach・state carry・resetの挙動と内部stateログを検証する（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため）
- [x] P4a loss振動を全batch loggingとshuffle対照で診断し、固定chunk順序の影響を確認する（9/11完了）
- [x] shuffle条件で学習したP4aをSAM2統合側で評価する（9/18完了、HOTA 53.944）
- [x] P4aのchunk/TBPTT長、batchサイズ、Mamba内部次元を探索する（見送り 11/24：9/18 MTGで探索を保留したため）
- [x] padding・maskingの挙動と正規化bbox lossのpixel換算を確認する（見送り 11/24：9/18 MTGでP4aの細かな探索を保留し、9/30 MTGでSAM2デコーダーのtemporal Mambaへ移行したため。pixel換算は9/18 MTGで確認済み（loss 0.07≒横9px・縦5px））
- [x] オクルージョンを含む定性的トラッキング可視化を用意する（10/18完了：中間発表で3手法×4パターンの定性比較動画を用意。11/24整理）
- [x] MIRU用の30 FPS動画・追跡結果可視化アプリ・定性候補を準備する（8月完了：MIRUで発表済み。11/24にユーザー確認）
- [x] SAM2デコーダーへのMamba統合を実装し、統合位置とトークン数の影響を確認する（10/08完了：MOSEでF0/F1を学習・評価。以降V1・V3・B・A-bを比較。11/24整理）
- [x] 承認済みMOSE specに基づくSAM2全体fine tuningとtemporal Mamba比較（F0/F1、tuning checkpoint選択、200系列lockbox評価）を完了する（2026-10-08。10/9にF1 adapterが実質未学習と判明し、Mamba効果は未検証）
- [ ] Mamba・LSTM・Transformerを同程度GFLOPS・速度条件で比較する
- [ ] state carryのID switch / hidden state contaminationを出力軌跡のシミュレーションで可視化する
- [ ] testデータで追跡性能を評価する
- [ ] SAM2MOTから着想を得た途中検出による補正機構を検討する
- [x] SAM2/SAMURAI/MOTの物体数変化とマスク特徴量対応を図示し、デコーダー／メモリへのMamba統合位置を比較する（見送り 11/24：デコーダーへの統合を実装済みで役目を終えたため（ユーザー確認））
- [x] SAM2MOTの検出器checkpointを公式版（Objects365→COCO、AP 64.1）に差し替え、valで比較する（10/13完了。val S4 ΔHOTA +0.05で当初は不採用、10/15に判断ルールにより採用に変更）
- [x] SAM2MOTでCoIの寄与が論文より小さい原因（AssA低下）を調べる（10/19完了。原因はCoIのStage 2の判定の誤りで、Stage 2を外すとAssAは上がるが重複が増えてHOTAは変わらない。o365tococoのtestではCoIのAssA低下は−0.11とほぼ消えたが、valでは−1.83残る）
- [x] temporal Mambaの統合方法の候補（FPN的な階層的統合など）を並行して試す（10/23完了：V3を実装し、V1・V3を学習。11/24整理）
- [x] 中間発表スライドを再構成する（ストーリー整理、手法比較表、3手法×4パターンの定性評価）（10/18発表）
- [x] ViEW原稿を提出する（締切 2026-10-30）（10/30 レイジ先生に送付、クローズ）
- [x] 10/14 MTGの指摘で中間発表スライドを再修正し、もう一度見てもらう（10/15にFB、10/18発表）
- [x] temporal MambaのV3（FPN的な統合）を試し、ある程度形にする（10/14 MTG、来週まで）（10/23完了：V3を実装し学習。11/24整理）
- [x] ViEWのコメントを優先度付けし、8ページ程度の原稿に反映する（完了：8ページ版の原稿を作成済み。11/24にユーザー確認）
- [x] temporal Mambaの学習を8フレーム程度の短い区間に切り替え、安定したら16フレーム以上に延ばす。1週間で数値を報告する（10/23 MTG）（10/30報告。8フレームでA〜Eを学習・評価。16フレーム以上への延長は10/30 MTGで見送り、アーキテクチャの開発へ）
- [x] 学習が安定した後、空間方向の統合（V3とV4を合わせる案など）を検討する（10/23 MTG）（11/24整理：10/30 MTGの空間方向の項目に引き継ぎ）
- [ ] SAM3をトラッキングの比較手法に加える（10/23 MTG）
- [x] ViEW原稿を10/23 MTGの指摘で直し、10/26ごろSlackで確認してもらう（10/28 FB、10/30 OK）
- [ ] 修論：SAM2・SAMURAI・SAM2MOTのすべてにMambaを入れた提案手法を2月までにまとめる
- [x] temporal Mambaに空間方向（フレーム間の対応）を入れる方法を考える。挿入位置は今のまま、潜在空間での対応の先行研究と、画像空間のフローを潜在空間にマッピングする案を調べる（10/30 MTG）（11/06完了：①-bを主軸に決定（11/06 MTG）。11/24整理）
- [ ] 開発用の学習を「Mambaだけ・10 epoch程度」にし、設定が決まったら30〜100 epochで数字を出す（10/30 MTG）
- [ ] 修論を手法1（動き予測）・手法2（特徴表現）のセクション構成にし、数式（日本語併記）と手法ごとの図を加える（10/30 MTG）
- [x] ①-bの対応付けを、ノイズで形が崩れないように改善する（空間的な制約など）。対応付けのアルゴリズムを差し替えられる形にする（11/6 MTG）（11/19完了：位置合わせ付きの対応付けとして段階0・1を実施。続きは11/20 MTGの学習ベースのヘッド。11/24整理）
- [x] optical flowを計算してみて、計算量を確かめる（①-a、11/6 MTG）→ [`experiments/2026-11-11-optical-flow-cost.md`](experiments/2026-11-11-optical-flow-cost.md)
- [x] 英論文紹介の4本（MambaOut、TV3S、TS-Mamba、Memory as Dynamics）を読む（11/6 MTG）（11/13までにスライド作成）
- [x] A-bの可視化を見直す（矢印の色の閾値、運んだマスクの図の数え方・表示範囲）（11/13 MTG）（11/13完了。11/24整理）
- [x] optical flowのパラメータ（探索範囲など）を理解して設定し直し、大きな動きに追従できるか確かめる（11/13 MTG）（11/13完了。11/24整理）
- [x] 位置合わせ付き（平行移動のみ）の対応付けでA-bを実装し、アダプターとして差し替えられる形にする（11/13 MTG） → spec 承認済み（11/18、段階0-方式と段階1）：[`specs/2026-11-17-alignment-correspondence-adapter-spec.md`](specs/2026-11-17-alignment-correspondence-adapter-spec.md)（11/19完了：段階0-方式・段階1を実施。基準案は関門で不採用。11/24整理）
- [x] Mambaの入れ方（シリアル＝ラスタースキャン／並列＝マスごと）を入れる場所ごとに検討する（11/13 MTG）（11/17完了：brainstormで入れる場所ごとに整理。11/24整理）
- [x] ViEWの原稿・ポスターに手法2を入れる（2手法を半分ずつ、図を半分程度に）（11/13 MTG）（12/08完了を確認：ポスターは12/2に手法2の値を手書き）
- [ ] 物体スコアの閾値を0に揃え、本線の比較（Mambaなし・A-b）をMOSEとDanceTrackで評価し直す（11/27 MTG）
- [ ] 位置合わせを普通に学習させ、来週のViEWまでに結果を出す（学習ベースが難しければ学習なしで通す）（11/27 MTG）（ViEWは学習なしのT-BSで通した。学習はViEW後に継続）（12/10：P0 の上で学習ベース（簡易版）を学習・評価。基準案との差は判定できなかった。続けるかは 12/11 MTG で決める）（12/11 MTG：位置合わせへの損失を入れたい。seed・フロー・止めるかの結論は出ていない）
- [x] Mambaの理由をデータセットの傾向分析（再出現までの長さ・映り続ける長さ・ID別のon/off、DanceTrack・MOTChallenge・SportsMOT）と先行研究の調査で示す（11/27 MTG）（12/08完了：[データセットの傾向](experiments/2026-12-08-dataset-onoff-stats.md)、[先行研究](papers/2026-12-08-deep-research-long-occlusion-reappearance.md)。12/11 MTG で「長い系列を扱える」を軸にすると決まった）
- [ ] Mambaの入れ込み方のアブレーションを設計する（sliding windowの窓の大きさを含む）（11/27 MTG）
- [x] 候補マスクに正解が入っていない割合を分析する（手法2の動機）（11/27 MTG）（12/08完了：外れた枠の92〜93%は3候補のどれにも正解がない。[分析ログ](experiments/2026-12-08-candidate-gt-coverage.md)）
- [ ] MambaをSAM2MOTに組み込み、ベースラインを上げる。手法1・手法2の併用も試す（11/27 MTG）
- [x] ViEWの動画に手法2を追加する（11/27 MTG）（12/2完了：動画は作らず、手法2の結果表のスライドで代えた。次回MTGで確認）
- [ ] 位置合わせの学習ベースのヘッドに、位置合わせへの損失を入れる（12/11 MTG）
- [ ] object pointer に Mamba を入れ、ID ごとの長期記憶にする案を試す（12/11 MTG）
- [ ] 空間方向の Mamba（ラスタスキャン）を試し、入れる・入れないをアブレーションで比べる（12/11 MTG）
- [ ] 手法2を SAM2MOT に組み込み、最先端手法と比べる（修論の実験2）（12/11 MTG）
- [ ] 修論：来週のレビューまでに、はじめに・関連研究・データセットの分析を書く（12/11 MTG）
- [ ] 修論の結論の章に、信頼度が下がらない問題・記憶の汚染を今後の課題として書く（12/11 MTG）
- [ ] 中間発表のスライドを、修論発表を想定して作る（手法1・手法2と入れ込んだ結果）（12/11 MTG）
- [ ] 現行の16枠から object pointer の参照枠を増やし、追跡性能の変化を確認する（12/18 MTG）
- [ ] 動き予測と時系列特徴表現の両モジュールを接続した状態でファインチューニングする方法を調べる（12/18 MTG）
- [ ] 修論の提案手法を役割の異なる2つのモジュールとして構成し、実験章にモジュールの有無と組み合わせの比較をまとめる。更新した原稿を12/23に見せる（12/18 MTG）

### フェーズ2：修論 / CVPR
- [ ] hidden state contaminationの定義・定量化指標の設計（12/11 MTG：記憶の汚染は修論の範囲外。結論の章で今後の課題に）
- [ ] 強制occlusionによる汚染実験（PCA・hidden state norm・cosine similarity可視化）（12/11 MTG：記憶の汚染は修論の範囲外。結論の章で今後の課題に）
- [ ] confidence gating / state reset / update skipの効果比較（12/11 MTG：記憶の汚染は修論の範囲外。結論の章で今後の課題に）
- [ ] SAM2/SAMURAIへの応用実験と最終評価

## 更新履歴

| 日付 | 内容 |
|------|--------|
| 2026-12-22 | 手法1・手法2をつないだ学習の文献調査（12/21）の案0c を既存の CSV で実施。手法1＋手法2で追跡が崩れた瞬間の選び損ね 1,036 回のうち、動き予測が完璧なら今の選択の式で 51% を救えるが、30% は予測をどこに置いても選べない。w を一律に変えても救う数と壊す数は同じくらい。12/23 MTG では、交互学習を本線（大きな間隔の1往復＝案A→案B、効けば短い間隔の案C）とし、今の式の壁には案D（状況ごとの重み）を並行で試す形で相談する（[実験ログ](experiments/2026-12-22-selection-oracle.md)）。 |
| 2026-12-19 | object pointer に Mamba で長い履歴を足す案（pointer案、12/17 spec）の評価が完了。本命の①（トークン）は DanceTrack HOTA が P0 より −38.08 と大きく下がり（判断：下がった）、②（全部の枠）も −30.19。崩れは系列の後半ほど大きく、同じ重みで履歴を直近15フレームに切ると −1.14 まで戻る。③（直前1枠）は −0.26 で変わらず。[実験ログ](experiments/2026-12-17-pointer-mamba.md) |
| 2026-12-18 | [MTG](meetings/2026-12-18-mtg.md)で、現行の手法2を修論に用い、object pointer は参照枠数の拡大から検証する方針を決定。2つのモジュールの役割とアブレーションが伝わる構成で原稿を進め、12/23に見せる。 |
| 2026-12-17 | pointer案（object pointer に ID ごとの Mamba を入れる案）の spec を承認（第4版、astra のレビュー3回）。学習前の計測（12/16）では「いない」判定が続く区間は 54.6%、本人の pointer を見せても P0 で戻れなかった区間の 1.8〜4.5% しか戻らず「pointer の経路は弱い」と出たが、学習まで進める。①トークン追加を本線、②全部の枠に残差、③直前1枠（後回し）、比較は Mamba なし・①・履歴15。主の判定は ① − P0 の DanceTrack HOTA（[spec](specs/2026-12-17-pointer-mamba-long-memory-spec.md)、[件数の集計](experiments/2026-12-17-pointer-mamba-counts.md)）。 |
| 2026-12-11 | MTG：Mamba を入れる理由は「長い系列を扱える」を軸にし、記憶の汚染と「信頼度が下がらない問題」は修論の範囲外（結論の章で今後の課題）。object pointer に Mamba を入れる案と空間方向の Mamba を並行して試す（良い方を本文、他方をアブレーション）。SAM2MOT は手法2を組み込む実験2にし、手法の章では扱わない。中間発表は修論発表を想定する。位置合わせは損失を入れたい（[議事録](meetings/2026-12-11-mtg.md)）。 |
| 2026-12-11 | 手法2の small（S-F0・S-Ab）の DanceTrack val 25系列を、閾値0・後処理ありで回し直した。HOTA 58.83・58.92 で、旧 run（閾値 −1・後処理なし）の手法2の上乗せ +2.30 は消えた（系列平均 −0.12 [−1.93, +1.62]。区間が0をまたがないのは IDSW の減少だけ）。基準の S-F0 が +1.09 上がり、S-Ab が −1.04 下がった。閾値と後処理のどちらが効いたかは未分離（[実験ログ](experiments/2026-11-25-method2-dancetrack-prelim-eval.md)） |
| 2026-12-10 | SAM2MOT で M（Mamba）が K（KF）より下がった系列（0014・0063・0004）の乗り移りの原因を、動き予測の記録を足して調べた（[spec](specs/2026-12-10-sam2mot-motion-trace-spec.md)、astra のレビュー2回）。記録を付けても出力は前回と md5 一致。M にしかない乗り移り 25件・K にしかない 18件のうち、動き予測が SAM の第1候補を覆して始めたもの（動き主導）は M・K とも 0 件で、どれも SAM の候補自体が別の人に移って始まっていた（SAM 主導 M 11・K 9、候補なし 6・5、GT a 不可視 8・2）。B1・B2（Mamba の状態の更新の制御）が対象とする場面は見つからなかった。M と K の差の原因（記憶の選び方、追跡の分かれ方）は未確認。記録の実装は `dev` にマージ（`9111ed1`）（[実験ログ](experiments/2026-12-09-sam2mot-method1-m-drop-diagnosis.md)）。 |
| 2026-12-10 | 手法2の位置合わせ（P0・閾値0・10 epoch）の4本の学習と、P0 を含む 9本の評価（A4000）を終え、spec 7.4 の比較1〜6と副の指標を集計した。主の比較（簡易版 − 基準案）+0.59pp [−0.18, +1.47] を含め比較1〜4はすべて判定できなかった。比較5の R(基準案) − R(A-b) は −0.67pp で下がった（持ち越しどうし・reset1 どうしは判定できず、学習の GPU が違う）。Mamba を足した4本は P0 より出力を空にする側に動き、正常追跡の割合はほぼ同じ。簡易版のヘッドは一定の「1マス下・1マス左」のずらしを覚えた（[実験ログ](experiments/2026-12-09-alignment-p0-training.md)） |
| 2026-12-10 | 穴埋めの後処理（`sam2/_C.so`）を戻した上で、手法2の tiny の5条件（T-0・T-Ab・T-BS・TB-dec・TC-dec）を閾値0で回し直した（0041・0094 は 150 の PRO 4500 を借用。142 と出力が一致することを確認）。HOTA 53.90・53.52・55.40・56.05・55.22。T-BS の伸びの分析もやり直し、結論は同じ（出力を控えた分で、正しく当てる数は増えていない）。新たに T-Ab も物体スコアを下げていると分かった。MTG エントリの数字を後処理ありにそろえた（[分析ログ](experiments/2026-12-02-tbs-gain-analysis.md)） |
| 2026-12-10 | 手法2の位置合わせ（spec 12/09 承認）：評価入口の共通実装と学習ベース（簡易版）を実装し、単体確認・pilot・照合に合格。P0・閾値0・10 epoch で基準案・A-b・対応なしの本学習を開始し、学習ベースと全評価を自動で続けるよう設定した（[実験ログ](experiments/2026-12-09-alignment-p0-training.md)）。 |
| 2026-12-09 | SAM2MOT（R2、Hiera-large）に動き予測を入れ、DanceTrack val 25系列で比べた（[spec](specs/2026-12-09-sam2mot-method1-motion-spec.md)）。トラックごとに動き予測の状態を分け、Q-R で直したフレームも記憶に使えるようにした。HOTA は R2 68.86 / KF 70.06 / Mamba 69.78。KF − R2 は +1.20（系列平均の差の 95% 区間 [+0.31, +1.84]）で改善、主に AssA +2.14・IDF1 +1.62。Mamba − R2（区間 [−0.69, +1.94]）と Mamba − KF（−0.28、区間 [−1.70, +0.61]）は揺れと区別できない。Mamba は 0014（−7.9）・0004（−5.2）で大きく下がる。`feat/method1-motion` を `dev` にマージした（`00d2412`、既定は動き予測なし）（[実験ログ](experiments/2026-12-09-sam2mot-method1-motion.md)）。 |
| 2026-12-09 | SAM2MOT 再現の追跡部分を dev の SAM2（新形式の predictor）に合わせ、Mamba なしで val 25系列を回した（[spec](specs/2026-12-08-sam2mot-mamba-integration-base-spec.md)）。R0（既存の再現）は md5 一致、新しい追跡コードの R2 は HOTA 69.29 → 68.86 で不一致。環境だけを変えた R1 も 68.83 と同じ大きさ・向きにずれたので揺れとみなし、ユーザー判断で R2 を以後の基準に採用して `feat/sam2-switch` を `dev` にマージした（`54998b3`）（[実験ログ](experiments/2026-12-08-sam2mot-dev-sam2-switch.md)）。 |
| 2026-12-08 | ViEW（12/3・12/4）の参加報告を記録：ポスターで受けた質問8件（Mambaの必然性、LSTM・GRUとの違い、SAM3との関係、固定パッチの state の妥当性、手法1＋2の併用、応用先、sliding window が多い理由、何フレーム記憶できるか）と、聴講した関連発表4件の知見。ChatGPT の整理を手元の記録と照合し、手法2の結果の欠落、MOTA の定義、11/27 MTG の方針（入れ込み方のアブレーションで正当化）との食い違いを注記した（[報告](papers/2026-view-poster/2026-12-08-view-conference-report.md)）。 |
| 2026-12-08 | 長い遮蔽後の再出現の先行研究（11/27 MTG の宿題）：Deep Research と本文の照合で、「ID ごとの Mamba state ＋信頼度が低い間は書き込まない」は SambaMOTR（MaskObs）・MeMOTR にすでにあると確認した。手元の記録では、別の人に乗っている長い区間でも SAM の予測 IoU は 0.5 を超える枠が 99.6% で、信頼度のゲートでは止まらない。差分の候補は「別の人を本人と思い込む」汚染（[レポート](papers/2026-12-08-deep-research-long-occlusion-reappearance.md)、[分析](experiments/2026-12-08-wrong-person-confidence.md)）。 |
| 2026-12-08 | データセットの傾向分析（11/27 MTG の宿題）：DanceTrack・MOT17・MOT20・SportsMOT の GT で、ID ごとの見える・見えないを数えた。16フレーム以上（object pointer の外）隠れてから戻る区間は、半分以上隠れる区間で 21〜53%、そうした遮蔽を1回以上経験する ID は DanceTrack 91%・MOT20 67%・SportsMOT 70%・MOT17 36%。SportsMOT の長い消失は9割が画面外から戻るもの。on/off の1周期は中央値 17〜56 フレーム（[実験ログ](experiments/2026-12-08-dataset-onoff-stats.md)）。 |
| 2026-12-08 | 候補マスクの分析（手法2の動機）：手法1の評価run（DanceTrack val・tiny・閾値 −1）の候補の記録をGTと突き合わせた。外れた枠の92〜93%は3候補のどれにも正解がなく、完璧に選んでも正解の枠は +3〜4 ポイント（手法1で61.8% → 65.0%）。100フレーム以上外れる区間では候補に正解が入る枠は2.8%（[実験ログ](experiments/2026-12-08-candidate-gt-coverage.md)）。 |
| 2026-11-27 | MTG：閾値は0にして実験を作り直す。Mambaの理由はデータセットの傾向分析と先行研究で示す（SAM2MOTのIDの集計は根拠として弱い）。Mambaは他モデルとの入れ替えではなく入れ込み方のアブレーションで正当化。位置合わせは普通に学習させ、難しければ学習なしで通す。ViEW動画に手法2を追加（[議事録](meetings/2026-11-27-mtg.md)）。 |
| 2026-11-27 | 手法2を Hiera-tiny（追加学習なし）の SAM2 上で学習し直し、DanceTrack val 25系列で評価：HOTA 53.51 → 53.26（系列平均の差 −0.28 [−2.44, +1.81]）で差は見えない。small での +2.01 とは異なる（[実験ログ](experiments/2026-11-26-method2-tiny-retrain.md)）。 |
| 2026-11-24 | 物体スコアの閾値：5/19以降のMOSEの学習・評価はすべて −1（SAMURAI由来、公式は0）で動いていたと確認。閾値0にするとF0は +1.06pp [+0.18, +1.95]、A16は変化なし（+0.00pp）。これまでの「adapter − F0」の比較は、F0だけが損をしていた可能性がある。A4000で揃えると、閾値0ではF0 +0.84pp・A16-reset1 +0.99pp・A16 +0.00ppで、A16 − F0 は +0.94 → +0.11pp、stateの寄与R(A16)は +0.95 → −0.04pp とほぼ0になった。これまでの「adapter − F0」「R」は閾値 −1 の条件つきの値（[実験ログ](experiments/2026-11-24-objscore-threshold.md)）。今後の閾値はユーザーが決める。 |
| 2026-11-24 | 16フレームの学習（A16・A8）を判定：8フレームより寄与は増えたが、正の寄与は確認できない。11/20 MTGの方針どおり学習区間は設定扱い（アブレーション）とし、段階B（Ab16）は行わない。11/20に「stateの単位の見直し・Codexの調査待ち」として保留していた理由は、MTGの方針とずれていたため取り消した。 |
| 2026-11-24 | マイルストーンを整理：実績のある12件とユーザー確認の2件を完了・引き継ぎに、旧ライン（YOLO＋Mamba／P4aの探索、9/18 MTGで保留）の9件と役目を終えた1件を見送りにした（日付ごとのTODOの整理と同じ基準）。 |
| 2026-11-22 | 古い object pointer の本人照合試験：Codex 利用上限で中断→回復後に再開して完走（全441件、失敗0）。「隠れている」の3候補とも当たり具合が 70% に届かず（A 0.0%、C 12.1%、A∩C 9.0%）、DanceTrack の判定は保留。MOT17 は記述のみ（判定に使わない）。ユーザーの事後確認が未実施のため暫定。 |
| 2026-11-21 | 古い object pointer の本人照合試験（spec 承認済み）を実行。単体確認・全72系列のキャッシュ作成まで完了。手順3の抜き取り検査で Codex 判定者が利用上限により候補ごと 64〜65% 失敗し、spec の止まる条件で停止中・暫定（判定は未実施）。 |
| 2026-11-20 | MTG（資料なし・口頭）：16フレームの学習の結果を見て判断（10・12でも可、論文ではアブレーション程度）。動きの対応は別問題として学習ベースのヘッドを実装・実験。A-aは信頼度で切り替え、両方低い場合は対象外。ViEWポスターは2手法を1つの図に、手法2は未実験と明記。 |
| 2026-11-19 | 位置合わせ付きの対応付けの段階0-方式（C1・C2・T1〜T5）と段階1を完了。基準案は 9×9・双線形補間に決めたが、関門 (b)・(e) で落ち、基準案での学習はしない。C1：推論時だけ W を RAFT・DIS に替えても A-b を上回らない。段階1の実装（追加のみ、未コミット）と単体確認は合格。 |
| 2026-11-17 | 位置合わせ付きの対応付けの spec を作成（draft、レビュー中）。基準はブロックの平行移動、本命は学習ベースの対応付け。動きの内訳の診断を MOSE・DanceTrack train で全量実行（手法の評価ではない）：DanceTrack は1フレームの動きの中央値 0.14 マス、1つの平行移動で合うマス 95%（MOSE 0.74 マス・76%）。分岐は Q1〜Q3 とも満たす（Q1 はきわどい）。 |
| 2026-11-16 | brainstorm：11/13 MTG の「平行移動のみ」は 11/12 の制約案（滑らかさ）より強い制約と整理。事前確認（CPU、MOSE）：物体ごとの平行移動から1マスより離れるマス 14%（速い層 28%）。DanceTrack の予備計測。 |
| 2026-11-13 | MTG: A-bは外形は保つが内側の並びが崩れると報告。可視化の正しさとoptical flowの設定を見直すよう指摘。位置合わせ付き（平行移動のみ）の対応付けから実装し、stateのシリアル／並列は入れる場所ごとに検討。ViEWに手法2も入れる。 |
| 2026-11-11 | A-a の宿題：OpenCVのoptical flowを MOSE tuning の速い動画3本・遅い動画3本で計測（CPU、cv2 にCUDAなし）。DIS ultrafast は1フレームあたり 1024で14.8 ms・256で0.9 ms（1スレッド）で、SAM2の1物体・1フレーム約30 msと比べて計算量は理由にならない。Farneback（サンプルの設定）は1024で約250 msかかり、速い動きを取れない。DIS は速い物体でも向きは合う（重心の移動との差 約1〜2マス、flowを0とした場合は5〜8マス）。前処理の縮小が1スレッドで8〜18 msかかる点に注意。追加でGPU 0のRAFTも測り、small 1024で91 ms・256で37 ms、large 1024で214 msとDISより遅いが、flowは物体の形どおりできれい。速い3本は物体が画面の端から出入りしており、重心の移動との比較では速い物体の正しさを判断できない。`experiments/2026-11-11-optical-flow-cost.md` に記録。 |
| 2026-11-11 | SAM2 repoの整理：B・A-bのブランチとViEWの計測スクリプトを `dev` に統合し、state carry型tinyの `kf_score_weight` を0.25に戻した（ViEWのHOTA 55.52の設定。9/1に0.5へ変わっていた）。devでViEWの評価runのコードと出力が一致することを確認。9/4・9/17のSAM2統合評価（P4a・P4a-shuffle）は0.5で回っており、7/23（0.25）との比較にはkfwの違いが混ざる。 |
| 2026-11-06 | MTG: ①-bは点推定がそろって正（区間はわずかに0を含む）。①-bを主軸に、対応付けをノイズに強くする（空間的な制約、差し替え可能な実装）。②・②'は深追いしない。optical flowは計算して計算量を確かめる。英論文紹介は4本。説明は画像処理の共通の用語で。 |
| 2026-10-30 | MTG: 8フレームの短い区間の学習の結果（valは上がるがMambaの効果・記憶の使用は0を含む）を報告。開発中はMambaだけを10 epoch程度で学習し、学習設定の調整ではなくアーキテクチャの追加開発（空間方向、潜在空間での対応）へ進む。ViEWは送付済みでクローズ。修論は手法1・手法2の構成で方針OK。 |
| 2026-10-23 | 学習コード `mose_adapter_train.py` のリファクタリング（R0〜R5）を完了。変更前の出力との照合（fp32・決定論的設定）で全ステップ合格し、SAM2 repo `1002_seminar` に6コミット。valは凍結評価の `evaluate_track`（J/F）と学習経路のloss の2本立てになり、val lossは旧ログと対象ごとに最大6e-3ずれる。valの時間は約2倍になる見込み。本学習と同じ設定での完走とF0の一致も確認。`experiments/2026-10-23-mose-adapter-train-refactoring.md`に記録。 |
| 2026-10-23 | 学習コード `mose_adapter_train.py` のリファクタリングspec（`specs/2026-10-23-mose-adapter-train-refactoring-spec.md`）を承認。挙動を変えない整理（R0〜R5）を、変更前の出力との照合で1段階ずつ進める。短い区間での学習とDanceTrackの定期評価は別spec。 |
| 2026-10-23 | MTG: temporal Mambaの学習を短い区間（8フレーム→16フレーム以上）に切り替えて1週間で数値を報告。まずまともな学習を優先し、空間方向とSAM2MOTへの組み込みは後。論文はSAM2・SAMURAI・SAM2MOTすべてにMambaを入れる提案として書き、修論は2月まで。SAM2MOT再現（test HOTA約71）を到達点とし、SAM3を比較に追加。ViEWは動き予測Mambaを本体に修正し、10/26ごろSlackで確認。 |
| 2026-10-19 | SAM2MOT再現: o365tococoでtest S1〜S4を提出し、S4 HOTA 70.79 / MOTA 80.04 / IDF1 78.53。valのFP分類（10/15）で残る差の主因はboxの位置ずれと判明。第三者の再実装（SAM2-Animal-Tracking）はval HOTA 69.10で本再現（69.29）と同水準。 |
| 2026-10-15 | SAM2MOT再現: 判断ルール（ノイズ範囲の差なら論文・公式設定に近い方、同等なら変更の少ない方）を採用し、検出器をo365tococo（公式README）に変更。val主値はS4 HOTA 69.29、testは作り直し未実施。CoI Stage 2を除外に使わない案はHOTA差なし（AssA↑とDetA・MOTA↓が相殺）で現行維持。 |
| 2026-10-14 | MTG: 中間発表スライドをレビューし再修正へ（用語説明の1枚化、TBD/TBA図、目的の1枚化、チェック形式の比較表、SAMURAI図ベースの手法説明、問題点スライドに全体像の図）。temporal MambaはV3（FPN的統合）から着手し来週までに形にする。ViEWのコメントは8ページ原稿で優先度を付けて反映。SAM2MOTは未相談。 |
| 2026-10-09 | MTG: 中間発表スライドをMOTタスク起点のストーリーに再構成し、定性評価は成功例・失敗例を両方示す方針。SAM2MOTはvalを先に引き上げ（検出器・CoI）、testは確認用。temporal Mambaは探索フェーズでLR修正と複数の統合方法を並行。ViEW原稿締切10/30。 |
| 2026-10-09 | MOSE F0/F1の事後診断：F1 adapterはLR 5e-6のためalpha≈2e-4で実質未学習、F0もtuning J&Fが最終stepまで上昇中で学習不足と判明。10/8の結論を「Mamba効果は未検証」と読み替え、summaryを更新。学習コードのSAM2 repo commit・成果物移動・worktree削除も記録。 |
| 2026-10-09 | SAM2MOT再現 test 35系列でS1〜S4（S4はQ-R補正方式）を実行。全段35/35成功・形式検証PASS。CodaBench提出用のtracker.zipを4段分作成（提出は未実施）。`experiments/2026-10-09-sam2mot-test-runs.md`に記録。 |
| 2026-10-08 | SAM2MOT再現 S4のA5切り分け：Q-Rを補正として入れるとHOTA 69.25（S3比+1.03、論文+1.7と同方向）。S4悪化の原因はconditioning frame追加だったと判明。test S1完了、test S2〜S4（S4は補正方式）を並行実行中。 |
| 2026-10-08 | 16:38 JST、F1 lockboxは245/570対象。F0 fit manifestに欠けるoptimizer情報を、最終checkpoint stateと同一hashのmodel/trainer sourceから再構成して実験ログに記録。freeze対象のmanifestは変更せず保持。 |
| 2026-10-08 | 16:31 JST、F1 lockboxは221/570対象。途中出力全件をfrozen index/frame順、t0除外、J/F/J&Fのfinite/rangeとobject平均、P0/F0とのprompt parityで監査し通過。8件のsource hashも一致。 |
| 2026-10-08 | 16:29 JST、F1 lockboxは216/570対象。途中出力をfrozen index順・frame coverage・有限指標・object平均・P0/F0同一promptで監査し通過。8ファイルのfreeze hashも一致。 |
| 2026-10-08 | 16:27 JST、F1 lockboxは205/570対象で進行中。F1 worker PID 1131047とdetached pipeline PID 878216を再確認。F1-reset・paired/系列長別summaryは未完了。 |
| 2026-10-08 | 16:25 JST、F1 lockboxは195/570対象。途中出力をfrozen trajectory/frame順・t0除外・有限範囲J/F/J&Fとobject mean整合で再監査し通過。全8 frozen source hashも一致。 |
| 2026-10-08 | 16:24 JST、F1 lockboxは187/570対象。P0/F0の保存予測PNGは対象別評価frameと全件一致。F1の完了object分に予測PNG欠落なしで、JSONL記録前の処理中objectに属する17 frame分も逐次出力を確認。F1-reset・paired集計は未完了。 |
| 2026-10-08 | 16:22 JST、F1 lockboxは177/570対象で進行。P0/F0全件の集計監査とF0/F1全学習log監査は通過し、P0/F0全570件とF1評価済み177件で保存prompt seed/tensorが一致。F1-reset・paired集計は未完了。 |
| 2026-10-08 | 16:17 JST、P0/F0 lockbox評価を完了。200動画・570対象でP0 J&F=0.70084、F0=0.73920。F1 lockboxは156/570対象で評価中、F1-resetとpaired集計は未完了。 |
| 2026-10-08 | 13:56 JST、F0 lockboxは102/570対象。worker PID 1099129で評価継続中。P0は200動画・570対象で完了、F1・F1-resetとpaired集計は未完了。 |
| 2026-10-08 | 13:34 JST、MOSE lockbox P0を200動画・570対象で完了。除外0、平均J=0.66448、F=0.73719、J&F=0.70084。F0 lockbox評価を開始し、F1・F1-resetとpaired集計は継続中。 |
| 2026-10-08 | 13:04 JST、P0 lockboxは446/570対象。全行を凍結index prefix、対象一意性、first frame/length/t0除外frame数、finite/in-range J/F/J&Fで監査し通過。 |
| 2026-10-08 | 13:02 JST、P0 lockboxは440/570対象。全440行で凍結index prefix、一意性、first frame/length、t0除外、finite/in-range J/F/J&Fを監査し通過。worker PID 1074677は稼働中。 |
| 2026-10-08 | 13:01 JST、P0 lockboxは431/570対象。全出力を凍結index順・unique object・first-frame/length・t0除外・finite/in-range J/F/J&Fで監査し通過。worker PID 1074677は稼働継続。 |
| 2026-10-08 | 13:00 JST、P0 lockboxは424/570対象。全出力が凍結trajectory順・一意性・初出frame/length・t0除外後frame数・finite/in-range J/F/J&Fに適合することを再監査。 |
| 2026-10-08 | 12:59 JST、P0 lockboxは414/570対象。途中出力全件を凍結trajectory順・unique ID・初出frame/length・t0除外後frame数・finite/in-range J/F/J&Fで検査し通過。worker PID 1074677は稼働中。 |
| 2026-10-08 | 12:58 JST、P0 lockboxは411/570対象。411行すべてを凍結trajectory prefix・unique object IDs・first frame/length・t0除外後frame数・finite/in-range指標で監査し通過。worker PID 1074677は稼働中。 |
| 2026-10-08 | 12:57 JST、P0 lockboxは404/570対象。部分出力全件を凍結trajectory prefix、unique IDs、初出frame/length、t0除外frame数、finite/in-range J/F/J&Fで検査し通過。 |
| 2026-10-08 | 12:56 JST、P0 lockboxが400/570対象に到達。部分出力400行をspec条件で監査し通過。worker PID 1074677は稼働中。 |
| 2026-10-08 | 12:55 JST、P0 lockboxは398/570対象。途中JSONL 398行をfrozen indexのexpected prefix・unique ID・first frame/length・t0除外後frame数・finite/in-range J/F/J&Fで監査し通過。worker PID 1074677は継続中。 |
| 2026-10-08 | 12:54 JST、P0 lockboxは395/570対象。全出力を凍結trajectory prefix、unique ID、first frame、trajectory/scored frame数、finite/in-range J/F/J&Fで再監査し通過。 |
| 2026-10-08 | 12:53 JST、P0 lockboxは390/570対象。全390行が凍結indexの期待prefix、一意対象、初出frame・軌跡長・t0除外後frame数、finite/in-range J/F/J&Fを満たすことを監査。worker PID 1074677は継続中。 |
| 2026-10-08 | 12:51 JST、P0 lockboxは380/570対象。全380行がfrozen indexの期待prefixと一致し、重複なし、first-frame・length・t0除外frame数・有限範囲J/F/J&Fを監査して通過。 |
| 2026-10-08 | 12:48 JST、P0 lockboxは374/570対象。最新partial JSONLを凍結index順・対象一意性・first frame・length・t0除外後frame数・finite/in-range指標で監査し通過。worker PID 1074677はGPU1で継続中。 |
| 2026-10-08 | 12:45 JST、P0 lockboxは366/570対象で部分出力監査を通過。別のSAM2MOT S4評価2件（GPU0）が同時稼働中。MOSE P0はGPU1で独立して進行し、worker PID 1074677を確認。 |
| 2026-10-08 | 12:44 JST、P0 lockboxは360/570対象。途中出力全行を凍結index順・unique ID・初出frame・軌跡長・t0除外後frame数・finite/in-range J/F/J&Fで監査し通過。 |
| 2026-10-08 | 12:42 JST時点でP0 lockboxは351/570対象、worker PID 1074677は稼働中。直前の349件までの部分監査は凍結index順・unique ID・初出frame・軌跡長・t0除外frame数・finite/in-range J/F/J&Fを通過。実装worktreeのgit commit/dirty状態も実験ログへ記録した。 |
| 2026-10-08 | 12:40 JST、P0 lockboxは342/570対象。途中出力を凍結trajectory index順・unique ID・初出frame・軌跡長・t0除外後frame数・finite/in-range J/F/J&Fで再監査し通過。評価worker PID 1074677はGPU1で継続中。 |
| 2026-10-08 | 12:37 JST、P0 lockboxは330/570対象。部分出力を凍結index順・unique ID・初出frame・軌跡長・t0除外frame数・有限範囲のJ/F/J&Fで監査し通過。worker PID 1074677は継続稼働し、pipelineはP0後にF0/F1/F1-resetとpaired summaryを実行する設定。 |
| 2026-10-08 | 12:35 JST、P0 lockboxは315/570対象。部分JSONL 315行は凍結indexの期待prefixと一致し、対象ID重複なし、軌跡長・評価frame数（t0除外）・finite/in-range J/F/J&Fを確認。Comet SDKとユーザー設定ファイルは存在するが、このMOSE runにはlogger未接続。 |
| 2026-10-08 | 12:32 JST時点でP0 lockboxは310/570対象。tmux評価worker PID 1074677が稼働し、GPU1で評価中。GPU0は515 MiB/32 GiB使用で空きがあるが、追加学習は既開始lockboxの主比較に含まれない探索runとなるため開始せず、凍結済み評価を継続する。 |
| 2026-10-08 | MOSE F1 full fitを2,789/2,789 step完了。全log・final checkpoint finiteとprompt replayを監査し、F0はstep2789、F1はstep2000をtuningから選択。選択checkpoint・評価plan・実装hashをlockbox前に凍結し、P0 lockboxを242/570対象まで評価中。 |
| 2026-10-07 | SAM2MOT再現 S4のQ-Rマッチ閾値を0.5に絞った切り分けrunを評価。HOTA 61.70でS4本番（61.85）とほぼ同じで、マッチ閾値の問題ではないと判明。test 35系列の検出生成も完了。 |
| 2026-10-07 | F0 full fitをstep 2,789まで完了。全学習logは連番・finite loss、最終checkpointのmodel/optimizer tensorもfinite。tuning候補step 500〜2,500評価済みで最高はstep 2,500（動画平均J&F 0.76933）。step 2,789 tuning評価37/313、F1 fit indexは400/1,121動画・1,002軌跡。selector・lockbox評価は継続中。 |
| 2026-10-06 | F0はstep 2,001/2,789。学習ログ全件のfinite・連番・sample order一致を再監査し、全て通過。step 1500/2000候補と1600/1700/1800/1900 recovery checkpointを確認。旧root直下のF1 step100成果物は9/30のpilotで、本学習は別の`F1_full_fit/`出力先を使うことを起動queueで確認。 |
| 2026-10-06 | 承認済みMOSE学習を再開。F0はstep 1400 recovery checkpointからstep 1403まで再計算。 |
| 2026-09-30 | MTGでtemporal Mambaの空間情報を保つ設計候補、HOTA 70以上の手法調査、中間発表・研究室見学資料の準備を整理。`meetings/2026-09-30-mtg.md`に記録。 |
| 2026-10-06 | S4の設定でA7の有効・無効を再確認。A7有効でHOTA −0.61、AssA −1.51、IDF1 −1.58と改善せず、A7は無効のまま。 |
| 2026-10-03 | SAM2MOT再現 S4（Q-R）をval 25系列で評価。HOTA 68.22→61.85、AssA −10.15、IDF1 −10.35で逆効果。全段の判定で寄与構造は未再現。`experiments/2026-10-03-sam2mot-s4-qr-results.md`に記録。 |
| 2026-09-30 | A7（低信頼フィルタ）の既定を無効に変更し、spec のA7行を更新。S4の前段はA6のみrunとし、S4実装後にA7の有効・無効を再確認する。 |
| 2026-09-30 | S3のA7切り分けrun（A6のみ）をval 25系列で評価。HOTA 68.22、AssA 64.57、IDF1 75.42。本番runのAssA低下の約2/3がA7由来と判明。`experiments/2026-09-30-sam2mot-s3-a7-ablation.md`に記録。 |
| 2026-09-28 | SAM2MOT再現 S3（CoI）をval 25系列で評価。HOTA 64.32→67.13、MOTA +17.10、IDSW −264、AssA −3.21、DetA +9.19。機構署名のAssA増・DetA不変と順序基準が不成立。結果を`experiments/2026-09-28-sam2mot-s3-coi-results.md`に記録。 |
| 2026-09-27 | SAM2MOT再現spec（`specs/2026-09-08-sam2mot-reproduction-spec.md`）を承認。期限 2026-10-16。本文は変更せず、Object Removal を S1 に含めた実装差分と解決済み未決事項を承認時メモとして追記。 |
| 2026-09-27 | SAM2MOT再現 S0〜S2の結果をexperimentsへ記録。S2の TrackEval を実施し、val 25系列で S1 HOTA 59.21 → S2 64.32（ΔHOTA +5.11、AssA −6.39、IDSW +737）。 |
| 2026-09-18 | MTG: unroll/TBPTTの細かな探索は一旦保留し、YOLO＋MambaとSAM2＋Mambaの比較条件整理、sequence別失敗分析、padding・detach境界の実装確認、SAM2デコーダーへのMamba埋め込み調査を優先する。 |
| 2026-09-18 | `shuffle=True`のP4a epoch100 checkpointをSAM2統合・TrackEval評価。25系列でHOTA 53.944、AssA 60.701、IDF1 62.172、IDSW 1,551。非shuffle P4aのHOTA 54.391を下回った。 |
| 2026-09-11 | MTG: P4a loss振動は固定chunk順序の影響を強く支持。shuffle条件のSAM2評価、ハイパラ探索、padding・maskingとbbox誤差の確認へ進む。View原稿は状態保持型MambaによるSAM2ベース物体追跡を軸にし、デコーダー統合は物体数変化と特徴対応を整理してから検討する。 |
| 2026-09-08 | SAM2MOT-lite実装リポジトリをREADME『実装コードの場所』へ登録し、棚卸しをexperimentsへ保存。検出入力がGTのオラクル条件である点、M6のフラグ不通・M8既定無効、M9未着手、val 15/25系列を確定。 |
| 2026-09-04 | MTG: stateful unroll + TBPTTの実装・学習を確認。detach/reset・内部stateログ・SAM2統合時の性能差を先に検証し、View原稿と研究室見学資料を進める方針を整理。 |
| 2026-08-28 | MTG: state carryの正しい学習、SAM2デコーダー統合、Mamba・LSTM・Transformerの同程度GFLOPS比較、ID switchを起点にした汚染可視化、test評価を優先する方針を確認。 |
| 2026-09-01 | P4aの承認済みspecに基づく実装に着手。L0/P4aのentrypoint・dataset・stateful forward・TBPTT smokeを追加し、実Mamba・CUDA smoke、checkpoint再load、legacy/stateful parityまで確認。 |
| 2026-07-30 | MTG: epoch100をSAM2統合の暫定基準とし、細かな`kf_score_weight`探索よりMambaTrack再現・state carry学習見直しを優先。MIRU定性候補はViewer確認後に採用する。 |
| 2026-07-27 | `best_tracking_hota.pth`（metadata上epoch20）をSAM2で25系列評価。HOTA 54.606でepoch100の55.520を下回った。 |
| 2026-07-23 | P2 cache更新制御を完了。B1 freezeはstate非有限イベントを抑制したが、B2/B3の単純trusted gate/resetは25系列でassociationを悪化させた。 |
| 2026-07-23 | P1 association分離を25系列で確認。A1 HOTA 47.233に対しA2 HOTA 47.910、AssA 30.843、IDF1 47.315、IDSW 2386。P2 cache更新制御の計画化へ進む。 |
| 2026-07-23 | 元MambaStatefulをSAM2/SAMURAIへ最小統合し、25系列でHOTA 55.520、IDF1 64.154を確認。epoch100固定の統合確認値として記録した。 |
| 2026-07-23 | MTG: scale・association・state carry学習を分離して切り分ける方針を確認。SAM2統合結果とMambaTrack系baselineの再現性を優先し、その後に入力混合・quality-aware state update・TBPTTをspec化して検証する。MIRUポスターは自前の時系列結果と簡略図へ修正する。 |
| 2026-07-22 | P1 association分離を3系列で完了。A1 HOTA 49.666に対しA2 HOTA 54.870、AssA 36.229、IDF1 53.660、IDSW 94。P2 cache更新制御は別spec・承認待ち。 |
| 2026-07-21 | P0.5としてMambaTrack / TrackSSM / MambaStatefulのDanceTrack val 25系列as-is比較を完了。次はP1 association分離の診断へ進む。 |
| 2026-07-21 | teacher forcing/free-running横断調査をBatch 4まで完了。association分離、cache更新ガード、入力分布混合、stateful TBPTTを段階的に検証するspec候補を作成。 |
| 2026-07-16 | MTG: state carryの推論単体検証を先行し、小規模過学習、teacher forcing/free running調査、validation頻度整理、MIRUポスター再構成を進める方針を決定。 |
| 2026-07-15 | TrackEval CLI/API parityとMamba側評価adapterのfull-val parityを確認。3sequence timingでtracker推論316.973秒、TrackEval3.490秒を計測し、候補周期1epoch smokeを確認。 |
| 2026-07-09 | MTG: validation 実装の成立を確認。TrackEval 側の関数化検証、tracking validation の命名整理、計算時間 profiling、MIRU ポスター構成を次課題として整理 |
| 2026-07-07 | 4ヶ月分の議事録分析をもとにREADME・マイルストーン・概要を更新。meetings/experiments/specsへ研究内容を整理 |
| 2026-07-07 | プロジェクト作成 |
| 2026-07-02 | MTG: TrackSSMの入出力形式の違いを発見、LRスケジューラ問題を確認、val設計の方針を決定、hidden state contamination調査開始 |
