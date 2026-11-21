---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [experiment, gpu, qwen3-embedding-8b, lora, license-clean, native]
spec: specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md
---

# native Qwen3-Embedding-8B expertの自前学習（実験ログ）

[承認spec](../specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md)に従う。

## ライセンスの根拠

- Qwen3-Embedding-8B: Apache 2.0（Kaggle Model `qwen-lm/qwen-3-embedding/Transformers/8b` v1、local cache `artifacts/model-cache/candidate08-qwen3-embedding-8b-kaggle-v1`、READMEのlicense表記 apache-2.0）
- Open Pool v15: CC-BY-SA-4.0／competition data: CC BY-SA 4.0／runner・configは自前コード
- 元のnative重み・token列・OOF参照・外部データは読まない（runnerは設定値の記録だけを使う）。

## runner実装（2026-11-21 00:00–00:10 JST）

- 新規 `src/gpu_native_q8_openpool_lora.py`、config `configs/gpu20-native-qwen3-embedding-8b-openpool-v15.json`、互換検査 `scripts/check_native_q8_export.py`（Kaggle repo commitは下記）。既存runnerは変更なし。
- モード: `--pilot`（GPUごと）、`--stage1`（共有warmup。torchrunでdata parallel可、勾配はrank間でall-reduce）、`--stage2 --fold K`（stage1 exportから開始し、held-out foldをloaderと同じwindow・calibration式で評価してexport）。checkpointは25 updateごと、SIGTERMで安全停止、`--resume`。
- 特徴・LoRA・保存名は`native_q8.py`の`NativeQ8`に合わせた（depth (3,…,36)の最終token、36層目はL2正規化、depthごとfp32 LayerNorm、plain/centered head、LoRA A/B fp32、キー`encoder.backbone.base_model.model.<module>.lora_{A,B}.default.weight`）。
- specからの追加の実装上の違い（記録）:
  - Stage 2のcentered CEは、group内の他の行の特徴をno-gradで先に計算し、自行だけ勾配を通したgroup平均で中心化する（行ごとにbackwardするmicro batch 1の制約のため）。group sizeが2〜18のときだけ適用（loaderの`eligible`と同じ範囲）。
  - 学習の入力はloaderの最初のwindow（instruction＋本文を511 tokenで切って`<|endoftext|>`）。長文の2番目以降のwindowは推論・評価でのみ使う。
  - schedulerはlinear warmup 10%（元の種類は記録なし）。
- tokenizer: local cache（Kaggle版）は`add_special_tokens=True`で`<|endoftext|>`を付けない。loaderの`assert tokenizer('')==[151643]`は、推論用に同梱する`base/`のtokenizer設定に依存する。学習側は`add_special_tokens=False`＋手動付与でloaderの`windows()`と同じtoken列になるため影響なし。Kaggle資産化の際に、EOS post-processor付きのtokenizer設定（公式Apache 2.0版）を同梱する必要がある（未対応・要確認）。

## pilot（2026-11-21 00:06–00:25 JST）

- Host142 GPU0（A4000）: 1回目はrunner内のtokenizer検査（上記）で開始前に停止→検査を`<|endoftext|>`のID一致に変更。2回目は資源gate通過だが計時が初回呼び出しのみで過大（`pilot-135ac6e4-superseded-cold-timing.json`として保全）。実データ16行のwarm計時を追加して3回目: finite logits/loss/gradients、peak 8,160 MiB＋reserve 4,096 / 16,376 MiB、warm 0.914 s/row（平均164 token）。
- loader互換: pilot後の自前trainablesを`scripts/check_native_q8_export.py`で検査し、524キーの名前・形・fp32・有限性がすべて一致（`match: true`）。
- Host141 GPU1・GPU2（A4000）: model cacheを転送（sha256全ファイル一致）、runner/configもsha256一致。両GPUでpilot pass（peak 8,160 MiB）、warm 1.22 / 1.18 s/row（Host141はHost142より遅い）。
- 見積もり（15%余裕込み、Open Pool 212,623行×2 epoch）: Stage 1はHost142 GPU0単独で約124 h、Host141 GPU1＋GPU2のworld 2で約81 h。Stage 2は1 foldあたり約1.6 h。
- **world 2でも72 hを超えるため、specに従い本学習（Stage 1）の前にユーザーへ報告する。** Stage 1は未開始。

