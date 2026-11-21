---
date: 2026-11-18
project: kaggle-name-that-llm
status: approved
approval_basis: user-request-2026-11-18（自前学習のspec案を作成してCodexへ渡すよう依頼）
execution_status: fold0-resumed-running; full-fit-running
tags: [spec, experiment, gpu, qwen3-14b, lora, open-pool, license-clean]
---

# Qwen3-14B adapterの自前学習（ライセンスが明確なQ14の置き換え）

> **ユーザー承認（2026-11-18）**: このspecの範囲で、runnerの実装（または設定の追加）、pilot、fold 0の学習、全データ学習、Kaggle上のprivate資産化とLBでの確認までを進めてよい。外部への公開（Datasetの公開、Discussionへの投稿）は含まない。

## 目的と背景

入賞を目指すため、ライセンスが明記されていない外部部品は提出に使わない。

- 公開LB `.69`〜`.70` 台のNotebookの多くは、`nuridudak/ntl-q14-lora-v4`（Qwen3-14B LoRA adapter＋heads、以下OQ4）を `n14b_clean` memberで使う。OQ4のDatasetはlicense欄が `other`、説明欄が空で、LICENSEファイルもない。
- HALX2158（mizuno0522）のwriteup「What the 0.684 public line costs when unlicensed inputs are removed」（2026-11-13）によると、`.684` 系からOQ4を外すと `.671` に下がる（寄与は約 `.013`）。
- OQ4の `meta.json` には学習レシピが書かれている（下記）。base modelのQwen3-14B-BaseはApache 2.0なので、同じレシピで自分で学習し直せば、ライセンスが明確な代替を作れる。
- 仮説: 自前のQ14 adapterをOQ4の代わりに使えば、`.70` 系Notebookのスコアをライセンスが明確な形で再現でき、手元の現best（Public `.626`、`.684` 基準は採点待ち）を上回る。

## 参照するもの・使わないもの

- OQ4の `meta.json` と `adapter/adapter_config.json` は、設定値を知るためにだけ読む。OQ4の重み（`adapter_model.safetensors`、`heads.safetensors`）は、学習・推論・初期化・比較のどれにも使わない。
- OQ4の学習データ（`prompt-disjoint pool v4`、193k行、そのうち10/24〜25の公開生成99k行）は、出所とライセンスが確認できないため使わない。
- 外部データは、これまでと同じOpen Pool v15（`crtproduction/name-that-llm-open-pool` v15、CC-BY-SA-4.0）だけを使う。

## 固定する学習設定（OQ4 `meta.json` に合わせる）

- **Base**: `Qwen/Qwen3-14B-Base`（Apache 2.0）。先頭27層だけを使う（`keep: 27`）。
- **Pooling**: 層 `[2,4,6,9,13,17,22,27]` のmean pooling。分類headは18クラス。
- **LoRA**: `r=16`、`alpha=32`、`dropout=0.05`。対象moduleは `adapter_config.json` の値に合わせる。head dropoutは `0.1`。
- **系列**: `max_len=447`。末尾に `<|endoftext|>`（`eos_id=151643`）を付ける。
- **最適化**: adapterのLRは `5e-5`、headのLRは `5e-4`、weight decayは `0.01`、warmup ratioは `0.1`、`epochs=2.0`、`seed=42`、gradient checkpointingあり。
- **バッチ**: `triplets_per_step: 6`、`group: 3` の意味（学習目的が分類のcross entropyだけか、triplet系の損失を含むか）は、実装前に公開Notebookや作者の説明から確認する。確認できない場合は、cross entropyで実効バッチを18にし、OQ4との違いとして記録する。
- **学習の流れ**: stage 1はOpen Pool v15で学習する。foldごとのpool filterは、既存のOLMo2 spec（`2026-11-14-olmo2-7b-4bit-openpool-lora-spec.md`）と同じにする。stage 2はofficial trainで学習する。
- **精度**: base重みはNF4、計算はBF16にする。fp16のGradScalerは使わない（11/13のQwen3-14B pilotで、GradScalerが原因とみられる非有限勾配が出たため）。

## 推論側との互換（最初に確認する）

- 置き換え先の `.70` 系Notebookで、`n14b_clean` memberがOQ4を読み込むコードを読む。adapterとheadsのファイル形式、pooling、tokenize、eosの付け方、logitの出し方を確かめる。
- 自前adapterは、そのloaderにそのまま渡せる形式（`adapter/`、`heads.safetensors`、`meta.json`）で出力する。

## 実装の範囲

- 既存の `src/gpu_openpool_qlora.py`（OLMo2用）で、configを足すだけで対応できるなら、新しいconfig（例: `configs/gpu19-qwen3-14b-base-keep27-openpool-v15.json`）だけを追加する。
- コードの変更が必要な場合は、候補専用の新しいファイルを作る。既存runnerのOLMo2での挙動は変えない（リファクタと挙動変更を分ける）。
- run artifactは `artifacts/gpu19-.../` に置く（Git対象外）。

