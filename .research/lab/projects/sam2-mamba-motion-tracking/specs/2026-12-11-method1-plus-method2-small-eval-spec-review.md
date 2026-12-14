---
date: 2026-12-11
project: sam2-mamba-motion-tracking
type: spec-review
target: 2026-12-11-method1-plus-method2-small-eval-spec.md
reviewer: Codex gpt-6.2-astra（reasoning effort high、読み取り専用）
---

# 手法1＋手法2を small で当てる評価の spec の独立レビュー

## 第1回（2026-12-11、初版に対して）

### Claude の確認（2026-12-11）

- `_run.json` は `adapter_info` が空でないときだけ書かれる（`_dt` の `scripts/main_inference_mot.py:463`）。今回は `--sam2_checkpoint` を使わないので、書かれるのは P-M2・P-M12 だけ。指摘のとおり。
- 出力先は `results/{exp_name}/{mode}_{model_name}`（同 `:573`）。前回の列のスクリプトは `sam2_small` 決め打ちなので、そのままでは P-KF・P-M1・P-M12 を拾えない。指摘のとおり。
- 0043 の既存の S-Ab（閾値0・後処理あり）の閾値の集計は `calls 1970`・`logits_total 1970`・`attr_values_seen {"0.0": 3940}`。照合値として使える。
- adapter の各段は `alphas × 射影出力` を `feat.dtype` にして足すだけ（`temporal_adapters.py:614`）。`bypass` も既にある（`:187`）。V3 の前提は成り立つ。
- 判断の基準の表で「片方だけ正」と「片方が負」が重なりうる点、COMBINED と系列平均で符号が変わりうる点（旧 small で +0.09 と −0.12）も指摘のとおり。
- 7件すべて spec の第2版に反映した。

### レビュアーの出力（そのまま）

