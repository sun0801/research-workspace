---
date: 2026-12-08
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md
---

## 位置合わせの関連研究（2025〜2026年）を調べた

学習ベースの位置合わせ（段階2）に進む前に、方向が見当違いでないかを確かめるため，2025〜26年の関連研究を調べた（網羅的ではない）．

- 固定した SAM2 の中で，Mamba のマスごとの state をフローや対応で運ぶ研究は見つからなかった
- 近い例は，固定したモデルに軌跡に沿った時間処理を足す Tracktention（CVPR 2025），フローで揃えてから Mamba に通す動画超解像（Gather-Scatter Mamba など），粗いフロー＋小さな conv の残差で特徴を伝播する VeloDepth
- 位置合わせの効果が大きいのは動きの大きいデータ（Sintel・REDS）．位置を固定したままの時間モジュールも，動きの小さい課題では効いている（TV3S など）
- 位置合わせは学習済みのフローから始めて本体と同時に学習するのが主流で，今の設計の「別に学習して固定」は少数派
- SAM2 の memory の上に再帰の state を足した効果は，2025〜26年でも小さい（修論で MOSE +0.4）．SAM2 系の改善の多くは memory の選び方と重複の処理から来ている
- **→ 相談：学習ベースのヘッドの前に，RAFT のフローで state を運んで Mamba を学習する「上限の確認」を先にやるべきか**
- 詳細: [関連研究のまとめ](../../papers/2026-12-08-related-work-2025-2026-state-alignment.md)
