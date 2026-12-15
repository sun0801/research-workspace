---
date: 2026-12-15
project: kaggle-name-that-llm
status: approved
approval_basis: 主spec「委任の線引き（2026-12-15）」のユーザー承認（短いspecで新しいGPU比較を開始可、Rules適合のDataset公開は判断して実施可）
tags: [spec, experiment, permissive, native-q8, kirill-v27]
---

# Kirill V27 + 自前 Native Qwen3-Embedding-8B 比較

## 目的

Private V27 baseline（parent ref `381952214`、mirror2 fork submission ref `59904027`）に含まれるthird-party Native Q8を、既存の自前5-fold Native Q8で固定置換し、Public LBで比較する。V27は現在Public `.737`（親作者報告）。baseline ref `59904027`の採点結果が出る前は、候補のローカル準備だけ行い、Kaggle実行・提出は重ねない。

## 候補・変更範囲

- 自前asset source: Kaggle Dataset `suntree0801/ntl-native-qwen3-embedding-8b-own-stage2` v1（private、既存specのStage2五fold、OOF BA `.684643301`）。base Qwen3-Embedding-8BはApache-2.0、DatasetはCC-BY-SA-4.0。native loader用の`fold*/trainables.safetensors`、calibration、manifest、base tokenizer/configが含まれる。
- Rules 6(a)に合わせ、既存private Datasetは変更せず、同じmodel-only assetsを使う別slug `suntree0801/ntl-native-qwen3-embedding-8b-own-stage2-public` をCC-BY-SA-4.0で新規作成する。README・attributionを公開用に直し、raw train/Open Pool rowsが含まれないことを確認してからuploadする。
- V27のprivate mirror2 forkを複製し、cell 15の`NATIVE`解決先だけ自前Datasetの`native-assets/manifest.json`へ向け、kernel metadataに自前Datasetを追加する。既存の`lightningv08` Datasetは他資産用に維持する。native share `.40`、group-embedding設定、全モデル・推論・後処理は固定し、NativeQ8の五fold weights/calibrationだけを置き換える。`qwen_groups.py`はこのbundleのsmall `base/` config/tokenizerをstageして公開Qwen base weightsを読むため、support filesが同じbaseに一致することも確認する。mirror sourceの3参照は維持する。
- 実装前にloader/export形状・dtypeをCPU/meta-deviceで再確認する。公開するDatasetにはモデル資産と説明・attributionのみを含め、raw official train/Open Pool行を含めない。

## Rules 6(a)・公開範囲とリスク

- private Datasetは全参加者が取得できず、Rules 6(a)の公開・等アクセス条件を満たさない。内容確認とCHECKSUMS照合後、**model-only assetの公開copyを新規作成**して無料・参加者共通で取得できるようにしてからNotebookへ接続する。Kaggle作成物の公開は主spec「委任の線引き（2026-12-15）」に基づく。
- 追加リスク: adapterは公式competition trainおよびCC-BY-SA-4.0 Open Pool v15で学習済み。raw rowsは公開Datasetに含めないが、学習済みweightsがtraining dataを記憶・再現しない保証はない。権利・memorizationの残余リスクを記録する。公開元のQwen3-Embedding-8BはApache-2.0。
- Private Notebook、Internet disabled、有料APIなし。Discussion/forumへの投稿なし。

## 検証・採用

1. local archiveの`sha256sum -c`、Dataset file inventory、loader互換、bundleの`base/` support filesと公開Qwen baseの一致を確認する。
2. public化後のvisibility/version/license/file inventoryを読み戻す。
3. V27 fork v2をT4・offline・private previewする。既知の3-row public preview branchは`FAST_COMMIT=True`となり、cell 13/15内の`if not FAST_COMMIT`本体と`infer.py`実行をskipして固定placeholderを出す。このpreviewはkernel packagingとoutput schema確認に限定し、Native Datasetのmount・推論・runtimeを検証したとは扱わない。mount pathはKaggle file listing（`native-assets/manifest.json`）とcell 15のrecursive globを静的照合する。自前weightsは過去のprivate Native Q8 previewで同一archiveを使い5 fold推論済み。
4. baseline ref `59904027`のscoreと採点完了を確認し、private preview・静的asset checksを通った後、同じCode Competition手順でv2を1件提出する。V27 sourceは7.0hのpipeline deadlineにGLM likelihood用1.8hを加え8.8hの総予算を宣言している。previewはruntime計測ではなく、固定モデル構成・同一Native weightsの過去実測とsource budgetを事前根拠とする。hidden runが9h cap内で完了することはcandidate submissionの結果で確かめる。提出前にRules・quota・submission limitsを公式照合する。
5. Public BA差はv2−ref `59904027`。固定share `.40`は調整しない。`+.005`以上でかつ銅圏境界以上なら上積み候補として保持。それ未満ならV27 baselineを優先し、重みをLBに合わせて調整しない。CVは足切りにのみ使う。

## 出力・記録

- local candidate: `notebooks/ntl-private-kirill737-v27-native-own/`（新規候補は既存V27を上書きしない）。
- 実験結果: `experiments/2026-12-15-v27-own-native-q8-addon.md`。Dataset公開、preview、submit、LB結果と理由・リスクを同じログにまとめる。
- No new model training; existing five-fold OOF/weights only. Kaggle output artifacts remain outside Git.
