---
date: 2026-12-20
project: kaggle-name-that-llm
type: spec
status: authorized
tags: [kaggle, validation, kimi, prompt-grouped]
---

# Kimi layer-69 probeのfold-safe OOF検証

## 実施根拠

承認済みStage 1 specの範囲で、足りない中間出力をHost142 GPUで計算する。2026-12-15の「委任の線引き」は、新しいGPU比較は短いspecを記せば追加承認待ちなしで開始できるとしている。

## 目的と比較

- V42のKimi K3 INT3 readerからlayer 69のpooled hidden stateを取得し、既存のprimary / confirmation prompt-grouped foldsで、fold外ラベルを使わないKimi probeを評価する。
- 基準は保存済みfive-reader proxyのOOF base/refined logits。比較する予測はV1 GLM refined proxy argmaxと、Kimi probeをV42の`plan.update`へ加えたprobe-only output。
- V42 exact logits、Kimi paired GLM reference cacheがないので、結果はprobe-only proxy診断であり、exact V42再現・LB予測ではない。公開`kprobe_d9_69_c01.npz`は学習fold provenanceがなく、OOF BAには使わない。

## 対象・範囲

- 既存のKaggle公開V42コード`kimi_reader.py`、`kimi_worker.py`、`kimi_plan.py`のreader/更新規則。コード自体は変更しない。
- 公開Kimi K3 INT3 weights (`andy2709/kimi-k3-int3-t4`) と、ローカルtrain.csv、既存prompt fold splits、`oof_logits.npz`を使う。
- layer-69 hidden stateはラベルを参照せずtrain全行について1回抽出する。各foldで標準化・18成分PCA・18クラスLogisticRegression（固定`C=0.1`）をfold-train行だけでfitし、held-out promptだけを採点する。PCA/linear probeの形状は公開artifactの構造に合わせる。`C=0.1`はファイル名`c01`からの推定であり、公開学習設定の再現とは主張しない。
- foldごとのprobe logitをV42の候補queue・locked行・top-choice更新ルールへ渡し、 paired GLM referenceがないためcontrast shiftは0とする。変更はheld-out行のみ許可。
- 対象外: 公開KProbeを用いたOOF BA、重みや学習データの提出、段階2の部品採用。

## 資源gateと手順

1. 全8 model variationと3 support artifactのmanifest/hashを検証する。
2. Host142で起動直前にGPU0/GPU1のUUID・process・VRAM使用量、`MemAvailable`を確認。GPU0/GPU1とも他研究プロセスがなく、各GPUで空きVRAMが`max(4 GiB, 25% total VRAM)`以上、Host `MemAvailable >= 16 GiB`の場合のみ開始する。UUID固定・`CUDA_DEVICE_ORDER=PCI_BUS_ID`を使う。
3. `kimi_reader.run_groups`のchunked inferenceでlayer 69までを実行し、peak VRAMがreserveを割らないこと、全2,699行の有限・一意なID対応、tokens/secと完了時間を記録する。OOMまたは安全gate違反は即停止し、OOM回避の再試行はしない。
4. 保存したhidden statesからprimary/confirmation各5 foldでfold-specific probeをfitし、BAと変更/救済/悪化件数を測る。base/refined OOF logitsとのID・label順を検証する。

## 判定・リスク

- 推論完了見込みがStage 1の12/23判断を妨げる場合は全fold完走を狙わず、完了済み範囲と理由を記録する。
- 公開probeの学習provenance不明はlabel leakageの可能性として扱い、prompt-fold BAに使わない。
- Kimi K3 LicenseにModel-as-a-Service / 大規模商用利用条件がある。内部のローカル検証のみとし、有料API・外部サービス化を行わない。
- 全結果を`experiments/2026-12-19-public-stack-local-validation.md`へ追記し、READMEには結論と再開点だけを反映する。
