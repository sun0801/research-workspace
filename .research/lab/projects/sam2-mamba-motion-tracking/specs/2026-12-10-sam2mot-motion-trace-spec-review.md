---
date: 2026-12-10
project: sam2-mamba-motion-tracking
type: spec-review
target: 2026-12-10-sam2mot-motion-trace-spec.md
reviewer: Codex gpt-6.2-astra（reasoning effort high、読み取り専用）
---

# 動き予測の記録を足す spec の独立レビュー

## 第1回（2026-12-10、初版に対して）

### Claude の確認（2026-12-10）

- 切り替わりの時点の指摘（最重要）を `hops.json` で確かめた。相手の run にない乗り移りのうち、最後に GT a に対応したフレームから `t*` までの間（`gap`）が 3 より大きいのは M 18/28 件・K 11/20 件で、レビューの数と一致。最大は M 187・K 137 フレーム。初版の `t*−3`〜`t*` の窓では、すでに b に乗った後の選択を見てしまう。
- 前回の M の manifest に `normal_steps`・`candidate_rows`・`reselected`・`qr_triggered`・`coi_memory_excluded` があること、前回の実行に `--qr-as-refinement` が付いていたことを確かめた（0004 で 5140・5140・1040・88・507）。

### レビュアーの出力（そのまま）

