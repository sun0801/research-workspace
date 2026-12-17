# pointer案（object pointer に ID ごとの Mamba）実装・pilot・学習・評価 実験ログ

- spec：[specs/2026-12-17-pointer-mamba-long-memory-spec.md](../specs/2026-12-17-pointer-mamba-long-memory-spec.md)（第4版、12/17 承認）。実装開始の承認（Implementation Gate）は 12/17 に受けた。
- 2026-12-17〜、Claude。コミットはまだしていない（頼まれるまでしない）。
- 図・スクリプトのフォルダ：[figures/2026-12-17-pointer-mamba/](figures/2026-12-17-pointer-mamba/)
- 学習・確認の出力：142 `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/pointer_mamba_20261217/`。DanceTrack の出力：各サーバーの `.../2025_03_aburatani_sam2/results/pointer_mamba_20261217/<行>/`。

## spec からの変更（12/17、ユーザーが認めたもの）

- **DanceTrack の P0**：12/11 の P-SAM2 を使い回さず、A4000 で25系列を回し直して P0 にする（spec 9. の「使い回しの条件」を使わない）。12/11 は系列によって RTX PRO 4500 を使っていたため、全行を A4000 にそろえる。
- **評価の GPU**：DanceTrack・MOSE とも、すべて A4000 で回す（spec 9. の「系列ごとに 12/11 と同じ種類の GPU」を置き換える）。系列ごとのホストと GPU を記録する。
- **学習の GPU**：A4000 に載らなければ 142 の RTX PRO 4500 に移してよい（12フレームのまま）。

- **③の本学習と評価（12/17 12:50 頃、ユーザーが承認）**：spec 10.「余裕があれば」の1つ目（③の本学習と評価）を、ユーザーが承認した。設定は pilot を通した本番と同じ（`ptr_last1.yaml`、①②と同じ 7,740 更新・seed 123・val-25 と誤検出の監視の回数）。142 GPU0 の RTX A4000 で回す。評価は spec 9. の DanceTrack の行（「③は学習したら」）に加え、MOSE tuning も①②と同じ入口で回す（比較4に③はないので記述だけ）。
- **①の中止と②③の中止の基準の扱い（12/17 16:40 頃、ユーザー決定）**：①は16:30に誤検出の中止の基準で止まった。「中止の基準で止まった」と記録し、評価しない（spec 9. の ① と ①・履歴15 の行、比較1・2、分岐の診断は行わない）。141 GPU0 は、直した ① のやり直しのために空けておく。**②③は、誤検出の中止の基準を外し（測定と記録は500更新ごとに続ける）、最後まで回す**。理由（ユーザー）：②は以前 d=44 → −13 と戻ったことがあり、一時的に跳ねるのか崩れ続けるのかを最後まで見たいため。評価は最後の checkpoint なので、結果を見た後の選択は入らない。報告には、線を超えた回数とその時点の val-25 を入れる。
  - 動いているプロセスの設定は書き換えられなかった（`/proc/sys/kernel/yama/ptrace_scope` が1で、gdb で attach できない）。そのため、②③はエポックの終わりの checkpoint から、中止の基準を外した設定（`ptr_resid_all_noabort.yaml`・`ptr_last1_noabort.yaml`、`trainer.pointer.misfire.abort: false` だけを足す）で続きを回し、元の学習は止めた（下の「本学習」の節）。
- **①の再開（12/18 00:05 頃、ユーザー決定）**：①も②③と同じく、中止の基準を外して最後まで回す（16:40 の「①は評価しない」を取り消す）。きっかけ：②③が線を2〜3回超えたあと戻った（② d=145 → 23、③ d=148 → −41）のを見て、①の 247 → 203 も一時的な跳ねでありうると考えた。**この判断は②③の誤検出の推移を見た後に決めた**（①の評価結果は見ていない。評価は最後の checkpoint だけ）。①の崩れ方は②③より大きかった（誤検出の跳ね 247、2エポック後の val −6.6 pp、トークンのノルムが pointer の2〜4倍・最大106倍）ので、戻らない可能性もある。141 GPU0 は、直した①の設定が決まるまで、この続きに使う。spec 9. の ① と ①・履歴15 の評価、分岐の診断も元どおり行う。
- 本学習の時間（12/17 08:10 頃、ユーザー決定）：pilot ① の実測で1本約21時間の見込み（1更新 約7秒 × 7,740、val-25 1回 約1,430秒 × 6、誤検出の監視 1回 約750秒 × 17）となり、引き継ぎの「1本14時間」を超えた。**結果を変えない高速化だけを入れ、14時間を超えるのは認める**（更新回数・監視の回数は spec のまま）。

## 作業場所（作ったもの・消すもの）

