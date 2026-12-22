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

## Pre-push gate (2026-12-22 15:43 JST)

- Current comparable result: our exact `.757` base ref `60238431` is COMPLETE at `.757`; the earlier V22 best was `.756`. Current official leaderboard reports `.844` leader and our rank 626 among 10,885 teams; deadline 2027-01-14 23:59 UTC.
- Rate guard passed (5h 99%, weekly 42%); Kaggle GPU quota is 29.91/30h, refresh 2026-12-26 09:00 JST. Submission history has no nonterminal refs; no 12/22 UTC scoring submissions yet. Rules §2(a)/(b): five submissions per day and two final submissions. Rules §6(a)-(b): public/equally accessible no-cost or reasonably accessible minimal-cost external data. All input refs match the already checked `.757` version, so the `.758` delta adds no new external resource. Private and Internet-off settings are verified in local metadata.
- Decision: push this draft for a private preview. This gate does not authorize a full-scoring submission until preview inspection and a fresh pre-submit check.

## Preview and full-scoring run (2026-12-22)

- Private v1 preview reached `COMPLETE` at 16:18 JST; `run-check.json` says preview=true, 3 rows, done, 17.78s. `submission.parquet` is `id,model`, has 3 unique IDs and no null labels; `sha256sum -c` reported一致 (prefix `8ec476c3`). Official competition rerun disables the public preview path. Preview time is not full runtime evidence.
- Fresh gate at 16:21 JST: rate guard 5h 99%/weekly 42%; GPU quota 29.90/30h; no active submission and no 12/22 UTC score submission before this run. Official state: 10,890 teams, our rank 637, Public leader `.844`, deadline 2027-01-14 23:59 UTC. Rules §2(a)-(b) allow five submissions/day and two final submissions; §6(a)-(b) governs qualifying external resources. No new external inputs vs `.757`, Internet disabled.
- Submitted private kernel v1 once at 16:23 JST. Ref `60262917`, initial status `PENDING`, four submissions remain today. Risk: `.758` score is author-reported; source code includes a 525-minute guard but full runtime is not independently measured. Do not resubmit v1.
