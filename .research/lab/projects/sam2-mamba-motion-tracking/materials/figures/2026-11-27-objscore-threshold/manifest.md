# Figure Manifest

## Source

- 資料：[../../2026-11-27-weekly-progress-mtg-materials.md](../../2026-11-27-weekly-progress-mtg-materials.md)（11/27 MTG、16フレームの学習の結果と物体スコアの閾値の件）
- 生成：2026-11-27、`python3 threshold_figs.py`（matplotlib、Noto Sans CJK JP）。新しい計算はせず、既存の値を描いただけ

## Figures

| file | type | purpose | source | note |
|---|---|---|---|---|
| 01-clip-length-state-contribution.png | result | 8・16フレームで学習したモデルの state の寄与 R（持ち越す − 毎フレーム0に戻す）と95%区間（閾値 −1） | `experiments/figures/2026-11-20-long-clip-state-usage/r_summary_out.txt` | MOSE tuning 125動画 |
| 02-threshold-levels.png | result | 閾値 −1 → 0 での J&F（F0、A16 持ち越す、A16 毎フレーム0に戻す） | [閾値の実験ログ](../../../experiments/2026-11-24-objscore-threshold.md) の表 | RTX A4000。閾値 −1 の F0 は10月の評価 |
| 03-threshold-diffs.png | result | A16 − F0 と R(A16) の対の差と95%区間を、閾値 −1・0 で並べた | SAM2 repo `runs/2026-11-24-objscore-threshold/paired_out2.txt` | 動画単位の bootstrap |

## 確認

- 2026-11-27：描いた値（図1の2組、図2の6点、図3の4組）を `r_summary_out.txt`・`paired_out2.txt`・実験ログの表と照合し、一致した。PNG を開き、ラベルの重なり・はみ出しがないことを目で確認した
