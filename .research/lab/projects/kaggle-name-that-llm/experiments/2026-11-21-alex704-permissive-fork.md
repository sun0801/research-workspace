---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [submission, permissive, public-notebook]
line: permissive
---

# `.704` 無改変private fork（permissive系）

- 方針: [spec 2026-11-21「最終提出の2本立て」](../specs/2026-11-06-gpu-autonomous-first-place-spec.md)のpermissive系。11/16節の「公開Notebookのprivate forkをそのまま提出」の承認範囲。ユーザー指示（2026-11-21 07:50頃「spec追記して両方進めて」）。
- Source: `alexchilton/name-that-llm-0-704-what-moved-the-board` v1（code cellsはscored ref `58585786` Public `.704`と同一と作者記載、11/20 21:44にpull済みのcache）。Notebookはbyte一致でコピー（`cmp`一致）、metadataは`id`・`title`・`code_file`・`is_private=true`だけ変更（Internet無効・T4・docker image・添付は親のまま）。コードはRules 3.6.bで利用。
- 予測に使う`Other`/空ライセンスの部品: OQ4（`nuridudak/ntl-q14-lora-v4`）、native Q8 task重み、GSQ、ntl666 prefit。strict系の最終候補にはしない。
- 07:57 JST: Kaggle GPU quota 14.43h used / 15.57h remaining（refresh 11/21 09:00 JST）を確認後、`suntree0801/name-that-llm-private-alex704-permissive` v1をpush（`RUNNING`）。interactive実行は親のFAST_COMMIT（3行preview）経路。
- 08:02 JST: v1 `COMPLETE`。出力の`submission.parquet`は3×2（`id, model`）、null 0、IDは公開test 3行と順序一致、labelは全て学習domain内（FAST_COMMIT preview）。
- 08:04 JST: competition submit（`--kernel … --version 1 --file submission.parquet`）、ref `58638747`。UTC 11/20枠の2件目。hidden rerunで全処理が走る。結果待ち。
