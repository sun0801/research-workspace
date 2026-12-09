---
date: 2026-12-09
project: sam2-mamba-motion-tracking
type: spec-review
target: 2026-12-09-sam2mot-method1-motion-spec.md
reviewer: Codex gpt-6.2-astra（reasoning effort high、読み取り専用）
---

# 手法1を SAM2MOT に入れる spec の独立レビュー

## 第1回（2026-12-09、初版に対して）

以下はレビュアーの出力そのまま。

**判定：要修正**

トラックIDを `obj_id` に渡し、除去時にそのIDの状態だけを消す設計は、固定版 `3409907` の predictor と整合します。通常の追跡経路では、SAM2本体を変更する必要は見当たりません。  
実装前に直すべき点は、**Q-R補正が翌々フレーム以降の空間記憶から外れること**、**smoke-Mが学習済みMambaを一度も予測に使わずに通り得ること**、**既存の起動スクリプトではGの失敗が終了コードに伝わらないこと**です。  
Gの5系列は回帰検査として妥当です。性能判定では、TrackEvalの全体HOTAと系列平均HOTAの区間を区別し、マージ条件に両smokeの合格を明記してください。

以下の `tracker.py` とランナーはSAM2MOTの `54998b3`、SAM2のソースはR2が使用した固定worktreeの `3409907` を指します。[対象spec](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-09-sam2mot-method1-motion-spec.md)