| もの | 場所 | 作った日時 | 消す時期 |
|---|---|---|---|
| worktree `_ptr`（branch `feat/pointer-mamba`、dev `7c18048` から） | 142 `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr` | 12/17 05:42 | 評価の後（本体にないファイルを照合してから） |
| worktree `_ptr`（`7c18048` detached、142 の変更を rsync で写し、md5 で照合） | 141 同じパス | 12/17 06:34 | 同上 |
| worktree `_dt`（`9419a8f` detached、P0 の回し直し用） | 141 `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt` | 12/17 05:39 | 07:25 に削除（中で本体にないファイルは Comet のオフラインログ16個だけで、141 本体の `comet_logs/` へ写して md5 を照合してから `git worktree remove`） |
| tmux `ptr_p0_142g0` | 142 | 12/17 05:41 | 07:21 にジョブの終了とともに閉じた |
| tmux `ptr_p0_141g0`・`ptr_p0_141g1` | 141 | 12/17 05:41 | 同上 |
| tmux `ptr_pilot_141g0`（pilot ②）・`ptr_pilot_141g1`（pilot ③）（ログ 141 本体の `runs/pointer_mamba_20261217/logs/`） | 141 | 12/17 07:21 | 08:28 にジョブの終了とともに閉じた（残ったプロセスなし） |
| tmux `ptr_train_token`（GPU0）・`ptr_train_resid_all`（GPU1）（本学習、ログ 141 本体の `runs/pointer_mamba_20261217/logs/train_141g*_*.log`） | 141 | 12/17 08:29 | `ptr_train_token` は 16:30 に①が中止の基準で止まり、ジョブの終了とともに閉じた（ログはファイルに残っている）。`ptr_train_resid_all` は 17:01 に元の②を止めて閉じた（続きは `ptr_train_resid_all_resume`）。DataLoader の残ったプロセス2つ（親が1、GPU1・②の tee の pipe を持っていた）も止め、残りなしを確認 |
| tmux `ptr_dt_lastvis`（DanceTrack の「Mamba なし」25系列、ログ `figures/2026-12-17-pointer-mamba/dt_ptr/lane_142g0_lastvis.log`） | 142 | 12/17 07:23 | 11:52 にジョブの終了とともに閉じた（25系列すべて `complete`、ログはファイルに残っている） |
| tmux `ptr_mose_lastvis`（MOSE tuning の「Mamba なし」、ログ 141 本体の `runs/pointer_mamba_20261217/logs/mose_141g2_lastvis.log`） | 141 | 12/17 08:40 | 09:49 にジョブの終了とともに閉じた（ログと出力はファイルに残っている。出力は 142 へ写し md5 一致） |
| tmux `ptr_train_last1`（③の本学習、ログ 142 本体の `runs/pointer_mamba_20261217/logs/train_142g0_last1.log`） | 142 | 12/17 12:55 | 17:02 に元の③を止めて閉じた（続きは下の `ptr_train_last1_resume`）。DataLoader の残ったプロセス（親が1）も止め、残りなしを確認 |
| tmux `ptr_bdiag_test`（分岐の診断の試し、pilot ① の checkpoint、ログ 141 本体の `runs/pointer_mamba_20261217/logs/branchdiag_test_141g2.log`） | 141 | 12/17 12:59 | 13:04 にジョブの終了とともに閉じた（残ったプロセスなし） |
| tmux `ptr_post_141g0`・`ptr_post_141g1`・`ptr_post_141g2`（学習後の評価の worker、ログ 141 本体の `runs/pointer_mamba_20261217/logs/post_141g*.log`） | 141 | 12/17 13:05 | 16:56 に閉じた（①の中止と②③の続きの回し方に合わせて作り直すため。待っているだけで、評価は1つも始めていなかった。残ったプロセスなし） |
| tmux `ptr_post_142g0`（同、ログ 142 本体の `runs/pointer_mamba_20261217/logs/post_142g0.log`） | 142 | 12/17 13:05 | 同上（16:56） |
| tmux `ptr_train_resid_all_resume`（②の続き、141 GPU2、ログ 141 本体の `runs/pointer_mamba_20261217/logs/resume_141g2_resid_all.log`） | 141 | 12/17 16:57 | 学習の確認の後 |
| tmux `ptr_train_last1_resume`（③の続き、142 GPU0、ログ 142 本体の `runs/pointer_mamba_20261217/logs/resume_142g0_last1.log`） | 142 | 12/17 17:02 | 12/18 08:08 にジョブの終了とともに閉じた（学習は完了、残ったプロセスなし） |
| tmux `ptr_train_token_resume`（①の続き、141 GPU0、ログ 141 本体の `runs/pointer_mamba_20261217/logs/resume_141g0_token.log`） | 141 | 12/18 00:08 | 学習の確認の後 |
| tmux `ptr_post_141g0`（DanceTrack ① → ①・履歴15 → MOSE ① → 分岐の診断 tuning・fit）・`ptr_post_141g1b`・`ptr_post_141g2b`（GPU1・GPU2 の②の worker が終わるのを待ってから、①・①・履歴15 の残りを分け合う）（ログは `post_141g*.log` に追記） | 141 | 12/18 00:08 | 評価の確認の後 |
| tmux `ptr_post_141g1`（MOSE ② → DanceTrack ②）・`ptr_post_141g2`（DanceTrack ②）・`ptr_post_142g0`（DanceTrack ③ → MOSE ③）（作り直した worker、ログは同じファイルに追記） | 141・142 | 12/17 17:03 | 評価の確認の後 |
| tmux `ptr_dt_p0off` | 142 | 12/17 06:33 | 06:53 にジョブの終了とともに閉じた（ログはファイルに残り、残ったプロセスなしを確認） |
| tmux `ptr_pilot_141g2`（最悪条件の計測 → pilot ①、ログ 141 本体の `runs/pointer_mamba_20261217/logs/pilot_141g2_token.log`） | 141 | 12/17 06:54 | 08:11 にジョブの終了とともに閉じた（残ったプロセスなし） |
| tmux `ptr_check7_141g2`（確認7・確認1の DanceTrack 部分、ログ 141 本体の `runs/pointer_mamba_20261217/logs/check7_141g2.log`） | 141 | 12/17 08:15（08:17 に作り直し） | 08:39 にジョブの終了とともに閉じた（残ったプロセスなし） |

- 142 の `_dt`（11/25 作成、12/11 の評価で使用）は今回は使っていない。
- worktree の中のリンク：`checkpoints/sam2.1_hiera_small.pt`・`runs/mose_temporal_mamba_20260930`（本体へ）、`results`（`../2025_03_aburatani_sam2/results`、`_dt` と同じ）。`sam2._C`（穴埋めの後処理）は editable install の finder で本体の `.so` が読まれる（`_dt` と同じ。sha256 `1b6fac2c6a6797e0…`）。
- コードとデータの照合（141 と 142）：DanceTrack val 25系列（25,558ファイル、一覧の md5 `03580c3b…`）、`_C.so`、small の checkpoint（md5 `51713b3d…`）、MOSE train の画像・注釈の一覧（名前と大きさ、md5 `d803d4e8…`）、`tuning_trajectories.json`（md5 `1a3fbf59…`）、`MOSE_short_clip_train_list.txt`（md5 `bd095f1d…`）が一致。

## 実装（`_ptr`、未コミット）

