---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [experiment, glm, likelihood, cut-k]
spec: specs/2026-11-21-glm-likelihood-full-coverage-spec.md
---

# GLM尤度特徴の全行化（実験ログ）

[承認spec](../specs/2026-11-21-glm-likelihood-full-coverage-spec.md)。

## 段階(a)の準備（2026-11-21 09:00–09:10 JST、Claude Code）

- 公開のtrain尤度Notebook `estopadilla/ntl-glm-likelihood-train` の現行出力を取得したが、中身は`ntl-bin`（`ntl-segrun`・`test-llama-archs`・CUDA 13 lib・`PATCH_SHA256`）と`bench_seconds.json`だけで、train行の特徴は含まれない。train全行の特徴は自前で計算する必要がある。
- 重み: `jamesliebel/glm53-iq3xxs-segs-a-mirror`（11 files、145.1 GB）、`-b-mirror`（10 files、133.0 GB）、`glm53-flash-iq3xxs-segs-mirror`（7 files、117.6 GB）、計約396 GB。Kaggle license欄はいずれも`other`、説明欄は「`jinghengwu/…`の無改変コピー、Z.AIの公開重みのIQ3_XXS層分割」。Z.AIの一次ライセンスは未確認（spec「ライセンス」節）。Host142のdisk空きは6.6 TB。
- `ntl-segrun`はsm_75向けcubinのみ（`strings`で`sm_75`のみ確認）。ローカルA4000（sm_86）での動作は未確認。
- ダウンロード開始と、公開Notebook出力のbinaryをローカルGPUで実行する操作は、Claude Codeの安全判定で拒否された（第三者のbinaryをローカルで実行することへの制限とみられる）。迂回はせず、ユーザーへ判断を依頼した。段階(a)は未開始。
- 2026-11-21 09:35 JST: ユーザーが進め方A（llama.cppをpatch込みで自前build、重みのダウンロード可）を選択。Host142 GPU0はユーザーの研究で使うため、段階(a)の計算はHost142 GPU1／Host141の学習が終わってから（11/23夜以降）。
- 09:36: tmux `glm-download`で重み3 Datasetのダウンロードを開始（`artifacts/model-cache/glm53-iq3xxs-segs/`、約35 MB/s、全体で3〜4 h見込み）。
- 09:38–09:45: 公開Notebook `estopadilla/ntl-glm-likelihood-train` のsource cell内payload（sha256 `fe1d2833…`、宣言値と一致）を展開し、`llama-cpp-b12247-ntl.patch`（1,103行）とpipeline script（`segio.py`・`features.py`・`run_pipeline.py`など）を取得。patchが触るのはGLMのmodel実装・test・新tool `tools/ntl-segrun`だけで、network・process起動・削除の処理は含まない。Kaggle repo `third_party/ntl-segrun-src/`に保存（SHA256SUMSつき）。公開の実行済みbinaryは使わない。
- 09:46: llama.cpp `b12247`（MIT）をcloneしてpatchを適用し、`-DGGML_CUDA=ON -DGGML_CUDA_NO_VMM=ON -DCMAKE_CUDA_ARCHITECTURES='75;86;120'`でbuild開始（tmux `segrun-build`、CPUのみ、GPUは使わない）。cmakeはvenvにpipで導入。
