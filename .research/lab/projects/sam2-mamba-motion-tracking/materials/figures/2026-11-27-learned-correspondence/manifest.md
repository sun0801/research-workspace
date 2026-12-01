# Figure Manifest

## Source

- 資料：[../../2026-11-27-weekly-progress-mtg-materials.md](../../2026-11-27-weekly-progress-mtg-materials.md)（11/27 MTG，学習ベースの対応ヘッドの作り方）
- 生成：2026-11-27，`python3 -I learned_head.py`．説明用の概念図で，データは使っていない
- 中身の根拠：[spec](../../../specs/2026-11-17-alignment-correspondence-adapter-spec.md) の「差し替え口」と「段階2」の設計値（11/24 改訂案，未承認）

## Figures

| file | type | purpose | note |
|---|---|---|---|
| 01a-learned-head-structure.png | concept | 学習ベースの対応ヘッドの構成（固定の部品と学習する部品） | ― |
| 01b-learned-head-cell.png | concept | 1つのマスの移動 u ＝ u₀ ＋ Δu と，双線形で W を作る様子 | 移動の値（u₀＝(2, 2)，Δu＝(0.6, −0.35) マス）は説明用の例．双線形の4マスは，移動先の点を囲む4つのマスの中心から計算した |

## 確認

- 2026-11-27：構成図の部品・数値（窓 ±7，9×9 ブロック，5×5，3×3 conv ×4，約12万パラメータ，Δu ±1マス，c は記録だけ）を spec の設計値と照合した．マスの図で，移動先の点（4.1, 3.15）が強調した4マスの中心で囲まれていることを確かめた．PNG を開き，文字の重なり・はみ出しがないことを確認した