| ファイル | 内容 |
|---|---|
| `sam2/modeling/pointer_mamba.py`（新規） | `PointerMamba`（W_in 257→256、LN、MambaCell d_state 16・d_conv 4・expand 2、W_out 0初期化。570,112 パラメータ）、`PtrState`（ID ごとの状態）、`memory_extra`（記憶の組み立てで足すもの）、`advance`（最終予測の後に1回進める） |
| `sam2/modeling/sam2_base.py` | `pointer_mamba`・`ptr_mamba_mode` の引数。`obj_ptr_proj` 直後の `p^raw` を保持。記憶の組み立てで①（末尾に1枠、位置 t−t_v）・③（t_diff=1 の枠の差し替え）・②の読み出しの記録。最終予測の後（記憶の符号化の前）に Mamba を進め、②は保存する pointer を `p+s` にする。`reset_motion_states` で状態も消す |
| `training/model/sam2.py` | `SAM2Train.track_step` に同じ処理（訂正クリックの後、記憶の符号化の前） |
| `training/model/sam2_pointer.py`（新規） | 助走方式の学習 forward（助走は勾配なし・autocast の重みキャッシュなし → 通し直し → 後半） |
| `training/dataset/pointer_dataset.py`（新規） | 4種類のサンプル（(seed, epoch, index) で決まる）、公式の拡張（ToTensor・Normalize を除き uint8 で CPU に置き、GPU で正規化）、GT が空になったら拡張を引き直す |
| `training/pointer_index.py`・`training/assets/pointer_mamba_index.json`（新規） | fit 分割の候補の索引。件数は 12/17 の集計と一致（再出現174・短い遮蔽1,177・消えたまま364・普通2,356物体／118,298位置） |
| `training/pointer_trainer.py`（新規） | `ShortClipTrainer` を元に、後半だけの損失（フレーム数で割る）、読まれない更新の skip、`samples.jsonl`、誤検出の監視、val-25 |
| `sam2/configs/sam2.1_training/short_clip/ptr_{base,token,resid_all,last1}.yaml`・`pilot_ptr_*.yaml`（新規） | 本番の設定と pilot（`stop_after_steps: 20`、時間の計測あり） |
| `training/mose_adapter_eval.py` | pointer の checkpoint の分岐（種類は manifest と config から、checkpoint の形から組む、strict）。`--ptr-mode lastvis`（Mamba なし）・`token_hist15`（①・履歴15） |
| `scripts/main_inference_mot.py` | `--ptr_mode off/lastvis/token_hist15`、`--trainer_checkpoint` の pointer の分岐、`_run.json` に ID ごとの更新回数と、最後の Mamba の状態（`s_{t−1}`・`h_t`・`p_v`・t_v）の sha256（12/17 07:05 に追加。確認7の「一緒に処理／単独で処理」の照合用。学習には関係しない） |
| `training/check_pointer_mamba.py`（新規） | 単体確認（spec 7.） |
| `training/eval_mose_fulltrack.py` | `evaluate_track` の画像の読み込みを、8スレッドで先読み（12/17 08:12、高速化だけ）。`load_frame` は (軌跡, フレーム, 解像度, 拡張) だけで決まり、全体の乱数を使わない。`EVAL_PREFETCH_WORKERS=0` で従来どおり1枚ずつ。MOSE tuning の先頭3動画・9物体で、先読みあり・なし・12/09 の P0-thr0 の J・F・フレームごとの値・物体スコア・予測マスク417枚がビット単位で一致。0.219 → 0.165 秒/フレーム（142 GPU0 を DanceTrack と共有した状態） |

- 実装中に見つけて直したこと：bf16 の autocast は、勾配なしで bf16 に変換した重みをキャッシュし、同じ autocast の中の後半でも使い回す。そのため助走を普通に `no_grad` で回すと、後半で Mamba の Linear の重みに勾配が届かない（スモークテストで `w_in`・`w_out` などの勾配が None）。助走だけ `cache_enabled=False` にして解消した。
- 長さ：10 epoch × 774 サンプル＝7,740 更新（174 × 20 / 0.45）。val-25 は学習前と2 epoch ごと（計6回）、誤検出の監視は学習前と500更新ごと。

## 単体確認（spec 7.、12/17 06:00〜06:30、142 GPU0 の A4000。P0 の回し直しと同じ GPU を共有）

出力：142 `runs/pointer_mamba_20261217/checks/`。fp32 は TF32 を切って回した。

