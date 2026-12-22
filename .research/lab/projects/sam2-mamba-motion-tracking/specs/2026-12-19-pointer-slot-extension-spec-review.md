---
date: 2026-12-21
project: sam2-mamba-motion-tracking
type: spec-review
target: 2026-12-19-pointer-slot-extension-spec.md（未承認。12/19 にユーザーが未決事項を決めた後の版）
reviewer: Codex gpt-6.2-astra（reasoning effort high、読み取り専用、`codex exec --ephemeral`）
---

# pointer の枠を増やす spec（枠拡張）の独立レビュー

## 第1回（2026-12-21）

### 判定と要約

**要修正**（要修正9件・要検討3件・軽微1件）。6条件と主の比較 `S64-15 − P0` はそのままでよいとされた。直すべき主な点は次のとおり。
- ÷(N−1) で 0〜1 に収まるのは通常の枠だけ。条件フレーム（初出のプロンプト）の pointer も同じ分母で割るので、長い系列では P0 でも 1 を超えている。
- MOSE の分母は動画の長さではなく、物体の初出からの軌跡の長さで決まる（313軌跡のうち T<64 が173、T<128 が274）。
- 単体確認2の pointer の個数の式が誤り。
- P0 の使い回しには、12/17 の本番コマンド（`run_m1m2.py`、閾値0、bf16）をそろえる必要がある。spec の「差は学習の config だけ」は、MOSE の入口を含めると誤り。
- MOSE の評価器は、過去の出力を `max(num_maskmem, max_obj_ptrs_in_encoder)` フレーム分まるごと GPU に残すので、N=128 でメモリが増える。
- 226区間のうち3区間は、最後に見えたフレームが初出（条件フレーム）で、P0 でも読めている（N=64 で新たに読めるのは 183/226）。
- ID の回復は r〜r+7 で判定するので、r で窓に入っても r+7 までに外れるものがある（N=64 で6件）。
- `time_decay.py` は帯の境目（100・300・600 フレーム目）を落とし、ID を問わない。

### Claude の確認（2026-12-21）

次の主張をコードと記録で確かめ、どれも正しかった。
- 条件フレームの pointer も `frame_idx − t` を同じ `t_diff_max` で割る（`sam2_base.py:999-1003`、`:1029`）。
- MOSE は `n = tr.length` を `num_frames` に渡す（`eval_mose_fulltrack.py:115`、`:143`）。過去の出力は `floor = idx − max(num_maskmem, max_obj_ptrs_in_encoder) − 1` より古いものだけ消す（`:161`）。
- `9419a8f..8067772` の差には `training/mose_adapter_eval.py`（+150行）と `training/eval_mose_fulltrack.py` も含まれる。
- 12/17 の P0 は `run_m1m2.py` 経由、`--autocast_dtype bfloat16 --mode sam2 --model_name small`（`dt_p0/run_p0_lane.sh:38-40`）。
- 226区間のうち、最後に見えたフレームが GT の初出のものは3区間（dancetrack0026 ID15、0035 ID5、0073 ID12）。N=64 で L ≤ 62 は185、初出を除くと183。r で入り r+7 までに外れるのは6件。
- `time_decay.py:26` の `range(lo+1, min(hi, n+1))` は 100・300・600 フレーム目をどの帯にも入れない。

確かめていないもの：MOSE の P0 の実測時間（6,072秒）、MOSE の高速化の有無の差、N=128 で A4000 に載るか（pilot で測る）。

### spec への反映（2026-12-21、ユーザーの指示「その方針で直して」）

要修正9件はすべて、要検討3件は提案どおり反映した（結論の範囲を「通常の窓を延ばした総合的な効果」に限る、主の比較を 0 と +1.0 の両方に照らす・MOSE は記述だけ、MOSE の所要時間を約1時間40分に）。軽微の1件（引数の扱い）も入口の説明に入れた。中身は spec の改訂履歴（2026-12-21）を参照。

### 依頼文

あなたは物体追跡・VOS と SAM2 の実装に詳しいレビュアーです。修士の研究の実験計画（spec）を、承認の前に独立した立場でレビューしてください。読み取りだけで、ファイルは編集しないでください。回答は日本語で。

## 対象
- spec：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md（未承認）
- 前提の見積もり：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-pointer-slot-coverage.md
- 関連の実験ログ（P0・lastvis・ID の回復の定義）：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md
- 12/18 MTG 議事録：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md
- SAM2 の実装（142 の本体、`dev`、`8067772`）：/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
  - 主に sam2/modeling/sam2_base.py（`_prepare_memory_conditioned_features` 付近）、sam2/sam2_video_predictor.py、scripts/main_inference_mot.py、training/mose_adapter_eval.py、training/mose_fulltrack.py
  - 12/17 の P0 は別コミット（`9419a8f`）で回した。比較には `git -C <repo> diff 9419a8f 8067772 -- <path>` が使える。

## 背景（短く）
SAM2 が memory attention で読む object pointer の枠（max_obj_ptrs_in_encoder=16）を推論だけで増やし（学習なし）、古い pointer に追跡に役立つ情報が残っているかを DanceTrack（主）と MOSE（副）で確かめる計画です。条件・判断基準・実装の形・GPU などはユーザーが決めた内容が spec に書かれていますが、問題があれば遠慮なく指摘してください。

## 見てほしいこと
1. spec に書かれたコードの事実（行番号、枠の数え方、時間の位置の正規化、属性を build 後に代入して効くか、SAMURAI モードを通らないか、16フレーム未満の動画の扱い、P0 からの推論経路の差）が、実際のコードと合っているか。
2. 条件の組（N=32・64・128 × 目盛り ÷15・÷(N−1)）と比較・判断基準で、問いに答えられるか。交絡、主の比較の選び方、多重比較、+1.0 HOTA の扱い、P0 の使い回しの妥当性。
3. 実装案（`obj_ptr_tpos_max_frames` の設定項目、入口の引数）で既定の動きが変わらないことを単体確認で十分に保証できるか。見落としている経路（例えば別の場所で max_obj_ptrs_in_encoder を参照する箇所、メモリやトークン数の上限、位置埋め込みの扱い）はないか。
4. ID の回復を「窓に入る区間／入らない区間」に分ける集計や、時間とともに崩れるかの集計の定義に問題はないか。
5. 実施手順・所要時間・リスクで抜けていること。

## 出力形式
- 最初に総合判定（承認してよい／要修正）と3行以内の要約。
- 次に指摘の表：| 重さ（要修正／要検討／軽微） | 指摘 | 根拠（ファイル:行、コードや記録の引用） | 直し方の案 |
- 根拠を確かめられなかった指摘は、その旨を書いてください。推測で事実を補わないでください。

### 回答（原文）

**総合判定：要修正。** 6条件と主比較 `S64-15 − P0` は維持してよいです。これで「古い通常枠を追加した追跡器の性能が変わるか」は評価できます。  
承認前に直したいのは、条件フレームを含む時間位置の説明、P0 を再現する起動条件、MOSE のメモリ見積もり、ID 回復と時間劣化の集計定義です。  
指定のコミット、保存済みの実行記録、GT と226区間を読み取り専用で照合しました。GPU での再実行とファイル編集は行っていません。

