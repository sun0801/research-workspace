---
date: 2026-12-17
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-18-weekly-progress-mtg-materials.md
---

## 最後に「いる」と判定した object pointer を足す対照

- 前回の宿題「object pointer に Mamba を入れ、ID ごとの長期記憶にする案を試す」への対照実験
- SAM2 が最後に「いる」と判定した時点の pointer を保存し，追加トークンとして読み出した
- DanceTrack val 25系列をすべて同じ GPU 機種（A4000）で評価した
- 全体 HOTA は元の SAM2 の 53.85 から 54.60 に上がったが，系列平均差は +0.51 点で95%区間は −0.34〜+1.45 点だった
- 長く消えた後に同じ ID に戻れた区間は，元の SAM2 の48件から49件になった（全226件）
- MOSE tuning 125動画の J&F は元の SAM2 比 −0.46 ポイントで，95%区間は0をまたいだ
- モデルが最後に「いる」と判定した時点で，すでに別の物体を追っていた可能性がある
- 詳細は[実験ログ](../../experiments/2026-12-17-pointer-mamba.md)