| 確認 | 結果 |
|---|---|
| 1 学習前の一致 | ②③（W_out=0）は MOSE tuning の3物体（42〜133フレーム、P0 の「いない」0〜114フレーム）で logit・マスク・保存する pointer が P0 と fp32 でビット単位で一致。③の読み出しは P0 の「前のフレームがいない」フレームと同じ数。①と「Mamba なし」は一致しない（logit の最大差 ①0.10〜0.32、Mamba なし 0.17〜1.08。記録） |
| 1（DanceTrack の1系列） | 学習前の①（pilot ① の checkpoint の `w_out` を0にしたもの。`w_out`=0 なら Mamba の出力は他の重みによらず0で、学習前と同じ）で dancetrack0081 を通した（141 GPU2、08:22〜08:39）。P0 との差（TrackEval、この1系列）：HOTA 43.71 → 44.87、DetA 39.10 → 38.66、AssA 49.22 → 52.44、IDF1 50.90 → 51.23、IDSW 177 → 170。足すトークンが0でも、位置 t−t_v の埋め込みつきの枠が1つ増えるだけで1系列の HOTA が約1点動く（記録） |
| 2 通し直しと逐次 | 0でない W_out（std 0.02）で、①②③×再出現・普通のサンプル、fp32 で通し直しの `s_t`・state が助走とビット単位で一致。推論の経路（1フレームずつ）の `s_t` とも一致。bf16 でも差0 |
| 3 勾配の通り道 | fp32、a−4 と a の損失それぞれで、勾配が届いた `s_t^replay` の枠が期待どおり（②：a−4 で h0−15〜h0−1 の15枠、a でも同じ15枠〔a は h0〜a−1 の後半のフレームを通して間接に読む〕、①③：h0−1 の1枠）。助走の最初の入力にも勾配が届く。②で上書きした値は助走の `p_t+s_t` と一致（二重に足していない）。memory attention が a で読んだ15枠の値が、助走の枠は `p_t+s_t^replay`、後半の枠は保存した値と一致 |
| 4(a) 打ち切りの実装 | 助走の結果を固定し、通し直し＋後半（a まで）の損失の方向微分を fp32 の中心差分と比べた。勾配の方向で相対誤差 ①0.1%・②0.04%・③1.2%（③は eps=1e-2 で閾値をまたぐ跳びあり）、勾配＋ランダムの方向で 0.02〜0.03%。ランダムの方向は差分が fp32 の損失の分解能（約1e-7）に埋もれるので判定に使わない。合格の幅は 2% |
| 4(b) 近似の大きさ（記録） | 区間18フレーム以下の短い実例（短い遮蔽2・消えたまま1・普通2）、bf16。打ち切った勾配と全区間に勾配を通した参照の cos 類似度：① 0.86〜1.00、② 0.80〜1.00、③ 1.00（読まれた2例。3例は読まれず）。cos が低いのは普通のサンプル `2d403c59`（①0.86、②0.80。②はノルムも 0.29 対 0.66）。再出現は区間が長く（最短でも25フレーム超）、全区間の勾配が A4000 に載らないので測っていない |
| 5 評価との一致 | 同じ画像・同じ箱・訂正なしで、学習の forward（助走と後半）の logit・マスク・pointer が推論の経路（`evaluate_track` と同じループ）と fp32・bf16 ともビット単位で一致。助走で残した logit はそのフレームの logit（ずれなし） |
| 6 時刻と①のトークン | `num_frames` は区間の長さ、正規化は15。①で frame h0 の記憶の末尾4トークンが `s_{h0−1}`、その位置の埋め込みが t−t_v から作られる（1行の proj と全行の proj の差 5e-7 以内）。`num_obj_ptr_tokens` 68＝4×17、RoPE をかける部分は 7×4096。t_v がないときは足さない |
| 7 進める回数 | マスク・箱・クリック＋訂正の3通りで、各フレーム1回（24フレームで24回）。**DanceTrack の部分**（[dt_check/check7_dt.sh](figures/2026-12-17-pointer-mamba/dt_check/check7_dt.sh)、141 GPU2、pilot ① の checkpoint、12/17 08:17〜08:22）：dancetrack0018 の1〜100フレームで、途中から現れる ID 7（24フレーム目〜）と ID 6（57フレーム目〜）を「一緒に」と「それぞれ単独で」処理し、MOT の出力行・最後の Mamba の状態の sha256 が一致、更新回数が 77・44（＝100 − 初出 + 1）で合格。MOT の入口は最初のフレームに物体がないと始められないので、1フレーム目からいる ID 1 を3通りとも入れた（ID 1 も3通りで一致）。初回は ID 1 を入れずに失敗した（入口の制約。記録だけ） |
| 8 データ | 種類の比率（20,000回の引き）が 0.450・0.253・0.147・0.150（再出現・普通・短い遮蔽・消えたまま）。100サンプルで、拡張の後の可視性（f0・隠れる直前・r が空でない）・空の区間・境界の規則の違反0（07:0x 終了）。公式の `RandomAffine` が「最初のフレームのマスクが空になる」として変換を飛ばした警告が5回（公式の挙動、`num_tentatives=1`） |
| 9 固定と設定 | 助走で残したテンソルに `requires_grad` なし、学習するパラメータ 570,112、SAM2 の重みに `requires_grad` なし（学習中の固定は trainer が sha256 で確認） |
| 10 ①・履歴15 | 39フレームの tuning の物体で、足したトークンが「t−15〜t−1 の入力を0の state（conv・SSM とも0）から通した値」と一致。t ≤ 15 では①と一致し、最初に差が出たのはフレーム16 |
| 11 既存の adapter | V3（`A_v3_f8_e10`）と P0（`P0_none_f8_e10`）の初期値と6フレームの出力が、`7c18048`（本体）と `_ptr` でビット単位で一致 |
| 12 分岐の診断 | [branch_diag.py](figures/2026-12-17-pointer-mamba/branch_diag.py)。12/17 12:59〜13:04 に pilot ① の checkpoint で試した（141 GPU2）：tuning の先頭4区間・fit の先頭2区間で、差し替えない複製が通常の①と r+7 までマスクがビット単位で一致（6/6）。作り直した枝は5区間で通常と違い、1区間（fit、pilot の小さい重み）で同じ。「初出から15フレーム以内」は、16フレーム以上の消失の後なので r − f0 ≥ 17 となり、どの区間にもない（その確認は起きない）。本番は学習後の①で回す |

- 確認の途中で直したのは確認のコード側だけ（期待値の誤り：②の a での間接の読み出し、③の読み出しが0回の動画の扱い、fp32 で12フレームの勾配が載らないので後半を a までにする確認用の設定）。学習のコードで直したのは、後半でも入力を記録し続けていた点（助走だけに直した。結果には影響しない）。

## 最悪の条件（spec 8.、141 GPU2 の RTX A4000、12/17 06:54〜07:06、bf16、本番の学習 forward と backward）

| 入れ方 | サンプル | 読み込み | 助走 | 通し直し | 後半 | backward | GPU の最大（alloc / backward 中 / reserved） | CPU の最大 RSS |
|---|---|---|---|---|---|---|---|---|
| ① | `c2e88575` 物体9、T=500（後半9フレーム、動画の終わりで切れる） | 135.2 秒 | 32.0 秒 | 0.97 秒 | 0.7 秒 | 3.3 秒 | 5.30 / 6.00 / 6.25 GiB | 11.0 GiB |
| ① | `c2e88575` 物体8、T=498（後半12フレーム） | 124.9 秒 | 33.2 秒 | 1.00 秒 | 0.9 秒 | 1.9 秒 | 6.91 / 7.86 / 8.15 GiB | 11.6 GiB |
| ② | 物体9、T=500 | 125.5 秒 | 30.7 秒 | 0.94 秒 | 0.6 秒 | 1.7 秒 | 5.32 / 6.00 / 6.27 GiB | 11.8 GiB |
| ② | 物体8、T=498 | 119.7 秒 | 31.3 秒 | 0.97 秒 | 0.9 秒 | 1.8 秒 | 6.91 / 7.86 / 8.20 GiB | 11.8 GiB |

- A4000（16 GB）に収まる（後半12フレームのまま。PRO 4500 への移動も後半の短縮も不要）。
- 読み込み（1枚ずつの画像の読み込みと公式の拡張、1プロセス）が約 0.25 秒/フレームで、助走（約 62 ms/フレーム）より重い。本番では DataLoader の6プロセスが並行して読むので、律速になるかは pilot の `data_wait_seconds` で見る。計測中、同じ 141 の GPU0・GPU1 では P0 の回し直しが動いていた（CPU を共有）。

## pilot（spec 8.、141 の RTX A4000、本番のコマンド＋`stop_after_steps: 20`）

run：141 本体の `runs/pointer_mamba_20261217/pilot_{token,resid_all,last1}/`。① は GPU2（07:06〜08:11）、②③ は GPU0・GPU1（07:21〜08:28）。