| 重さ（要修正／要検討／軽微） | 指摘 | 根拠（ファイル:行、コードや記録の引用） | 直し方の案 |
|---|---|---|---|
| 要修正 | **「÷(N−1) なら時間位置は 0〜1」は条件フレームには成立しません。** 初出プロンプトは通常窓の外でも残り、その実距離を同じ分母で割ります。長い系列では P0 もすでに 1 を超えます。`S64-N − S64-15` では、古い通常枠、直近15枠、初出プロンプトの時間位置が同時に変わります。 | [sam2_base.py:999][cond] は条件 pointer に `frame_idx - t` を使い、[同:1029][pe] は全 pointer に同じ `t_diff_max` を適用します。[spec:84][design] の「1 を超える値のせいかを確かめられる」は強すぎます。8フレーム設定は [MOSE 学習 YAML:7][traincfg] で確認できましたが、使用する公式重みの全学習での入力範囲は今回の資料から確認できません。 | 「÷N で 1 以下なのは通常枠」「÷15 で新たに 1 超となるのは追加した通常枠」と書く。同じ N の比較は**正規化方式全体の差**として報告する。pilot では条件枠と通常枠を分けて、元フレーム・距離・実効分母を記録する。 |
| 要修正 | **MOSE は「動画長」でなく「物体の初出からの軌跡長」で分母が決まります。** `T<N` の `-N` は `÷(T−1)` です。これは少数例の例外ではなく、旧 P0 の313軌跡を数えると `T<64` が173、`T<128` が274あります。 | [mose_fulltrack.py:106][trajectory] で初出以降を切り出し、[eval_mose_fulltrack.py:115][moseeval] で `n=tr.length`、同143行で `num_frames=n` を渡します。件数は [P0 の objects.jsonl][objects] の `length` を再集計しました。DanceTrack は [sam2_video_predictor.py:782][dtlength] で動画全体の長さを渡します。 | 表の分母を `-N = min(T,N)−1`、`-15 = min(T,16)−1` と明記する。`T≤16` では全条件が同じになること、`16<T<N` では `-N` の実効分母が公称値より小さくなることを両入口の確認に入れる。`T=1` は初期化だけで除算に到達しないことを確認する。 |
| 要修正 | **単体確認2の pointer 個数の期待式が誤っています。** 初出を `f0`、現在を `t>f0` とすると、1プロンプト・連続順方向追跡の通常枠は `min(t−f0−1, N−1)` 個です。例えば初出の次フレームでは、読むのは条件 pointer 1個だけです。 | [sam2_base.py:1012][collect] は通常窓を走査して `out is not None` のときだけ追加します。[sam2_video_predictor.py:546][dedup] は条件フレームと同じ時刻の通常出力を除去します。`no_obj_ptr` に置換されたフレームには出力があるので1枠使います。[sam2_base.py:718][noobj] | 個数は「選択済みの過去条件枠＋通常窓で実際に取得した出力数」で検証する。途中初出の ID を使い、`t−f0=1,16,17,64,128` で **元フレーム列とその4倍のトークン数**を照合する。bit 一致は同じ履歴・同じ距離の埋め込みで検証し、分岐後の追跡出力とは区別する。 |
| 要修正 | **DanceTrack の P0 再利用は妥当ですが、1系列の `.txt` 一致だけでは本番の比較条件を固定できません。** `9419a8f → 8067772` で指定の推論3ファイルに差がないことは確認できました。一方、旧 P0 は素の `main_inference_mot.py` を既定引数で起動していません。 | [run_p0_lane.sh:38][p0lane] は `run_m1m2.py`、`--autocast_dtype bfloat16`、`--mode sam2`、small を指定。[run_m1m2.py:46][wrapper] が閾値0を毎回設定します。素の既定は [sam2_base.py:110][defaults] の閾値 −1 と [main_inference_mot.py:567][dtargs] の fp16 です。またコミット全体には `training/mose_adapter_eval.py`、`training/eval_mose_fulltrack.py` 等の差もあり、[spec:30][diffclaim] の「差は……だけ」は誤りです。 | 「引数なし」は**新しい2引数だけを省略**する意味に限定し、旧 wrapper を含む本番コマンドを spec に載せる。全系列で閾値、bf16、重み・`_C.so`、SAMURAI 無効、後処理、正常完走を記録する。その上で長く途中初出のある系列が旧 P0 とバイト一致すれば再利用し、不一致なら原因を切り分けて P0 を取り直す。 |
| 要修正 | **MOSE も P0 の入口と照合対象を明示する必要があります。** こちらの既定重みは F0 です。比較すべき P0 は 12/10 開始の A4000・125動画の run で、同名の2動画の試走もあります。 | [mose_adapter_eval.py:233][moseargs] は `args.sam2_checkpoint or DEFAULT_F0`。本番の [P0 manifest:4][manifest] は `--sam2-checkpoint checkpoints/sam2.1_hiera_small.pt --min-obj-score-logits 0 --save-predictions`、コミット `f1fa446e`。そのコミットと `8067772` の差分では、`evaluate_track` 本体は同じで、入口の `mose_adapter_eval.py` には変更があります。[P0 summary:19][summary] は313物体、125動画です。 | 本番 manifest のパス、index、物体順と prompt seed を固定する。短軌跡と長軌跡について旧 P0 とマスク・フレーム別 J/F・物体スコアを照合し、不一致時は MOSE 側の P0 も再評価する。「物体が1つの動画」は「各物体を独立に追跡し、物体平均→動画平均で評価」に直す。 |
| 要修正 | **MOSE の GPU メモリは「attention に足すトークンが約1%」から見積もれません。** N を増やすと、参照できる pointer と一緒に、評価器が GPU 上に保持する過去の出力辞書の数も増えます。 | [eval_mose_fulltrack.py:149][prune] は `out` 全体を保存し、161行で `floor = idx - max(model.num_maskmem, model.max_obj_ptrs_in_encoder) - 1` として削除します。`out` には [training/model/sam2.py:461][hires] の高解像度マスク・複数候補もあります。[mose_fulltrack.py:386][trainprune] にも同属性の参照がありますが、今回の評価で通る削除処理は前者です。DanceTrack は [predictor:790][compact] で出力を縮約・オフロードします。 | N=128 の pilot を**両入口**で実施する。MOSE は保存済み最長の300フレーム軌跡、DanceTrack は長く ID が多い系列を使い、CUDA の peak allocated/reserved、CPU RSS、完走時間を測る。OOM 時は、古い通常出力を pointer だけに縮約する変更と同値確認を別途判断する。現時点では A4000 に収まるかは未確認。 |
| 要修正 | **`L≤N−2` は「再出現フレーム `r` で最後の可視時刻が通常窓に入る」条件として正しいです。ただし「P0 にはなく、拡張で新たに読める」とは一致しません。** 226区間と GT 初出を照合すると、最後の可視フレームが初出プロンプトそのものの区間が3件あります。 | [イベント表:78][events]・109・153行の3件。例えば `dancetrack0073` の ID 12 は [GT の78フレーム][gt73] が初出で、`r=252, L=173`。N=128 の通常窓にも入りませんが、条件 pointer として P0 から読めます。N=64 の従来の `185/226` のうち2件はこの初出と重なるので、最後の可視時刻を**新たに**読めるのは `183/226` です。 | 既存の coverage は「`r` での通常窓の幾何学的被覆」として残し、「初出条件枠ですでに参照」「追加通常枠で新規参照」を別列にする。どちらも GT 上の時刻の判定であり、その pointer が本人を表していたかは未確認とする。 |
| 要修正 | **ID 回復の判定時刻と、窓に入るかを判定する時刻が異なります。** 既存指標は `r…r+7` の可視フレームで1回でも本人に割り当たれば回復です。`r` で入る pointer が、回復したフレームまで残っているとは限りません。また消失前に正しく追えていたことも要件にありません。 | [id_recovery.py:87][idjudge]。`r+k` で最後の可視時刻までの距離は `L+1+k`。保存済み226件で、N=64 の通常窓内185件のうち6件は `r+7` までに境界を越えます。窓外は N=64 で41件・11系列、N=128 で11件・5系列です。[イベント表][events] | 旧指標は比較可能性のため維持し、層名を「`r` 時点の通常窓内／外」にする。`r` 単独の正しい割当も併記する。各 N で**同じイベント集合に対する条件−P0**を計算し、分母・系列数・改善件数・悪化件数を示す。H2 の「集中」は層間の回復率差の差を系列 paired bootstrap で記述し、希少層の分母ゼロの再標本数を添える。 |
| 要修正 | **`time_decay.py` をそのまま使うと境界フレームを落とし、ID の崩れも見逃します。** | [time_decay.py:26][decay] の `range(lo+1,min(hi,n+1))` は100・300・600フレームをどの帯にも入れません。33行は GT ごとの最大 IoU で、ID を問わず、同じ予測が複数 GT のヒットになり得ます。34行は GT がない帯も `max(t,1)` により 0 と表示します。入力先も旧実験に固定されています。 | 帯を `1–100 / 101–300 / 301–600 / 601以降` と明示し、空帯は欠測にする。旧指標を「任意 ID の box 被覆率」として残し、同じ系列・帯での P0 差、GT 数、寄与系列数、一対一対応で本人 ID が合う率を併記する。長期保持による劣化を見るなら、動画の絶対時刻に加えて ID 初出からの経過時間で見る。 |
| 要検討 | **主比較と6条件は目的に合っていますが、主張できるのは枠拡張の総効果までです。** `/15` では共通する距離の位置式を保てます。一方、枠を足すと attention の重み配分が変わり、次フレーム以降のマスク記憶・pointer 自体も分岐します。lastvis との差には、個数のほか選択基準・到達距離の違いも含まれます。 | [spec:48][lastvis] の lastvis は最後の「いる」判定を距離無制限で1個追加。[memory_attention.py:74][attention] は結合後の memory 全体を key/value に使います。[12/18 議事録:85][mtg] の決定は、まず現行方式で参照枠を増やして性能を見ることです。 | 主比較は変更不要。「凍結した SAM2 で通常窓を延ばした結果」と結論する。改善しても本人の古い外観情報が原因と断定せず、改善しなくても情報が残っていないとは結論しない。機序を主張する場合に限り、同一履歴・同一枠数・同一位置で追加 pointer の内容だけを変える対照を次段に置く。 |
| 要検討 | **0 点に対する改善、実用上の +1.0 HOTA、MOSE の非劣化は別の判断です。** 主比較を事前に1つに固定した点は妥当です。副次の各95%区間は同時信頼区間ではありません。 | [spec:150][decision] は主を系列平均 HOTA の1比較に固定していますが、157行では +1.0 の解釈を「判定できなかった」ときだけに限定しています。MOSE の「悪くならない」には許容低下幅がありません。 | 主比較はどの結果でも、95%区間を **0 と +1.0 の両方**に照らして報告する。例えば `[+0.2,+0.8]` は「正の差は支持、1点改善には届かない」。残り5条件と同じ N の比較は探索的推定として扱い、最大値を事後に主結果へ昇格させない。MOSE は差と区間の記述に留めるか、非劣性を主張するなら許容幅を事前指定する。 |
| 要検討 | **11.5時間は実行枠の概算です。特に MOSE の1時間10分には別 worktree の高速化が入っています。** また、現行 DanceTrack は途中失敗でも `.txt` を残すため、ファイルの存在で完了判定すると部分結果を集計できます。 | [12/17ログ:66][prefetch] は `_ptr` で8スレッド先読みを追加。今回の [evaluate_track:122][moseeval] は逐次 `load_frame` です。実測は旧 P0 が6,072秒、lastvis が4,123秒でした。[mose_boot.json:15][timing]。DanceTrack は [main_inference_mot.py:453][partial] の `finally` で MOT を保存し、573行では出力先を相対 `results/…` としています。 | MOSE は旧 P0 実測の約1時間41分も予算に入れ、3枚同時稼働時の I/O を pilot で測る。141 に未 push の実装コミットを渡す方法、checkpoint・データ・MOSE index・本体 `runs/` への出力先を固定する。`tee` 使用時は推論の終了コード、正常終端、後処理、25系列／125動画・313物体の完備を確認してから集計する。 |
| 軽微 | **build 後の属性代入、SAMURAI 分岐、4トークン化の説明は概ね正確です。** 確認した通常経路には16固定の RoPE 上限は見当たりません。spec の RoPE 個数の参照行と、CLI を通す箇所は補足できます。 | [sam2_base.py:78][defaults]・177行が既定16と代入。[main_inference_mot.py:197][mode] が `sam2` 用設定を選び、[sam2_base.py:898][samurai] の分岐条件は `self.samurai_mode`。[small YAML:103][small] で signed・射影・過去条件のみが有効。4分割後に個数を確定するのは [sam2_base.py:1048][tokens]、RoPE 除外は [transformer.py:296][rope] です。 | 新規属性は既定 `None`、CLI 未指定時は既存属性を上書きせず、明示する N・M は2以上とする。既存の位置引数をずらさず追加し、DanceTrack の単一系列・一覧実行の両方に引数を通す。[main_inference_mot.py:578][dispatch]。実効 N/M、`samurai_mode=False`、pointer 有効を各 run に残す。 |

