---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [evaluation, cpu, oof, cut-k, spectral]
spec: specs/2026-11-21-cutk-oof-evaluator-spec.md
---

# cut-k OOF評価器（実装と検証）

[承認spec](../specs/2026-11-21-cutk-oof-evaluator-spec.md)に従う。

## 実装

- `scripts/eval_cutk_oof.py`（Kaggle repo）。入力はfold別`probabilities.npz`（`ids`・`classes`・`probabilities`）のdirを base／candidate に指定し、後処理は`--base-post`／`--candidate-post`（`none`・`spectral`）。各drawで、評価promptごとに k 行を非復元抽出して1つのbatchにまとめ、後処理をそのbatchにかけ直し、BA差（candidate−base）を出す。draw 200、seed 42+k。sealed holdout 30 prompt（seed 2026）は`--final`のときだけ評価。参照として、元のscreenと同じfold単位で後処理した全行の差も出す。
- 出力: `artifacts/cpu-cutk-oof-evaluator-v1/*.json`（Git対象外）。CPUのみ、1回約30秒。

## 検証（Spectral、2026-11-21 08:55 JST）

- 実装の同一性: fold単位でSpectralをかけた予測が、保存済み`cpu-spectral-cluster-meanfield-v1/primary-oof-postprocessed.parquet`と**2,699行すべて一致**。
- base＝基準blend（primary OOF）、candidate＝基準blend＋Spectral、selection 120 prompt・2,159行:

| 1 promptあたりの行数 k | 平均差 | 95%範囲 | 正の割合 |
|---|---|---|---|
| 1 | +.0008 | [−.043, +.048] | 49.5% |
| 2 | +.0095 | [−.018, +.038] | 71.5% |
| 3 | +.0141 | [−.012, +.036] | 86.0% |
| 4（参考） | +.0207 | — | 98.5% |
| 6（参考） | +.0316 | — | 100% |
| 9（参考） | +.0475 | — | 100% |
| 全行（fold単位、参考） | +.0857 | — | — |

- 読み方: 手元の全行評価の`+.086`は、間引くと k に応じて縮み、LBの実測`+.019`（v12→v13）は k≈3〜4の値に近い。評価器はSpectralの「手元では大きく、LBでは小さい」を再現した。LBは1点のみで`.009`程度のぶれがあるため、hidden testの1 promptあたり回答数を決める根拠にはしない。
- **specの採用条件（k=1,2,3すべてで平均差＞0かつ正の割合60%以上）では、SpectralはLBで`+.019`効いたにもかかわらず不合格になる**（k=1が49.5%）。k=1ではprompt内の比較相手がいないためSpectralが原理的に効かないことによる。→ 2026-11-21 09:00頃のユーザー判断で、判定はk=2,3に改めた（spec改訂節）。Spectralは新条件で合格（k=2 71.5%、k=3 86.0%）。script既定値も`--ks 2,3`に変更。