| 重要度（要修正／要検討／軽微） | 該当箇所（spec の節） | 問題（根拠のファイル:行。確認済みか推測かを明記） | 修正案 |
|---|---|---|---|
| 要修正 | 背景・決めたこと2・リスク（34、50、146–147行） | **確認済み。** 通常のQ-R補正は単一マスクで `kf_score=0` を書き、preflightが元の非条件エントリを置換する。補正フレームを `f` とすると、`f+1` では直前枠が強制追加され、補正後の空間記憶とpointerが読まれる。`f+2` 以降では `kf_score > 0` に落ちるため、補正が空間記憶の過去枠に選ばれない。一方、pointerの過去枠は別ループで時刻順に選ぶ。土台のQ-R④は翌フレームまでの検査なので、この差があっても合格する。`sam2_base.py:673,898,919,1012,1309`、`sam2_video_predictor.py:529,821`、`tracker.py:328`。 | 「記憶に入れる」を「保存済みエントリのうち、各推論で読む空間記憶を選ぶ」に改め、`f+1` と `f+2` 以降の違いを書く。R2でQ-Rは25系列に23,843件あり、K/M対R2の解釈に関わる。ユーザー決定どおり補正ロジックは維持してよい。[土台の結果](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-08-sam2mot-dev-sam2-switch.md:51) |
| 要修正 | 変更対象5・smoke条件4–5（67、97–98行） | **確認済み。** Mは5観測に達する前も直前のboxを予測として重み付けできる。`fallback_mode` はその期間も `None`。したがって「strictロード・fallbackなし・選び直しあり」のすべてを満たしても、学習済みdeltaを使った証拠にならない。さらに候補記録は更新**後**のstateを載せるため、初めてreadyになった行の予測自体はwarm-up中のものになり得る。`mamba_stateful_motion_filter.py:200,333,397`、`sam2_base.py:609,634,686`。 | 同一IDで「予測前に `pending_delta` が存在し、その予測で3候補を採点した」件数をsmoke-Mで1以上とする。「SAMの第1候補」は `argmax(sam_candidate_ious)` と定義し、通常伝播の `selected_idx` と比較する。CoI削除・Q-R上書きの前に数え、対象行数も残す。 |
| 要修正 | 変更対象2・6、smoke条件1–3（64、68、94–96行） | **確認済み。** `reset_state(tr.state)` は全IDを消す。`kf_states` は `motion_states` と同じ辞書への参照なので、辞書ごと差し替える実装では参照が分かれ得る。`init_state()` も全消去するが、現行の途中追加はこれを呼ばず `_derive_state()` を使う。通常のドライバは1系列1プロセスなので、単に次の系列が成功しただけでは終了時の解放を検査できない。`sam2_base.py:151,156,311`、`sam2_video_predictor.py:50,683`、`tracker.py:380,451,999,1015`、`run_val25.sh:42`。 | 除去はgeneratorを閉じ、既存辞書で `pop(tid, None)` し、当該stateを解放する。全消去は系列境界に限定する。期待ID集合を伝播履歴から独立に作り、途中追加直後・初回通常伝播後・途中除去前後・`close()` 直後で照合する。Q-R前後では当該IDの観測履歴とoffsetが進まないことも検査する。 |
| 要修正 | 変更対象3–5（65–67行） | **確認済み。** CLI名 `kf` に対応するモデル値は **`kalman`**。`kf` や `none` を `motion_model_type` に渡すと警告後に `kalman` へフォールバックする。現行の `runtime_record()` は上書きなしでベースyamlを再composeしており、既存の `resolved_config` ハッシュだけではK/Mの実効設定を検証できない。`sam2_base.py:107,115,134`、`s4_run_qr.py:243`。 | `none → samurai_mode=False`、`kf → True/kalman`、`mamba_stateful → True/mamba_stateful` を明記し、構築後に実体と照合する。ベースyamlにないキーには `++model.<key>=...` を使う。Mはlarge yamlの `motion_*` 一式を固定する。呼出側の上書き、builder追加分込みの解決設定、構築後の `fill_hole_area=0` を別々に記録する。[builder](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/build_sam.py:119) |
| 要修正 | 回すrun・G・実施手順（77–90、133–136行） | **確認済み。** `run_val25.sh` の `REF` 既定は旧 `s4_o365`。評価は既定でval全25系列を要求し、Gの5系列・smokeの1系列では欠損扱いになる。さらに検査の終了コードをログに出したあと `log "done"` で終わる。実際のR2ログも `check exited 1` のあと `done`。逆にK/Mはmd5が変わって当然なので、検査の終了コード1だけでも完走失敗とは判定できない。`run_val25.sh:24,52,63`、`check_val25_run.py:78,89`、`eval_trackeval.py:93`。[R2起動ログ](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-08-sam2mot-dev-sam2-switch/sam2switch_r2.driver.txt:83) | Gは `REF` に**master worktree配下のR2出力の絶対パス**を指定し、`SEQS` を固定、`NO_EVAL=1` とする。Gは完走・形式PASS・5/5一致、smokeは完走・形式PASS・検査合格、K/Mは25/25完走・形式PASS・評価JSON完備をそれぞれ明示判定する。K/Mには別々の評価tracker名も割り当てる。評価器は同名の既存ディレクトリを削除する。`eval_trackeval.py:34`。 |
| 要修正 | K・Mの判定（103–114行） | **確認済み。** 既存bootstrapが推定するのは25系列を等重みにした平均差。TrackEvalの `COMBINED` はTP等を系列間で集約して再計算する別の量。現行表では、全体が正でも系列平均区間の上限が負なら「悪化」、逆向きなら「揺れ」となり非対称。`TrackEval/trackeval/metrics/hota.py:120`、`paired_boot3.py:22,29`。 | 11/26の方法を継ぐなら、改善は「全体差 > 0 かつ系列平均区間下限 > 0」、悪化は「全体差 < 0 かつ上限 < 0」。符号不一致と0を含む場合は別記する。25系列を同じ順で照合し、全比較に同じ再標本、2.5・97.5百分位、丸め前の値を使う。M−R2とM−Kを両方満たして主張するのか、個別に報告するのかも事前に決める。[既存の集計コード](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_tiny_20261126/trackeval25/paired_boot3.py:22) |
| 要修正 | マージ・実施手順（119、135–138、159行） | **確認済み。** 119行の明文条件は「G合格・K/M完走」で、両smokeの合格を含まない。現行ランナーの `status="ok"` もsmoke違反ゼロを意味しない。除去・Q-R・CoIが一度も発生しなければ「違反0」だけは成立する。`s4_run_qr.py:147,152`、`tracker.py:347,354`。 | 同一の追跡コード・SAM2固定コミットで「G合格・両smoke合格・K/M完走と評価完備」をマージ条件にする。smokeは途中除去、途中追加、通常のQ-R、CoI除外の検査件数も正であることを求める。性能の符号をマージ条件から外す方針は妥当。実行・マージの担当と委任範囲は承認時に確定する。`CLAUDE.md:220`。 |
| 要検討 | リスク・smoke-M・長系列（77–78、149–150行） | **コード経路は確認済み、今回の発生は未確認。** Mはoffsetが上限2,048に近づくと履歴からcacheを再構築する。`observe()` が現在の観測を履歴に追加したあと、再構築でその履歴を投入し、続けて同じ現在観測を1トークン投入する。0019は2,402フレームあるため、同一IDの状態が十分長く継続すればこの分岐に届く。302フレームのsmokeでは届かない。`mamba_stateful_motion_filter.py:300,322,346,372`。 | Mで上限到達・再構築の回数と対象IDを記録する。「観測ごとに必ず1トークン」とは記述しない。発生した場合は固定版の挙動として報告し、SAM2側の修正が必要かは別判断にする。 |
| 要検討 | 揺れの参考・Gの解釈（71、90、113、119行） | **既存JSONで確認済み。** R2−R1は全体 **+0.0320**、系列平均 **+0.1493**、系列差の標本SD **1.9777**。R1/R2のtorch・venvは共通で、主な変更は追跡コードとSAM2実装。R1には `loguru` のパス追加もある。同一設定の反復分散を測った値ではない。5系列のmd5も残り20系列の同一性までは示さない。`2026-12-08-sam2mot-dev-sam2-switch.md:30,38,61,69`。 | R2−R1は「実装切替に対する感度の参考」として同じ列構成で表示し、改善閾値には使わない。Gの結論は「指定5系列のMOT出力がバイト一致」とする。G不一致時は、同じ現環境で旧 `59cd3ea` を不一致系列だけ照合すれば、環境変化と今回の編集を切り分けられる。 |
| 軽微 | 背景・リスク（27、31、34、150行） | **確認済み。** `tracker.py:781` はQ-Rの事前記録で、除去時の `reset_state()` は **1012行**。R2実測は20:38→23:46の**約3時間9分**。4.4時間は旧条件に基づく見積もり。tinyの54.11は5/20のポスター用runで、12/8の再実行は54.07。候補ログを持つ旧runの48.75とも区別される。`sam2switch_r0_r2.md:24`、土台spec:194、`2026-12-08-candidate-gt-coverage.md:163,168,179`。 | 行番号と所要時間を訂正する。tinyの52.71→54.11→55.52は過去runの参考値とし、runの出所、穴埋め条件、tinyの重み0.25と今回のlargeの0.15を添える。 |

