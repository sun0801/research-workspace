---
date: 2026-11-27
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-11-27-weekly-progress-mtg-materials.md
---

## 手法2を tiny の SAM2 で学習し直して DanceTrack で評価した

- ポスターの表（SAM2・SAMURAI・手法1）はすべて Hiera-tiny・追加学習なしなので、手法2も同じ tiny の SAM2 の上で学習し直し、表と並べられる比較を1つ作った
    - SAM2 は公式の Hiera-tiny をそのまま固定し、Mamba だけを MOSE で学習（設定・回数は small の手法2と同じ。22 epoch、最後の重みを使う）
    - DanceTrack val 25系列にそのまま当て（DanceTrack では学習していない）、同じ tiny の SAM2 で Mamba なしと比べた

| | HOTA | IDF1 | IDSW |
|---|---|---|---|
| tiny の SAM2、Mamba なし | 53.51 | 61.15 | 1580 |
| 手法2（tiny） | 53.26 | 60.98 | 1510 |

- tiny では、手法2で HOTA は上がらなかった（−0.25。系列ごとの差の平均 −0.28、95%区間 [−2.44, +1.81]、25系列中13系列で上）。ほかの指標も区間が0を含み、差は見えない
    - 1つの学習済み重み・1回の評価での結果
- small（MOSE で追加学習した SAM2）の上の手法2では HOTA +2.30（系列平均 +2.01 [+0.18, +3.81]）だった。tiny と small では SAM2 の大きさと MOSE での追加学習の有無が両方違うので、どちらが効いているかは分けられない
- MOSE の val（25動画）では、tiny でも J&F は学習前 0.700 → 0.714 に上がっていた（small は 0.781 → 0.782）。MOSE での伸びが DanceTrack に移らなかった理由は未確認
- 今回の Mamba なしの tiny は 53.51 で、ポスターの SAM2 の 51.27 より 2.24 高い。ポスターの SAM2 の出力（4月）は、当時のコードの初期値で SAMURAI の候補の選び直し（カルマンフィルタ）が入ったまま出していた可能性が高い（1系列で、4月のコードの出力が再現し、その機能を切ると今の SAM2 の出力とほぼ同じになることを確認。25系列では出し直していない）
- 詳細: [実験ログ](../../experiments/2026-11-26-method2-tiny-retrain.md)
