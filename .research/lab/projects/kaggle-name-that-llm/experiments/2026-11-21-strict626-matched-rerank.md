---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [strict, matched-prompt, reranking, private-notebook, add-on]
line: strict
parent: suntree0801/name-that-llm-private-olmo-add-on v2 (Public .626, ref 58456880)
component: kozykappa/name-that-llm-matched-prompt-reranking v3
---

# strict `.626` + matched-prompt reranker

- 方針: [spec 2026-11-21「最終提出の2本立て」](../specs/2026-11-06-gpu-autonomous-first-place-spec.md)のstrict系。11/16節「既存の部品を足したLB確認」の承認範囲で、個別specは作らない。部品は`.676`に足してPublic `.682`（+`.006`）になったものと同じ（[11/19ログ](2026-11-19-publicbest-matched-prompt-rerank.md)）。設定は固定で、調整はしない。
- 未提出。提出するかはリードエージェントが決める。

## 出典と変更点

- 親: `notebooks/name-that-llm-private-olmo-add-on-v2/name-that-llm-private-olmo-add-on.ipynb`。Public `.626`（ref `58456880`）を出したprivate kernel v2のsourceで、11/17にpullしたremote v2と全cellが一致することを再確認した（[11/17ログ](2026-11-17-public-baseline-olmo-addon-pilot.md)）。親の15 cellは中身も順序も変えていない（ビルダーで確認）。モデル・重み・blend weight・Sinkhornはそのまま。
- 部品: `PeerExpert`・`MatchedStyle`・`PromptMatcher`・`Refinement`の4 module（`peer_style.py`・`matched_style.py`・`prompt_neighbors.py`・`refinement.py`）。`.676`版Notebook（`notebooks/name-that-llm-ntl684-matched-prompt-rerank`、cell 55–58）から本文をそのままコピーし、書き出し先だけ`/tmp/ntl-matched-rerank-runtime/`に変えた。ビルダーは本文のSHA-256を固定値と照合する。11/21に`kozykappa/name-that-llm-matched-prompt-reranking`の現行sourceをpullし、4 moduleの本文がbyte一致することも確かめた。コードはRules 3.6.bで利用。
- 差し込み位置: 親の最終cell（`P = softmax(LOGIT)` → 50行以上ならSinkhorn → `P.argmax`で`submission.parquet`を書く）の直後に7 cellを足した（説明markdown、runtime folder作成、4 module、rerank本体）。親の`submission.parquet`を先に書かせ、それをfallbackにする。
- rerankの入力: Sinkhorn後の`P`を、親の`LABELS`順からrerankerのsorted label順へ並べ替え、`log(max(P, 1e-300))`をscoreにする。`.676`版（`final-logits.npz`をsoftmax→log）と同じ扱い。GLM-likelihoodのlocked行はないので`locked`は全てFalse。trainは`find("train.csv")`（親と同じ解決。親のlogで2,699×4）を`dtype={'id','prompt_id': str}`で読む。
- 安全確認（rerank本体cell）:
  - 親が書いた`submission.parquet`の列が`id, model`で、IDが`test["id"]`の順と一致し、labelが`sub`と一致すること。
  - train 2,699行・ID重複なし・必要な列あり、label集合が`LABELS`と同じ18個であること。
  - 並べ替えた`P`の形・有限・行和1と、そのargmaxが親の出力labelを再現すること（再現しなければ停止）。
  - 書き直した`submission.parquet`のID順・null・label domain。
  - 時間: `T0`（親cell 1）からの経過が7h45m以上ならrerankを飛ばして親の出力を残す。rerank後に8時間以上なら親の出力を残す（記録のstatusは`skipped_runtime_budget_after_compute`）。結果は`matched-prompt-rerank-runtime.json`に出す。
  - `.676`版と同じく、rerank中の例外はfallbackにせずNotebookを止める（親Notebookも「失敗したmemberは止める」方針）。
- `.676`版との違い: `.676`版はinteractive preview（3行）ではrerankを飛ばしていたが、`.626`親にはpreview分岐がないので、3行previewでもrerankを実行する。このためKaggle preview runでrerank経路そのものを確かめられる。

## ライセンス（strict基準）

予測の経路で読まれる外部の重み・データは親から増えていない。reranker部品は公式train（text・label）と親の確率しか読まない。添付はmetadataで次を確認した（11/21 08:2x JST、Kaggle CLI `datasets metadata`）。

| 添付 | 予測で読むもの | ライセンス |
|---|---|---|
| `nishantdahal/ntl-handwriting-blend` | Qwen3-14B/Qwen2.5-14B LoRA・heads、DeBERTa-v3-large、SVC用`pool_v4.parquet` | CC-BY-SA-4.0（説明欄に各poolの出典とCC BY/CC BY-SA/CC0、baseのApache 2.0・MITを明記） |
| `suntree0801/name-that-llm-private-olmo-addon-assets` | 自前OLMo 2 adapter・heads・helper | CC-BY-SA-4.0（自前。学習はOpen Pool v15 CC-BY-SA-4.0と公式train） |
| `suntree0801/name-that-llm-private-bnb-wheel` | bitsandbytes 0.50.2 wheel | Dataset欄は`other`だが、wheel自体はMIT（11/17・11/20に`.dist-info/METADATA`とLICENSEを確認）。ソフトウェアで重み・データではない |
| Model `qwen-lm/qwen-3` 14b-base、`qwen-lm/qwen2.5` 14b、`allenai/olmo-2` 1124-7b | base model | Apache 2.0（11/17に確認済み） |