> **判定：要修正**
> 
> 通常伝播では、候補と採点時の予測 box を追加の GPU 読み出しなしで記録できます。一方、既存の `_mem_calls` では全記憶を観測できず、Q-R 補正後の記憶と同フレームの MOT 出力も区別が必要です。  
> 最も大きい問題は切り替わり時点です。`t*−3` が最後の GT a 対応より後になる例は **M 18/28 件、K 11/20 件**あり、現規則はすでに b に乗っている途中の選択を「乗り移りの原因」と判定し得ます。  
> md5 一致は既存の `hops.json` を再利用する条件として妥当です。実装前に、**どの行を観測したか、どの時点の選択に帰属できるか、どこから判定不能とするか**を固定することを勧めます。
> 
> | 重要度（要修正／要検討／軽微） | 該当箇所（spec の節） | 問題（根拠のファイル:行。確認済みか推測かを明記） | 修正案 |
> |---|---|---|---|
> | 要修正 | 解析・判定の規則（67–80行） | **確認済み。** `t* = hops.json["f"]` は、最後に a に対応した `f_prev` の後、出力が初めて b に **CLEAR 型対応**したフレーム。未対応区間を飛ばし、対応は他の出力との割当にも依存する。`gap > 3` は上記の29件で、M の 0004・track 3 には `gap=187` の例がある。窓の左端ですでに b 側なら、そこで SAM 第1候補が b でも、以前の動き主導の切り替わりを否定できない。[hops.py:49][hopdef]、[per_gt.py:77][clear]、[hops.json:4461][gap] | `t*` は照合の目印として維持し、`f_prev`、`gap`、最後の確認可能な a 側選択、最初の b 側選択を別々に出す。`f` の前後で切り替わりを観測できた例だけに開始機構を付ける。窓の左端から b、途中に欠測、既に両 run が分岐している例は、その時点の選択と開始原因を別欄にする。 |
> | 要修正 | 判定の規則・候補の「側」（71–80行） | **確認済み。** 実 GT と対象48件を照合すると、`t*` に a の有効な GT 行がない例が **M 6件、K 2件**あり、4フレームの窓全体で欠ける例も **M 4件、K 2件**ある。これを「a 側候補なし」に数えると、正解候補の欠落と GT の欠測が混ざる。また、a 側候補ありで「SAM 第1候補も選択候補も b 側だが別 index」「第1候補はどちらでもなく選択候補は b」、両側 IoU 同値が現表から漏れる。後者の実件数は未確認。[per_gt.py:21][gtread]、[hop_kinds.txt:3][kinds]、[対象 spec:71][rules] | 先に GT の有無、候補記録の有無、空 box を判定する。その後 `SAM第1候補の側 × 選択候補の側 × index変更` から分類する。b→b の index 変更は「人物側は不変」、中立→b は独立区分にできる。「候補なし」は両 GT を観測でき、a 側候補がゼロの場合に限る。同率最大は実装どおり先頭 index とし、同率だったことも残す。 |
> | 要修正 | 判定の規則・H2（77、98行） | **確認済み。** フレーム `f` では通常伝播と MOT 行の決定が先で、CoI・Q-R はその後。同じ `f` のイベントは `f` の候補選択を引き起こせない。また CoI は記憶の除外であり、発動だけでは box の飛びを示さない。[tracker.py:1235][emit]、[tracker.py:1267][order]、[tracker.py:1022][qr] | 先行イベント窓を `f−5…f−1` とし、`f` 当日は「選択後のイベント」に分ける。Q-R と CoI 成功を別フラグにし、補正前後の box、または次の予測とのずれを確認できた場合だけ「飛びへの遅れ」と読む。頻繁に発動する系列では、同トラックの通常フレームにも同じ窓を置き、近接の頻度を併記する。 |
> | 要修正 | 仮説・H1 相当・補助記録（24、78、82、97行） | **確認済み。** M は採点後に `observe`、低信頼ならトークンを消費しない `mark_unstable`、再初期化なら `reset_with_observation` に分かれる。`pending_delta` がない予測は直前の観測 box を使う。したがって「b と IoU ≥ 0.3 の選択フレーム数」は状態を b で更新した長さとは一致しない。予測 IoU が a よりわずかに高いだけでも現 H1 は成立する。K の `stable` も、状態辞書を置換する分岐では更新後の値を保証しない。[sam2_base.py:594][mselect]、[sam2_base.py:651][kselect]、[mamba_stateful_motion_filter.py:390][predict]、[同:419][unstable] | H1 の観測名を「b 側への予測先行」にする。`f` より前に、両 GT が有効な **b 側の観測**を実際に受理したか、最後の reset 以後か、その後 `pre_pending=true` の予測で a→b の順位逆転が起きたかを別欄にする。5フレーム中の有効数、絶対 IoU、差も出す。H1 と H2 の併存を残し、B は次に検証する仮説として扱う。 |
> | 要修正 | 変更対象2・記憶の読み取り（45、82行） | **確認済み。** 通常の K/M でも hook は動くが、`_WatchNonCondRecorder` が記録するのは監視中の Q-R 補正エントリだけ。smoke で全件になるのも **非条件**辞書だけで、条件フレームの空間記憶・obj_ptr は別経路を通る。また `.get` にはスコアを調べただけのアクセスが含まれる。[tracker.py:362][memhook]、[tracker.py:509][memcount]、[sam2_base.py:898][memscan]、[同:970][memuse]、[同:989][ptr] | 最小修正は補助指標を「Q-R 補正エントリの実読」に限定すること。全記憶を問いに残すなら、trace 有効時だけ条件・非条件の双方を観測し、`maskmem_features`／`obj_ptr` の実アクセスを `(track, 推論フレーム, 参照フレーム, 用途)` ごとに集約する。スコア走査は除外し、既存の Q-R 統計とも照合する。 |
> | 要修正 | 背景・変更対象2–4（19、42–48行） | **確認済み。** `_motion_after_step` は条件フレームを早期 return し、途中追加は直接 `next(gen)` を呼ぶ。box prompt は2点扱いで、この設定では単一マスク、`selected_idx=0`、動きによる採点なし。Q-R 当日の MOT 行は通常伝播の結果のまま、記憶は補正結果に置き換わり、`f+1` から通常伝播に戻る。したがって、メモリに読まれたフレームの **MOT 出力側**と**実際の記憶側**は異なり得る。[tracker.py:475][normal]、[同:718][addition]、[同:1029][qrphase]、[sam2_base.py:673][single]、[Hiera-large 設定:113][multicfg] | 行種を `normal`、`qr`、`coi`、必要に応じて初期化・途中追加に分ける。Q-R は検出 box に加え、preflight 後の確定エントリにある単一候補の box を記録し、元の通常行と結ぶ。取得不能なら理由付き欠測とする。全行を `(run, seq, track_id, MOTの1始まりframe, 行種)` で識別し、同一フレームの上書きを防ぐ。 |
> | 要修正 | 変更対象2・座標変換（46、71行） | **確認済み。** 候補は 1024² の高解像度マスク上の正画素の最小・最大 `xyxy`。空マスクには `[0,0,0,0]` が入る。MOT は動画サイズに logits を補間してから二値化し、外接矩形の幅・高さに `+1` した `xywh`。予測 box は連続値で、Q-R の検出もすでに動画座標。選択候補を縮尺変換しても MOT box と厳密一致する保証はない。[sam2_base.py:512][boxes]、[sam2_video_predictor.py:387][resize]、[mask_utils.py:26][maskbox]、[tracker.py:1056][qrbox] | 座標形式と系列ごとの `W,H,image_size` を固定する。候補の画素外周を使うなら右下を `+1` して半開区間にし、x を `W/1024`、y を `H/1024` 倍する。連続値の予測 box と動画上の Q-R 検出には別規約を明記する。過去の CLEAR 対応には元の MOT 行を使い、候補側との不一致・閾値近傍を報告する。 |
> | 要修正 | 記録の正しさ（88–91行） | **確認済み。** 照合項目は前回の両 manifest に存在するが、JSONL の総行数とは一致しない。例として M/0004 は `normal_steps=5140`、`reselected=1040`、`qr_triggered=88`、`coi_memory_excluded=507`。CoI のペア判定は 337+187 件あり、同じトラックを集合にまとめてから除外するため件数が違う。[M manifest:74][mcounts]、[同:109][mmotion]、[K manifest:109][kmotion]、[tracker.py:951][coicount] | 系列別・行種別に、通常行＝`motion_stats.normal_steps`、複数候補行＝`candidate_rows`、最初の SAM argmax と別 index の行＝`reselected`、採点あり＝`predicted_rows`、Q-R 成功＝`qr_triggered`、CoI 成功／失敗＝`coi_memory_excluded`／`coi_skipped_cond_frame` と照合する。対象8組では `candidate_rows=normal_steps`、CoI 条件フレームスキップは全て0。重複キー、候補配列長、index 範囲、重み付き argmax の一致も確認する。 |
> | 要修正 | md5・マージ条件（33、90、104行） | **確認済み。** 前回 G が確認したのは `motion=none` の5系列の MOT バイト一致。K/M の再実行決定性はここからは言えない。md5 の対象は書き出した MOT 行で、候補・記憶・未出力ステップの同一性までは検査しない。再現 repo は新フラグ OFF の回帰を1系列以上求めている。[前回結果:19][oldg]、[detections.py:54][writer]、[CLAUDE.md:165][off] | 8出力の md5 一致を旧 hops 利用の必須条件として残す。不一致時は「旧出力を再現できず、帰属不能」で停止し、差分・runtime・trace を保存する。実装起因との断定は保留する。trace OFF の回帰をマージ条件と許可 run に明記し、同一設定で ON/OFF を比較できるようにする。 |
> | 要検討 | 解析の読み方・期待結果（93–100、133–141行） | **確認済み。** 問いはイベントの件数割合、判断表の主条件は `stay` 加重割合。「明らかに高い」「多い」と分母が未定義。`stay` は未対応の穴を飛ばして数えた b へのマッチ数で、AssA 損失への寄与ではない。対照0073も28/20件に含まれ、同じ track の反復イベントもある。局所的な順位逆転は確認できても、過去の記憶や分岐を含む追跡全体の因果は識別できない。[hops.py:54][stay]、[hops.py:88][other]、[summary_hops.txt:3][summary]、[対象 spec:97][decision] | 下落3系列を主集計（M 25件、K 18件）、0073を対照（M 3件、K 2件）として別掲する。件数を主、`stay` 加重を副とし、分子・全件・判定可能件数を併記する。判定不能を含む上下限、系列別・長い1件を外した感度、IoU・時間窓の感度条件を事前指定する。B/C/D の選択条件を数値化できなければ、観測から支持される次の比較までを書く。特に重み C は目的にあるが判断表に対応行がない。 |
> | 要検討 | 実行・実施手順・任せ方（56–63、117–131行） | **確認済み。** 前回は `--qr-as-refinement` を明示しており、省略すると Q-R の条件が変わる。wrapper は既存 `.txt` のある出力先を拒否し、`NO_EVAL=1` でも全長・md5 の検査を行う。100フレーム試行は全長検査に通らず、wrapper の最後の `done` も合格を意味しない。[前回 manifest:4][cmd]、[s4_run_qr.py:331][qrflag]、[run_val25.sh:31][wrap]、[check_val25_run.py:46][check] | K/M の引数に `--qr-as-refinement`、完全な系列名、絶対 `REF`、新 worktree の runner／`PYTHONPATH` を明記する。100フレーム試行は専用出力先とし、100到達・行種・内容で判定する。本番は `check_run.json` の `complete`、`validate_pass`、各 `md5_match` を読む。trace も系列ごとに `.partial` から確定し、中断・再試行で古い行を混ぜない。 |
> | 軽微 | 背景・診断資料の引用（17–19行） | **確認済み。** 親診断の 0004/M は、対応なし8件に対して「交差5・a消失2・重なりなし2」と合計が9件。詳細分類ファイルでは 4・2・2。「交差」は直前10フレームの最大 IoU で数える指標もあり、`t*` 当日の可視状態と区別が要る。[診断本文:69][diag]、[hop_kinds.txt:18][kind4]、[hops.py:59][gtiou] | 28/20件の母集団は維持し、内訳を引用するときは「直前区間での交差」と「当日の排他的な分類」のどちらかを明記する。 |
> 
> ### 確認して問題がなかった点
> 
> - **指定した候補情報の直列化は CPU 側で完結する。** 候補座標の `.item()`、スコアの `.cpu().tolist()`、index・状態の `int`／`bool` 変換はすでに SAM2 内で行われ、predictor はその辞書を確定エントリに渡す。`pre_pending` も `next(tr.gen)` の前に作る Python の真偽値。既存値をその場で直列化するために、推論の再呼び出し、乱数、追加の tensor 同期は要らない。Q-R 前のエントリ有無は辞書の membership、CoI 成否は既存の1回の戻り値で足りる。[sam2_base.py:536][raw]、[同:686][debug]、[sam2_video_predictor.py:817][compact]、[tracker.py:462][pending]
> - **`kf_pred_bbox` は K/M とも、そのフレームの候補を実際に採点した更新前予測。** M は予測を保存してから加重 argmax、次に観測更新を行う。K も `kf.predict` の結果を保存してから採点・更新する。初期化・再初期化で予測が `null`、採点配列が空になるのは正常。M で学習済み予測が使われたかは `pre_pending` と実際の採点の両方で区別できる。[sam2_base.py:625][predm]、[同:657][predk]、[tracker.py:496][reselect]
> - **コミット・主要設定・基準出力は整合する。** Git で指定 worktree の `28d4085`、`dev` の `00d2412`、固定 SAM2 の `3409907` を確認した。実行コミット `3694539` から `dev` までの `sam2mot_repro/` の差分は実行ログ1件のみ。前回の HOTA、重み 0.15、閾値 −1、構築後の `fill_hole_area=0`、M の checkpoint も記録と一致する。`run_val25.sh` は追加引数を runner に転送するため、フラグ転送のための変更は不要。[前回結果:34][config]、[前回結果:58][hota]、[M manifest:1839][resolved]、[run_val25.sh:45][forward]
> - **M 28件・K 20件は再確認できた。** 正確な抽出条件は `stay >= 20 and not other`。`other` は相手 run の全 hop から、±15フレーム・同じ2人・方向不問で判定し、相手側に `stay >= 20` は要求しない。この定義を固定すれば再現できる。[hops.py:88][other]、[同:104][filter]
> 
> ### 確認できなかったこと
> 
> - trace は未実装のため、実際の8出力の md5、行の取りこぼし・重複、追加 hook の副作用、書き出し時間、約40分の見積もりは未確認です。
> - 48件のどれが動き主導か、補正後の記憶がどちらの人物を表すか、状態汚染が起きたかは既存成果物からは確定できません。特に、全出力が一致しても、新しい trace の時刻・座標・記憶参照が正しいかは別途検査が必要です。
> - 査読はソース、Git 履歴・差分、既存 JSON・GT の読み取りと集計だけで行いました。ファイル編集、GPU コマンド、追跡・学習・評価の実行は行っていません。
> 
> [hopdef]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:49
> [clear]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/per_gt.py:77
> [gap]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.json:4461
> [gtread]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/per_gt.py:21
> [kinds]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hop_kinds.txt:3
> [rules]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:71
> [emit]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1235
> [order]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1267
> [qr]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1022
> [mselect]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:594
> [kselect]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:651
> [predict]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:390
> [unstable]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:419
> [memhook]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:362
> [memcount]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:509
> [memscan]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:898
> [memuse]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:970
> [ptr]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:989
> [normal]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:475
> [addition]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:718
> [qrphase]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1029
> [single]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:673
> [multicfg]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/configs/sam2.1/sam2.1_hiera_l.yaml:113
> [boxes]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:512
> [resize]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:387
> [maskbox]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/mask_utils.py:26
> [qrbox]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1056
> [mcounts]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:74
> [mmotion]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:109
> [kmotion]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_K_3694539/manifest_val25.json:109
> [coicount]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:951
> [oldg]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-sam2mot-method1-motion.md:19
> [writer]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/detections.py:54
> [off]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/CLAUDE.md:165
> [stay]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:54
> [other]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:88
> [summary]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/summary_hops.txt:3
> [decision]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:97
> [cmd]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:4
> [qrflag]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/s4_run_qr.py:331
> [wrap]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/run_val25.sh:31
> [check]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/check_val25_run.py:46
> [diag]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-sam2mot-method1-m-drop-diagnosis.md:69
> [kind4]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hop_kinds.txt:18
> [gtiou]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:59
> [raw]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:536
> [debug]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:686
> [compact]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:817
> [pending]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:462
> [predm]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:625
> [predk]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:657
> [reselect]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:496
> [config]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-sam2mot-method1-motion.md:34
> [hota]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-sam2mot-method1-motion.md:58
> [resolved]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:1839
> [forward]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/run_val25.sh:45
> [filter]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:104
## 第2回（2026-12-10、第2版に対して）