> 判定：要修正
>
> `9419a8f` の推論経路では、手法1と手法2はコード変更なしで併用できます。今回の初出 box・順方向伝播では、temporal Mamba は各 ID の初出から最終フレームまで各1回呼ばれ、その後に手法1が候補を選びます。  
> V3 の前提は3段とも、射影出力が有限なら成立します。元の特徴を bf16 に丸め直す処理はありません。0043 の最終 MOT `.txt` のバイト一致は、今回の組み合わせでは実機未確認です。  
> 本番前に直したいのは、V1 の行別条件、V2 の期待更新数、125件の完了判定、旧スクリプトの出力先です。0043 には **14 ID・合計1,970更新**という独立した照合値があります。  
> 系列単位の paired bootstrap と主比較2つは問いに合っています。「片方だけ有意なら片方だけ効く」「片方より低ければ打ち消し」という解釈は修正が必要です。以下はコードと既存記録の読み取りによるレビューで、ファイル編集・新規推論は行っていません。
>
> | 重要度（要修正／要検討／軽微） | 該当箇所（spec の節） | 問題（根拠のファイル:行。確認済みか推測かを明記） | 修正案 |
> |---|---|---|---|
> | 要修正 | 実施手順 2・完了判定 | **確認済み。** `_run.json` の条件は `adapter_info` が空でないことです。`--sam2_checkpoint` だけでも書かれます。今回の指定では **P-M2・P-M12 の2行だけ**です。MOT・CSV・run JSON は `finally` で書かれ、閾値 JSON も例外時に書かれます。最後の `yield` の後に失敗しても `last_yielded` は最終値になり得ます。旧 lane は終了コードを記録しますが、合格条件に使っていません。[main_inference_mot.py:315][mot315]、[同:453][mot453]、[同:524][mot524]、[eval_thr_mot.py:70][thr70]、[run_lane_fill.sh:49][lane49] | 全行で**その試行の終了コード0、正常な iterator 終了ログ、後処理スキップ警告0、期待する `(frame, obj_id)` と候補 CSV の完全一致、MOT `.txt` の存在・形式**を要求。2行では `last_yielded` と ID 別更新数も照合する。空マスクは MOT 行を出さないため、MOT の最終行を完走の証拠にしない。5行×25系列の組を照合してから TrackEval に渡す。 |
> | 要修正 | 実施手順 2・出力 | **確認済み。** 実際の保存先は `results/{exp_name}/{mode}_{model_name}`。旧 lane と集計は `sam2_small` 固定です。そのまま流用すると P-KF と P-M1・P-M12 の結果を拾えません。同じ mode の2条件は `exp_name` まで同じだと上書きされます。[main_inference_mot.py:572][mot572]、[run_lane_fill.sh:27][lane27]、[chain_fill.sh:25][chain25] | 行別に `exp_name` を分け、末尾は `sam2_small`、`samurai_small`、`samurai_mamba_stateful_small` を mode から生成する。V3 には診断専用の出力先を割り当てる。再試行時も同じ試行のログ・CSV・JSON・MOT を一組として検査する。 |
> | 要修正 | 実施手順 V1・strict load | **確認済み。** V1 の「動き予測が `mamba_stateful` で読み込み済み」を P-M2 にも課すと合格不能です。P-M2 は `samurai_mode=False`、既定の `motion_model_type="kalman"`、`motion_filter=None`。P-M12 の motion filter は通常の Python オブジェクトで、内部モデルを独立に strict load するため、trainer のキーとは衝突しません。一方、対応方式は重みのキーだけでは識別できず、manifest・resolved config が欠けると通常の V3 としても strict load が通り得ます。[sam2_base.py:107][base107]、[motion filter:89][motion89]、[同:164][motion164]、[mose_adapter_eval.py:46][loader46] | 動き予測の読込検査は P-M1・P-M12 に課す。P-M2・P-M12 共通で `v3_corr / image / window=15 / blockshift / k=9 / bilinear`、3段、`per_object_state=True`、checkpoint SHA、読込後の P0 部分を検査する。既存の同一 checkpoint の評価には **P0 と固定テンソル519個が一致**した記録があります。[BS10/summary.json:17][bs17]、[同:31][bs31] |
> | 要修正 | コードで確かめたこと・仮説・比較対象 | **確認済み。** SAMURAI の3閾値が掛かるのは過去の非条件フレームの**空間 memory の選別**です。条件フレームは別に入り、直前フレームは閾値不合格でも候補に追加されます。object pointer も別ループで取得します。手法1の `motion_states[oid]` と手法2の `_obj_streams[obj_id]` は別管理ですが、手法2がスコア・候補を変えれば、選択 bbox、動き状態、後続の memory 入力は変わります。**推測**なのは、実際に採用 memory 数が減るか、それが精度差を説明するかです。[sam2_base.py:888][base888]、[同:919][base919]、[同:986][base986]、[同:594][base594]、[temporal_adapters.py:225][ad225] | 仮説を「過去の非条件空間 memory の採用元・数が変わり得る」と限定する。P-M12−P-M2 は**動き予測による選択と SAMURAI の memory 選別を合わせた追加効果**として報告する。動き予測の置換に最も近い比較は P-M1−P-KF。 |
> | 要修正 | 実施手順 V2・閾値0 | **確認済み。** 初出時は box から実 ID 付きで1回推論し、伝播時はその条件出力を再利用します。preflight の追加計算は memory encoder だけです。以後は実 ID・batch 1 で `stream_step` を1回呼びます。同一 ID の重複・逆順更新は例外になりますが、2条件の回数一致だけでは共通の欠落を検出できません。閾値ラッパーは SAMURAI 分岐より前の共通 head を毎回上書きし、8要素の `out[6]` も正しいです。ただし JSON の `threshold` は要求値の転記です。[predictor:269][pred269]、[同:517][pred517]、[同:597][pred597]、[sam2_base.py:1195][base1195]、[同:499][base499]、[同:731][base731]、[eval_thr_mot.py:36][thr36] | GT 初出が1始まりの `f`、系列長が `N` なら期待更新数は ID ごとに `N−f+1`。**0043 は183フレーム、14 ID、合計1,970回**。全5行で `calls=logits_total=1970`、`attr_values_seen={"0.0":3940}` と候補 CSV の ID・フレームを照合し、P-M2・P-M12 は ID 別更新数も照合する。P-M1・P-M12 は候補 CSV で warm-up 後の `used_true_state_carry` と動きスコアの使用を確認する。「0043 の最終出力が他行と違う」は観察項目に移す。出力一致だけでは未接続と判定できません。[既存0043の ID 別回数:18][oldrun]、[同閾値集計:9][oldbins] |
> | 要検討 | 実施手順 V3 | **確認済み。** 対象の `CorrespondencePyramidAdapter` は64・128・256の各段で `alpha × 射影出力` **だけ**を `feat.dtype` に変換し、元の `feat` に足します。高解像度2段の戻り順も元どおりです。3係数が0で射影出力が有限なら、元特徴に追加の bf16 丸めは入りません。係数0でも state 更新・輸送は走り、`0 × NaN/Inf` はゼロになりません。**未実測**なのは、対象 GPU 上での全系列内の有限性と最終 `.txt` のバイト一致です。[temporal_adapters.py:592][ad592]、[同:610][ad610]、[latent_correspondence.py:394][latent394] | 同一 GPU・同一環境で checkpoint 読込**後**に3係数のゼロを確認し、初出と伝播の両方で3段の入出力の dtype・shape・有限性・`torch.equal` を検査する。その上で指定の2対の **MOT `.txt`** をバイト比較する。差があれば、最初にずれた ID・フレームを特定し、既存の `adapter.bypass=True` で入力をそのまま返す対照と比較する。[temporal_adapters.py:187][ad187] |
> | 要検討 | 表の行・共通条件・GPU 割り当て | **確認済み。** small YAML の `sam2.1`→`samurai` の差は self/cross の `feat_sizes` と末尾の SAMURAI 設定群、`samurai`→stateful の差は motion 設定群です。既定の `kf_score_weight` は0.15ですが、SAM2 行はこの混合を通らず、SAMURAI 3行はすべて0.25です。RoPE は1024入力の64×64 query に対し、32初期化側も同じ式で再生成します。5行の外側の bf16 autocast と既定の `fill_hole_area=8` は共通です。**既存実測**では同じ0043でも A4000 と PRO 4500 の出力1,970行中964行が異なりました。[samurai small YAML:42][yaml42]、[stateful small YAML:121][yaml121]、[RoPE:289][rope289]、[main_inference_mot.py:258][mot258]、[build_sam.py:138][build138]、[11/25実験ログ:38][log38] | 23系列／2系列の割当は妥当。各系列の5行を同じ GPU 機種・ソフトウェア環境に固定し、各ホストで `_C` の読込元と穴埋めの実行を確認する。旧 lane 同様 `M2_ADAPTER_STATE_OFFLOAD` を解除し、全行に GPU・dtype・後処理設定を記録する。修論の表には、各 ID を初出の GT box で初期化する評価条件も明記する。[run_lane_fill.sh:10][lane10]、[main_inference_mot.py:276][mot276] |
> | 要修正 | 評価指標・成功/失敗の判断基準 | **確認済み。** 25系列を対応させ、全比較で同じ引き直しを使う設計は、系列等重みの平均差という問いに合います。ただし TrackEval の `COMBINED` とは別の量です。実際に旧 small 評価では同じ2行の HOTA が **COMBINED で +0.09、系列平均差で −0.12** でした。また「片方だけ正」と「片方が負」の行は、片方が明確に正・他方が明確に負のときに重複します。[旧 bootstrap:16][boot16]、[同:25][boot25]、[11/25実験ログ:110][log110]、[同:118][log118] | 主張は「この重み・評価条件で、**系列等重み HOTA が両単独法を上回る**」に固定する。各差を「正／0を含む／負」と独立に記録し、片方だけ正なら「その比較で改善を確認」、負なら「その単独法より低下」と書く。**両方の改善を同時に要求する一つの主張**なら各区間の多重性補正を必須にする理由はありません。片方ずつ独立に確証的な結論を出すなら Holm 等を事前指定する。相乗・打ち消しまで論じる場合は、同じ引き直しで交互作用 `P-M12 − P-M1 − P-M2 + P-SAM2` を別に評価する。 |
>
>
> [mot315]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/scripts/main_inference_mot.py:315
> [mot453]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/scripts/main_inference_mot.py:453
> [mot524]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/scripts/main_inference_mot.py:524
> [mot572]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/scripts/main_inference_mot.py:572
> [mot258]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/scripts/main_inference_mot.py:258
> [mot276]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/scripts/main_inference_mot.py:276
> [thr70]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-25-method2-dancetrack-prelim-eval/fill_20261210/eval_thr_mot.py:70
> [thr36]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-25-method2-dancetrack-prelim-eval/fill_20261210/eval_thr_mot.py:36
> [lane10]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-25-method2-dancetrack-prelim-eval/fill_20261210/run_lane_fill.sh:10
> [lane27]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-25-method2-dancetrack-prelim-eval/fill_20261210/run_lane_fill.sh:27
> [lane49]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-25-method2-dancetrack-prelim-eval/fill_20261210/run_lane_fill.sh:49
> [chain25]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-11-25-method2-dancetrack-prelim-eval/fill_20261210/chain_fill.sh:25
> [base107]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:107
> [base888]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:888
> [base919]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:919
> [base986]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:986
> [base594]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:594
> [base1195]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:1195
> [base499]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:499
> [base731]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam2_base.py:731
> [motion89]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/utils/mamba_stateful_motion_filter.py:89
> [motion164]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/utils/mamba_stateful_motion_filter.py:164
> [loader46]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/training/mose_adapter_eval.py:46
> [bs17]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/eval/tuning/BS10/summary.json:17
> [bs31]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/eval/tuning/BS10/summary.json:31
> [pred269]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/sam2_video_predictor.py:269
> [pred517]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/sam2_video_predictor.py:517
> [pred597]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/sam2_video_predictor.py:597
> [ad187]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/temporal_adapters.py:187
> [ad225]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/temporal_adapters.py:225
> [ad592]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/temporal_adapters.py:592
> [ad610]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/temporal_adapters.py:610
> [latent394]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/latent_correspondence.py:394
> [oldrun]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_small_20261210_fill/SAb_fill/sam2_small/dancetrack0043_run.json:18
> [oldbins]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_small_20261210_fill/SAb_fill/sam2_small/dancetrack0043_objscore_bins.json:9
> [yaml42]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/configs/samurai/sam2.1_hiera_s.yaml:42
> [yaml121]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/configs/samurai_mamba_stateful/sam2.1_hiera_s.yaml:121
> [rope289]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/modeling/sam/transformer.py:289
> [build138]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/sam2/build_sam.py:138
> [log38]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-25-method2-dancetrack-prelim-eval.md:38
> [log110]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-25-method2-dancetrack-prelim-eval.md:110
> [log118]: /mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-25-method2-dancetrack-prelim-eval.md:118
> [boot16]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_small_20261210_fill/paired_boot3.py:16
> [boot25]: /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_small_20261210_fill/paired_boot3.py:25
## 第2回（2026-12-11、第2版に対して）