### 確認して問題がなかった点

- **`obj_id` と内部indexは分離されています。** 新しい各stateの最初の物体は、外部IDの値によらず `obj_idx=0` です。box入力は受け取った `obj_id`、通常伝播は `obj_ids[obj_idx]` を `track_step` に渡し、consolidateは内部indexで走ります。初期化と途中追加では現在box入力の後にある採番を入力前へ移し、Q-Rでは既存の `tr.track_id` を渡せば成立します。boxは2点、largeの多マスク条件は0～1点なので、初期box・途中追加box・Q-R自体は動き状態を更新せず、最初の通常伝播で状態ができます。[predictorのID割当](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:119)・[通常伝播](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:609)・[多マスク条件](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:1328)
- **Mambaの時系列cacheはID別に保持できます。** フィルタ本体は重み・device・設定を共有し、履歴、`pending_delta`、`InferenceParams`、各層のcacheはstateごとに確保します。モデル上の `_last_candidate_debug` は呼び出しごとに上書きされるので、記録には当該トラックの `compact_current_out["candidate_debug"]` を使えます。[cacheの確保](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/utils/mamba_stateful_motion_filter.py:266)・[トラック出力への保存](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:817)
- **CoI削除による `KeyError` や条件フレームの二重参照を、固定設定の通常経路では認めませんでした。** 非条件エントリは `.get()` してからスコアを読むため、削除済みなら飛ばします。`frame_idx-1` を候補に強制追加しても、実体がなければ空間記憶にもpointerにも入りません。条件フレームは別に選択され、R2の `max_cond_frames_in_attn=-1` では未選択の条件集合は空です。条件フレームに重なるQ-Rではpreflightが非条件側を取り除き、既存smokeもそのケースを別集計します。[空間記憶](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:898)・[preflight](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:546)・[重複時の検査](/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:815)
- **「2つの仕組み」という大分類は維持できます。** pointerの**参照時刻**はK/Mでも通常の直近時刻ループで選びますが、pointerの**中身**は選択候補のtokenに依存します。`stable_ious_threshold=0.3` は選んだ観測で動き状態を更新する条件、`min_obj_score_logits=-1` はR2でも使うマスク・物体存在判定、記憶の `obj_score>0` は別の条件です。単一マスク時のdecoder内の安定性フォールバックもR2と共通です。SAMURAIで例外になるメモリ制限は `eval_max_mem_frames` 指定または `eval_no_obj_ptrs=True` の場合で、今回の既定値 `None/False` は適合します。[候補とpointer](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:678)・[メモリ制限](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam2_base.py:838)・[単一マスク経路](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/modeling/sam/mask_decoder.py:145)
- **large yamlの選び方と `_C.so` に対するGの設計は妥当です。** 3ファイルの差分では、SAMURAI・motion設定以外の値の差はself/cross attentionの `feat_sizes` 2か所です。builderは呼出側上書きの後に後処理設定を追加しますが、motionキーとの衝突はありません。実ランナーは構築直後に `fill_hole_area=0` を設定し、predictorは `>0` の場合だけ穴埋めを呼びます。`motion=none`・adapterなし・各state一物体なら、外部ID変更からマスクやMOT行を変える演算経路も見当たりません。[largeのM設定](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/configs/samurai_mamba_stateful/sam2.1_hiera_l.yaml:121)・[構築後の設定](/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/sam2mot/tracker.py:1035)・[穴埋め分岐](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_sam2mot_pin/sam2/sam2_video_predictor.py:795)
- **基準値と系列選定は既存成果物に合っています。** R2の6指標、追跡コード `59cd3ea`、SAM2 `3409907`、マージ先 `54998b3`、M用checkpointの指定パスを確認しました。R2 manifestでは0019が最長2,402、0058が次の1,601、0026が302フレームです。0026だけでも途中追加19・途中除去16・Q-R 457・CoI除外658件があり、状態の作成・維持・除去を検査するsmoke系列として根拠があります。[R2の記録](/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot_switch/sam2mot_repro/logs/sam2switch_r0_r2.md:30)・[系列別manifest](/mnt/HDD10TB-2/aburatani/2026_05_aburatani_sam2mot/results/tracks/sam2switch_r2_59cd3ea_pin3409907/manifest_val25.json)

