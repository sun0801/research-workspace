---
date: 2026-11-24
project: kaggle-name-that-llm
tags: [experiment, kaggle-notebook, permissive, submission-candidate]
spec: specs/2026-11-06-gpu-autonomous-first-place-spec.md
---

# 公開 `.721` Notebookのpermissive候補確認

## 公開sourceの判定

**(a) 試す — permissive系候補としてprivate previewする。** [zayd88903/0-721-name-that-llm](https://www.kaggle.com/code/zayd88903/0-721-name-that-llm) v2。検索結果の題名は`.721`を主張するが、これは投稿者側の表示であり、自分たちのLB実測ではない。Notebook metadataはpublic、T4、internet off。2026-11-24にKaggle sourceとmetadataを確認した。

- 2026-11-21改訂「最終提出の2本立て」により、公開Notebookのprivate forkとpermissive系候補の検証は許可範囲。これは最終提出2件の選定ではなく、最終選定時のユーザー承認も代替しない。
- 実行コードはGLM-5.3/FlashのGGUF likelihoodを呼び、OQ4 (`ntl-q14-lora-v4`)、native Q8 task weights、GSQ、prefit cacheもactiveな推論引数に含む。これらはstrict候補には不適格だが、permissive系では現行specが許可する公開資産として扱う。GLMは外部API呼び出しではなく添付重みを使うローカル推論。Notebook metadataはinternet off。
- sourceのpreviewは`FAST_COMMIT=True`で3行の定数予測を出すため、元のままのpreviewでは推論・runtimeを検証できない。private forkではこのflagだけfalseにして、3行previewで実推論を通し、出力形式・実行時間・active inputsを確かめる。その他のモデル・blend設定は変えない。
- sourceは`RUN_LIMIT_S=7h`とGLM stage timing gateを持ち、コンペの9h上限内を狙う。3行previewは4,000行runtimeを証明しない。runtimeの判断はper-model計時とKaggle hidden-runで更新する。

## 次

1. source v2をそのままprivate forkし、preview専用に`FAST_COMMIT=False`だけ設定する。
2. Official rules・privacy・quotaをpush前に確認し、previewを実行する。
3. preview/runtime/license条件を通過した場合にcompetition submitし、Public LBを記録する。permissive候補を最終2件へ選ぶ段階で、ライセンス失格リスクを報告してユーザー承認を得る。

- 2026-11-24 16:12 JST: private Notebook version 1をpush。Kaggleはmetadata title/ID slug不一致のwarningを返したが、作成ref `suntree0801/name-that-llm-private-zayd-0721-permissive` はprivate、internet off、T4で、session statusは`RUNNING`。source version 2のNotebookから、実推論preview用に`FAST_COMMIT=False`だけを変えた。警告を解消するため、次version用のlocal metadata/builder IDを実際のrefに合わせた。実行中previewは重複pushせず完了を待つ。