[cond]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:999
[pe]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1029
[design]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:84
[traincfg]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/configs/sam2.1_training/sam2.1_hiera_b+_MOSE_finetune.yaml:7
[trajectory]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_fulltrack.py:106
[moseeval]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:115
[objects]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/objects.jsonl:1
[dtlength]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/sam2_video_predictor.py:782
[collect]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1012
[dedup]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/sam2_video_predictor.py:546
[noobj]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:718
[p0lane]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/dt_p0/run_p0_lane.sh:38
[wrapper]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/dt_p0/run_m1m2.py:46
[defaults]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:78
[dtargs]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:567
[diffclaim]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:30
[moseargs]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:233
[manifest]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/manifest.json:4
[summary]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:19
[prune]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:149
[hires]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/model/sam2.py:461
[trainprune]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_fulltrack.py:386
[compact]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/sam2_video_predictor.py:790
[events]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba-counts/dancetrack_events.jsonl:78
[gt73]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val/dancetrack0073/gt/gt.txt:7647
[idjudge]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/id_recovery.py:87
[decay]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/time_decay.py:26
[lastvis]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:48
[attention]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/memory_attention.py:74
[mtg]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md:85
[decision]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:150
[prefetch]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md:66
[timing]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/mose_boot.json:15
[partial]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:453
[mode]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:197
[samurai]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:898
[small]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/configs/sam2.1/sam2.1_hiera_s.yaml:103
[tokens]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1048
[rope]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam/transformer.py:296
[dispatch]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:578
## 第2回（2026-12-21、第1回を反映した版に対して）

対象：第1回の指摘を反映した spec（未承認）。修正前の版、第1回の記録も渡した。レビュアーは Codex gpt-6.2-astra（reasoning effort high、読み取り専用、第1回とは別のセッション）。

### 判定と要約

**要修正**（新しい指摘：要修正6件・要検討1件・軽微1件）。第1回の13件の反映は、十分5件・不十分7件・誤り1件（12/22 訂正。当初「十分6・不十分6」と書いたのは数え誤り）。6条件と主の比較はそのままでよく、実際の分母の式と N=64 の新規参照 183/226 も確かめられた。残る主な点：
- DanceTrack の checkpoint と出力先が作業ディレクトリからの相対パスなので、worktree で回すと本体の `runs/` に出ない。
- MOSE の単体確認4で抜き取って回すと、prompt の seed（`1000003 + i`）が変わり、P0 と一致しなくなる。T ≤ 16 の軌跡は2本しかない。
- ID の回復の3つの層が排他的でない（0073 ID12 が「初出の条件枠」と「窓の外」の両方に入る）。
- 単体確認3の「射影後もビット一致」は保証されない（12/17 は 5e-7 以内で確かめた）。「1 を超える値は学習で見ていない」の根拠は確認できない。
- MOSE の保持する出力は「約18倍」ではなく、長い軌跡で 19 → 131 個（約6.9倍）。
- `time_decay` は読み込み時に ID を捨て、入力先が旧実験に固定されている。一対一の対応は帯に分ける前に、フレーム全体で取る必要がある。

### Claude の確認（2026-12-21）

次の主張をコードと記録で確かめ、どれも正しかった。
- `main_inference_mot.py:209` の checkpoint、`:573` の `results/{exp_name}/...` は相対パス。
- `mose_adapter_eval.py:325` は `seed = 1000003 + i`（i は全軌跡の通し番号）。
- 3つの層を「①最後に見えたのが初出 → ②①以外で L ≤ N−2 → ③①以外で L > N−2」の順に割り当てると、N=32 が 3/113/110、64 が 3/183/40、128 が 3/213/10（合計226）。
- `time_decay.py` の `load()` は `v[2:6]` だけを保存し、`RES` は `results/pointer_mamba_20261217` に固定。
- MOSE の倍率：P0 は N=16 なので、削除直後に残る通常の出力は 18 個（＋条件1）、N=128 で 130 個（＋条件1）。第1回の反映で書いた「約18倍」（128/7）は誤り。

### spec への反映（2026-12-21、ユーザーの指示「その方針で直して」）

新しい指摘8件と、第1回の不十分・誤りの7件をすべて反映した。中身は spec の改訂履歴（2026-12-21、第2回）を参照。あわせて、141 の本体に `data`（リンク）・`checkpoints/sam2.1_hiera_small.pt`・`.venv-sam2` があり、MOSE の index の sha256 が P0-thr0 と同じ（`1cef53ce…`）ことを確かめた。

### 依頼文

あなたは物体追跡・VOS と SAM2 の実装に詳しいレビュアーです。修士の研究の実験計画（spec）を、承認の前に独立した立場でレビューしてください。これは第2回のレビューです。読み取りだけで、ファイルは編集しないでください。回答は日本語で。

## 対象
- spec（第1回の指摘を反映した版、未承認）：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md
- 第1回のレビュー記録（指摘・確認・反映の方針）：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec-review.md
- 第1回の対象だった修正前の spec：/tmp/claude-1123/s/104278657456/scratchpad/astra_slot/spec_before_r1.md
- 前提の見積もり：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-pointer-slot-coverage.md
- 関連の実験ログ：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md（P0・lastvis・ID の回復）、スクリプトは /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/（id_recovery.py、time_decay.py、dt_p0/run_p0_lane.sh、dt_p0/run_m1m2.py）、イベント表 /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba-counts/dancetrack_events.jsonl
- 12/18 MTG 議事録：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md
- SAM2 の実装（142 の本体、dev、8067772）：/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2（sam2/modeling/sam2_base.py、sam2/sam2_video_predictor.py、scripts/main_inference_mot.py、training/mose_adapter_eval.py、training/eval_mose_fulltrack.py、training/mose_fulltrack.py）。MOSE の P0 の記録は runs/short_clip/P0/eval/tuning/P0-thr0/。

