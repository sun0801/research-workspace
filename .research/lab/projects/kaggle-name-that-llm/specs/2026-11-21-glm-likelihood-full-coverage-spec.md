---
date: 2026-11-21
project: kaggle-name-that-llm
status: approved
approval_basis: ユーザー承認 2026-11-21 09:00頃（「提案2もspec案書いて進めて」）。調査結果の提案2（.research/secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-findings.md）
execution_status: stage-a-setup
tags: [spec, experiment, gpu, glm, likelihood, cut-k]
---

# GLM尤度特徴を全行に広げる（段階的に）

## 目的と背景

- 公開`.70x`系統は、GLM-5.3・GLM-5.3-Flash（候補18モデルのうちの2つ）の尤度を、最もGLMらしい約15%の行にだけ使い、Public `+.012`（作者記載、`.684`→`.696`）を得ている。手元OOFでのrecallは`glm-5.3` `.19`・`glm-5.3-flash` `.30`と低く、伸びしろが大きい。
- 首位帯は候補モデルの尤度をtest全行で取っていると推定される（調査結果、未確認）。
- 仮説: GLM尤度特徴を全行に使えば、15%適用より手元cut-k OOFで改善し、LBでも上積みがある。

## 段階と各段のgo条件

### 段階(a) train全行の尤度特徴とOOF screen（ローカル）

- 公開`.70x`のGLM段（`v1/segio.py`・`features.py`・`run_pipeline.py`・`v1_stage.py`、W125 notebookに同梱）と同じ特徴（GLM-5.3・Flashの層分割GGUF、token数・上限は公開設定どおり）を、official train 全2,699行で計算する。
- 重み: `jamesliebel/glm53-iq3xxs-segs-a-mirror`・`-b-mirror`・`glm53-flash-iq3xxs-segs-mirror`（Z.AIの公開重みのIQ3_XXS層分割、計約396 GB）。実行binaryは公開Notebook出力の`ntl-bin`（llama.cpp MIT＋patch、sm_75向け）。ローカルGPU（A4000、sm_86）で動かない場合は、同じpatchを当てたllama.cppをローカルでbuildする（patchの出所・sha256を記録）。
- headは自前で学習する（公開の`ll_model.json`係数は使わない）。fold別にtrain foldだけで学習し、held-out foldを予測する。
- 比較（cut-k評価器、`specs/2026-11-21-cutk-oof-evaluator-spec.md`の判定 k=2,3）: base＝基準OOF、candidate A＝15%routing（公開設定の選び方）でGLM特徴を足したもの、candidate B＝全行で足したもの。**go条件: Bが base と A の両方に対して、k=2,3で判定を通ること。** 通らなければ段階(b)へ進まず報告する。
- 資源: Host142 GPU0（A4000）を使う。Host142 GPU1・Host141はQwen14・native Q8の学習が終わるまで使わない。資源gate（実測peak＋4,096 MiB、`MemAvailable >= 16 GiB`、他プロセスなし）に従う。disk約400 GB（Host142に6.6 TB空き）。
- 所要の見込み: 公開W125で7.7 s/行（T4×2）。2,699行×2モデルで数時間〜十数時間。pilot（数十行）で実測し、24 hを超える見込みなら本計算の前に報告する。

### 段階(b) Kaggle上のruntime試作

- (a)がgoの場合のみ。strict系の最良Notebookに、全行GLM（まずFlash、GLM-5.3は時間の許す範囲）を入れたprivate rehearsalを作る。gate: 親込みで8 h以内、時間が足りないときは15%版へfallbackする作り。Kaggle枠は10〜15 hを上限の目安にする。

### 段階(c) 統合とLB

- (b)のgateを通った版を1本提出し、strict best＋`.005`を超えたら採用する。重みや閾値をLBを見て調整しない。

## ライセンス

- GLMの重みはKaggle上のlicense欄が`other`、説明欄に「Z.AIの公開重みの無改変コピー」と記載。strict系で使う前に、Z.AIのGLM-5.3／Flashのライセンス本文（MIT系と記載あり）を一次情報で確認し、実験ログに記録する。確認できない場合は permissive系でのみ使う。
- `ntl-bin`はllama.cpp（MIT）とpatchの公開Notebook出力（Rules 3.6.b）。patch本文とsha256を記録する。

## 範囲外

- Kimi-K3・Qwen3.8の尤度（I/Oが大きく、ライセンス未確認）。
- 公開headの係数の流用、LBに合わせた調整。

## 記録

- 実験ログ `experiments/2026-11-21-glm-likelihood-full-coverage.md`。ダウンロード、binary確認、pilot、本計算、cut-k結果、Kaggle試作、提出ごとに追記する。