### Claude の確認（2026-12-10）

- 座標の整合の指摘を前回の manifest で確かめた。通常の伝播の数に対する MOT の書き出し行の割合は、M で 0014 0.930・0063 0.951・0004 0.995・0073 0.979、K で 0014 0.933・0063 0.968・0004 0.995・0073 0.970。「通常の行の 99% 以上」は正しい記録でも通らない。
- `mamba_stateful_motion_filter.py` で、`observe` が `last_update_reliable = True`、`mark_unstable` が `False` を立てることを確かめた（観測を受け取ったかは `stateful_step` の差より `last_update_reliable` で読む方がよい、という指摘と合う）。

### レビュアーの出力（そのまま）

> **判定：要修正**
> 
> 第2版で、対象48件の定義、主集計と対照の分離、Q-R・CoI の時間順、記録 OFF の回帰は明確になりました。  
> 実行前に直すべき点は、**M の観測受理を別フレームの `stateful_step` で判定していること**と、**正しい trace でも通らない座標検査**です。0014/M では、全通常行に対する MOT 行の割合は最大でも 93.0% です。  
> また、`f_prev` の時点ですでに出力 box が b に近い実例があります。第2版の `f` で確認できる局所的な候補選択を、乗り移りの始まりに帰属できる条件が必要です。
> 
> | 重要度（要修正／要検討／軽微） | 該当箇所（spec の節） | 問題（根拠のファイル:行。確認済みか推測かを明記） | 修正案 |
> |---|---|---|---|
> | 要修正 | 付帯の印「b 側の観測で状態を更新」（115行） | **確認済み。** `stateful_step` は**当該行の処理後**の `seqlen_offset`。次行との差は次行の処理を表す。同じ行の前後差に直しても、最初の4観測は受理しても offset は 0、5観測目で履歴をまとめて処理する。`mark_unstable` は観測を受理せず、`reset_with_observation` は新しい履歴の第1観測を受理する。上限での cache 再構築は履歴を使い続けながら offset を下げる。`fallback_mode` はこの実装では `None`。対象4系列の旧 M の上限再構築は0回だが、ウォームアップ時の誤判定は残る。[sam2_base.py:594][mb]、[同:695][debug]、[filter:200][fd]、[同:315][cache]、[同:357][obs]、[同:410][reset] | M の通常行では、当該行の `last_update_reliable` で受理を判定する。現在の分岐なら、予測 box なしは reset＋初回受理、採点あり・reliable は継続受理、採点あり・unreliable は `mark_unstable`。最後の reset 行を新しい履歴に**含める**。cache 再構築は別フラグにできる。`f` で学習済み予測を使ったかは `pre_pending` と実際の3候補採点で別掲する。 |
> | 要修正 | 同・K の扱い（115行） | **確認済み。** K も毎回は観測更新しない。初期化は `initiate`、採点後の選択候補の SAM IoU が閾値を超えたときは `update`、それ以外は `stable=0` として観測を取り込まない。初期化・更新時には辞書を置換するため、`candidate_debug.stable` が更新後の値を指す保証もない。[sam2_base.py:651][kb]、[同:698][debug] | 「b 側を選んだ回数」と「b 側の観測を採用した回数」を分ける。後者を K でも比較するなら、通常行で `initiate`・採点後更新・低信頼スキップを区別する。更新後の確認には `motion_states[track_id]` の Python 値を使える。 |
> | 要修正 | 判定のフレーム `f`（89–101行） | **既存出力で確認済み。** CLEAR の a 対応は、出力 box が b より a に近いことを保証しない。対象48件の `f_prev` で、旧 MOT box の IoU が a より b に高い例は **M 7件、K 2件**。0014/M・track 2 の GT 3→5 では、308フレームで a に対応していても IoU は **a 0.549、b 0.975**。これは MOT box の実測で、未記録の選択候補については未確認。区間内で一度 b 側に出て a 側へ戻る場合も、最初の b が `t*` の乗り移りにつながるとは決まらない。[hops.json:1812][hop308]、[MOT:3665][mot308]、[GT:3318][gt3]、[GT:5352][gt5]、[per_gt.py:77][clear] | `f_prev` 自身の選択候補の側、最後に確認した a 側、最初の b 側、そこから `t*` までの a 側への復帰を記録する。左端ですでに b、途中に判定不能区間、または一時的な b の後に復帰した例には、`f` 当日の選択分類を残し、開始原因は未確定とする。 |
> | 要修正 | 候補の側・分類表（91–110行） | **規則の重複と未定義を確認済み。** a 側候補ゼロで「第1候補 b→別 index の b」なら106・108行の両方、「中立→b」なら106・110行の両方に入る。また、93行の b 側判定には a との比較が必要なのに、100行では a が見えない時点にも `f` を置く。旧 `t*` で a の有効 GT 行がない例は M 6件・K 2件。GT の有効条件も明文化したい。[対象spec:93][side]、[同:104][classes]、[per_gt.py:21][gtload] | 分岐順を固定する。例として、まず区間中の行・GT の有無を調べ、b だけが有効で b の IoU が閾値以上なら「a 不可視・b と重なる」とする。両 GT 有効なら a 側候補ゼロを先に確定し、**残りだけ**を第1候補の側と index で分類する。b の中の付け替え等も残したければ別の属性にする。GT は旧診断と同じ有効行を使う。 |
> | 要修正 | 座標の整合（67・145–146行） | **旧 manifest で不成立を確認済み。** 通常行は出力可否を決める前に数える。一方、MOT は状態・マスク面積等を通った行だけに書き、初期化・途中追加当日の行も含む。0014/M は `normal_steps=15177`、`rows_written=14113`。すべての MOT 行を通常行と仮定しても 92.99%。同様に **0014・0063・0073 は K/M とも** 99% に届かない。対応のある行に限定しても、候補と MOT は別解像度で補間・二値化するため、IoU 0.9 未達だけで換算誤りとは断定できない。[M manifest:363][rows]、[同:380][steps]、[tracker.py:1235][emit]、[predictor:387][resize] | ① キーとフレーム換算、② 通常行のうち MOT に出た件数、③ 両方にある同一 `(run, seq, track_id, mot_frame)` での IoU 分布、を分ける。出力済みの動画座標 box と MOT 行の一致は厳密に検査できる。縮尺変換した候補との「0.9・99%」は分母を明記し、未達時は小さい box・境界・補間・キーずれの内訳を調べてから原因を決める。 |
> | 要修正 | 行数・配列の照合（141–144行） | **確認済み。** `normal_steps`、`candidate_rows`、`reselected`、`predicted_rows` は `sequences[seq].motion_stats` 内。`qr_triggered`、`coi_memory_excluded`、`coi_skipped_cond_frame` は `sequences[seq]` 直下。`predicted_rows` は複数候補かつ予測 box あり。未採点の正常行では `kf_candidate_ious`・`weighted_scores` は `[]`。また CoI の `False` は「非条件辞書に無い」であり、関数自体は条件辞書への所属を確認しない。[M manifest:79][mcounts]、[同:109][mmotion]、[tracker.py:496][counts]、[同:829][exclude]、[sam2_base.py:546][empty] | JSON の階層を明記する。通常の SAM box・SAM IoU は長さ3、動き IoU・加重得点は採点ありで3、なしで0。加重得点は**先頭 argmax の index**を照合する。CoI は戻り値と条件辞書への所属を別々に記録し、旧カウンタには戻り値で照合する。対象8組では `candidate_rows=normal_steps`、`coi_skipped_cond_frame=0`。 |
> | 要修正 | 付帯の印・B1/B2 の読み（114–119・154–155行） | **定義上確認済み。** `f` は区間最初の b 側選択なので、同じ側規則を使うと、完全に観測できた `(f_prev,f)` 内での「先行する b 側選択」は定義上0件。30フレーム指標が拾えるのは主に `f_prev` 以前で、長い gap ほど機会が減る。さらに「Q-R 検出と補正前候補の IoU < 0.5」が示すのは入力との差で、補正結果の移動量や次の予測の遅れは測っていない。[対象spec:97][first]、[同:115][marks]、[tracker.py:1029][qr] | `f_prev` 以前の受理済み b 観測と、`f` から `t*`・滞在区間にかけての b 観測を別集計にし、観測可能フレーム数を添える。Q-R は補正前候補・補正後候補・次の採点時予測の IoU を対応づける。検出との差だけが取れた例はその名称で報告し、B2 の「予測が追いつかない」は未判定とする。 |
> | 要修正 | 判断表・止まる条件（150–158・190行） | **規則上確認済み。** 「同上」が予測先行半数まで引き継ぐと C 行は成立しない。共通条件だけを指すとしても、予測先行と Q-R の飛びがともに半数以上なら B1/B2 が重なる。**30%以上50%未満は最終行で受けられる**が、差20ポイント未満や上下限の逆転を含めて明示されていない。欠測が多い場合、判定可能例の30%未満から全イベントの直接原因を否定できない。[対象spec:148][decision]、[同:190][stop] | 共通条件を独立に書き、その下を「予測先行のみ／Q-R のみ／両方／どちらも半数未満／付帯情報不足」に分ける。半数の分母は主3系列の M の動き主導件数とし、有効観測不足を陰性にしない。30%ちょうどから50%未満、差不足、分母0は保留。欠測込みの各 run の範囲を `[L,U]` とし、「どの欠測割当でも M>K」は `L_M>U_K`。低率の結論を全件に広げるなら `U_M<0.30` を求め、表現は「主要な開始パターンに見えない」にとどめる。停止の「半数超」も、主集計の run 別か、a 不可視を含むかを定める。 |
> | 要検討 | Q-R の実読・補助の記録・感度（48・119–130行） | **確認済み。** `_mem_calls` にはスコア走査もあり、同じ補正エントリが複数の推論・用途で読まれる。123行の「数」は、実読の延べ回数と異なる参照元数のどちらにも読める。参照元の MOT 出力は補正前。`diverge` は GT a に対応した両 run の出力の最大200フレームの探索で、対象の0063/M・track 1・`t*=115` では `null`。感度で IoU 閾値を変えると `f` 自体も動く。[tracker.py:509][reads]、[hops.py:92][div]、[対象spec:123][aux] | Q-R 補正限定のまま、既存の entry ID 照合と `maskmem_features`／`obj_ptr` の実アクセスを使う。延べ回数と異なる参照元数、補正前出力側と補正後候補側を別欄にする。既存の空間・pointer カウンタとも照合できる。`diverge=null` は欠測とし、差の符号を固定する。閾値感度では `f` と付帯窓から再計算し、10フレーム窓で必要な有効数、最長1件を除く単位も指定する。 |
> | 要検討 | 実行・P/O-K・マージ（71–81・138–146・162・175–190行） | **確認済み。** wrapper の `REF` は**ディレクトリ**で、検査側が系列ファイル名を足す。O-K 表の `.txt` をそのまま渡すと不一致になる。P の100フレームは全長703の `complete` に通らず、wrapper は `NO_EVAL=1` でも全長・md5 検査を呼ぶ。旧 manifest の Q-R 206回・CoI 115回は0073全長の値で、先頭100での発生を保証しない。P 不合格時の後続停止もマージ条件には明記されていない。[run_val25.sh:45][wrap]、[check_val25_run.py:46][check]、[M manifest:1282][m73] | `SEQS` は P/O-K が `dancetrack0073`、T が4系列。O-K/T-K の `REF` は旧 K ディレクトリと明記する。O-K も完走・形式 PASS・1件の md5 一致・trace 未生成を確認する。P は短縮 run の manifest と同じ100フレームのカウンタで判定し、イベント0件と書き漏れを区別する。P 不合格、T のファイル欠落・形式不良・キー不正も後続停止に含める。 |
> | 軽微 | 実施手順6・診断表の訂正（182行） | **確認済み。** 0004/M の `gt_iou ≥ 0.3` は5件、排他的な `hop_kinds.txt` は交差4・a 不在2・離れている2。`t*=295` は当日 a が不在でも、窓最大 IoU は約0.420で、両集計に入る。窓の実装は `t*−10…t*` の両端込み。[hops.py:59][window]、[summary_hops.txt:8][sum]、[hop_kinds.txt:18][kinds] | 排他的内訳を 4/2/2 とし、「当日不在を先に分類」と明記する。窓最大で交差した5/8は独立した指標として残す。 |
> 
> ### 確認して問題がなかった点
> 
> - **対象件数と基準値。** `hops.json` の `stay >= 20 and not other` を再集計し、0014・0063・0004・0073 の順に M は **10・7・8・3**、K は **8・3・7・2**。主は **25/18**、対照は **3/2**、合計は **28/20** で一致した。`other` は相手 run の全 hop から同じ2人・向き不問・±15フレームで判定する。HOTA の R2 68.86、K 70.06、M 69.78 と対象3系列の差も前回結果どおり。[hops.py:88][other]、[手法1結果:58][result]、[同:94][seqresult]
> - **フレーム換算と途中追加。** `mot_frame = frame_idx + 1`。runner は tracker の `frame_id` をそのまま writer に渡す。途中追加で直接 `next(gen)` するのは追加当日の条件フレームだけで、登録後は翌フレームから既存トラックと同じ `_advance → _motion_after_step` を通る。51行はここまで確定事項として書ける。以後の通常行の欠落は記録不良として検出できる。[tracker.py:726][add]、[同:1193][loop]、[同:475][after]、[s4_run_qr.py:132][writer]
> - **Q-R 補正後の box は追加 GPU 計算なしで取得できる。** この設定の box prompt は2点扱いで単一候補になる。`candidate_debug[0]["selected_sam_bbox"]` は Python 値で、predictor の compact output に残り、preflight が同じ `out` を確定辞書へ格納する。通常の refinement では preflight 後の非条件エントリから読める。これは補正後の **1024座標の候補 box** なので、61行の候補規約で変換する。Q-R・CoI 当日を先行原因から外したこと、記憶の対象をユーザー決定どおり Q-R 補正に限ったことも妥当。[sam2_base.py:705][box]、[predictor:817][compact]、[同:529][preflight]、[tracker.py:1072][qrpost]
> - **`check_run.json` の項目名と OFF 回帰の趣旨。** トップレベルの `complete` と `validate_pass`、`per_seq[*].md5_match` は実在する。トップレベルの `md5_match` は一致**件数**なので、T ごとに対象系列名の集合が4件と一致し、各行が真であることを読む。O-K を T-K にも含まれる0073に置く設計は、リポジトリの OFF 回帰条件に合う。md5 不一致時に旧 hops での解析を止め、原因を trace 実装に決めつけない修正も妥当。[check_val25_run.py:78][jsoncheck]、[CLAUDE.md:165][off]
> - **コミット・設定・実装箇所。** Git で再現 worktree の `28d4085`、`dev` の `00d2412`、固定 SAM2 の `3409907` を確認した。実行時 `3694539` から `dev` までの `sam2mot_repro/` 差分は実行ログ1件。指定の関数・runner・wrapper は存在し、旧 manifest の `--qr-as-refinement`、Hiera-large、重み0.15、閾値−1、構築後 `fill_hole_area=0`、M の checkpoint とも一致する。wrapper は追加引数を転送できる。[旧Mのコマンド・設定][cmd]、[解決後設定:1839][config]、[run_val25.sh:47][wrap]
> 
> ### 確認できなかったこと
> 
> - 実際の選択候補がどの `f` で b 側に移るか、48件の分類、受理済み b 観測・学習済み予測・Q-R 後のずれの割合は、既存成果物からは確定できません。上記の `f_prev` の実測には旧 MOT box を使いました。
> - MOT と対応する通常行に限定した IoU 分布、P の先頭100フレームでの3行種の出現、変更後の md5・行数・実行時間は未確認です。査読はソース、Git 履歴・差分、保存済み JSON・MOT・GT の読み取りと軽い集計だけで行い、ファイル編集や GPU コマンド、追跡・学習・評価は実行していません。
> 
> [mb]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:594
> [debug]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:695
> [fd]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:200
> [cache]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:315
> [obs]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:357
> [reset]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:410
> [kb]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:651
> [hop308]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.json:1812
> [mot308]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/dancetrack0014.txt:3665
> [gt3]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/data/DanceTrack/val/dancetrack0014/gt/gt.txt:3318
> [gt5]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/data/DanceTrack/val/dancetrack0014/gt/gt.txt:5352
> [clear]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/per_gt.py:77
> [side]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:93
> [classes]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:104
> [gtload]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/per_gt.py:21
> [rows]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:363
> [steps]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:380
> [emit]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1235
> [resize]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:387
> [mcounts]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:79
> [mmotion]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:109
> [counts]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:496
> [exclude]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:829
> [empty]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:546
> [first]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:97
> [marks]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:115
> [qr]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1029
> [decision]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:148
> [stop]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:190
> [reads]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:509
> [div]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:92
> [aux]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-10-sam2mot-motion-trace-spec.md:123
> [wrap]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/run_val25.sh:47
> [check]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/check_val25_run.py:46
> [m73]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:1282
> [window]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:59
> [sum]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/summary_hops.txt:8
> [kinds]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hop_kinds.txt:18
> [other]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-sam2mot-method1-m-drop-diagnosis/hops.py:88
> [result]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-sam2mot-method1-motion.md:58
> [seqresult]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-sam2mot-method1-motion.md:94
> [add]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:726
> [loop]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1193
> [after]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:475
> [writer]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/s4_run_qr.py:132
> [box]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:705
> [compact]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:817
> [preflight]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:529
> [qrpost]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1072
> [jsoncheck]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/scripts/check_val25_run.py:78
> [off]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/CLAUDE.md:165
> [cmd]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:4
> [config]: /mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/method1_M_3694539/manifest_val25.json:1839