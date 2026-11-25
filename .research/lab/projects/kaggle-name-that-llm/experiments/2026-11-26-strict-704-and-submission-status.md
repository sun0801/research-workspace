---
date: 2026-11-26
project: kaggle-name-that-llm
tags: [strict-candidate, license-audit, submission-status]
---

# Strict `.704` 派生と提出状態

## GLM-free strict candidate

- ユーザー選択: GLM-5.3/Flash likelihood 経路を外し、strict候補にする。
- 2026-11-25 21:39 JSTにprivate v3をpushし、22:18 JSTに`COMPLETE`。実推論pipelineは1,119秒、`members failed: none`。3行previewの`submission.parquet`は`id,model`、ID順・unique・nullなし・既知18 labelを確認。hidden約4,000行のruntimeとこのv3のLBは未確認。
- 予測で読む外部資産を再確認: `nlm-l24-adapters` / `nlm-l24-adapters-v5` はMIT、`ntl-handwriting-blend` と自前Qwen14 DatasetはCC BY-SA 4.0、Qwenのbase modelsはApache 2.0、Llama baseはLlama 3.1 Community License。bitsandbytes wheel自体のMIT Licenseも確認済み。公開NotebookコードはコンペRules 3.6.bの適用対象。
- v3ではGLM-5.3/Flashの重み・likelihood計算、OQ4、第三者native Q8、GSQ、prefit cacheを予測経路と添付metadataから除去。unused Open Pool/matched-clean読込とFAST_COMMIT placeholderも除去。GLMのクラス名がlabel一覧に残ることは、GLM重み・尤度推論を実行することを意味しない。
- private previewはloader・出力検証であり、LB結果やhidden runtimeの証明ではない。public submissionはまだ行っていない。

### 2026-11-26 01:05 JST: runtime projection and submission readiness

- Recovered the completed private v3 output with `kaggle kernels output suntree0801/name-that-llm-private-alex704-qwen14-own --path /tmp/kaggle-strict704-preview`. `submission.parquet` is 3 rows, columns `id, model`, unique IDs, no nulls, and known labels. The session log reports 1,119 seconds and `members failed: none`.
- Working estimate for the approximately 4,000-row hidden rerun: the three L24 models that process train plus test took 481 / 172 / 116 seconds over 2,702 rows, scaling to about 6,699 rows gives 1,907 seconds. Test-only inference stages scale from the observed 3-row run using configured batch sizes: own Q14 + N14B about 4,000 seconds, Qwen2.5-14B about 500 seconds, and DeBERTa about 625 seconds. Keeping the remaining 259 seconds fixed yields approximately 7,291 seconds (2.0 h); a 2x uncertainty reserve is 4.1 h, below the 9 h Code Requirement.
- This is a linear extrapolation from a 3-row preview, not a measured hidden runtime; passage lengths and T4 throughput may differ. The 2x reserve is retained. Rate guard passed at 01:05 JST (5-hour 97%, weekly 30%); authenticated Kaggle GPU quota is 18.00/30.00 h used, 12.00 h remaining, refresh 2026-11-28 09:00 JST. The daily submission allowance remains used for the current UTC day, so submit this candidate only after the next reset and rechecking the quota.
- Scheduled submission poll at 01:01 JST left refs `58878374` and `58884697` `PENDING`; no state change, new submission, or push.

## `.676`親系統のライセンス再分類

- `.684`親のactive `native_embedding` / `wemm_embedding` は、第三者のtask weights（Qwen3-Embedding-8B、Tencent WeMM4B）を実際に読み込む。各`ORIGIN.json`は出典と帰属を記すがライセンス欄がない。
- 元Dataset `concyclics/ntl-native-q8-multidepth-fivefold-20261103` と `concyclics/ntl-wemm4-native-fivefold-20261104` はKaggle metadata照会が`datasets.get` denied。集約Datasetのlicense欄は`Other`で、説明は元ライセンス維持を述べるものの、これら2 componentの明示ライセンスは特定できなかった。
- よってrefs `58868708`（Public`.676`）と、その`.676`親を使うcandidateは、Publicスコアとして保持するがstrict bestには数えない。提出に使う場合もstrict扱いしない。現strict Public bestは引き続きref `58851014`、`.667`。

## 2026-11-26 00:31 JST status poll

- The separate private `.676` parent + self-Q14 Notebook `suntree0801/name-that-llm-strict-676-olmo-qwen14-add-on` changed from `RUNNING` to `COMPLETE` by the scheduled poll. Its output mode is `exact_public_format_preview` with 3 rows, `model_weights_loaded=false`, and `hidden_runtime_verified=false`; the `id,model` parquet has 3 rows and no nulls. This is format-only, not inference/runtime evidence, and is not submitted.
- rate guard `codex_rate_limit.py --guard 15`: pass（5h 81% remaining、weekly 31% remaining、00:13 JST）。
- authenticated `kaggle competitions submissions name-that-llm`: ref `58872640`が`COMPLETE` Public`.682`へ更新。refs `58878374`と`58884697`は`PENDING`。ref `58868708`は`COMPLETE` Public`.676`。Hidden runtime / Private scoreはCLIに表示されない。
- 直近の5件で日次提出枠を使用済み。今回のpollでは新規submission・pushなし。次回枠が使える時点で、公式条件・rate guard・Kaggle GPU quota・preview/license/runtime gateを再確認する。
- Kaggle GPU quotaの最新記録は11/25 22:22 JST時点で17.99/30h使用、12.01h残（refresh 11/28 09:00 JST）。Host142 GPU0予約・GPU1利用不可、Host141は別研究runの資源状態を尊重。別研究のjobは停止・変更していない。有料APIも使っていない。