## 見てほしいこと
1. 第1回の指摘（要修正9・要検討3・軽微1）が、spec に正しく十分に反映されているか。反映の仕方に誤りや新しい矛盾がないか。
2. 書き足した内容（分母 min(T,N)−1 の説明、本番の起動コマンド、単体確認1〜5、ID の回復の3つの層、time_decay の直し方、判断の書き方、所要時間）が、コードと記録に照らして正しいか、実行できるか。
3. まだ残っている、承認の前に直すべき問題。

第1回で妥当とされた点（6条件、主の比較 S64-15 − P0 など）を蒸し返す必要はありませんが、反映の結果として問題が生じていれば指摘してください。

## 出力形式
- 最初に総合判定（承認してよい／要修正）と3行以内の要約。
- 次に第1回の各指摘の反映状況の表：| 第1回の指摘 | 反映（十分／不十分／誤り） | 根拠 |
- 次に新しい指摘の表：| 重さ（要修正／要検討／軽微） | 指摘 | 根拠（ファイル:行、コードや記録の引用） | 直し方の案 |
- 根拠を確かめられなかった指摘は、その旨を書いてください。推測で事実を補わないでください。

### 回答（原文）

**総合判定：要修正。** 6条件と主比較 `S64-15 − P0` は維持してよく、実効分母の式と N=64 の新規参照 `183/226` も確認できました。  
承認前に直すべき点は、DanceTrack の実際の入出力先、MOSE の抜き取り再現時の prompt seed、ID 回復の3層の重複、メモリ倍率と時間位置の説明です。  
修正前後の spec、指定コミット `8067772`、保存済み P0、イベント表と GT を読み取りだけで照合しました。GPU での一致・ピークメモリ・141 での実行は未検証です。

### 第1回の各指摘の反映状況

| 第1回の指摘 | 反映（十分／不十分／誤り） | 根拠 |
|---|---|---|
| 要修正1　条件フレームを含む時間位置 | 不十分 | 条件枠も実距離を同じ分母で割ること、同じ N の比較は正規化方式全体の差になることは正しく反映。ただし参考表に「範囲は学習と同じ 0〜1」が残り、本文と矛盾する。[spec:93][s93]、[spec:102][s102] |
| 要修正2　MOSE の実効分母 | 十分 | `-N` は `min(T,N)−1`、`-15` は `min(T,16)−1`。DanceTrack は動画長、MOSE は初出からの軌跡長を渡す。313軌跡を再集計し、`T<64` は173本、`T<128` は274本。`T=1` は初期条件フレームだけで除算に達しない。[predictor:782][pred782]、[eval_mose_fulltrack.py:139][eval139]、[sam2_base.py:880][base880] |
| 要修正3　単体確認2の pointer 個数 | 十分 | 1プロンプト・連続順方向なら、通常枠は `min(t−f0−1,N−1)` 個。初出の次は条件枠1個・4トークン。`no_obj_ptr` への置換も出力辞書のエントリを消さない。元フレーム列を照合する変更は妥当。[spec:125][s125]、[sam2_base.py:1012][collect]、[predictor:546][dedup] |
| 要修正4　DanceTrack の P0 と本番起動 | 不十分 | wrapper・閾値0・small・bf16・後処理と、旧 P0 の `.txt` を照合する方針は一致。`9419a8f..8067772` の指定推論3ファイルにも差はなかった。ただし掲載コマンドを worktree で実行しても、指定された本体 `runs/` に MOT は出ない。[旧起動:38][lane]、[spec:118][s118]、[main_inference_mot.py:573][mot573] |
| 要修正5　MOSE の P0 と照合対象 | 不十分 | 12/10 の A4000・125動画・313物体、公式 small、閾値0、動画平均 J&F 76.9756 の特定は正しい。短・長軌跡だけを抜き出す単体確認4では、旧 P0 の元の index 番号を保持する手順が欠ける。[P0 manifest:5][manifest]、[P0 summary:19][summary]、[mose_adapter_eval.py:325][seed] |
| 要修正6　MOSE の GPU メモリ | 誤り | 全出力辞書を保持する点と、両入口で N=128 を測る単体確認5は正しい。新たに書いた「保持する出力が約18倍」は P0 比として誤り。長軌跡の削除後は条件枠込みで19個から131個、約6.9倍。[spec:38][s38]、[eval_mose_fulltrack.py:149][prune] |
| 要修正7　通常窓の被覆と新規参照の区別 | 不十分 | GT 初出とイベント表を照合し、初出条件枠3件、N=64 の通常窓の幾何学的被覆185件、新規参照183件を確認。ただし第3層から初出条件枠を除く記述がない。[spec:51][s51]、[spec:135][s135]、[イベント表:153][ev153] |
| 要修正8　回復判定時刻と層別比較 | 不十分 | `r…r+7` の旧指標、`r` 単独、改善・悪化件数、系列 paired bootstrap は反映済み。N=64 で `r` の窓内から `r+7` までに境界を越える6件も確認した。残る問題は3層の排他性と、H2 でどの層同士の差を取るか。[spec:136][s136]、[id_recovery.py:87][judge] |
| 要修正9　`time_decay.py` の境界・欠測・本人 ID | 不十分 | 新しい帯、GT ゼロの欠測、本人 ID 指標、初出からの経過時間はいずれも妥当。ただし旧コードは読み込み時に ID を捨て、結果の親ディレクトリも旧実験に固定する。この2点を変更対象に入れる必要がある。[spec:138][s138]、[time_decay.py:5][decay] |
| 要検討1　主張を枠拡張の総効果に限る | 十分 | attention と後続履歴の分岐、lastvis とは個数・選択基準・到達距離も異なることを明記した。12/18 MTG の決定とも整合する。比較表の「列が良いか」も「lastvis との差」にそろえると一貫する。[spec:175][s175]、[議事録:85][mtg] |
| 要検討2　0、+1.0 HOTA、MOSE 非劣化の区別 | 十分 | 主比較をどの結果でも両閾値に照らし、副次区間の非同時性を明記した。MOSE は差と区間の記述に限定。提示された3例の解釈も妥当。[spec:166][s166]、[spec:173][s173] |
| 要検討3　所要時間・完走確認・実行環境 | 不十分 | MOSE の実測は P0 が6,072.09秒、先読みありの lastvis が4,122.86秒。DanceTrack ③の4時間34分も確認でき、本評価のみ約37 GPU時間・3枚で約12.5時間は妥当な概算。完走確認は改善したが、worktree と出力先の接続が未解決。[P0 summary:9][elapsed]、[mose_boot.json:34][lasttime]、[12/17ログ:256][dttime] |
| 軽微1　CLI・SAMURAI・4トークン化・RoPE | 十分 | 既定 `None`、未指定時の属性維持、N/M≥2、単一系列・一覧の両経路、実効値の記録が入った。参照行だけ直すとよい。4分割は1039–1045行、個数確定は1048行、RoPE 除外は `transformer.py:296`。[sam2_base.py:1048][tokens]、[transformer.py:296][rope] |

### 新しい指摘・承認前に残る修正

