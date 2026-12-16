---
date: 2026-12-16
project: sam2-mamba-motion-tracking
type: spec-review
target: 2026-12-16-spatial-scan-2x2-spec.md
reviewer: Codex gpt-6.2-astra（reasoning effort high、読み取り専用）
---

# 空間スキャン案（2×2）の spec の独立レビュー

## 第1回（2026-12-16、初版に対して）

### Claude の確認（2026-12-16）

- `load_trainer_checkpoint` は `cells.*` から段を取り、段がなければ manifest を読む前に例外になる（`mose_adapter_eval.py:83-86`）。① は読めず、② は通常の V3 を組んで strict load で止まる。指摘のとおり。
- `set_checkpointing` は `MambaCell` だけを切り替える（`temporal_adapters.py:162-166`）。指摘のとおり。
- 12/09 の `compare.py` の比較の組は旧実験の名前で決め打ち（`compare.py:21-29`）。`breakdown.py` は予測がないと `FileNotFoundError` で止まる（`:69-70`）。指摘のとおり。
- 対応なしの pilot の学習前の `val_J&F` は 0.7885314438873465、val-25 は 1,308 秒、ログ上のメモリのピークは 11 GB（`log.txt:432`）。指摘の値と一致した。
- 初版の「比較3が上がらなければ V3 と組んで効くと書く」は交互作用の区間なしには言えない。言いすぎだった。
- 12件すべてを spec の第2版に反映した。加えて、指摘（RNG）の提案に沿って、空間スキャンの部品を専用の乱数で作り、① と ② の初期値をそろえることにした。

### レビュアーの出力（そのまま）

