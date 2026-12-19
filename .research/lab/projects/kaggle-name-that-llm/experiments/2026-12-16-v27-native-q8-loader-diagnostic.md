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

## 2026-12-16 JST — hidden failure の静的例外経路確認

- 保存済みV27+Native Q8 `infer.py` と `native_q8.py` を読み、Native worker統合を追跡した。workerが`native.npz`を出さない場合に`RuntimeError`を起こし、外側の`NATIVE SKIPPED` handlerが提出artifactを削除して例外を再送出する。この経路はref`59923658`の空scoreと整合するが、workerの最初の例外自体は取得できておらず、原因を確定しない。
- 判断: 候補コード・設定を変えず、再push・再提出もしない。元の一回限りlocal diagnosticはPyTorch import前に終了済み。Kaggle上での別診断は、別specとKaggle quota gateを用意してから判断する。リスク: 新しいruntime証拠がないため、Native loader故障の原因は不明のまま。

## 次

- 現在の一回限りspecはこの環境診断で終了。PyTorchの新規installや別Python環境での再試行は行わない。Native Q8の再検証は、利用可能なPyTorch環境が整い、再実行のspec条件を満たす場合に別途判断する。

## 2026-12-16 14:07 JST — 個別提出詳細の取得

- `kaggle competitions submission 59923658` は `COMPLETE`、Public/Private score空欄、Errorは `Your notebook hit an unhandled error while rerunning your code. Note that the hidden dataset can be larger/smaller/different than the public dataset` を返した。個別照会でもtraceback・初発例外・runtimeは得られず、既知のgeneric errorを確認しただけである。既存の静的例外経路とは整合するが、原因確定には至らない。構成変更・再push・再提出はしない。

- 2026-12-19 13:41 JST reconciliation: authenticated Kaggle CLI confirms ref`59923658` `COMPLETE`, with Public/Private scores blank and only the generic hidden-rerun unhandled-error message. Initial exception and exact runtime remain unknown. No same-version retry; retain the earlier no-change/no-resubmit decision.