| 確認 | ① token | ② resid_all | ③ last1 |
|---|---|---|---|
| 学習前の val-25（P0 は 0.7885314438873465） | 0.789096（差 +0.00057、記録） | **0.7885314438873465（全桁一致）** | **全桁一致** |
| 20更新の loss・勾配が有限 | すべて有限 | すべて有限 | すべて有限 |
| 読み出しと optimizer の step | 20更新すべてで読まれ、step あり（t_v がプロンプトのフレームからあるため。読まれない場合は下の作った入力で確認） | 同左 | 読まれない更新7回（step なし、重みの初期値からの変化量が前と同じ＝重みは不変）。「読まれない → 初めて読まれる → 読まれない → また読まれる」を自然に含む |
| 最初の有効な backward | `w_out` だけに勾配（1.2e-3）、上流は0 | `w_out` だけ（1.9e-2）、上流は0 | `w_out` だけ（1.0e-2）、上流は0 |
| 2回目以降 | 上流（`w_in`・MambaCell・LN）にも勾配 | 同左 | 同左 |
| 通し直しの一致（`s`・SSM の state） | 20更新すべてで一致 | 同左 | 同左 |
| `grad_clipped` の更新 | 記録（samples.jsonl） | **13/20** | 1/20 |
| GPU の reserved の最大 | 8.1 GiB | 8.1 GiB | 8.1 GiB |
| 誤検出の監視（N=929、P0 は 127、止める線 d ≥ 47） | 学習前 d=11、20更新後 d=11 | d=0 → d=8 | d=0 → d=−4 |

- ①の「読まれない → 初めて読まれる → また読まれる」（自然には起きなかったので、spec 8 のとおり入力を作った。[pilot/check_token_unread.py](figures/2026-12-17-pointer-mamba/pilot/check_token_unread.py)、141 GPU2、出力 `runs/pointer_mamba_20261217/checks/token_unread.log`）：再出現のサンプル `01e3cec8` 物体3（T=47、h0=35）を、最初のフレームを箱のプロンプトに固定し、物体スコアの頭の出力から 1e4 を引いて回すと、読み出し0回・`loss` に勾配なし（trainer は step しない）。同じサンプルを普通に回すと、読み出し12回・`w_out` だけに勾配（1.2e-2、上流は0）。AdamW を1 step 進めてもう一度回すと、上流にも勾配（最大 2.0e-3）。合格。初回は最初のフレームがマスクのプロンプトで、logit がマスクから作られる（+10、物体スコアの頭を通らない）ため読み出しが0にならなかった（確認の作り方の誤り）。
- 学習率の群：Mamba の15個は lr 3e-4（weight decay 0.1 が7個、0 が8個）。固定している SAM2 のパラメータも optimizer の群に入っている（lr 5e-6、214個・304個）が、勾配がないので AdamW は動かさない（trainer が固定を sha256 で確認）。
- ②③のログの末尾に、20更新で打ち切ったときの DataLoader のワーカーの後片付けの例外（`_MultiProcessingDataLoaderIter.__del__`）が1つずつある。学習の終了後で、結果には影響しない。
- 時間（データ待ちを除いた1更新の秒数を h0 に回帰し、sampler の平均 h0 = 68.4 で評価）：

| | 1更新 | 助走 | 7,740更新 | val-25（6回） | 誤検出の監視（17回） | 計（先読みなし） |
|---|---|---|---|---|---|---|
| ① | 1.71 + 0.0746 × h0 = 6.81 秒 | 73.9 ms/フレーム | 14.6 時間 | 1,432 秒 × 6 = 2.4 時間 | 746 秒 × 17 = 3.5 時間 | 20.6 時間 |
| ② | 7.13 秒 | 76.7 ms/フレーム | 15.3 時間 | 2.3 時間 | 3.7 時間 | 21.3 時間 |
| ③ | 6.89 秒 | 77.9 ms/フレーム | 14.8 時間 | 2.3 時間 | 3.7 時間 | 20.9 時間 |

  - データ待ちの平均は1〜1.5秒/更新（長いサンプルで1回に十数秒）。val-25 と監視は先読みで約25%短くなる見込み。1本およそ20時間（ユーザーが14時間超えを認めた）。
- 新しい評価入口：pilot ① の checkpoint を strict に読み、MOSE tuning の1動画（4物体）が最後まで通った（各物体の Mamba の更新回数＝軌跡の長さ 36）。DanceTrack の1系列は確認7で通す。

## 本学習（12/17 08:29〜、141 の RTX A4000）

| 入れ方 | GPU | run | 開始 |
|---|---|---|---|
| ① token | 141 GPU0 | `runs/pointer_mamba_20261217/token/20261217T082903+0900_7c18048` | 08:29 |
| ② resid_all | 141 GPU1 | `runs/pointer_mamba_20261217/resid_all/20261217T082904+0900_7c18048` | 08:29 |

| ③ last1 | 142 GPU0 | 142 本体の `runs/pointer_mamba_20261217/last1/20261217T125506+0900_7c18048` | 12:55（ユーザーの承認、spec 10.） |

- 起動：[train/train_lane.sh](figures/2026-12-17-pointer-mamba/train/train_lane.sh)（A4000・`sam2` の import 元・HEAD を確かめ、コードの sha256 `8c1709b2…` を記録）。③も同じスクリプト・同じコード（sha256 `8c1709b2…`、142 の `_ptr` で計算して一致）・同じ設定（`ptr_last1.yaml` は `ptr_token.yaml` と `ptr_mamba_mode`・`condition` だけが違う）。
- 12:54 の時点（①②）：学習前の val-25 は ① 0.789096（pilot と同じ）、② 0.7885314438873465（P0 と全桁一致）。固定した重みの sha256 は両方 `2e1cb068…`。1エポック（774更新）が終わり、1,295・1,311更新まで進んだ。誤検出の監視（N=929、P0 127、線 47）：① d=11 → 13（500更新）→ −1（1,000更新）、② d=0 → **44**（500更新）→ −13（1,000更新）。②の500更新は線の手前まで上がったが、次の測定で下がった（止める条件は2回続けて線以上）。
- 15:11 の時点（①② 約2,000更新、③ 約870更新）：
  - **① の誤検出が 2,000 更新で d=247（N=929 のうち 374 フレームで logit > 0、線 47）。初めて線を超えた**。それまでは d=11 → 13 → −1 → 14（0・500・1,000・1,500 更新）。止める条件は「2回続けて線以上」なので、学習は止まっていない。次の測定（2,500 更新）でも線以上なら、学習は自分で止まる（`checkpoint_misfire_stop.pt` を保存）ので、そこで相談する。
  - **① の val-25（2エポック後、1,548 更新）は 0.7228（学習前 0.7891 から −6.6 pp）**。② は 0.7740（−1.5 pp）。val は監視だけに使う（spec 5.）。
  - 250 更新ごとの中央値：① の loss 0.64 → 1.19、Mamba の出力と pointer のノルムの比 `s_over_p` 1.1 → 2.7（最大 106）、勾配のクリップは 250 更新中 194〜239 回。② の loss 0.75 → 1.04、`s_over_p` 0.45 → 0.91、クリップ 225〜246 回。
  - ② の誤検出：d=44（500）→ −13 → 1 → 45（2,000 更新、線の手前）。③（142）：学習前の val-25 は P0 と全桁一致（0.7885314438873465）、誤検出は P0 127（141 と一致）、d=0 → 34（500 更新）。
