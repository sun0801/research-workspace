---
date: 2026-11-20
project: kaggle-name-that-llm
status: approved
approval_basis: ユーザー依頼 2026-11-20 23:40（空きGPUで、.704系統から外す部品を自前で作り直す案のspec化）。ユーザー承認 2026-11-21 00:20頃（別セッション経由の引き継ぎで「方針OK、承認済みとしてrunner実装→pilotから進める」）
execution_status: runner-implementation
tags: [spec, experiment, gpu, qwen3-embedding-8b, lora, license-clean, native]
---

# native Qwen3-Embedding-8B expertの自前学習（`.704`系統のnative部品の置き換え）

## 目的と背景

- `.704`の採点済みsource（Alex Chilton `name-that-llm-0-704-what-moved-the-board` v1、ref `58585786`）は、最終段で「native Qwen8 expert」を`native_share 0.40`で混ぜる。log空間で`(1-0.40)·logP + 0.40·lp_fold`をfold平均する。
- このtask重みは`lightningv08/ntl-olmo2-native24-final-inference-assets`内の`ntl-native-q8-multidepth-fivefold-0679`（作者CHEN Han、元Dataset `concyclics/ntl-native-q8-multidepth-fivefold-20261103`）。aggregate licenseは`Other`で、重みの再利用条件が書かれていない。このため自前のライセンスclean候補（`notebooks/name-that-llm-private-alex704-qwen14-own/`）では`native_share 0`にしている。
- 公開の提出履歴では、このexpertを40%で足した版が`.673→.680`に上がった（Alex Chilton「All Public + What Failed」run 80、作者報告）。`.704`系統で外す部品の中では寄与が最も大きい。
- 学習レシピは同梱の`study.json`・`manifest.json`・`calibration/fold*.json`と、推論コード`native_q8.py`に残っている。baseのQwen3-Embedding-8BはApache 2.0なので、同じレシピで自分で学習し直せばライセンスが明確な代替を作れる。
- 仮説: 自前native expertを`.704`自前Q14候補に`share 0.40`で戻すと、nativeなしの版よりPublic LBが`+.005`以上上がる。

## 参照するもの・使わないもの

- 元の重み（`fold*/trainables.safetensors`）と、公開token列・OOF参照（`tokens.npz`、`oof_reference.npz`）は、学習・推論・初期化・比較のどれにも使わない。読むのは設定値（`study.json`、`manifest.json`、`calibration/fold0.json`）と推論コードだけ。
- 元の外部学習データ（196,190行、`data_manifest_sha256`だけが記録され、出所は不明）は使わない。外部データは、これまでと同じOpen Pool v15（CC-BY-SA-4.0、212,623行）だけを使う。

## 固定する設定（`study.json`の`controls`／`warmup_controls`と`native_q8.py`に合わせる）

- **Base**: `Qwen/Qwen3-Embedding-8B`（Apache 2.0、元はrevision `1d8ad4ca…`）。全36層を使う。入力は`INSTRUCTION`（`'Instruct: Identify the language model that generated the text based on its writing style.\nQuery: '`）＋本文。末尾に`<|endoftext|>`（151643）を付け、最大512 token。
- **特徴**: depth `(3,6,9,12,18,24,30,36)`の最終token位置のhidden stateを取る。36層目は`last_hidden_state`をL2正規化する。各depthにLayerNorm（fp32）をかけ、連結（32,768次元）してplainとcenteredの2つのhead（18クラス）に入れる。
- **LoRA**: 全層の`q/k/v/o/gate/up/down_proj`、`r=16`、`alpha=32`（scale 2.0）、`dropout=0.05`、fp32のA/B行列。head dropoutは0.1。保存形式は推論側`NativeQ8`の`trainables.safetensors`の名前と形に合わせる。
- **Stage 1（外部warmup）**: Open Pool v15で2 epoch、実効batch 64、adapter LR `2e-4`、head LR `5e-4`、CEのみ（centered係数0）、label smoothing 0.05、weight decay 0.01、grad clip 1.0、warmup比0.1、seed 42。クラス順を揃えたサンプリング（`per_update_class_sequence_matched`）は、再現できる範囲で行い、できなければ通常のshuffleとして違いを記録する。
- **Stage 2（official）**: 該当foldの学習行で2 epoch、1 updateあたりprompt group 4つ。adapter LR `5e-5`、head LR `5e-4`。損失はplainのCE＋0.5×centered（group平均を引いた特徴）のCE。label smoothing 0.05。
- **精度**: A4000（16GB）では、baseをNF4・計算をBF16にする（元の推論はfp16のbase）。fp16のGradScalerは使わない。
- **fold**: 登録済みの`GroupKFold(prompt_id, 5)`（`artifacts/2026-11-06-cpu-cycle/folds.parquet`）。元は独自のprompt 5-fold。

## 元レシピとの違い（記録して進める）

1. **Stage 1を5 foldで共有する**: 元は「fresh backbone」からfoldごとに学習した可能性がある。ここでは1回のwarmupを全foldで共有し、そこから5 foldのStage 2を分ける。Stage 1のpoolからは、official trainのどのpromptにも一致・近似する行を全fold分まとめて除く（Q14 specのfold filterの和集合）。どのfoldのheld-out promptも、warmupに入らない。
2. **外部データ**: 元の196,190行（出所不明）ではなくOpen Pool v15を使う。
3. **calibration**: 推論側は、foldごとの`plain_scale`・`centered_scale`・`selected_centered_weight`を読み、`outer_labels_used=false`を要求する。元はinner CVで選んでいる（fold0は`selected_centered_weight=0.5`、scale約1.1〜1.2）。inner CVの追加学習はしない。weightは元の選択値0.5に固定し、scaleは1.0に固定する。`outer_labels_used=false`は事実どおりに書く。
4. **精度**: NF4 base（上記）。

