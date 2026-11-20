---
date: 2026-11-21
project: kaggle-name-that-llm
status: approved
approval_basis: ユーザー承認 2026-11-21 08:50頃（「spec案書いて進めて」）。調査結果の提案3（.research/secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-findings.md）
execution_status: implemented-validated
tags: [spec, evaluation, cpu, oof, cut-k, validation]
---

# cut-k OOF評価器（LBと相関する手元評価）

## 目的と背景

- 手元のprompt-grouped 5-fold OOFは、各promptに18回答がそろった状態で評価している。hidden testは1 promptあたり約2回答と推定され（作者記載・未確認）、prompt内の回答同士を比べる後処理（Spectral、centering、割り当て、matched-prompt rerank）の効果が手元では過大に出る。
- 実例: Spectral mean-field は手元OOFで `+.078`（primary BA `.586`→`.665`）だったが、Public LBでは `+.019`（v12 `.541`→v13 `.560`）だった。
- 目的: OOFを1・2・3回答に間引いた評価（cut-k）を作り、LBに出す前の足切りに使う。スコアを直接上げるものではない。

## 固定内容

- **入力**: 行ごとの確率を持つOOF（`ids`・`classes`・`probabilities`のfold別npz、または同じ列を持つparquet）。base と candidate の2系列。candidate は「行ごとの確率」か「baseに後処理を当てたもの」のどちらか。
- **後処理の扱い**: 後処理（例: Spectral）は、間引いた後のbatch全体に対して毎回かけ直す（間引く前の結果を使い回さない）。凍結済みの実装（`notebooks/spectral-port/spectral_cell.py`）を変更なしで使う。
- **間引き**: 評価対象の各promptから k 行を非復元で抽出（k ∈ {1, 2, 3}、参照用に全行）。prompt内の行が k 未満なら全行。全promptの抽出行を1つのbatchにまとめて採点する（test batch型）。draw数は200、seedは固定（42 から連番）。
- **指標**: batch全体のbalanced accuracy。各drawで candidate − base を計算し、k ごとに平均・2.5/97.5パーセンタイル・正の割合を出す。
- **採用条件（足切り）**: k = 1, 2, 3 のすべてで、平均差が正かつ正の割合が60%以上。満たさない候補はLBに出さない。満たした候補の順位づけには使わない（僅差はLBと`.005`閾値で判断する現行ルールを維持）。
- **sealed holdout**: 150 promptのうち30 promptをseed 2026で選び、選定用の集計から外す。holdoutの結果は `--final` を付けたときだけ出す（最終確認専用）。
- **検証（評価器そのものの確認）**: Spectral（base＝基準blend、candidate＝基準blend＋Spectral）で、全行の差が既知の `+.078` 前後になること、cut-k の差が全行より明確に小さくなることを確認する。LBの `+.019` は1点だけなので、合わせ込みには使わない。

## 実装の範囲

- 新規 `scripts/eval_cutk_oof.py`（CPUのみ）と、結果の出力先 `artifacts/cpu-cutk-oof-evaluator-v1/`（Git対象外）。既存のscript・成果物は変更しない。
- 疑似batchに外部の行（Open Poolのholdoutなど）を混ぜる拡張は、予測が手元にないため今回は行わない（制約として記録）。

## 範囲外

- 提出、GPUの使用、既存OOFの作り直し。
- 評価器の結果に合わせて後処理の設定を調整すること。

## 記録

- 実験ログ `experiments/2026-11-21-cutk-oof-evaluator.md` に、実装、検証（Spectral）、使い方を書く。READMEの「現在の状況」に1行追加する。

## 改訂（2026-11-21 09:00頃、ユーザー承認）: 判定に使う k

- 採用条件を「**k = 2, 3** のすべてで平均差が正かつ正の割合60%以上」に改める（上の「k = 1, 2, 3」より優先）。
- 理由: k = 1 ではprompt内に比較相手がいないため、prompt内比較型の後処理は原理的に効かず、判定に意味がない。Spectralの検証で、k = 1, 2, 3 の条件だとLBで`+.019`効いたSpectralが不合格になった（[検証ログ](../experiments/2026-11-21-cutk-oof-evaluator.md)）。行ごとの改善（後処理なしのmember追加など）は、従来どおり全行OOFも併せて見る。
- k = 1 の値は参考として出してよいが、判定には使わない。LB 1点への合わせ込みにならないよう、以後この条件は固定する。