- **16:30 に ① が中止の基準で止まった**：2,500 更新の誤検出が d=203（374 → 330 フレーム）で、2回続けて線（47）以上になった。trainer が `MisfireStop` で止まり、`checkpoints/checkpoint_misfire_stop.pt`（2,500 更新）を保存した（ほかに `checkpoint_2.pt`（2エポック、13:36）、`checkpoint.pt`（3エポック目の終わり、15:54））。レーンのログは `train exit 1`。tmux `ptr_train_token` はジョブの終了とともに閉じた。spec の中止の基準に当たったので、①の評価はせず、ユーザーに相談する（学習後の評価の worker は、①の確認に通らないので①の仕事を飛ばす）。
  - 同じ時点の ②：2,500 更新で d=83（線以上、1回目）。③：1,500 更新で d=8。
  - 実際の速さ：1エポック目の1更新の平均は約10.4秒（`train/epoch_mean_seconds`、データ待ちを含む）。pilot の見積もり（約7秒＋データ待ち1〜1.5秒）より遅く、2本を同じ 141 で並べている影響と見ている（未確認）。この速さだと1本25時間前後。

### ②③の続き（中止の基準を外して、エポックの終わりから。12/17 16:57〜）

| 入れ方 | GPU | 続きの run（元の run はそのまま残す） | 再開した checkpoint | 開始 | 捨てた更新 |
|---|---|---|---|---|---|
| ② resid_all | 141 GPU2 | 141 本体の `runs/pointer_mamba_20261217/resid_all_resume/20261217T082904+0900_7c18048_from_s2322` | 元の `checkpoint.pt`（3エポックの終わり、2,322 更新、md5 `410d118e…`） | 16:57 | 元の 2,322〜2,678 更新（元は 17:01 に止めた） |
| ③ last1 | 142 GPU0 | 142 本体の `runs/pointer_mamba_20261217/last1_resume/20261217T125506+0900_7c18048_from_s1548` | 元の `checkpoint.pt`（2エポックの終わり、1,548 更新、md5 `b07a87b9…`） | 17:02 | 元の 1,548〜1,695 更新（元は 17:02 に止めた） |

- 続きの run の作り方：[train/make_resume_dir.py](figures/2026-12-17-pointer-mamba/train/make_resume_dir.py)（checkpoint を `checkpoints/checkpoint.pt` として写し、履歴の jsonl をその更新までで切り、誤検出・val の出力を写す。`resume_from.json` に元を記録）。起動は [train/resume_lane.sh](figures/2026-12-17-pointer-mamba/train/resume_lane.sh)（`train_lane.sh` と同じ確認、設定は `ptr_<mode>_noabort`）。
- コードの変更：`training/pointer_trainer.py` に、再開したときに誤検出の P0 の値（127）と「続けて線以上」の回数を `misfire_history.jsonl` から戻す処理を足した（今までは学習の最初にしか P0 を測らないので、再開すると P0 が空になる）。コードの sha256 は `8c1709b2…` → `ab85a12f…`（141 と 142 で一致）。ログで「resumed at step 2322 (epoch 3): misfire P0 127, consecutive over 0, abort False」（③は step 1548・epoch 2）を確認。
- **学習はビット単位では再現しない**：続きの②の最初の更新（2,322）は、loss が元と同じで、勾配のノルムが少し違った（23.889 → 23.940）。その後の更新は少しずつずれ、8更新後には loss が大きく違った（55.2 と 1.31）。pilot と本学習（同じ設定、最初から）でも、最初の更新から勾配のノルムが違い、2更新目から loss がずれていた（①②とも）。bf16 の backward が非決定的なためと見ている（未確認）。続きの run も、元の run も、同じ手順の1つの実現で、どちらかが正しいわけではない。
- 23:07 の時点（中止の基準は外してある。線 47）：

| 入れ方 | 更新 | 誤検出 d（2,500 / 3,000 / 3,500 / 4,000 更新） | 線以上の回数（再開前を含む） | val-25（0 / 1,548 / 3,096 更新） |
|---|---|---|---|---|
| ② | 4,094 | 78 / 145 / 23 / 60 | 3（2,500・3,000・4,000。元の run の 2,500 も d=83 で線以上だった） | 0.7885 / 0.7740 / 0.7535 |
| ③ | 4,116 | 53 / 148 / 29 / −41 | 2（2,500・3,000） | 0.7885 / 0.7843 / 0.7718 |

  - 1更新あたり（データ待ち・監視・val を含む平均）：② 約12.5秒（141）、③ 約8.5秒（142）。終わるのは ③ 12/18 の8時前後、② 12/18 の12時前後の見込み。
- `samples.jsonl` の `delta_norm` は、プロセスが始まったときの重みからの変化なので、続きの run では再開した checkpoint からの変化になる（元の run の値とはつながらない）。

### ①の続き（12/18 00:08〜、ユーザー決定）

