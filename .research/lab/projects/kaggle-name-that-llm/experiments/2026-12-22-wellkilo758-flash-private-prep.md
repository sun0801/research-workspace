---
date: 2026-12-22
project: kaggle-name-that-llm
type: experiment
status: in_progress
tags: [kaggle, permissive, wellkilo, flash, private-fork]
---

# Wellkilo `.758` Flash候補のprivate準備

## 候補の根拠

- 親は [Wellkilo Kimi + ATLAS + Flash](https://www.kaggle.com/code/wellkilo/lb-0-758-name-that-llm-kimi-atlas-flash) のscore-linked V1 (`scriptVersionId=385933609`)。本文は、Kimi `.08` の`.757` stackにGemini 3.7/3.8 Flash morphology passを加え、Public`.758`と主張する。公開Notebookは2×T4・525分checkpoint limitと説明するが、実測full runtimeは示していない。
- V1とV2のコード36セルは同一。`.757` V1と比較すると35→36セルで、Flash passの追加とpipeline統合が差分。19 Datasets / 1 Kernel / 20 Modelsの参照は`.757` V1と同じ。
- Wellkilo・Bigbag・HuananのCOMPLETE session出力は3行previewだけ（それぞれ19.43s / 16.43s / 26.48s）。`run-check.json`のhashと各`submission.parquet`は`sha256sum -c`で一致（ログ用prefix `8ec476c3`）。これはpreview所要時間で、full runtimeの根拠ではない。
- Wellkilo V1のmetadataはInternet enabledだが、MarkdownはInternet offと説明する。静的検索では`requests` / `urllib` / Hub downloaderの呼び出しは見つからない。private forkではInternetを明示的にoffにする。
- BigbagとHuananはWellkilo `.758`とコード36/36一致。Youdaiも36/36一致だが自分の公開sessionは3行previewで、採点refを示していない。これらを独立したscore確認として数えない。FHJZWH版はタイトルどおり未検証。
- 見立て・リスク: `.758`はscore-linked versionの著者主張であり、Leaderboardからの当日独立確認とfull runtimeの計測はまだない。現在採点中の同一`.08` base ref `60238431`が終わるまで別候補を提出しない。

## Local private/offline draft

- 保存先: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/private-wellkilo-kimi008-atlas-flash-20261222/`。
- 変更範囲はkernel metadataだけ: 新しいprivate slug/title、`is_private=true`、`enable_internet=false`、親の`id_no`を除去、Notebook filenameをdraft slugへ合わせた。GPUはenabledのまま。
- 元V1と36コードセルが完全一致し、入力参照19/1/20件が保持されていることを確認。push・実行はしていない。
- 次の手順: ref `60238431`の結果を受けてこの候補を選ぶか再判定し、選ぶ場合はfresh pre-push gateとoffline previewを通してからfull-scoringを1回だけ行う。同じ `.758` recipeのprivate forkは重複提出しない。