## 実装の範囲

- 候補専用の新しいrunner `src/gpu_native_q8_openpool_lora.py`を作る。データ読み込み・preflight・lock・checkpoint・SIGTERMでの安全停止・`--resume`は、既存の`gpu_openpool_qlora.py`の補助関数と、Q14 runnerの書き方に合わせる。既存runnerの挙動は変えない。
- 出力はfoldごとの`fold{k}/trainables.safetensors`と`calibration/fold{k}.json`、`manifest.json`（クラス順）。推論側`NativeQ8`のloaderにそのまま渡せる形にする。
- 最初に、推論側`native_q8.py`のloaderでランダム初期化の自前出力を読み込めることを、CPUまたは小さい入力で確認する（名前・形・dtypeの互換）。
- run artifactは`artifacts/gpu20-native-qwen3-embedding-8b-openpool-v15/`に置く（Git対象外）。

## GPUと資源の条件

- **使うGPU**: Host142 GPU0、Host141 GPU1・GPU2（A4000 16GB）。Host142 GPU1はQwen14 full-fit、Host141 GPU0はQwen14 fold0が使用中なので触らない。各runはUUIDを固定し、既存の資源gate（実測peak＋4,096 MiB、`MemAvailable >= 16 GiB`、他プロセスなし）に従う。Host141は使う直前に空きを確認する。
- **pilot**: 512 token、microbatch 1で、load・forward・backward・optimizer stepを通す。Stage 1とStage 2×5の所要時間を見積もって記録する。
- **見積もり**: 粗い見積もりでは、Stage 1は392,380行×2 epoch相当で、A4000 1枚で約100時間かかる（Q14の実測0.9秒/行からの類推）。Stage 2は1 foldあたり約1〜2時間。
  - pilotの見積もりでStage 1が72時間を超える場合は、Host141のGPU1・GPU2の2枚でDDP（world 2）にしてよい。元の`warmup_world`も2。それでも72時間を超える場合は、本学習の前に報告する。
  - Stage 2の5 foldは、空いているA4000に分けて並行に回してよい。
- **pilotが通らない場合**: 系列長・層数・LoRAの範囲は変えずに報告する。

## 評価と採否（2026-11-16改訂の方針に従い、LBで決める）

1. **pilot**: 資源条件を満たし、loss・logit・勾配がすべて有限であること。
2. **fold 0のOOF**: Stage 1→fold 0のStage 2の後、fold 0のheld-out行で、calibration後のBAを出す。
   - BAが`.60`未満なら、残りのfoldに進まずに報告する。参考値として、元のinner選択スコアは約`.676`、自前Q14の判定線は`.58`。
   - `.60`以上なら、fold 1〜4を進める。
3. **5 fold OOF**: 全fold分のOOF BAを記録する。CVは「明らかに悪化していないか」の足切りにだけ使う。
4. **Kaggleでの確認**: 自前のnative重みを、自分のprivate Dataset（予定するライセンスはCC BY-SA 4.0）に置く。次の2つをprivate Notebookでpreview・runtimeまで確かめてから、提出して比べる。
   - (a) `.704`自前Q14候補（native 0）
   - (b) (a)に自前nativeを`native_share 0.40`で戻したもの
   - shareや他の設定は変えない。両方の提出は、自前Q14のfull-fit artifactが揃ってから行う。
5. **採用**: (b)のPublic LBが(a)より`+.005`以上高ければ採用する。shareをLBを見ながら調整し続けることはしない。

## 記録

- 実験ログ: `experiments/2026-11-20-native-qwen3-embedding-8b-own.md`。pilot、Stage 1、fold 0、5 fold、Kaggle資産、提出ごとに、変化があったときだけ追記する。
- ライセンスの根拠を1か所にまとめる（Qwen3-Embedding-8B Apache 2.0、Open Pool v15 CC-BY-SA-4.0、competition data CC BY-SA 4.0、自前コード）。
- READMEの「現在の状況」と`summary`を更新する。

## 対象外

- 元のnative重み・token列・OOF参照・外部データを使うこと。
- GSQ（Qwen3.8-27B tail8 adapter、`gsq_share 0.03`）とprefit readout（`.704`では`tfidf_w`・`distort_w`・`svc_w`がすべて0）の作り直し。寄与が小さいか、効いていないため。
- 自前の重みやDatasetを公開すること。
- 系列長・層数・LoRAの範囲を変えた別の比較（別specにする）。

## 関連して見つかったこと（このspecの対象外）

- `.704`自前Q14候補のビルド（`/tmp/build_alexchilton_704_qwen14_own.py`）は、`deb`メンバー（DeBERTa-v3-large、`w 1.0`）を「ライセンス不明」として外している。しかし推論コード`run_enc`が読むのは`DEB = .../ntl-handwriting-blend/deberta_v3_large`の`encoder/`と`head.safetensors`である。このDatasetはCC BY-SA 4.0、DeBERTa baseはMITで、`.620`基準と同じ資産になる。`nlm-enc-v5`（ModernBERT encoder）は添付されているが、activeなメンバーには使われていない。したがって`deb`は学習なしで戻せる見込みである。11/16改訂の「既存の部品を足したLB確認」として扱えるかは、Dataset版の再確認後に判断する。