| 重さ（要修正／要検討／軽微） | 指摘 | 根拠（ファイル:行、コードや記録の引用） | 直し方の案 |
|---|---|---|---|
| 要修正 | **DanceTrack の起動例と保存先を一致させる。** 現状では追跡自体に成功しても、集計先に結果がない可能性がある。 | `checkpoint = f"checkpoints/sam2.1_hiera_{model_name}.pt"`、`pred_folder = f"results/{exp_name}/{args.mode}_{args.model_name}"`。いずれも作業ディレクトリ相対。旧 worktree では checkpoint と `results` のリンクを用意していた。`--sam2_checkpoint` は最初の build **後**の追加ロードなので、それだけでは最初の相対パスを解消しない。[main_inference_mot.py:209][mot209]、[同:573][mot573]、[12/17ログ:48][oldlinks] | 例えば worktree を作業ディレクトリとし、`--video_folder` は本体の絶対パス、既定 checkpoint は本体へリンク、`results/pointer_slot_20261219` は本体 `runs/pointer_slot_20261219` へリンク、と具体化する。wrapper・stats・ログのパスも固定する。両入口とも `-15` は `M=16`、`-N` は M を省略、と明記する。`tee` 使用時は推論側の終了コードを保存する。 |
| 要修正 | **MOSE の単体確認4で、抜き取り後も元の seed を使う。** 対象の順番を保つだけでは、P0 再利用を誤って不合格にできる。 | `seed = 1000003 + i`。初出 box は `torch.rand` で揺らす。`T≤16` は **2本だけ**で、`b8e1ec26/1` は T=10・seed 1000172、`ee9caa47/1` は T=11・seed 1000247。最長例 `fac3378e/1` は T=300・seed 1000039。現行 CLI の `--limit-videos` は先頭動画の指定。[mose_adapter_eval.py:221][limit]、[同:325][seed]、[sam2_utils.py:188][noise]、[objects.jsonl:170][obj170]、[同:245][obj245]、[同:37][obj37] | 全 index を列挙して元の `i` を保持したまま対象だけ評価するか、保存済み `prompt_seed` を渡す。まず初出 box 座標・ラベルを照合し、次に初出後のマスクとフレーム別 J/F、初出を含む物体 logit を比較する。`T=1` は実データにないので単体確認3では1フレーム入力を使う。MOSE の起動例には必須の `--condition`、新規 `--out-dir`、旧 P0 と同じハッシュの `--index-file` も記す。[P0 summary:30][index] |
| 要修正 | **3層を排他的に定義する。** `dancetrack0073` ID 12 が「初出条件枠」と「通常窓外」の両方に該当する。 | この区間は最終可視が初出78、`r=252, L=173`。指定のどの N でも通常窓外だが、条件枠で既に読める。N=64 で今の文言どおり各層を独立に数えると `3+183+41=227` になる。[GT:7647][gt73]、[イベント表:153][ev153]、[spec:135][s135] | 「①最終可視＝初出、②①以外かつ `L≤N−2`、③①以外かつ `L>N−2`」の順に割り当てる。再集計した期待件数は **N=32 が 3/113/110、64 が 3/183/40、128 が 3/213/10**。H2 は例えば「②の条件−P0」から「③の条件−P0」を引くと固定し、①は3件の内訳を示す。旧指標は消失前の正しい割当を要求しないことも一文添える。 |
| 要修正 | **単体確認3で、時間位置の数式と射影後のビット一致を分ける。** また、使用重みの学習で「1超は未観測」とする根拠は確認できない。 | コードは全 pointer の `obj_pos / t_diff_max` に sine PE を適用し、その行列をまとめて `obj_ptr_tpos_proj` に渡す。N が変われば射影の行数も変わり得る。旧確認は「1行の proj と全行の proj の差 5e-7 以内」で、ビット一致を根拠にしていない。確認できた8フレームは MOSE 学習 YAML の設定。[sam2_base.py:1029][pe]、[12/17ログ:84][projlog]、[学習 YAML:7][traincfg] | 同じ距離・分母の正規化入力と同じ形状での PE を厳密に照合する。本番形状での射影後は別に最大差を記録し、判定するなら dtype に応じた許容差を先に決める。これは単体確認1の P0 MOT バイト一致とは別の試験。「1超」は**追加通常枠が P0 の通常枠の範囲を超える**と書き、条件枠と公式重みの学習範囲を区別する。[spec:102][s102]、[spec:126][s126] |
| 要修正 | **MOSE の「約18倍」を訂正する。** pilot を行う理由は妥当だが、現行 P0 を基準にした倍率が違う。 | `floor = idx - max(num_maskmem, max_obj_ptrs_in_encoder) - 1`、削除条件は `t < floor`。長軌跡で削除直後に残る通常出力は `N+2` 個、条件出力は別に1個。P0 は既に N=16 であり、`128/7` は比較の分母に使えない。[eval_mose_fulltrack.py:149][prune]、[P0 manifest:49][memmanifest] | 「辞書に残る出力数は長軌跡で19→131、約6.9倍。GPU ピークは単体確認5で実測」とする。 |
| 要修正 | **`time_decay` の入力と一対一対応の計算順を指定する。** 特に ID 初出からの経過時間で先に GT を絞ると、他の GT との割当競合が消え、本人一致率が変わり得る。 | 旧 `load()` は `v[2:6]` だけを保存し、`RES` は旧実験に固定。旧被覆率は GT ごとの最大 IoU。既存の `id_recovery.match` は同一フレームの全 GT・全予測を受け取り、IoU≥0.5 の一対一対応を返す。[time_decay.py:5][decay]、[同:31][decay31]、[id_recovery.py:62][match] | P0 と各条件の MOT ディレクトリを別々に渡し、旧 P0 も修正版で再集計する。各フレーム全体で `match` した後、各 GT を動画時刻または `f−f0+1` の帯に割り振る。本人一致の分母はその帯の全 GT box、GT ゼロは欠測とし、系列平均を出す場合は同じ寄与系列で P0 と対にする。 |
| 要検討 | **P0 不一致時に、再取得で解決する場合と実装を直す場合を明記する。** | 単体確認1は「新引数省略」と「明示16/16」の両方を旧 MOT と比較し、不一致なら P0 を回し直す手順。新しい2通りが互いに違う場合は、P0 を取り直しても既定動作の同値性は確立しない。[spec:124][s124]、[spec:210][s210] | 新しい2通りが不一致なら本評価を止めて実装・環境を切り分ける。両者が一致して旧結果だけが異なる場合に、原因と新 baseline の条件を記録して P0 を再取得する。 |
| 軽微 | **実施順と参照番号をそろえる。** | 手順3で worktree を作った後、手順4で未 push コミットを fetch して再び作る記述になっている。所要時間欄の「単体確認3で測る」は実際には5。DanceTrack ③の実測日は12/18。[spec:182][s182]、[spec:194][s194]、[12/17ログ:256][dttime] | `fetch → 対象コミットを確認 → detached worktree 作成` を一度だけ書く。計測先を単体確認5、実測日を12/18に直す。 |

[s38]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:38
[s51]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:51
[s93]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:93
[s102]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:102
[s118]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:118
[s124]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:124
[s125]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:125
[s126]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:126
[s135]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:135
[s136]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:136
[s138]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:138
[s166]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:166
[s173]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:173
[s175]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:175
[s182]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:182
[s194]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:194
[s210]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:210
[pred782]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/sam2_video_predictor.py:782
[dedup]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/sam2_video_predictor.py:546
[eval139]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:139
[prune]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:149
[base880]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:880
[collect]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1012
[pe]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1029
[tokens]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1048
[rope]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam/transformer.py:296
[mot209]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:209
[mot573]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:573
[lane]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/dt_p0/run_p0_lane.sh:38
[manifest]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/manifest.json:5
[memmanifest]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/manifest.json:49
[summary]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:19
[elapsed]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:9
[index]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:30
[obj37]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/objects.jsonl:37
[obj170]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/objects.jsonl:170
[obj245]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/objects.jsonl:245
[limit]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:221
[seed]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:325
[noise]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_utils.py:188
[traincfg]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/configs/sam2.1_training/sam2.1_hiera_b+_MOSE_finetune.yaml:7
[ev153]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba-counts/dancetrack_events.jsonl:153
[gt73]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val/dancetrack0073/gt/gt.txt:7647
[judge]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/id_recovery.py:87
[match]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/id_recovery.py:62
[decay]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/time_decay.py:5
[decay31]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/time_decay.py:31
[mtg]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md:85
[lasttime]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/mose_boot.json:34
[oldlinks]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md:48
[projlog]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md:84
[dttime]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md:256
## 第3回（2026-12-21〜22、第2回を反映した版に対して）

対象：第2回の指摘を反映した spec（未承認）。第2回の対象の版とレビュー記録も渡した。レビュアーは Codex gpt-6.2-astra（reasoning effort high、読み取り専用、別のセッション）。12/21 20:36 の1回目は Codex の利用上限で回答が空だったため、12/22 に同じ依頼文で頼み直した。

### 判定と要約

**要修正**（新しい指摘：要修正4件・要検討1件・軽微2件）。第2回の16件（新規8件＋第1回からの持ち越し8件）の反映は、十分9件・不十分7件。3つの層の件数、H2 の向き、`time_decay` の集計の順、MOSE の保持数 19 → 131 はコードと記録に一致した。残る主な点：
- MOSE の単体確認4は「引数なし」1通りしか回さないので、「新しい2通りどうしの不一致」を判定できない。初出を含む物体スコアと、初出の後のマスクの照合範囲も書く。
- 単体確認・pilot・本番で出力先が同じだと、DanceTrack は上書き、MOSE は `summary.json` があると `FileExistsError` で止まる。
- `CUDA_DEVICE_ORDER` だけでは GPU を選べない。各 worker で `CUDA_VISIBLE_DEVICES` を指定する（12/17 の lane は指定していた）。
- worktree の `data` はコミット済みのリンクなので作らなくてよい。出力のリンク先は先に作る。
- 新しい2通りが一致して旧 P0 とだけ違うとき、共通の実装変更のせいの可能性も残る（要検討）。

### Claude の確認（2026-12-22）

