# Figure Manifest

## Source

- 資料：[../../2026-11-27-weekly-progress-mtg-materials.md](../../2026-11-27-weekly-progress-mtg-materials.md)（11/27 MTG、Mamba を入れる理由）
- 生成：2026-11-27、`python3 -I occlusion_switch.py ../../../experiments/figures/2026-11-21-dancetrack-occlusion-id-keep/mot_occlusion_idkeep_out.txt`。新しい計算はせず、既存の集計出力の S4 を描いただけ

## Figures

| file | type | purpose | source | note |
|---|---|---|---|---|
| 01-occlusion-id-switch.png | result | 隠れていた長さ別に、再び見えたとき別の ID に付いた割合と95%区間（SAM2MOT 再現 S4） | [ID の集計](../../../experiments/2026-11-21-dancetrack-occlusion-id-keep.md)の出力 `mot_occlusion_idkeep_out.txt` | DanceTrack val 25系列。「隠れている」は代用の定義（別の人の枠に面積の50%以上が重なる、または途中で GT が欠ける）。区間は系列単位の cluster bootstrap |

## 確認

- 2026-11-27：スクリプトが読んだ6区分の値（1.1・2.7・3.2・5.8・10.7・23.9% と区間）が、実験ログの表と出力ファイルの S4 と一致した。PNG を開き、ラベルの重なりがないことを確認した