> 判定：要修正  
> ②を主比較、①を補助比較にする2×2は、研究の問いに合っています。新規学習は予定どおり2本で足ります。  
> 実装前に直すべき点は、①を復元できない評価入口、空間 Mamba に届かない checkpointing の切替、既存の集計コードでは新しい比較が出ないことです。  
> 学習前の全桁一致とサンプル一致には既存 run の照合値があります。一方、A4000 での新しい scan の backward、VRAM、所要時間は実機確認が必要です。  
> 修論では「V3 に足して改善した」と「V3 があるときに特に効く」を区別してください。以下は `dev` の `7c18048`、指定の記録、保存済み run の読み取りによるレビューです。ファイル編集・学習・推論は行っていません。
> 
> | 重要度（要修正／要検討／軽微） | 該当箇所（spec の節） | 問題（根拠のファイル:行。確認済みか推測かを明記） | 修正案 |
> |---|---|---|---|
> | 要修正 | §2–4 評価入口・adapter の生成 | **確認済み。** `load_trainer_checkpoint` は `cells.*` から数値の段名を取り、①は manifest を読む前に例外になります。さらに、生成と返却する `adapter_type` も `levels` の有無に依存します。②は3段を検出できても、現状は通常の V3 を生成して新しい重みが strict load で余ります。manifest の `adapter.type` に入るのは設定名ではなく Python クラス名です。[mose_adapter_eval.py:83][loader]、[同:113][build-eval]、[short_clip_trainer.py:155][manifest] | factory に `scan`・`v3_scan` を登録する。①②は manifest のクラス名、または resolved config の `trainer.model.temporal_adapter.adapter_type` と鍵を照合し、①は V3 の段なしでも生成・記録する。②の `cells` は既存の数値3段だけにする。pilot checkpoint で①②の strict 再読込、型・重み・非ゼロ残差・出力一致を確認する。既存型の分岐は温存できる。[temporal_adapters.py:670][factory] |
> | 要修正 | §1・§5.4–5 activation checkpointing・bf16 | **確認済み。** 継承元の `set_checkpointing` が切り替えるのは `MambaCell` だけです。空間用の `Mamba.forward` は V3 の `_step` と別経路で、`causal_conv1d` がない環境でも scan 本体は CUDA 拡張の `fwd`・`bwd` を使います。A、D、Δ の bias は FP32 を明示しています。**推測。** この構成で bf16 と再計算が正しく動くこと、16 GB に収まることは、ソースからは確定できません。[temporal_adapters.py:82][ckpt]、[同:162][toggle]、[mamba_simple.py:143][mamba]、[selective_scan_interface.py:46][cuda]、[同:71][bwd] | 空間部品にも明示的に切替を伝え、勾配有効時に純粋な scan 計算を `use_reentrant=False` で包む。②では既存3セルの切替も維持する。A4000・`[1,4096,256]`・本番 bf16・`inference_params=None` で、同一重み／入力の checkpointing 有無を比較する。`W_out` を非ゼロにした検査で、出力、両方向のパラメータ勾配、②で V3 側へ戻る勾配の有限性と数値差を確認する。manifest のフラグだけで合格にしない。 |
> | 要修正 | §8 評価・集計 | **確認済み。** `compare.py` の比較対は旧実験の名前で固定され、`models.json` に①②を足しても、新しい主比較・ΔR・交互作用は出ません。また `breakdown.py` は採点フレームの PNG が1枚でも欠けると止まります。spec で `--save-predictions` を明記しているのは②だけです。[compare.py:22][comp]、[同:83][comp-loop]、[breakdown.py:69][break]、[secondary_table.py:21][sec] | ①・②の持ち越し両方に `--save-predictions` を指定する。集計には H1・H2・H3、交互作用、②−①、②−対応なしの reset1 差を明記する。125動画・313物体の ID を旧評価と照合し、各動画内で物体平均を取り、同じ動画の引き直しで各差を計算する。差の表示単位は pp にそろえる。 |
> | 要修正 | 仮説・成功/失敗の判断基準 | **確認済み。** 比較1は「V3 ありで空間スキャンを追加する効果」、比較3は「V3 なしで追加する効果」です。比較1が正、比較3が判定保留でも、両効果の差が正とは言えません。spec は交互作用を探索的と定めた一方、この場合に「V3 と組んで効く」と書いています。また比較2・3にも無補正95%区間で独立の成否判定を付けています。[spec:150][judge]、[同:159][claim]、[同:185][limits] | 確証的な判定は H1 に固定する。H1 が正で H3 が保留なら「V3 ありでは改善を確認した。V3 なしでは判定できなかった」と書く。V3 の有無で効果が変わるという主張には、動画ごとの `(②−対応なし)−(①−P0)` とその区間を使う。H2・H3 は副次的な推定と明記し、個別に確証的結論を出す方針なら多重性の扱いを事前指定する。 |
> | 要修正 | 問い2・評価指標 R・修論での解釈 | **確認済み。** reset1 は adapter の state を毎フレーム初期化しますが、SAM2 の過去マスク・pointer の経路は残ります。R は同じ重みで持ち越しを切ったときの**追跡全体の J&F 差**です。実際に12/09の同一 GPU 比較では、A-b の ΔR は +0.65 pp でも、持ち越し差は −0.20 pp、reset1 差は −0.85 pp でした。[temporal_adapters.py:189][state]、[eval_mose_fulltrack.py:149][ev-memory]、[12/09実験ログ:213][old-r] | ②と対応なしそれぞれの carry・reset1・R に加え、carry 同士、reset1 同士、ΔR の差と区間を並べる。ΔR が正なら「②の方が reset1 による低下が大きい」と読める。長期記憶の保持時間、空間スキャン自身のフレーム間記憶、内部 state の利用量までは主張しない。 |
> | 要修正 | §5.1–4・§7 学習前の一致、方向テスト | **確認済み。** V3 は `W_out` の weight・bias をともにゼロ化し、**残差だけ**を元特徴の dtype に戻して加えます。これなら scan 出力が有限である限り、初期恒等写像を期待できます。旧 pilot の正確な J&F は `0.7885314438873465`。保存済みの旧 pilot と P0 を照合すると、対象25動画すべてで動画別 J&F が一致しました。一方、「1トークンを変えれば双方向の合計が全トークンで変わる」は成立条件がありません。LN で消える摂動もあり、遠方差は丸めで消え得ます。[temporal_adapters.py:117][zero]、[同:375][resid]、[旧pilot val_history.jsonl:1][val]、[spec:94][direction] | 初期値では scan 射影直前の有限性、加算前後の dtype・値、②の V3 重みと3段の出力・state を照合する。val は丸めた記載値でなく旧64物体の J・F・prompt と照合する。方向テストはチャネルの一部に摂動を入れ、各方向の**因果的に届かない側が不変**、制御した近傍に応答があること、逆順を戻す軸を検査する。ゼロ射影での経路一致だけでは未接続も通るため、§5.4 は非ゼロ射影でも行う。 |
> | 要検討 | §5.6・§8 既存評価の再利用と SHA | **確認済み。** 再利用の条件はよくそろっています。旧3評価は A4000、P0、閾値0、同一 index、同一 evaluator、21,919物体フレームです。NONE10 と reset1 は同じ `64cf00ee…` の checkpoint で、固定519テンソルも P0 と一致しました。ただし NONE10 持ち越し1動画の平均だけでは、P0 の別入口や reset1 の退行、物体間で相殺した差を検出できません。[12/09実験ログ:167][reuse]、[NONE10/summary.json:7][none]、[NONE10-reset1/summary.json:3][reset-summary]、[P0-thr0/summary.json:8][p0] | 旧結果の全量再評価を前提にする必要はない。新入口で同じ先頭動画を P0・NONE10・NONE10-reset1 の3経路に通し、旧 `objects.jsonl` の物体別・フレーム別 J/F、prompt、保存済み logit と照合する。新旧入口の SHA と共通 evaluator の SHA、index、checkpoint、閾値の出所を記録する。不一致が残る経路は新旧を混ぜず、同一入口で比較をそろえる。 |
> | 要検討 | §1・§5.7 weight decay とパラメータ数 | **確認済み。** spec の名前は、**adapter 直下**の `norms.scan`・`alphas.scan` と、両方向とも末尾が `.mamba.D` になる配置なら既存規則に合います。YAML は D を `*.mamba.D`、αを `temporal_mamba_adapter.alphas.*`、LN をクラスで選びます。Python 側は葉名と先頭の `norms.`・`alphas.` で選ぶため、共通部品の下に丸ごとネストするとずれます。`_check_optimizer` は両集合を実際に照合します。[A_v3.yaml:29][yaml]、[mose_adapter_train.py:211][wd]、[short_clip_trainer.py:123][wd-check] | 完全名の例を spec に1組載せる。両方向の `A_log`・`D`、各 bias、LN、αは decay 0、`outs.scan.weight` と Mamba の射影・conv の weight は 0.1。既定 Mamba と bias あり `W_out` なら、方向ごと **437,760**、① **941,825**、② **1,512,388** が manifest の期待値になる。[mamba_simple.py:58][params]、[旧pilot manifest.json:79][count] |
> | 要検討 | §2・§5.4,8 ①の空 state と reset | **確認済み。** 学習側は `init_state` の戻り値を渡し、SAM2 は `temporal_state is not None` で分岐するので `{}` は正しく学習経路に入ります。マスク直通フレームでは adapter をスキップし、前の state を保ちます。評価側は物体ごとに reset し、`stream_step` のフレーム順・ID・更新数は state と別管理です。部分 reset の `fresh[name]` だけは空 dict に使えません。[training/model/sam2.py:330][train-state]、[同:381][mask-state]、[sam2_base.py:1161][base]、[temporal_adapters.py:189][state]、[同:212][stream]、[sam2_base.py:311][objreset] | ①は常に `{}` を返し、V3 の段を持つと報告しない。学習のマスク直通と通常フレーム、評価の連続フレーム・次物体への切替を通す。①の carry/reset1 一致は **学習済みまたは非ゼロ射影**で、出力と実際の呼出回数を確認する。これが通れば①の全量 reset1 を省く根拠になる。 |
> | 要検討 | §3・§6–7 RNG とサンプル一致 | **確認済み。** 新しい Mamba の初期化は乱数を消費しますが、loader は epoch ごとの専用 generator、trainer は更新ごとに Torch を再 seed、モデルの prompt 用 NumPy RNG も独立です。旧 pilot と旧本学習の先頭20更新を照合すると、動画・物体・フレーム・画像の和と絶対値和・初期 prompt・訂正フレームは全件一致し、loss は19件で異なりました。訂正クリックの座標は学習後の予測誤差にも依存します。[sam2_datasets.py:171][rng-data]、[short_clip_trainer.py:244][rng-step]、[同:270][sample-record]、[training/model/sam2.py:539][click]、[旧pilot samples.jsonl:1][ps]、[旧本学習 samples.jsonl:1][rs] | ②の V3 重みの初期一致と、入力サンプルの一致を別に検査する。pilot は上記の入力・初期 prompt・訂正フレームを20件すべて照合する。loss や予測依存の訂正座標は一致条件から外す。①②の空間部品まで同一初期値にそろえる意図があるなら、V3 の初期化順を保ちつつ scan 用の独立 seed を指定する。 |
> | 要検討 | §7・中止基準・評価指標の時間 | **確認済み。** 旧対応なし pilot は val-25 に **1,308秒**、更新10時点のログ上のピークは **11 GB**。この表示は `max_memory_allocated` を十進 GB で切り捨てた値です。`samples.jsonl.seconds` は forward/backward 周辺のみで、後続の optimizer step とデータ待ちを含みません。評価の `seconds_per_frame` は PNG 保存を含む壁時計時間です。**推測。** 新しい②の余裕と14時間内の完走は未確認です。[旧pilot log.txt:430][perf]、[train_utils.py:202][mem]、[short_clip_trainer.py:246][rng-step]、[trainer.py:749][timing]、[mose_adapter_eval.py:267][eval-time] | pilot の早い段階で本番形状の bf16 backward を通し、20更新では訂正ありの重い clip まで含めて allocated・reserved・デバイス空き容量を測る。時間は **11,210 × 定常時の壁時計秒/更新 ＋ 6 × 新条件の val-25 秒 ＋ 保存等**で①②別に判定する。OOM・非有限勾配・想定枝の勾配欠落・固定重みの変化は停止、14時間超は既定どおり相談とする。速度比較も予測保存の条件をそろえる。 |
> | 要検討 | 背景・期待される結果・修論・pointer 案との関係 | **確認済み。** 11/17 の「4,096ステップ先」は時間用 V3 の重みと bias 由来の固定 Δ による試算です。新しい空間 scan の実効距離は未測定です。B の通常 memory 条件での ΔR は +0.01［−1.00, +1.08］、+0.07［−0.45, +0.62］pp で、いずれも増加を確認できなかった結果です。今回の区間も既知の tuning 集合の動画間変動を表し、学習 seed 間の変動は含みません。[11/17計測:20][tau]、[B実験ログ:281][b1]、[同:378][b2]、[12/09実験ログ:215][old-limits]、[12/11議事録:113][mtg] | 主が保留なら「この seed・構成・評価集合では、V3 への空間スキャン追加による上積みを確認できなかった」と差・区間を載せる。正なら、共同学習した追加部品全体の改善として書く。B とは土台・epoch・挿入箇所が異なり、空間情報の要否や長期記憶の必要性には一般化できない。「約1 pp」は過去の区間幅の目安にとどめる。pointer 案を本文に選ぶ判断と、両案の性能差の立証も区別する。 |
> 
> [loader]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:83
> [build-eval]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:113
> [manifest]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/short_clip_trainer.py:155
> [factory]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:670
> [ckpt]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:82
> [toggle]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:162
> [mamba]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/.venv-sam2/lib/python3.12/site-packages/mamba_ssm/modules/mamba_simple.py:143
> [cuda]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/.venv-sam2/lib/python3.12/site-packages/mamba_ssm/ops/selective_scan_interface.py:46
> [bwd]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/.venv-sam2/lib/python3.12/site-packages/mamba_ssm/ops/selective_scan_interface.py:71
> [comp]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-alignment-p0/compare.py:22
> [comp-loop]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-alignment-p0/compare.py:83
> [break]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-alignment-p0/breakdown.py:69
> [sec]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-alignment-p0/secondary_table.py:21
> [judge]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec.md:150
> [claim]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec.md:159
> [limits]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec.md:185
> [state]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:189
> [ev-memory]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/eval_mose_fulltrack.py:149
> [old-r]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md:213
> [zero]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:117
> [resid]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:375
> [val]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/pilot_P0_none_f8_e10/20261209T232407+0900_f1fa446/val_history.jsonl:1
> [direction]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec.md:94
> [reuse]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md:167
> [none]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0_none_f8_e10/20261210T001350+0900_f1fa446/eval/tuning/NONE10/summary.json:7
> [reset-summary]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0_none_f8_e10/20261210T001350+0900_f1fa446/eval/tuning/NONE10-reset1/summary.json:3
> [p0]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0/eval/tuning/P0-thr0/summary.json:8
> [yaml]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/configs/sam2.1_training/short_clip/A_v3.yaml:29
> [wd]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_train.py:211
> [wd-check]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/short_clip_trainer.py:123
> [params]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/.venv-sam2/lib/python3.12/site-packages/mamba_ssm/modules/mamba_simple.py:58
> [count]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/pilot_P0_none_f8_e10/20261209T232407+0900_f1fa446/manifest.json:79
> [train-state]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/model/sam2.py:330
> [mask-state]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/model/sam2.py:381
> [base]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:1161
> [stream]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py:212
> [objreset]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:311
> [rng-data]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/dataset/sam2_datasets.py:171
> [rng-step]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/short_clip_trainer.py:244
> [sample-record]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/short_clip_trainer.py:270
> [click]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/model/sam2.py:539
> [ps]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/pilot_P0_none_f8_e10/20261209T232407+0900_f1fa446/samples.jsonl:1
> [rs]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0_none_f8_e10/20261210T001350+0900_f1fa446/samples.jsonl:1
> [perf]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/pilot_P0_none_f8_e10/20261209T232407+0900_f1fa446/logs/log.txt:430
> [mem]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/utils/train_utils.py:202
> [timing]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/trainer.py:749
> [eval-time]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/mose_adapter_eval.py:267
> [tau]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-17-mamba-state-time-constants.md:20
> [b1]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-04-temporal-mamba-spatial-mixing.md:281
> [b2]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-04-temporal-mamba-spatial-mixing.md:378
> [old-limits]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md:215
> [mtg]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-11-mtg.md:113
## 第2回（2026-12-16、第2版に対して）