- 141 GPU0 の RTX A4000。続きの run：141 本体の `runs/pointer_mamba_20261217/token_resume/20261217T082903+0900_7c18048_from_s2322`（元の `checkpoint.pt`、3エポックの終わり、2,322 更新、md5 `e2b4d51b…`）。元の run（16:30 に中止の基準で止まった）はそのまま残す。捨てた更新は元の 2,322〜2,499。
- 設定は `ptr_token_noabort.yaml`（`ptr_token.yaml` に `trainer.pointer.misfire.abort: false` だけを足す）。この設定ファイルが増えたので、コードの sha256 は `722c03ea…`（141 と 142 で一致。学習のコードは `ab85a12f…` と同じ）。
- ログで「resumed at step 2322 (epoch 3): misfire P0 127, consecutive over 1, abort False」を確認（2,000 更新の d=247 が線以上なので、続けて超えた回数は1から始まる。中止しないので結果には影響しない）。
- 終わるのは 12/18 の20時ごろの見込み（②と同じ 141 で並ぶので、1更新 約11〜12秒）。

### 12/18 06:10 の時点（①②③、中止の基準なし）

| 入れ方 | 更新 | 誤検出 d（500更新ごと、線 47。再開後の run の値） | 線以上の回数 | val-25 |
|---|---|---|---|---|
| ① | 3,873 | 11, 13, −1, 14, 247 / 再開後 2,500: 10, 3,000: 238, 3,500: 119 | 4（2,000・元の 2,500（203）・3,000・3,500） | 0.7891（0）→ 0.7228（1,548）→ 0.7652（3,096） |
| ② | 6,157 | 0, 44, −13, 1, 45, 78, 145, 23, 60, 84, 175, 65, 82（0〜6,000） | 8（元の run の 2,500 の 83 を含む。続きの run だけなら7）（12/18 08:10 に数え直して訂正。06:10 の時点では9と書いていた） | 0.7885 → 0.7740 → 0.7535 → 0.7393（4,644） |
| ③ | 7,022 | 0, 34, 12, 8, 145, 53, 148, 29, −41, 35, 151, 79, 13, 129, 105（0〜7,000） | 7（12/18 08:10 に数え直して訂正。06:10 の時点では9と書いていた） | 0.7885 → 0.7843 → 0.7718 → 0.7864 → 0.7905（6,192） |

- ①の再開後の 2,500 更新は d=10（元の run の 2,500 は 203）。学習はビット単位で再現しないので、同じ更新数でも値が大きく違いうる。
- ③の val-25 は 6,192 更新で P0（0.7885）を少し上回った。②は下がり続けている。

### ③の学習の終了（12/18 08:08）

- `train exit 0`。完了の確認（[train/check_train_done.py](figures/2026-12-17-pointer-mamba/train/check_train_done.py)）：`train-complete`、最後の checkpoint の md5 `d3d3bc6c…`、10エポック・7,740 更新、固定した重みの sha256 は全6回 `2e1cb068…`。
- val-25：0.7885（0）→ 0.7843 → 0.7718 → 0.7864 → 0.7905 → **0.7855（7,740、最後）**。
- 誤検出 d（0〜7,500 更新と最後）：0, 34, 12, 8, 145, 53, 148, 29, −41, 35, 151, 79, 13, 129, 105, 100, 45（最後）。線以上は17回中8回。
- tmux `ptr_train_last1_resume` はジョブの終了とともに閉じた（残ったプロセスなし）。08:08 から 142 GPU0 で DanceTrack ③ の評価が自動で始まった（その後 MOSE ③）。

## DanceTrack の P0 の回し直し（A4000、12/17 05:41〜）

- 12/11 の P-SAM2 と同じ経路（`_dt`、`9419a8f`、`run_m1m2.py` で閾値0、bf16、穴埋めの後処理あり、`--mode sam2`）。スクリプト：[figures/2026-12-17-pointer-mamba/dt_p0/](figures/2026-12-17-pointer-mamba/dt_p0/)（`run_p0_lane.sh`、12/11 からそのまま写した `run_m1m2.py`・`check_job.py`）。
- 3レーン：142 GPU0、141 GPU0・GPU1（すべて RTX A4000、PCI 順）。系列は `claims/<seq>/where` にホストと GPU を記録。
- 06:30 の時点で8系列が完了（すべて `complete`、ログに「Skipping the post-processing」なし）。12/11 に PRO 4500 で回した 0041・0094 も A4000 で OOM なく完了。
- **25系列すべて完了**（07:21。25ジョブすべて `complete`、ログに「Skipping the post-processing」なし）。141 の出力を 142 へ写し、md5 の一致を確かめた。系列ごとのホストと GPU は [allocation.txt](figures/2026-12-17-pointer-mamba/allocation.txt)（142 GPU0 が8系列、141 GPU0 が9系列、141 GPU1 が8系列。すべて RTX A4000）。
- TrackEval（[dt_aggregate.sh](figures/2026-12-17-pointer-mamba/dt_aggregate.sh)、出力は 142 本体の `results/pointer_mamba_20261217/trackeval25/`）：

| | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| P0（12/17、A4000）COMBINED | 53.85 | 48.10 | 60.66 | 61.24 | 1,449 |
| P0（12/17）系列平均 | 56.14 | 52.60 | 60.83 | 64.58 | 57.96 |
| 参考：12/11 の P-SAM2（A4000 と PRO 4500 の混在） | COMBINED 54.18、系列平均 56.39 | | | | |

- 12/11 との系列ごとの照合：**12/11 に A4000 で回した11系列は、MOT の `.txt` がバイト単位で同じ**（12/11 と今回でホストが違う系列も含む）。**12/11 に PRO 4500 で回した14系列はすべて違う**（HOTA の差 −3.49〜+1.11、大きいのは 0019 の −3.49・0094 の −2.74・0025 の −1.26・0030 の +1.11）。GPU の機種の違いだけで、系列ごとの HOTA が数点動く。H1 の比較を同じ機種でそろえる理由になる（新しい行もすべて A4000 で回す）。
- ID の回復（[id_recovery.py](figures/2026-12-17-pointer-mamba/id_recovery.py)、226イベント）：P0 で戻れた 48件（21.2%）。消えている間に予測 A が他の GT に付いた 162件（71.7%）、窓の中で予測 A が他の GT に付いた 131件（58.0%）、窓の中で他の予測 ID が A の GT に付いた 85件（37.6%）、窓の中の A の GT があるフレームのうち予測 A が付いたのは 196/1,652（11.9%）。
- tmux `ptr_p0_142g0`・`ptr_p0_141g0`・`ptr_p0_141g1` は、ジョブの終了とともに閉じていた（ログはファイルに残っている。07:21 に残ったプロセスがないことを確認）。

