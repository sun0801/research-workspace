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