レビュアー：Claude のサブエージェント（general-purpose、読み取り専用。CPU での小さな照合のみ）

### 判定と要約

- 判定：要修正（追記1点だけで、直せば承認してよい）。
- 第1回の12件のうち11件は直っている。不十分だったのは評価入口の1件で、pilot の checkpoint を新しい評価入口で strict に読み直す確認が抜けていた（新しい読み込みのコードを本学習の後に初めて動かすことになる）。
- コードで確かめて問題がなかったこと：weight decay の規則と完全な名前（CPU で同じ構成を組んで、Python 側・YAML 側の両方と一致）、パラメータの数（437,760／941,825／570,563／1,512,388）、`fork_rng` での初期値（② の V3 部分は V3 とビット単位で一致、① と ② の空間スキャンも一致、作った後の CPU の乱数の状態も V3 だけのときと一致）、データ・プロンプトの取り出しがモデルを作るときの乱数に左右されないこと、空の state `{}` が学習・streaming・評価のどこでも壊れないこと。

### 指摘

| 重要度 | 該当箇所 | 指摘 | 第3版での対応 |
|---|---|---|---|
| 要修正 | §5・§7 | pilot の `checkpoint_stopped.pt` を新しい評価入口で strict に読み直す確認がない | §7 に追加（種類、重みの一致、残差が0でないこと、`--limit-videos 1` で最後まで通ること） |
| 要検討 | §1 初期値 | `fork_rng()` は devices を省くと見えている GPU すべてで CUDA を初期化する。`torch.manual_seed` は GPU の seed も変えて漏れる | `fork_rng(devices=[])` と `torch.default_generator.manual_seed(scan_seed)` に固定。seed は `scratch.seed` から渡して manifest に残す。CPU 上にあることを assert |
| 要検討 | 確認2 | クラスを直接作るだけでは、学習と同じ道（`set_seeds` の後に hydra で作る）を通らない。`W_out`=0 なので val でも初期値の違いが見えない | 確認2を hydra 経由に変更。manifest に V3 部分と空間スキャン部分の初期値の hash を残す |
| 要検討 | 判断の基準・比較4 | 補正しない副次的な区間で「V3 の有無で効果が変わる」と主張してよいとしている。3本の学習の seed の揺れを含まない | 比較4は探索的にし、「可能性がある」までの書き方に限定 |
| 要検討 | pointer 案との振り分け | pointer 案と合わせると確証的な判定が2つ（族ごとの誤り率 約9.75%）。選んだ方の数値は楽観的 | 修論で「2案から選んだので楽観的になりうる。単一 seed」と明記し、余裕があれば DanceTrack を外部での確認に使う（Bonferroni は採らない） |
| 軽微 | 判断の基準 | 「上がった」の書き方に「この seed・評価集合で」がない | 追加 |
| 軽微 | 確認5 | `selective_scan` の backward は非決定的なことがあり、ビット一致を条件にすると落ちうる（推測） | 先に checkpointing なしを2回回して揺れを測り、許容幅にする |
| 軽微 | §2 設定 | `A_v3.yaml` の `levels` が継承され、① に段があるように見える | ① の設定で `levels: null`、factory も scan に段が渡されたらエラー |
| 軽微 | §1 記録 | `param_group_name` が両方向を `scan_dirs` の1群にまとめる。`_record` を `p64` にすると V3 の値を上書き | 群を `scan_dirs.fwd`・`scan_dirs.bwd` に分ける、記録のキーは `pscan` |
| 軽微 | §7 pilot | `frozen_params_sha256_at_start` と checkpointing の値も照合できる | pilot の照合項目に追加 |
| 軽微 | §6 | 2本を同じサーバーで並べるとデータの読み込みを取り合う（推測） | 並べるなら pilot も同時に回して時間を測る |

### Claude の確認（2026-12-16）

- `param_group_name`（`training/mose_adapter_train.py:248-252`）は、先頭が `cells`・`norms`・`outs`・`topdown`・`alphas` 以外なら先頭の名前だけを返すので、`scan_dirs` の1群になる。指摘のとおり。
- `fork_rng` の `devices` の既定は None で、すべての GPU を対象にする（torch 2.10 のソース）。指摘のとおり。
- 評価入口に `--limit-videos` がある（`mose_adapter_eval.py:156`）。
- すべての指摘を spec の第3版に反映した。