- レビュアー：Claude Code のサブエージェント（general-purpose、読み取り専用、私の結論は渡さず spec とコードだけを渡した）

### Claude の確認（2026-12-11）

- bf16：`MambaStatefulMotionFilter` は入力を float32 で作るが、`self.model(x)` は `main_inference_mot.py:258` の bf16 の autocast の中で、autocast を外していない（`mamba_stateful_motion_filter.py:305-307`）。adapter は外している（`temporal_adapters.py:454,555,580`）。SAMURAI の回し直し（`results/samurai_fill_20261209/run_lane_samurai.sh`）は `--autocast_dtype` なし（＝fp16）。指摘のとおり。
- 142 の GPU は GPU0＝RTX A4000、GPU1＝RTX PRO 4500 Blackwell の2枚（nvidia-smi）。spec の「142 の2枚で15時間前後」は 23系列を A4000 にする割り当てと両立しない。指摘のとおり。
- bf16 の扱いと「P-KF＋M2」を足すかはユーザーに聞く。ほかは第3版に反映した。

### レビュアーの出力（要約と表の見出しはそのまま。表の根拠・修正案と末尾の「自分で確かめたこと」は短くまとめた）

> 判定：要修正
>
> コードを読んだ範囲では、spec「コードで確かめたこと」の主張（併用できること、手法2→手法1の順、strict な読み込みとぶつからないこと、RoPE、閾値ラッパー、SAMURAI の memory 選別、初出フレームの使い回し、0043 の 1970、全体の 245,291、sha256）は正しい。ただし `9419a8f`→`dev` の差分は、git を使わない指示のため確かめていない。
> いちばん大きい問題は bf16 です。手法1の動き予測（Mamba）は bf16 の autocast の中で動き、box の座標が 2〜4 px 刻みに丸められる。これまで手法1を評価した run は fp16 で回っていた。KF（numpy）はこの影響を受けないので、P-M1 − P-KF や P-M1 自体の値が手法1に不利な方向へずれるおそれがある（影響の大きさは推測）。
> ほかに直したい点は3つ。① 1ジョブごとの完了判定で `_run.json` の中身（adapter の方式・sha）を見ていない。141 で manifest を写し忘れると、通常の V3 のまま黙って通る。② 142 は A4000 が1枚しかないので、「142 の2枚で15時間前後」は spec 自身の割り当てと両立しない。③ 主の主張で検出できる差の目安が書かれていない。
>
> | 重要度 | 該当箇所（spec の節） | 問題（根拠。確認済みか推測か） | 修正案 |
> |---|---|---|---|
> | 要修正 | 表の行・共通（`--autocast_dtype bfloat16`）、比較対象（P-M1 − P-KF） | 確認済み（仕組み）：推論はまるごと `torch.autocast(dtype=bf16)` の中（`main_inference_mot.py:258`）。動き予測の `MambaStateful.forward` は `input_proj`（Linear 4→256）から始まり（`mamba_stateful_motion_filter.py:65`）、`_rebuild_state_from_history`・`_advance_state`（`:305-307`、`:349-351`）は autocast を外していない。adapter は `temporal_adapters.py:555,580` で外している。正規化した box の座標を bf16 にすると、1024 換算で 0.5 付近は 4 px、0.3 付近は 2 px 刻み（CPU で確認）。KF は numpy なので影響を受けない。確認済み（経緯）：SAMURAI の回し直しは fp16、手法1の表も fp16、`--autocast_dtype` の既定は float16。`samurai_mamba_stateful` を bf16 で回した記録は見つからない。推測：予測が劣化して P-M1・P-M12 の選択が変わりうる。 | (a) 診断ラッパーで動き予測の中だけ autocast を外し FP32 で回す（P-M1・P-M12 で同じ）。(b) bf16 のままなら、0043 で bf16 と FP32 を比べ、限界として書く。 |
> | 要修正 | 完了の判定（P-M2・P-M12）、未決事項（141） | 確認済み：`load_trainer_checkpoint` は ckpt の2つ上の `manifest.json` か `config_resolved.yaml` から v3_corr を判断し、無いと通常の V3 として strict に読めてしまう（`mose_adapter_eval.py:46-68`）。1ジョブごとの判定は `last_yielded` と更新回数しか見ない。動き予測の重みも設定の絶対パスで読む。 | P-M2・P-M12 は `_run.json` の `adapter_type`・`corr_*`・`trainer_checkpoint_sha256`・`model_cfg`・`autocast_dtype`・`device_name` を照合。他の3行は `_run.json` が無いこと。全行でログの mode・config・`samurai_mode`・`motion_model_type` が行と合うこと。ホストごとに動き予測の重みの sha256（142 は `ee3e2b70…`）を記録。 |
> | 要修正 | 見積もり | 確認済み：142 は GPU0＝A4000、GPU1＝PRO 4500。前回 23系列を A4000 で `sam2` 行 3.71 時間、adapter の行 6.23 時間。A4000 1枚に 5行×23系列で約24時間＋SAMURAI の分。 | 見積もりを直す。(a) 系列を丸ごと PRO 4500 に移す（1系列の5行は同じ機種、割り当てを表で残す）、(b) 141 の A4000 を使う。 |
> | 要検討 | 比較対象・判断の基準 | 推測：P-KF − P-SAM2 が大きいと、組み合わせで効いたのが Mamba か SAMURAI 一般か区別できない。 | 「P-KF＋M2」を足して 2×2 にするか、足さないなら限界として先に書く。 |
> | 要検討 | 評価指標・判断の基準 | 確認済み：同じ設定の HOTA の区間の幅は約 ±1.8、系列ごとの差は −10.9〜+10.9。推測：両方の差が 2 HOTA 近く無いと主の主張は成り立ちにくい。 | 検出できる差の目安と、「差は見えない」・COMBINED と系列平均の符号が逆のときの書き方を先に決める。 |
> | 軽微 | V1 | 確認済み：P-KF・P-SAM2 の条件、adapter が無いことの確認が無い。 | 5行すべてに条件を書く。 |
> | 軽微 | V2（warm-up） | 確認済み：予測 IoU ≤ 0.3 で stable=0 になり、次で `reset_with_observation`。準備期間は何度も起きる。 | 「直前の reset から5回以上受け入れた後の行では真」「`selected_idx == argmax(weighted_scores)`」と書く。 |
> | 軽微 | V3 | 確認済み：alpha=0 の run も閾値0にしないとバイト比較は落ちる。 | 閾値の上書きと重ねると明記。 |
> | 軽微 | V2・本番 | 確認済み：V2 の出力の置き場所と、本番の列のスクリプトで回すかが無い。 | V2 は本番と同じ列のスクリプト・完了判定で回す。0043 の出力を本番に使うかも決める。 |
> | 軽微 | `_C`・本番 | 確認済み：`_dt/sam2/` に `_C.so` は無く、editable finder で本体の `_C.so` が読まれる。 | ジョブごとに `sam2._C.__file__` と sha256 を記録。 |
> | 軽微 | 未決事項（`_dt` の片付け） | 確認済み：`_dt` に `comet_logs/` と `visualization/<mode>/small/` ができる。 | `_dt` を消す前の照合に入れる。 |
>
> 自分で確かめたこと：spec の主張（`sam2_base.py:1181-1197`・`:551`・`:594-650`・`:898-928`・`:499`、`sam2_video_predictor.py:597-606`、`transformer.py:289-291`、motion filter が nn.Module でない、設定ファイルの差分）、0043 の 14 ID・1,970 と val 全体の 245,291（GT から再計算）、2つの sha256、P0 の run の manifest。未確認：`9419a8f`→`dev` の差分、RoPE の数値実験の再実行。手法1は 10/26 に PRO 4500 で25系列を回した記録がある。