次の主張をコードと記録で確かめ、どれも正しかった。
- `data` は git でモード 120000 のリンク（中身 `/mnt/HDD10TB-2/aburatani/2025_04_aburatani_samurai/data`）。
- `mose_adapter_eval.py:307` は `summary.json` があり `--overwrite` がなければ `FileExistsError`。
- `main_inference_mot.py:457` は `<seq>.txt` を `"w"` で開く。
- 12/17 の `run_p0_lane.sh:12` は `CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G`。
- `mose_fulltrack.py:226` は各フレームの画像にも `aug["seed"] + idx * 1009` の乱数を使う（`--only-objects` で通し番号を保つ必要がさらに強い）。

また、第2回の要約で「第1回の反映：十分6・不十分6」と書いたのは数え誤りで、原文の表は十分5・不十分7・誤り1だった（astra の指摘）。記録と spec の改訂履歴を直した。

### spec への反映（2026-12-22、ユーザーの指示「7件を直した後に…」）

新しい指摘7件をすべて反映した。中身は spec の改訂履歴（2026-12-22）を参照。spec に引いた行（`run_m1m2.py:133`、`mose_adapter_eval.py:205`、`eval_mose_fulltrack.py:147`）も確かめた。続けて、ユーザーの指示で、会話の文脈を持たない Claude（Opus）のサブエージェントに独立のレビューを頼む（第4回）。

### 依頼文

あなたは物体追跡・VOS と SAM2 の実装に詳しいレビュアーです。修士の研究の実験計画（spec）を、承認の前に独立した立場でレビューしてください。これは第3回のレビューです。読み取りだけで、ファイルは編集しないでください。回答は日本語で。

## 対象
- spec（第2回の指摘を反映した版、未承認）：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md
- 第1回・第2回のレビュー記録（指摘・確認・反映の方針、回答の原文）：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec-review.md
- 第2回の対象だった版：/tmp/claude-1123/s/104278657456/scratchpad/astra_slot/spec_before_r2.md
- 前提の見積もり：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-pointer-slot-coverage.md
- 関連の実験ログ：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md、スクリプトは /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/（id_recovery.py、time_decay.py、dt_p0/run_p0_lane.sh、dt_p0/run_m1m2.py）、イベント表 /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba-counts/dancetrack_events.jsonl
- 12/18 MTG 議事録：/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md
- SAM2 の実装（142 の本体、dev、8067772）：/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2。MOSE の P0 の記録は runs/short_clip/P0/eval/tuning/P0-thr0/。
- 補足：141 は別のマシンで、同じパスに本体（dev、7c18048）がある。141 の本体には data（/mnt/HDD10TB-2/aburatani/2025_04_aburatani_samurai/data へのリンク）、checkpoints/sam2.1_hiera_small.pt、.venv-sam2 があり、runs/mose_temporal_mamba_20260930/tuning_trajectories.json の sha256 は 1cef53ce1e80… であることを Claude が確かめた。あなたからは 141 は見えない。

## 見てほしいこと
1. 第2回の指摘（新しい指摘8件と、第1回の反映で不十分・誤りとされた7件）が、spec に正しく十分に反映されているか。反映の仕方に誤りや新しい矛盾がないか。
2. 今回書き足した内容（作業ディレクトリとリンク、DanceTrack・MOSE の起動コマンド、--only-objects、3つの層の件数と H2 の定義、単体確認1・3・4の書き直し、time_decay の新しいスクリプトの定義、MOSE のメモリの倍率）が、コードと記録に照らして正しいか、実行できるか。
3. まだ残っている、承認の前に直すべき問題。承認の前に直す必要がない細かい点は「軽微」としてください。

これまでに妥当とされた点（6条件、主の比較 S64-15 − P0、判断の書き方など）を蒸し返す必要はありません。

## 出力形式
- 最初に総合判定（承認してよい／要修正）と3行以内の要約。
- 次に第2回の各指摘の反映状況の表：| 第2回の指摘 | 反映（十分／不十分／誤り） | 根拠 |
- 次に新しい指摘の表：| 重さ（要修正／要検討／軽微） | 指摘 | 根拠（ファイル:行、コードや記録の引用） | 直し方の案 |
- 根拠を確かめられなかった指摘は、その旨を書いてください。推測で事実を補わないでください。

### 回答（原文）

**総合判定：要修正。** 3層の件数、H2の差の向き、`time_decay` の集計順、MOSEの保持出力数 `19 → 131` は、コードと記録に一致しました。  
承認前に直したいのは、MOSEの単体確認4で比較する2通りの実行、確認用と本番用の保存先、worktreeの既存リンク、3枚のGPUの割り当てです。  
第2回の原文を数えると、第1回からの持ち越しは「不十分7件＋誤り1件」の**8件**です。要約の件数と本文が食い違うため、以下は新規8件と合わせて16件を掲載します。[第2回の判定表](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec-review.md:190)

### 第2回の各指摘の反映状況

| 第2回の指摘 | 反映（十分／不十分／誤り） | 根拠 |
|---|---|---|
| 新規1　DanceTrackの作業ディレクトリ・起動・出力先 | 不十分 | checkpoint、wrapper、閾値0、bf16、`--exp_name` の組み合わせは正しいです。リンク先を先に作れば、MOTは本体の `runs/pointer_slot_20261219/dancetrack/<行名>/sam2_small/<seq>.txt` に出ます。一方、`data` はコミット済みのシンボリックリンクで、作成指示が実際のcheckoutと合いません。[spec:128][s128]・[main_inference_mot.py:573][mot573] |
| 新規2　MOSEの抜き取り時のseedと起動引数 | 不十分 | 元の `i` を保つ設計、`--condition`、公式small、閾値0、index、`--out-dir` は正しいです。短い2本と最長例のseedも一致しました。残る不足は単体確認4の比較手順と、初出フレームを含む物体スコアの照合範囲です。[spec:144][s144]・[mose_adapter_eval.py:325][m325]・[eval_mose_fulltrack.py:147][e147] |
| 新規3　排他的な3層とH2 | 十分 | 226区間とGT初出を再照合し、N=32 は **3/113/110**、64 は **3/183/40**、128 は **3/213/10** でした。`0073` のID 12は①だけに入ります。H2は `（条件−P0の回復率差）② − （同）③` と明記されています。[spec:152][s152]・[イベント表:153][ev153] |
| 新規4　射影前後の一致と学習範囲 | 不十分 | 単体確認3の「射影前はビット一致、射影後はfp32で最大絶対差 `1e-5`」と、公式重みの学習範囲を未確認とする修正は妥当です。参考表の「t_diff 1〜15 はビット単位で今と同じ」には、射影前という限定が残っていません。[spec:108][s108]・[spec:140][s140]・[sam2_base.py:1034][b1034] |
| 新規5　MOSEの約18倍を訂正 | 十分 | 削除条件は `t < idx − N − 1`。十分長い軌跡では削除直後の通常出力が `N+2` 個、条件出力が1個なので、P0は19個、N=128は131個、比は **6.89** です。GPUピークをpilotで別途測る方針も整合します。[spec:38][s38]・[eval_mose_fulltrack.py:161][e161] |
| 新規6　`time_decay` の入力・ID・対応順 | 十分 | 旧版の固定 `RES` と `v[2:6]` を改め、各フレームの全GT・全予測で `match` してから帯に振り分けます。これなら同じフレームで別の年齢帯にいるGTとの割当競合も保存されます。[spec:155][s155]・[time_decay.py:5][decay]・[id_recovery.py:62][match] |
| 新規7　P0不一致時の分岐 | 不十分 | DanceTrackの単体確認1には「新2通りが違えば停止」が入りました。MOSEの単体確認4は新1通りしか指定せず、リスク節には今も「一致しなければ P0 を回し直す」とあります。[spec:136][s136]・[spec:144][s144]・[spec:231][s231] |
| 新規8　実施順・参照番号・実測日 | 十分 | `fetch → コミット確認 → detached worktree作成` が一度だけになり、時間計測は単体確認5、DanceTrack③の実測日は12/18に訂正されています。[spec:203][s203]・[12/17実験ログ:256][log256] |
| 持ち越し・要修正1　条件フレームの時間位置と学習範囲 | 十分 | 条件枠も実距離を同じ分母で割ること、長系列ではP0でも1を超えること、公式重みの学習範囲は未確認であることがそろいました。[spec:98][s98]・[sam2_base.py:999][b999] |
| 持ち越し・要修正4　DanceTrackのP0を再現する本番起動 | 不十分 | 旧P0の推論引数と新しいMOTの保存先は整合します。旧laneが設定していたGPUの可視化範囲と、worktreeのリンク作成手順に不足があります。[旧run_p0_lane.sh:12][lane12]・[spec:128][s128]・[spec:205][s205] |
| 持ち越し・要修正5　MOSEのP0と照合対象 | 不十分 | 旧P0は125動画・313物体、J&F 76.9756、indexのSHA-256も一致します。`--only-objects` の元番号保持で抜き取りは可能ですが、単体確認4だけでは指定の不一致分岐を判定できません。[P0 summary:19][summary]・[spec:144][s144] |
| 持ち越し・要修正6　MOSEのGPUメモリ | 十分 | 19個と131個は、条件出力を含む辞書の保持数として正確です。保持する `out` には高解像度の複数候補マスクも入ります。[eval_mose_fulltrack.py:149][e149]・[training/model/sam2.py:461][hires] |
| 持ち越し・要修正7　通常窓の被覆と新規参照 | 十分 | N=64の幾何学的被覆185件から、最終可視が初出でもある2件を除くと、新規参照は183件です。第3層からも初出条件枠を除いています。[spec:50][s50]・[見積もり:37][coverage] |
| 持ち越し・要修正8　回復判定時刻と層別比較 | 十分 | 旧指標の `r…r+7` と `r` 単独を併記し、各層内で同じイベントに対する条件差を取ります。N=64で `r` では窓内、`r+7` までに通常窓を外れる6件も再確認しました。[spec:151][s151]・[id_recovery.py:87][judge] |
| 持ち越し・要修正9　時間帯の境界・欠測・本人ID | 十分 | 100・300・600フレーム目の所属、GTゼロの欠測、任意IDの被覆率と本人一致率の分母、同じ寄与系列でのP0差が定まりました。[spec:157][s157]・[time_decay.py:31][decay31] |
| 持ち越し・要検討3　所要時間・完走確認・実行環境 | 不十分 | MOSEの旧実測6,072秒、DanceTrack③の4時間34分に基づく約37 GPU時間は本評価の概算として妥当です。ただし約12.5時間の前提となる3枚への割り当てが起動例にありません。[P0 summary:9][elapsed]・[12/17実験ログ:256][log256]・[spec:205][s205] |

