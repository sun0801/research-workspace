---
date: 2026-12-09
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md
---

## SAM2MOT に動き予測（KF と手法1の Mamba）を入れた

- 前提：11/27 MTG の「Mamba を SAM2MOT に組み込み，ベースラインを上げる」の2段目．SAMURAI と同じく，3つの候補マスクを動き予測の box との IoU も使って選び直し，記憶に読むフレームも動き予測のスコアで選ぶ形で，SAM2MOT（Hiera-large）に入れた．
- 比べたもの（どれも DanceTrack val 25系列，同じ検出，同じ環境）：

| | 動き予測 |
|---|---|
| 基準（前回採用した新しい構成） | なし |
| KF | SAMURAI のカルマンフィルタ |
| Mamba | 手法1（state を持ち越す bbox の Mamba，tiny と同じ checkpoint） |

- 動き予測の重みは KF・Mamba とも 0.15（SAMURAI の large の設定．tiny の手法1は 0.25）．
- SAM2MOT に合わせるため，動き予測の状態をトラックごとに分け，Quality Reconstruction（Q-R）で直したフレームも記憶に使えるようにした（そのままだと動き予測のスコアが 0 になり，2フレーム後から記憶に選ばれない）．
- 分かったこと：KF は基準より上がった．Mamba は全体では上がったが，系列ごとのばらつきが大きく，揺れと区別できない．Mamba は KF を超えなかった．

| | HOTA | DetA | AssA | IDF1 |
|---|---|---|---|---|
| 基準 | 68.86 | 72.81 | 65.28 | 76.65 |
| KF | 70.06 | 72.98 | 67.42 | 78.27 |
| Mamba | 69.78 | 73.28 | 66.61 | 77.84 |

- KF − 基準：HOTA +1.20．系列ごとの差の平均の 95% 区間（bootstrap）が +0.31〜+1.84 で 0 を含まない．上がった分は主に AssA（+2.14）と IDF1（+1.62）．
- Mamba − 基準：HOTA +0.92 だが，区間は −0.69〜+1.94．25系列中，0014（−7.9）・0004（−5.2）で大きく下がり，0073（+7.9）・0005（+5.6）・0034（+5.1）で大きく上がる．
- Mamba − KF：HOTA −0.28（区間 −1.70〜+0.61）．tiny の SAMURAI では Mamba が KF より約 +1.4 高かったが（7/23，条件がそろっていない参考値），large・SAM2MOT の上ではその差は見えなかった．
- 動き予測は実際に効いている：通常のフレームの約 22% で，SAM が1番に推した候補と違う候補を選んだ（KF・Mamba とも）．
- 気になること：
    - Mamba が大きく下がった系列（0014・0004）で何が起きているか（Mamba の予測が外れて候補を選び間違えるのか）は，まだ見ていない（未確認）．
    - Q-R・CoI で記憶を直しても，動き予測の状態は直していない（今回はわざと触らなかった）．
    - 重み 0.15 は SAMURAI の large の値のままで，SAM2MOT の上では調べていない．
- 詳細: [実験ログ](../../experiments/2026-12-09-sam2mot-method1-motion.md)
