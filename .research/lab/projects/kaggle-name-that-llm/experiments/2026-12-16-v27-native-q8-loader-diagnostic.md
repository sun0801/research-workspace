---
date: 2026-12-16
project: kaggle-name-that-llm
tags: [diagnostic, qwen3-embedding-8b, native-q8, gpu]
---

# V27 + Native Q8 reader 局所推論診断

Spec: [one-row diagnostic](../specs/2026-12-16-v27-native-q8-loader-diagnostic-spec.md)

## 結果

- 06:30 JST、rate guardは5h `78%`・weekly `83%`。Host142 GPU0 A4000 (`GPU-135ac6e4`) は15 MiB、GPU1 RTX PRO 4500 (`GPU-8a059266`) は176 MiB使用、`MemAvailable` 223,685,796 kB。重複runnerなし。specの資源gate通過後、2 GPU・1行・全5 foldの診断を起動。
- Native asset bundleは `sha256sum -c CHECKSUMS.sha256` で一致（コマンド: `sha256sum -c CHECKSUMS.sha256`、archive prefix8: `20e8de23`）。
- Runnerは2.0秒でexit 1。`/usr/bin/python3` に `torch` がなく、`NativeQ8.__init__` の先頭 `import torch` で失敗。CUDAモデル読込前であり、GPU使用量は15/176 MiBのまま、RAM gateも維持。Native loader・fold weights・推論の互換性は評価できていない。
- Host141の読み取り確認でもsystem `/usr/bin/python3` に `torch` はなかった。GPU1は15 MiB使用で空いていたが、別研究でGPU0/2が使用中だったため、それらには触れていない。Host141での診断は実行していない。
- 候補Notebook・metadata・推論設定は変更せず、再push・再提出なし。原因不明のhidden rerun errorは未解決のまま。今回の診断は環境依存でmodel load前に終了したため、hidden errorの原因を推定する証拠にはならない。

## 次

- 現在の一回限りspecはこの環境診断で終了。PyTorchの新規installや別Python環境での再試行は行わない。Native Q8の再検証は、利用可能なPyTorch環境が整い、再実行のspec条件を満たす場合に別途判断する。