### 確認できなかったこと

- K/Mの実効Hydra設定、現環境でのcheckpointのstrictロード、Gのmd5一致、smokeの各イベント件数・state carry使用、0019でのcache再構築の発生有無は未確認です。今回確認したのは固定ソースと既存成果物までで、ファイル編集・GPUコマンド・追跡・学習・評価は行っていません。
- R2−R1から同一設定での再実行分散は推定できません。また、予定の3条件で判定できるのはSAMURAIを組み込んだ構成全体の差と、その構成内でのM−Kです。候補選択と空間記憶選択それぞれの寄与は、この比較からは決まりません。
### Claude の裏取り（2026-12-09）

- Q-R の補正エントリが K・M で記憶に選ばれにくくなる件：確認済み。単一マスクの出力では `kf_iou_val = 0.0`（固定 worktree の `sam2_base.py:676`）が `current_out["kf_score"]` に入り（`:1309`）、SAMURAI の記憶の選び方は `kf_score > memory_bank_kf_score_threshold`（0.0）を求める（`:907–914`）。`f+1` では直前フレームとして強制的に入るが、`f+2` 以降は選ばれない。
- `motion_model_type` の値は `kalman`（`sam2_base.py:115–140`、未知の値は警告して `kalman` に戻る）：確認済み。
- Mamba の予測は `pending_delta` がない間は直前の box をそのまま返す（`mamba_stateful_motion_filter.py:390–408`）：確認済み。
- トラック除去の `reset_state()` は `tracker.py:1012`（spec の 781 は誤り）：確認済み。