`nuridudak/ntl-q14-lora*`、`lightningv08/ntl-olmo2-native24-final-inference-assets`、`Other`・空ライセンスの重みは添付していない。

## ローカルCPU smoke（GPU不使用）

- `scripts/build_strict626_matched_rerank_notebook.py`で生成したNotebookから追加cellを取り出し、親cell 1の変数（`LABELS`・`find`・`T0`）を模して実行した。module書き出し先だけscratchに置き換えた。`CUDA_VISIBLE_DEVICES=""`、BLAS 4 thread、`nice`。全体2分16秒、peak RSS 551 MB。
- 3行preview（公式`test.csv`、確率はDirichlet乱数）: `applied`、変更0行、ID順一致。
- 公式train 600行（確率はprompt-grouped 5-foldのchar TF-IDF logistic OOFを2乗して鋭くしたもの）: `applied`、変更49行、fit+evidence 36.7秒、ID順・形・label domain一致。rerankerは全trainでfitするので、この600行はrerankerの学習に含まれる。BAの変化（proxy `.296`→`.344`）はリークを含むため、効果の根拠にはしない。
- 7h45m guard（`T0`を7.76時間前に設定）: `skipped_parent_runtime_budget`、親の出力のまま。
- 8時間guard（時計を差し替えてrerank後を8.1時間にした）: `skipped_runtime_budget_after_compute`、記録上は5行変わる計算だったが、ファイルは親の出力のまま。
- 4,000行での時間は、11/19に同じmoduleで測った73秒（fit 30秒 + evidence 43秒、2 thread）を目安にする。

## Kaggle private run（preview）

- 08:23 JST: GPU quota 14.51h used / 15.49h remaining（refresh 11/21 09:00 JST）を確認し、`suntree0801/name-that-llm-private-strict626-matched-rerank` v1をpush。remote metadataは`is_private=true`、GPU有効、Internet無効、T4、competition `name-that-llm`、Dataset 3件・Model 3件（上の表のとおり）。remote sourceの22 cellがローカルと一致。
- 08:36 JST: v1 `COMPLETE`（logの最終時刻718秒）。親の部分は`.626` v2と同じ流れで、SVC 394秒、Qwen3-14B 452秒、Qwen2.5-14B 490秒、DeBERTa 503秒、bitsandbytes 0.50.2をwheelから入れてOLMo 5 foldまで657秒。traceback・エラーなし。
- rerankは3行previewで実行され、`matched-prompt-rerank-runtime.json`は`status: applied`、`test_rows: 3`、`changed: 0`、rerank後の経過692.8秒（rerankのfit+evidenceは約36秒）。
- `/tmp/claude-1123/strict626-output/`にpullした`submission.parquet`は3×2（`id, model`）、null 0、IDは公開`test.csv`の3行と順序一致、labelは全て学習domain内。`.626` v2のpreview出力と完全に同じ（3行とも変更なし）。
- 未検証: hidden 4,000行での実行時間と変更行数。親`.626`のhidden runtimeは分かっていないが、preview 657秒のうち大半はSVCのfitと各modelのloadで、11/17のローカル見積もりではOLMoのhidden分が約54分。rerankは4,000行で73秒（11/19のCPU計測）の見込みで、9時間上限に対して余裕は大きいと見ている。
- `.626`親は`LOGIT`に複数memberの重み付きlog確率を足すため、`.676`親より確率が鋭い（marginが大きい）可能性がある。rerankの閾値は固定なので、変更行数は`.676`より少なくなるかもしれない。調整はしない。
- 次: 提出はリードエージェントの判断。提出するときは11/17の注意どおり、出力directoryで`--file submission.parquet`（basename）を指定する。

## 提出（2026-11-21 08:39 JST、Claude Code）

- ユーザー承認（08:38頃）を受け、`kaggle competitions submit name-that-llm --kernel suntree0801/name-that-llm-private-strict626-matched-rerank --version 1 --file submission.parquet`で提出。ref **`58639694`**、UTC 11/20枠の3件目（残り2）。系統: **strict**。比較基準はstrict best `.626`（ref `58456880`）、採用閾値は`+.005`。結果待ち。

## 結果（2026-11-21 11:21 JST、Claude Code）

- ref `58639694`は`COMPLETE`、**Public `.625`**（strict基準`.626`との差 −.001）。採用条件（`.631`以上）に届かず**不採用**。差はnoise threshold `.005`の範囲内で、matched-prompt rerankerは`.626`基準ではLB上の効果が見えない（`.676`基準では+.006）。strict bestは`.626`のまま。