### 新しい指摘・承認前に残る修正

| 重さ（要修正／要検討／軽微） | 指摘 | 根拠（ファイル:行、コードや記録の引用） | 直し方の案 |
|---|---|---|---|
| **要修正** | **MOSEの単体確認4を、実際に三者比較できる手順にする。** | spec:144 は「引数なしで `--only-objects`」とだけ指定し、同じ行で「新しい2通りどうしの不一致」を判定しています。旧P0の `objects.jsonl` には初出boxとラベル、`obj_scores.jsonl` には指定3例でそれぞれ **10・11・300フレーム分**のlogitがあります。評価器がマスクとJ/Fを保存するのは `idx > 0` からです。[spec:144][s144]・[eval_mose_fulltrack.py:147][e147]・[P0 objects.jsonl:170][obj170] | 同じ `--only-objects` と元の `i` で、**新引数省略・明示16/16・保存済みP0**を照合する。対象は初出のbox座標・ラベル、初出を含む全T個のlogit、初出後のT−1枚のマスクとJ/Fと書く。新2通りが違えば停止する扱いをリスク節にもそろえる。 |
| **要修正** | **単体確認・pilot・本番の出力先を分ける。** 同じ行名で起動例を使うと、比較結果を失うか、本番が起動時に止まります。 | DanceTrackは `<seq>.txt` を `"w"` で開き、wrapperのstatsも `"w"` で開きます。MOSEは抜き取りでも `summary.json` を書き、同じ `--out-dir` の次の実行は `FileExistsError` になります。[main_inference_mot.py:457][mot457]・[run_m1m2.py:133][wrap133]・[mose_adapter_eval.py:307][m307]・[同:387][m387] | 確認の `default` と `16-16`、N別pilot、本番で `--exp_name`・stats・ログ・`--out-dir` を別にする。MOSEの本番は各条件の空の出力先から開始し、旧P0は照合元として読む。 |
| **要修正** | **各workerでGPUを1枚に固定する。** | spec:205 の `CUDA_DEVICE_ORDER=PCI_BUS_ID` は列挙順を指定します。DanceTrackのbuild先は `"cuda:0"`、MOSEの `--device` 既定値も `"cuda:0"` です。旧laneには `CUDA_VISIBLE_DEVICES=$G` があり、今回使うwrapper単体にはその設定がありません。[main_inference_mot.py:212][mot212]・[mose_adapter_eval.py:205][m205]・[旧run_p0_lane.sh:12][lane12] | 各tmuxでPython起動前に `CUDA_VISIBLE_DEVICES=<そのworkerのPCI順GPU番号>` を設定する。3枚ともA4000なので、デバイス名に加え、割り当てた番号かUUIDをログに残す。3枚同時のpilotにも同じ手順を使う。 |
| **要修正** | **worktreeの `data` は既存リンクを使い、出力リンクの実体を先に用意する。** | spec:128 は `data → 141本体のdata` を作る指示です。142で `git ls-files --stage data` はモード `120000`、`git show 8067772:data` の内容は `/mnt/HDD10TB-2/aburatani/2025_04_aburatani_samurai/data` でした。このコミットから作るworktreeには最初から `data` があります。また推論側はリンク配下で `os.makedirs(pred_folder, exist_ok=True)` を呼びます。[spec:128][s128]・[main_inference_mot.py:575][mot575] | `data` は `readlink -f` とGT・画像の読み取りで確認する。新規に用意するのは公式smallのcheckpointリンクと結果リンク。先に本体の `runs/pointer_slot_20261219/dancetrack/`、ログ先、worktree側の `results/` を作り、結果リンクの解決先を確認する。 |
| **要検討** | 新2通りが一致して旧P0だけと違った場合、共通の実装変更による差も候補に残ります。 | 新2通りは同じ変更後コードを通ります。さらにMOSEではseedが初出boxだけでなく、`aug["seed"] + idx * 1009` による各フレームの画像にも使われます。新2通りの一致だけでは、旧結果との差を環境差と特定できません。[spec:138][s138]・[mose_fulltrack.py:226][augment] | 旧結果と違う場合だけ、同一ホスト・同一入力で変更前コードの短い対照を取る。差が環境に由来すると切り分けられた場合は新P0を採用し、変更後だけで差が出る場合は実装を調べる。 |
| **軽微** | 単体確認3のfp32許容差を、参考表と実行時のdtypeにもそろえる。 | `get_1d_sine_pe(...)` の直後に `obj_ptr_tpos_proj(...)` があり、本番の両入口はbf16 autocast内で動きます。12/17の「5e-7以内」はそのときの測定値です。[sam2_base.py:1034][b1034]・[main_inference_mot.py:258][mot258]・[eval_mose_fulltrack.py:136][e136]・[12/17実験ログ:84][log84] | 参考表を「同じ距離・分母の正規化値と**射影前**のsine PEがビット一致」とする。`1e-5` はautocastを無効にしたfp32試験に適用し、本番bf16でも観測する場合はdtypeと最大差を別に記録する。 |
| **軽微** | 比較表の「3つの層ごと」と、①は3件の内訳だけを示す方針をそろえる。 | spec:154 は①を個票、H2を②対③と定めていますが、spec:190 は3層すべてを「副次的な推定」としています。再集計ではN=128の③も10件・5系列です。[spec:154][s154]・[spec:190][s190] | 比較表を「①は3件の内訳、②・③は層別の条件差、H2は②−③」とする。H2の区間は同じ系列再標本で両層を計算し、どちらかの分母がゼロの回を除いて、その回数を報告する。 |

確認は142の `dev`（`8067772`）、第2回対象版との差分、保存済みP0、イベント表とGTの読み取りで行いました。141の本体・venv・indexの現状はご提示の確認結果に依拠しています。新CLIは実装前のため、141での起動、GPU上の出力一致、N=128のピークメモリは未検証です。ファイルは編集していません。

[s38]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:38
[s50]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:50
[s98]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:98
[s108]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:108
[s128]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:128
[s136]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:136
[s138]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:138
[s140]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:140
[s144]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:144
[s151]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:151
[s152]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:152
[s154]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:154
[s155]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:155
[s157]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:157
[s190]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:190
[s203]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:203
[s205]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:205
[s231]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-pointer-slot-extension-spec.md:231
[ev153]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba-counts/dancetrack_events.jsonl:153
[coverage]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-pointer-slot-coverage.md:37
[log84]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md:84
[log256]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md:256
[lane12]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/dt_p0/run_p0_lane.sh:12
[wrap133]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/dt_p0/run_m1m2.py:133
[match]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/id_recovery.py:62
[judge]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/id_recovery.py:87
[decay]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/time_decay.py:5
[decay31]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-17-pointer-mamba/time_decay.py:31
[b999]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:999
[b1034]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1034
[mot212]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:212
[mot258]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:258
[mot457]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:457
[mot573]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:573
[mot575]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:575
[e136]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:136
[e147]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:147
[e149]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:149
[e161]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:161
[hires]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/model/sam2.py:461
[augment]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_fulltrack.py:226
[m205]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:205
[m307]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:307
[m325]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:325
[m387]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:387
[obj170]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/objects.jsonl:170
[summary]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:19
[elapsed]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:9
## 第4回（2026-12-22、第3回を反映した版に対して）

