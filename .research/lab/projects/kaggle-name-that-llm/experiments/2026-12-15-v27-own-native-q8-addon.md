---
date: 2026-12-15
project: kaggle-name-that-llm
tags: [permissive, v27, native-q8, dataset, add-on]
---

# V27 + 自前 Native Q8 add-on

## 判断とリスク

- **判断/理由/リスク:** 主spec「委任の線引き」に従い、Rules 6(a)の無料・公開・全参加者アクセス条件を満たす公開資産を使う。V27内のQ14重みは`Other`で説明欄が空のため、権利と出所の不確実性は残り、候補をpermissiveとして扱う。
- 自前adapterはofficial trainとCC BY-SA 4.0 Open Pool v15で学習済み。public Datasetにはモデル資産・設定・説明・attributionだけを含め、学習データのraw rowsは含めない。重みが学習例を記憶・再現しない保証はなく、残余リスクを許容して進める。

## 公開Datasetの準備

- Rules 6(a)の確認結果：利用する外部データは、全参加者が無料で取得できる公開資産であることが条件。private Datasetは条件を満たさないため、private版は変更せずmodel-onlyの公開copyを作成した。
- `suntree0801/ntl-native-qwen3-embedding-8b-own-stage2-public` v1 はKaggle上で`Ready`・public、license `CC BY-SA 4.0`。file listingで21ファイル（5 foldのtrainables、5 calibration、manifest、base config/tokenizer等）を確認。
- ローカル資材の`sha256sum -c CHECKSUMS.sha256`は**一致**（`native-assets.tar`先頭8桁 `20e8de23`）。archiveは25 memberで、`train.csv`・Open Pool/raw dataらしいファイル名は0件。`base/vocab.json`と`base/tokenizer.json`内vocabは151,643件で一致した。
- 追加判断：Dataset作成の初回はtitleの長さ制限でCLIに拒否されたため、titleを短縮して再実行し、public v1の作成・readbackを確認した。初回失敗でDatasetや提出枠は消費していない。

## 候補のローカル準備

- 候補ディレクトリ：`/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/ntl-private-kirill737-v27-native-own/`。
- parent V27 mirror forkを複製し、Notebookのcell 15だけで`NATIVE` manifestの検索先を新しいpublic Datasetへ変更。metadataには`suntree0801/ntl-native-qwen3-embedding-8b-own-stage2-public`を1件追加し、他の参照は保持。diff確認でNotebookの変更cellは`[15]`のみ。
- native share `.40`、group embedding設定、推論・スコア・後処理はそのまま。candidateはprivateのローカル状態で、まだpush・preview・提出していない。
- 親のV27 mirror submission ref `59904027` は2026-12-15 15:23 JSTの確認で`PENDING`、Public scoreなし。add-on specどおり、採点完了までこの候補のKaggle実行はしない。
- GPU jobは起動していない。

## 次

1. ref `59904027` の状態を30分以上の間隔で軽く確認する。
2. `COMPLETE`後にRules・quota・提出制限を公式確認し、候補をprivate T4/offline previewする。
3. output schema・runtime gateを確認し、preview完了後にref `59904027`との比較用提出を判断する。
