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

## Initial private-preview plan

1. source v2をそのままprivate forkし、preview専用に`FAST_COMMIT=False`だけ設定する。
2. Official rules・privacy・quotaをpush前に確認し、previewを実行する。
3. preview/runtime/license条件を通過した場合にcompetition submitし、Public LBを記録する。permissive候補を最終2件へ選ぶ段階で、ライセンス失格リスクを報告してユーザー承認を得る。

- 2026-11-24 16:12 JST: private Notebook version 1をpush。Kaggleはmetadata title/ID slug不一致のwarningを返したが、作成ref `suntree0801/name-that-llm-private-zayd-0721-permissive` はprivate、internet off、T4で、session statusは`RUNNING`。source version 2のNotebookから、実推論preview用に`FAST_COMMIT=False`だけを変えた。警告を解消するため、次version用のlocal metadata/builder IDを実際のrefに合わせた。実行中previewは重複pushせず完了を待つ。
- 2026-11-24 22:45 JST: 実行中のlocal v1 sourceを再確認。`FAST_COMMIT=False`、`V1_REHEARSAL_N=0`のため、小さなfake-test rehearsalには切り替わらず、attached competition `test.csv`に対してfull pipelineを実行する設定。metadataはcompetition sourceを含み、internet off/T4/private。完了後はoutput・runtime logを回収して、実測行数と所要時間を記録する。
- 2026-11-24 23:33 JST: CLIでversion 1を確認、引き続き`RUNNING`。16:12頃の投入から約7時間20分経過し、`RUN_LIMIT_S=7h`を超えたが、これはnative/GSQ substageのdeadline設定でNotebook session自体を停止するhard timeoutではない。Kaggleの9h実行上限前なので停止・再投入せず継続。terminal後にoutputと実行時間を回収し、9h runtime gateを判定する。


## Version 1 terminal result — 2026-11-25

- 04:33 JST scheduled `kaggle kernels status` changed v1 from `RUNNING` (04:03) to `CANCEL_ACKNOWLEDGED`. No stop request was issued from this session. `kaggle kernels output suntree0801/name-that-llm-private-zayd-0721-permissive/1 -p /tmp/kaggle-permissive-0721-v1-output` recovered the log and artifacts.
- The output contains no `submission.parquet`, so the preview did not produce a completed prediction artifact, public score, or competition submission. The final log event is at about 25,279 seconds (~7.02 hours) into the kernel run; it ends after `q14v5` adapters for folds 0–4, before the remaining pipeline and final write. The recovered logs do not state why Kaggle acknowledged cancellation, so the 9-hour cap is not asserted as its cause.
- Earlier in the same run, `comp_stack.py` exited 1 after 22,149 seconds with an OSError: the attached `lightningv08/ntl-olmo2-native24-final-inference-assets` tree lacked `model.safetensors`/`pytorch_model.bin` under its nested `ntl-lora24-fivefold-training/lora24/final/base_config`. The notebook continued. A later Qwen-groups worker asserted that it saw zero GPUs and was skipped; the pipeline fell back to TF-IDF groups. These are degraded/incomplete execution evidence, not a valid candidate score.
- Authenticated `kaggle quota` at 04:38 JST: 13.89/30.00 GPU hours used, 16.11 remaining; refresh 2026-11-28 09:00 JST. No automatic rerun or configuration change was made. The permissive candidate remains ineligible for final selection without the required user approval.
- Next: keep this run's partial artifacts as diagnostics. Prioritize the strict GLM-free candidate. Do not submit this version; any new permissive run would need a separate runtime/path review and a new pre-push gate.
