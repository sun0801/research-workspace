---
date: 2026-11-26
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-11-27-weekly-progress-mtg-materials.md
---

## 手法2（A-b）を DanceTrack で評価した（予備評価）

- ViEW のポスターに手法2の結果を載せられるか見るため、MOSE で学習した手法2（A-b、11/6 MTG で報告した重み）を、DanceTrack val 25系列にそのまま当てた（DanceTrack では学習していない）
- 比べる相手は同じ SAM2（Hiera-small、MOSE で追加学習）で Mamba なし。どちらも SAM2 単体の追跡（カルマンフィルタ・手法1なし）
- 手法2は ID ごとに Mamba の状態を持つように、推論のコードを直した

| | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| 同じ SAM2、Mamba なし | 57.51 | 51.08 | 65.01 | 66.48 | 1501 |
| 手法2 | 59.81 | 53.22 | 67.46 | 68.65 | 1303 |

- 手法2で HOTA +2.3（系列ごとの差の平均 +2.01、95%区間 [+0.18, +3.81]、25系列中17系列で上）。IDF1 も上がり、ID の入れ替わり（IDSW）は 1501 → 1303 に減った。AssA の区間は0を含む
    - 1つの学習済み重み・1回の評価での結果
    - 系列ごとの差のばらつきは大きい（−10.95 〜 +13.65）
- ポスターの表の SAM2・SAMURAI・手法1 は Hiera-tiny・追加学習なしなので、数字は直接比べられない（Mamba なしの基準だけで 57.51）
- 気になること：手法2は1人あたり約 0.58 GB の状態を GPU に持つので、人数の多い系列（22〜25人）は 16 GB の GPU に載らなかった（この2系列だけ 32 GB の GPU で評価）
- 詳細: [実験ログ](../../experiments/2026-11-25-method2-dancetrack-prelim-eval.md)