## 新しい経路で Mamba を切ったときの一致（P0off）

- `_ptr` の `main_inference_mot.py --ptr_mode off` で 0081 を 142 GPU0 で回し、P0（`_dt`）の MOT の `.txt` とバイト単位で比べる（12/17 06:33 起動、[dt_ptr/run_ptr_lane.sh](figures/2026-12-17-pointer-mamba/dt_ptr/run_ptr_lane.sh)）。
- **一致**（06:53 終了、exit 0、142 GPU0 の RTX A4000）：MOT の `.txt` が P0 とバイト単位で同じ（md5 `018ced06…`）、候補の CSV も同じ。`check_job.py` は `complete`、`check_ptr_run.py` は `ptr-ok off`（Mamba の更新 0）。
- `check_job.py` の写しは、pointer の行で `_run.json` があることを異常として扱っていたので、その行だけ許すように直した（判定の他の部分は 12/11 のまま）。

## 「Mamba なし」（lastvis）の評価（A4000）

- DanceTrack val 25系列：142 GPU0 の1レーン（07:23〜11:52、tmux `ptr_dt_lastvis`）。25ジョブすべて `complete`・`ptr-ok`（ID ごとの更新回数が「最後のフレーム − 初出 + 1」）、ログに「Skipping the post-processing」なし。集計は 12:56 に [dt_aggregate.sh](figures/2026-12-17-pointer-mamba/dt_aggregate.sh)（`P0 lastvis`）で、出力は [paired_boot.txt](figures/2026-12-17-pointer-mamba/paired_boot.txt)・[id_recovery.txt](figures/2026-12-17-pointer-mamba/id_recovery.txt)・[allocation.txt](figures/2026-12-17-pointer-mamba/allocation.txt)（全行の集計のときに上書きする）。

| | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| P0 COMBINED / 系列平均 | 53.85 / 56.14 | 48.10 / 52.60 | 60.66 / 60.83 | 61.24 / 64.58 | 1,449 / 57.96 |
| Mamba なし COMBINED / 系列平均 | 54.60 / 56.66 | 48.30 / 52.90 | 62.06 / 61.50 | 62.41 / 65.57 | 1,450 / 58.00 |
| 差（系列平均、paired bootstrap 95%区間） | +0.51 [−0.34, +1.45] | +0.30 [−0.86, +1.59] | +0.67 [−0.52, +2.00] | +1.00 [−0.15, +2.21] | +0.04 [−2.88, +2.72] |

- HOTA の差は系列で上下に割れた（上がった12、下がった13。最大 +7.31 は 0025、最小 −4.17 は 0097）。参考の比較（spec の比較表では ① − Mamba なし の相手として使う）。
- ID の回復（226区間）：戻れた P0 48件（21.2%）→ Mamba なし 49件（21.7%）。消えている間に予測 A が他の GT に付いた 162 → 157、窓の中で 131 → 134、窓の中で他の予測が A の GT に付いた 85 → 90、窓の中で予測 A が付いたフレーム 196 → 180 / 1,652。
- MOSE tuning 125動画（141 GPU2、08:40〜09:49、tmux `ptr_mose_lastvis`、[mose/run_mose_row.sh](figures/2026-12-17-pointer-mamba/mose/run_mose_row.sh)、閾値0、313物体）：J&F 76.5126（P0-thr0 76.9756）、差 −0.46 pp [−1.16, +0.11]（動画単位の paired bootstrap、上がった55・下がった69動画）。集計は新しく作った [mose_boot.py](figures/2026-12-17-pointer-mamba/mose_boot.py)（12/16 の `compare_2x2.py` と同じ手順：物体 → 動画の平均 → 動画の平均、全行で物体の一覧と閾値0を確かめる）→ [mose_boot.txt](figures/2026-12-17-pointer-mamba/mose_boot.txt)。
- MOSE の再出現20区間（[mose_rescue.py](figures/2026-12-17-pointer-mamba/mose_rescue.py) → [mose_rescue.txt](figures/2026-12-17-pointer-mamba/mose_rescue.txt)）：戻れた 11/20（P0 も 11/20）、救った0・壊した0。P0 の分類は、いない判定が15フレーム続いた9・r−1 で「いる」のまま別の物体に乗らなかった8・r−1 で「いる」のまま別の物体に乗った2・直前だけいない1。

## 学習後の評価の段取り（12/17 13:05 に worker を起動）

- [post_chain.sh](figures/2026-12-17-pointer-mamba/post_chain.sh)：GPU ごとの worker。必要な学習の終了（レーンのログの「train exit」）を待ち、[train/check_train_done.py](figures/2026-12-17-pointer-mamba/train/check_train_done.py) で確かめてから（exit 0、10エポック・7,740更新、val-25 が6回で固定した重みの sha256 が1つ、誤検出の監視が2回続けて線以上になっていない・最後が `_final`、`checkpoint.pt` がある、誤検出で止めた checkpoint がない）、仕事を順に回す。確認に通らない学習の評価はしない。評価は最後の `checkpoints/checkpoint.pt`（spec 5.、モデルの選択なし）で、md5 をログに残す。
  - DanceTrack は系列ごと（`claims/<seq>`）、MOSE と分岐の診断は仕事ごと（`post_claims/`）に取り合うので、同じホストの worker で分け合う。どのレーンも A4000 でなければ止まる。
  - 141 GPU0：DanceTrack ① → ①・履歴15 → ②。141 GPU1：MOSE ② → DanceTrack ② → ① → ①・履歴15。141 GPU2：MOSE ① → ①・履歴15 → 分岐の診断（tuning → fit）→ DanceTrack の残り。142 GPU0：③の学習の後に DanceTrack ③ → MOSE ③。
  - 偽の run で待ち・確認・checkpoint の受け渡しを試した（完了なら checkpoint のパス、run がなければ止める）。
- **17:03 に作り直した**（①の中止と②③の続きに合わせて）：続きの run（`<mode>_resume/`）があればそちらを使う。完了の確認は、続きの run では「2回続けて線以上」を合否に使わず、線を超えた回数を出す。①・①・履歴15・分岐の診断の仕事は外した。141 GPU0 は使わない（①のやり直し用に空ける）。
  - 141 GPU1：MOSE ② → DanceTrack ②。141 GPU2：②の学習の後に DanceTrack ②。142 GPU0：③の学習の後に DanceTrack ③ → MOSE ③。
