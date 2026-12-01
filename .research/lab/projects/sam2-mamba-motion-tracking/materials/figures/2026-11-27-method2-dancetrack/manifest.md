# Figure Manifest

## Source

- 資料：[../../2026-11-27-weekly-progress-mtg-materials.md](../../2026-11-27-weekly-progress-mtg-materials.md)（11/27 MTG、手法2の DanceTrack 予備評価）
- 生成：2026-11-27、`python3 -I per_seq_hota.py <SAM2 dt worktree>/results/m2_dancetrack_20261125/trackeval25`（matplotlib、Noto Sans CJK JP）

## Figures

| file | type | purpose | source | note |
|---|---|---|---|---|
| 01-per-seq-hota-diff.png | result | DanceTrack val 25系列の系列ごとの HOTA の差（手法2 A-b − Mamba なし F0、Hiera-small）。平均と95%区間を重ねた | TrackEval `trackeval25/m2_{F0,Ab}/pedestrian_detailed.csv` の `HOTA___AUC`。区間は[実験ログ](../../../experiments/2026-11-25-method2-dancetrack-prelim-eval.md)の値 | 閾値 −1。dancetrack0041・0094 は両条件とも RTX PRO 4500、ほかは RTX A4000 |

| 02-per-seq-hota-diff-small-tiny.png | result | 系列ごとの HOTA の差（手法2 − Mamba なし）を small（F0 の上の A-b）と tiny（公式 Hiera-tiny の上の A-b-tiny）で並べた．資料ではこちらを使う | small は上と同じ．tiny は `2025_03_aburatani_sam2/results/m2_tiny_20261126/trackeval25/tiny_{T0,TAb}/pedestrian_detailed.csv`，区間は[tiny の実験ログ](../../../experiments/2026-11-26-method2-tiny-retrain.md)の値 | `python3 -I per_seq_hota_small_tiny.py <small の trackeval25> <tiny の trackeval25>`．閾値 −1 |

## 確認

- 2026-11-27：スクリプトが出した平均 +2.01・上がった系列 17/25・最小 −10.95（0065）・最大 +13.65（0005）が、実験ログの値と一致した。COMBINED の HOTA（57.51・59.81）も一致。PNG を開き、ラベルの重なりがないことを確認した
- 2026-11-27：02 で，tiny の平均 −0.28・上がった系列 13/25・最小 −9.99（0010）・最大 +8.15（0026）・全体の HOTA（53.51・53.26）が実験ログと一致した．PNG を開き，ラベルの重なりがないことを確認した
