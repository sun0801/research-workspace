---
date: 2026-11-21
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-11-27-weekly-progress-mtg-materials.md
---

## 古い人物の特徴で再出現時に本人を選ぶ実験の設計を確認した

- SAM2を指定の設定で読み込み、人物がいないと判断する物体スコアの閾値が −1 であることを確認した。計画の「負値を除外」では、人物の特徴が残っている枠も落ちる。
- 本人が再出現した時刻に他の可視人物も全員抽出し、各方法を同じ候補・同じイベントで比べる必要がある。
- 長い履歴と直前5枚の精度差の区間が0を含むときは、どちらがよいか未決とする。追加履歴で改善しても、時系列モデルを選ぶには単純平均などとの次の比較が要る。
- [実装前査読と修正案](../../specs/2026-11-21-old-pointer-identity-probe-review.md)