対象：第3回の指摘を反映した spec（未承認）。レビュアーは Claude（Opus）の general-purpose サブエージェント（ユーザーの指示「opus の文脈を知らないサブエージェント」）。会話の結論とこれまでのレビュー記録は渡さず、spec・コード・記録だけを渡した。読み取り専用（GPU・ジョブ・ssh なし）。

### 判定と要約

**承認してよい**（要修正0件・要検討6件・軽微8件）。コードの事実と3つの層の件数はコードと記録で再現できた。要検討は実行の段取り：
1. MOSE で旧 P0 とだけ違うときの「変更前のコードの対照」は、変更前に `--only-objects` がないので書いたとおりには回せない。`--limit-videos 17`（先頭17動画、通し番号は振り直されない）で回せる。141 の本体 `7c18048` は推論の経路で `8067772` と差がなく、そのまま対照に使える。
2. 完了判定と集計のスクリプト（`check_job.py`・`dt_aggregate.sh`・`boot_ptr.py`）は 12/17 のパスと行名に固定されている。3つの層と H2 の bootstrap はどのスクリプトにもない。
3. 各 tmux の事前の通しの出力先が決まっておらず、MOSE は事前に通さないので、誤りが約9時間後まで分からない。
4. 単体確認2の「読んだ pointer の元フレーム」の記録の仕方が書かれていない（今の `mem_debug` は pointer の元フレームを記録しない）。
5. 単体確認3の射影の後の確認が fp32 だけで、本番の bf16 の経路を見ていない。
6. 142 の本体でコミットするとき、142 で本体から動くジョブとぶつかりうる。

軽微：spec:70 と結論の範囲の食い違い、r+7 までに窓から外れる件数（N=32 で ② の 42/113）、P0 の8系列は 142 で回した（ホストをまたぐ比較）、-15 の足した枠が条件フレームのように扱われうる、問い3が判断基準の表にない、見出しの「GPU 1枚」、行番号のずれ、スクリプトの 141 への写しと GPU の空きの確かめ直し。

### Claude の確認（2026-12-22）

次の主張をコードと記録で確かめ、どれも正しかった。
- `mose_adapter_eval.py:220-222` の `--limit-videos` は、tuning の先頭 k 動画で軌跡を絞るだけで、番号を振り直さない（索引は tuning の順であることを `:217` で検査している）。
- `git diff 7c18048 8067772` の推論・評価の経路の差は、`training/mose_adapter_eval.py`（+50行）と `sam2/modeling/temporal_adapters.py` だけ。
- `seed = 1000003 + i` は `:326`、`if idx > 0` は `eval_mose_fulltrack.py:151`（spec の行番号がずれていた）。
- 12/17 の P0 の25系列は、`claims/*/where` で 141 が17系列、142 が8系列。

指摘の全文は下の「回答（原文）」のとおり。

### 回答（原文、要約と指摘の表）

**総合判定：承認してよい**（要修正なし。要検討の6件は、承認するときに方針を一言決めておくのが望ましい）

| 重さ | 指摘 | 直し方の案（要旨） |
|---|---|---|
| 要検討 | MOSE の「一致しないとき」の対照が、変更前のコードに `--only-objects` がないので書いたとおりには回せない | 変更前のコードの対照は `--limit-videos 17`（先頭17動画、3,137フレーム、約15分、`fac3378e/1` の i=36 を含む）で回す。141 の本体（`7c18048`）をそのまま対照に使える。「`--limit-videos` は使わない」の理由は「先頭の動画しか選べない」だけにする |
| 要検討 | 完了判定と集計の手順が書かれていない（`check_job.py:53` は stats を `{OUT}/{SEQ}_objscore_bins.json` に探す。`dt_aggregate.sh`・`boot_ptr.py` は 12/17 のパスと行名に固定。3つの層と H2 の bootstrap はない） | 完了判定のスクリプト（stats のパスを引数に）、新しい集計スクリプトの名前・置き場所、集計するホストと rsync・md5、TrackEval の出力先を書く。stats の判定は 12/17 と同じ基準 |
| 要検討 | 各 tmux の事前の通しの出力先が未定。MOSE は DanceTrack 2条件（約9時間）の後なので、誤りが9時間後に分かる。`pilot_N*` と共用すると `FileExistsError` | 出力先を `pre_<行名>` に決め、MOSE も `--only-objects` で1軌跡を事前に通す |
| 要検討 | 単体確認2で読んだ pointer の元フレームの記録の仕方が未定（`mem_debug` はマスク記憶のフレームとトークン数だけ、`sam2_base.py:1052-1057`） | `mem_debug is not None` のときだけ働く記録（pointer の t・距離・`t_diff_max`・条件枠か）を足すか、確認用スクリプトで包むかを書く |
| 要検討 | 単体確認3の射影の後が fp32 だけ。本番は bf16 autocast で、行数で kernel が変わると直近15枠の埋め込みも最後の桁で変わりうる（12/17 は中身0の枠を1つ足しただけで 0081 の HOTA が 43.71 → 44.87） | bf16 autocast でも回し、直近15枠の射影の後の最大差を記録する。0 でなければ「差を足した古い枠に帰せる」に「数値の揺れも含む」と添える |
| 要検討 | 142 の本体でコミットするとき、142 で本体から動くジョブとぶつかりうる（今は SAM2 の Python プロセスなし） | コミットの時点で 142 の本体から動くジョブがないことを確かめる、と1行足す |
| 軽微 | spec:70「本人の pointer の列が効くか…今回測る」と結論の範囲が食い違う | 「直前の数十フレーム分の pointer（本人以外や `no_obj_ptr` を含む）を読ませたときの総合的な効果」に直す |
| 軽微 | r+7 までに窓から外れる件数が N=64 の6件だけ。② のうち N=32 で 42/113、48 で18、64 で6、128 で2 | 表に足し、N=32 の②は「r の時点だけ」を主に読むと書く |
| 軽微 | 12/17 の P0 は25系列のうち8系列（0004・0014・0026・0034・0035・0047・0073・0081）を 142、17系列を 141 で回した | 単体確認1は 142 で回した系列（例 0081）を選び、ホストをまたいでも一致するか同時に確かめる。P0 の参照ファイルを 141 へ写す |
| 軽微 | -15 では 1 を超える通常の枠が数十個入り、条件フレームのように扱われうる | リスクに1行 |
| 軽微 | 問い3が判断基準の表になく、帯の主が曖昧 | 表に「記述」の行、帯は両方出す、12/17 の「予測数/GT 数」も残す |
| 軽微 | 見出し「単体確認（GPU 1枚）」と単体確認5の3枚が食い違う | 見出しを直す |
| 軽微 | 行番号のずれ（seed は :326、`idx > 0` は `eval_mose_fulltrack.py:151`、縮約した出力は `sam2_video_predictor.py:810`） | 直す |
| 軽微 | `run_m1m2.py`・`check_job.py` の 141 への写しと md5、GPU の空きが 12/19 時点 | 起動の前に `nvidia-smi` で確かめ直し、スクリプトを写して md5 を照合する |

確かめた範囲（サブエージェントの記載）：SAM2 のコード、git の差（9419a8f・f1fa446・7c18048 → 8067772）、P0-thr0 の記録（J&F 76.9756、index の sha256、T の分布、seed）、P0 のホスト、3つの層の再集計（一致。N=128 の③は10件・5系列で、分母0の再標本が47回）、r+7 の件数、12/17 のスクリプト。確かめられなかった範囲：141 の状態、bf16 で行数によって射影が変わるか、N=128 の MOSE の実メモリ（概算では保持する出力は多くても約2 GB）、Comet がリンク先の結果を取り込むか。前回までの astra のレビューは独立性のため読んでいない。

### spec への反映と承認（2026-12-22、ユーザーの指示「反映して承認に進んで」）

要検討6件・軽微8件をすべて反映した（spec の改訂履歴 2026-12-22 第4回）。反映の前後の差分で14件それぞれの箇所を確かめた。r+7 までに窓から外れる件数（N=32 で 42、64 で 6、128 で 2）は Claude も再集計して一致した。spec は status: approved にした。実装開始の承認と GPU の割り当ての確認はこれから。
