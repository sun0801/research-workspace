---
date: 2026-11-20
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-11-27-weekly-progress-mtg-materials.md
---

## 学習区間を延ばす実験のレビュー

- 8フレームと16フレームで学習したモデルを比べる実験計画を、既存の実験記録・実装と照合した。
- 成功の判定には、8フレームより state の寄与が増えたことに加え、16フレームのモデルで state が正に寄与していることも確認する必要がある。
- 区間を延ばすと、逆伝播の長さだけでなく、1更新で見るフレーム数と loss の集計対象も変わる。今回の比較から言えるのは、16フレームで学習する条件全体の効果まで。
- 寄与を確認できなかった結果と、寄与が負だった結果を分ける。対応付けを加えた場合も同じ基準で扱う。
- spec は承認待ち。レビューでは本文の改訂と学習は行っていない。
- 詳細：[レビュー記録](../../specs/2026-11-20-temporal-mamba-long-clip-state-usage-spec-review.md)／[対象spec](../../specs/2026-11-20-temporal-mamba-long-clip-state-usage-spec.md)
