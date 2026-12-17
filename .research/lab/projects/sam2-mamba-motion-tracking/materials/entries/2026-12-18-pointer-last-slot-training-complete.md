---
date: 2026-12-18
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-18-weekly-progress-mtg-materials.md
---

## 直前の object pointer だけ補う案の学習が完了

- 直前フレームで対象を「いない」と判定したときに，そのpointer枠だけを読み出し時に補う構成を学習した
- 12/18 08:08に予定の7,740更新を終了し，最後のチェックポイントでDanceTrackの評価が始まった
- MOSEの監視用25動画のJ&Fは学習前78.85%に対し，途中は79.05%まで戻り，学習終了時は78.55%だった
- 遮蔽中の誤検出は監視17回中8回で途中経過を確認する基準を超えた
    - 最終測定の誤検出は元のSAM2より45フレーム多く，監視の基準は47フレーム
- 詳細は[実験ログ](../../experiments/2026-12-17-pointer-mamba.md)