## GPUと資源の条件

- **GPU**: Host142 GPU1（32GB、11/17に予約解除済み）を優先する。使えない場合はHost142 GPU0、またはHost141の16GB GPUを使う。どの場合も、既存specの「GPU・メモリ安全」とOLMo2 specの資源gate（実測peak＋4,096 MiBのreserve、`MemAvailable >= 16 GiB`、他プロセスなし）に従う。
- **pilot**: 447 token、microbatch 1で、load・forward・backward・optimizer stepを通す。全fold分と全データ学習の所要時間の見積もりを記録する。
- **見積もりが長い場合**: 合計が72時間を超える見込みなら、本学習の前にユーザーへ報告する。
- **pilotが通らない場合**: 試してよい変更は、使うGPUを32GBのGPU1へ移すことだけ。系列長やLoRAの範囲は変えずに報告する。

### 改訂（2026-11-19、ユーザー承認）: Host141への移動と全データ学習の並行実行

- **移動**: ユーザーが研究でHost142を使うため、fold 0はHost141のA4000へ移して、`--resume` で続きから再開する。ユーザーから指示があるまで、Host142のGPU0/GPU1はKaggleで使わない。上の「Host142 GPU1を優先する」より、この項を優先する。
- **全データ学習の並行開始**: fold 0の結果を待たずに、全データ学習（評価と採否の手順3）をHost141の別のA4000で今すぐ始めてよい。72時間を超える見込みは、ユーザーが承認済み。全データ学習の設定は手順3のとおりとし、fold 0と同じ固定設定を使う。
  - fold 0のBAが `.58` 未満になったら、全データ学習はその時点で安全に停止し、checkpointを残して報告する。
  - `.58` 以上なら、全データ学習をそのまま続け、終わったら手順4へ進む。
- **資源条件**: 2つのrunは、それぞれ別のGPUでUUIDを固定する。GPUごとに資源gate（実測peak＋4,096 MiB）を確認する。Host141の `MemAvailable >= 16 GiB` は、2つのrunを合わせた状態で確認する。
- **途中での移動**: 今後もユーザーの指示があれば、checkpointの保存直後に安全に停止し、別のGPU・ホストで `--resume` から再開してよい。

## 評価と採否（2026-11-16改訂の方針に従い、LBで決める）

1. **pilot**: 上の資源条件を満たし、loss・logit・勾配がすべて有限であること。
2. **fold 0のOOF**: 保存済みの `GroupKFold(prompt_id, n_splits=5)` のfold 0だけで、stage 1→stage 2を学習・評価する。BAを、OQ4作者の全OOF `.636`、既存のOLMo2のfold 0（`.574`）と並べて記録する。
   - fold 0のBAが `.58` 未満なら、全データ学習へ進まずにユーザーへ報告する。
   - `.58` 以上なら全データ学習へ進む。5 fold全部のOOFは、この採否には必須にしない。
3. **全データ学習**: stage 1はOpen Pool全体で行い、official trainとの完全一致だけを除外する。stage 2はofficial train全件で行う。
4. **Kaggleでの確認**: 自前adapterを、自分のprivate Datasetに置く。予定するライセンス表記はCC BY-SA 4.0（学習データの条件に合わせる）。次の順にprivate Notebookで3行previewとruntimeを確かめ、提出する。
   - (a) `.70` 系の公開Notebook（候補はスコアの根拠とライセンスを確認して1つ選ぶ）で、OQ4を自前adapterに置き換えたもの。置き換えるのはOQ4だけで、blend比（例: 72/28）は変えない。ほかに使われている部品は、ライセンスを確認する。ライセンスが明記されていない部品は外すか、明記された代替に置き換え、その内容を記録する。
   - (b) 今の基準Notebookに、自前Q14を固定の重みで足したもの。
5. **採用**: Public LBが、そのときの手元best＋`.005` を超えたら採用する。重みやblend比を、LBを見ながら調整し続けることはしない。

## 記録

- 実験ログは `experiments/2026-11-18-qwen3-14b-own-adapter.md` にまとめる。pilot、fold 0、全データ学習、Kaggle資産、提出ごとに、変化があったときだけ追記する。
- 次のライセンスの根拠を、ログに1か所でまとめて記録する。
  - Qwen3-14B-Base: Apache 2.0
  - Open Pool v15: CC-BY-SA-4.0
  - competition data: CC BY-SA 4.0
  - 自前のコード
  - 置き換え先Notebookの各部品のライセンス
- READMEの「現在の状況」と `summary` を更新する。

## 対象外

- OQ4の重みやOQ4の学習データを使うこと。
- 自前adapterやDatasetを公開すること、Discussionへ投稿すること（ユーザーの判断で別途行う）。
- 系列長・層数・LoRAの範囲を変えた別の比較。これを行う場合は、別のspecにする。