## Stage 1開始（2026-11-21 00:18 JST）

- ユーザーが約81 hの見積もりを承認（00:17 JST頃）。Host141 tmux `native-q8-stage1-141`、`torchrun --standalone --nproc_per_node 2`、`CUDA_VISIBLE_DEVICES=GPU-51b57ca0…,GPU-48a73ba5…`、`--stage1 --long-fit-reported`。log `artifacts/gpu20-native-qwen3-embedding-8b-openpool-v15/stage1.log`。
- Stage 1 pool: 212,506行（全official promptの近似一致の和集合11 group・117行を除外）、3,321 update/epoch × 2 epoch（実効batch 64、rankごと32行）。開始時の使用VRAMは各GPU約7.9 GB。
- DDPの勾配集約は新規実装のため、最初のcheckpoint（25 update）で速度・lossの有限性・両rankの稼働を確認する。
- 00:42 JST: 初回checkpoint step 25/6,642（15:37:16Z）、mean loss 2.982（有限、ln 18≈2.89にlabel smoothing込みで開始直後相当）、両rank稼働（GPU1/2各8.4 GB、空き7.6 GB）、`stop_requested=false`。stage1_planから約16.6分/25 update＝約39.7 s/update（初回load込み）。この速度なら残り約73 h（11/24 01時台）。定常速度は次のcheckpointで確認する。
- 01:13 JST: step 75（16:10:13Z）、loss 2.982→2.882→2.788と低下。定常速度は25 updateあたり986–994 s＝**約39.5 s/update**（rankあたり32行で1.23 s/行、pilot計時と整合）。残り6,567 updateで約72 h、完了見込み11/24 01時台（Stage 2はその後）。VRAM空き7.6 GBで安定。
- 03:49 JST: step 275（18:44:08Z）。step 175以降の25 update間隔は1,230–1,240 sで安定し、**約49.3 s/update**（step 75までの約39.5 sより25%遅い）。両rank・GPU0のQwen14 fold0とも稼働中で、Host141のload averageは3.0、他のcompute processはない。原因は未特定（行の長さの偏り、またはGPU0との同居による帯域の競合が候補）。この速度が続くと残り6,367 updateで約87 h、完了見込みは11/24 18時台（承認時の81 h見込みより約6 h遅い）。

- 2026-11-21 14:05 JST: Scheduled Host141 poll confirms `native-q8-stage1-141` and both torchrun ranks remain active on the configured GPU1+GPU2 UUIDs. Stage1 reached step 1,100/6,642, mean loss `1.8007262`, `stop_requested=false`. The last three 25-step intervals averaged 44.21 s/update (latest interval 49.6 s); with 5,542 Stage1 updates remaining, the provisional estimate is about 78.3 h including 15% margin, before the unmeasured Stage2. GPU1/GPU2 use 8,393/8,391 MiB; Host141 `MemAvailable` is 99,360,092 kB, safely above 16 GiB. No process or GPU allocation was changed.
- 2026-11-21 14:41 JST: Scheduled Host141 poll: Stage1 is at step 1,125/6,642, mean loss `1.7930592`, `stop_requested=false`, with both DDP ranks active on their pinned UUIDs. The latest 25-step interval took about 49.7 s/update; 5,517 Stage1 updates remain, projecting ~87.6 h including 15% margin, before unmeasured Stage2. GPU1/GPU2 use 8,393/8,391 MiB; Host141 `MemAvailable` is 99,378,780 kB. No job or GPU allocation changed.
