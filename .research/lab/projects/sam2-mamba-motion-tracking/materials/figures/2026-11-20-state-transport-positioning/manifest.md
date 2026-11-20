# Figure Manifest

## Source

- 資料：[../../2026-11-20-weekly-progress-mtg-materials.md](../../2026-11-20-weekly-progress-mtg-materials.md)（11/20 MTG、マスごとの state の先行研究と本研究の位置づけ）
- 生成：2026-11-20、`python3 state_positioning.py`。説明用の概念図で、データは使っていない。
- 先行研究の分類の根拠：[brainstorm メモ 2.2・2.4 節](../../../../../../secretary/notes/brainstorm/2026-11-17-state-design-serial-vs-parallel.md)
- sha256：
  - 63c9d77e833fd425da172dc7f05e870291f75357817ed7d590079e7a05848bad  00-state-transport-positioning.png

## Figures

- 00：物体が右へ1マス動いたとき、マスごとの時間方向の記憶がどこへ行くか。左＝位置に貼り付けたまま（空間は attention で混ぜる。TV3S は window ごとなので入れていない）、中＝RNN の hidden state を flow で運ぶ、右＝Mamba の state を対応で運ぶ（本研究）。4×4 に簡略化。
