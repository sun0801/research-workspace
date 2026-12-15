---
date: 2026-12-16
project: kaggle-name-that-llm
status: approved-for-agent-execution
tags: [diagnostic, qwen3-embedding-8b, native-q8, gpu]
---

# V27 + Native Q8 reader の局所推論診断

実施根拠: ユーザーの2026-12-15「委任の線引き」で、新しいGPU比較は短いspecを作成して開始してよい。目的は、hidden rerunで原因不明の例外になった Native Q8 reader のモデル読込・fold重み互換・forwardを局所的に切り分けること。

## 対象と範囲

- Base model: `artifacts/model-cache/candidate08-qwen3-embedding-8b-kaggle-v1/`（Qwen3-Embedding-8B）。
- Adapter/head/calibration: `artifacts/native-q8-own-dataset-staging-public/upload/native-assets.tar`（自前Native Q8 public Datasetと同一資材）。
- Inference helper: private preview v1から保存した `/tmp/v27-native-preview-v1/native_q8.py`。検証用コピーだけを使い、Kaggle Notebookや同repoのrunner/configは編集しない。
- Query: ローカルcompetition `test.csv`の先頭1行（本文のみ。ラベルを参照しない）。5 foldをすべて推論し、出力は`/tmp`へ保存する。
- 所要上限: 30分。長時間学習やKaggle push・submissionは行わない。

## 資源gate

- Host142ローカルで実行し、直前にGPU UUID・空きVRAM・RAM・既存processを確認する。GPU0 A4000とGPU1 RTX PRO 4500が空き、Host `MemAvailable >= 16 GiB` の場合だけ開始。
- `CUDA_DEVICE_ORDER=PCI_BUS_ID`を設定し、GPU UUID順と2枚の割当を記録する。2枚を使い、helperの2-GPU layer-mapを通す。
- 各GPUに4 GiBのreserveを残す。GPU0 16 GiBの使用量上限は12,280 MiB。いずれかがgateを超える場合は安全に停止し、retryや設定変更はしない。
- Codex rate guardが15%以上であることを開始直前に確認する。

## 方法・採否

1. asset tarを`/tmp`へ展開し、既存`CHECKSUMS.sha256`を`sha256sum -c`で確認する（hash本文は記録せず、一致・コマンド・先頭8桁のみ記録）。
2. helperの`--limit 1 --batch 1`で、5 foldのモデル読込と1行推論を一度だけ実行する。生成物にfold `0..4`、shape `(5,1,18)`、finite logitsが揃うこと、所要時間とpeak VRAMを確認する。
3. 成功なら「Native model/asset/helperの局所互換は通過」とし、hidden rerunの原因が特定できたとは結論しない。失敗なら最初の例外を保存し、原因の見立てを記録する。
4. 結果にかかわらず、Kaggle candidate、share、推論設定を変更せず、再提出しない。これはフルNotebook/runtime/scoreの代替ではない。

## 既存runnerとの違い

既存runnerはKaggle上でV27全体を実行し、GLM/Kimi/ATLAS等を含む全推論と9時間枠を評価する。この診断はそのうち自前Native Q8 readerのモデル読込・5-fold forwardだけを局所実行し、hidden test依存のmount・統合・全runtimeを評価しない。
