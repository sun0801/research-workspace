---
date: 2026-12-20
project: kaggle-name-that-llm
type: source-audit
tags: [public-notebook, candidate-screen, runtime]
---

# 2026-12-20 public Notebook audit

Kaggle公式Notebook検索を2026-12-20に一度行い、候補の最新sourceと実行出力を`kaggle kernels pull` / `kaggle kernels output`で確認した。提出候補のpreview・runtime・score claimを区別する。

## 判断

- **(b) 試さない** — [Knight Fork `.748 Reproduction + What Worked`](https://www.kaggle.com/code/knightfork/name-that-llm-0-748-reproduction-what-worked)。9 cellsの検証レポートで、推論Notebook本体ではない。本文はKozy `.754` pipelineと出力一致後にref`60090920` Public`.748`になったと報告し、w=3.0 siblingはno-score・timeout-boundaryと推測する。いずれも本文上の本人報告で、コードの独立runtime測定ではない。追加提出対象にはせず、`.754`系列のscore/runtime再現リスクとして参照する。
- **(c) 保留** — [eewnah1 `Name That LLM: TF-IDF + Prompt-Constraint Baseline`](https://www.kaggle.com/code/eewnah1/name-that-llm-tfidf-prompt-constraint)。3 cellsの軽量CPU基準手法（word/char TF-IDF、GroupKFold、test passage cluster、one-label-per-prompt割当）。Notebook metadataにinput attachment・GPUがなく、埋め込み出力・数値CV・Public LBも提示されていない。Stage 2を開始するときに既存cluster処理との相補性を必要ならCPUでscreenする。今は別候補として提出しない。
- **(b) 別候補として試さない** — Huanansu `.789`、GLM60 `.754`の照合結果は[採点中vkmxoa候補ログ](2026-12-19-vkmxoa-0789-cluster-trial.md)に記録。前者はactive private draftとcode/inputが同一、後者は説明文のGLM alpha変更が実コードに反映されず、どちらも最新sessionは3-row previewのみだった。
- **(a) 試す（提出済み）** — Gatewood `.754`報告版にcluster cellを足したprivate draftをref`60117685`で提出済み。別版の提出はせず、同refの結果でこの系統を評価する。
- **(b) 試さない（前の試用判断を更新）** — [Bigbag `ntl-0744-w050`](https://www.kaggle.com/code/bigbag1983/ntl-0744-w050), private v1。previewは完了済みだが、Aikh `.44` private replay ref`59955917`と同じ15 Dataset/20 Model構成で、コード差はATLAS weight`.44→.50`のみ。`.44`本提出は9時間上限を超過しており、weight変更は重い推論を除かないため、`.50`も時間内完走の根拠がなく追加full scoringは見送る（runtime同等との見立ては推定）。9時間以内の実測または重い段を除く実質的なコード差が出た場合だけ再検討する。

## 共通risk

- `.748`・`.754`・`.789`の各claimは、対応するNotebook/version/refと提出履歴の直接照合が取れない限り投稿者表示として扱う。previewの`COMPLETE`や3-row outputをhidden full scoring・9h内runtimeの証拠にしない。
- Rules 6(a)上の公開data/weightsの残余riskは既存候補ログに記録。有料API・有料/非公開データは使用しない。
