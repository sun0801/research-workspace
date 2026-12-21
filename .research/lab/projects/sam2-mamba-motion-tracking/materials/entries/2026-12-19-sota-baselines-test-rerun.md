---
date: 2026-12-19
project: sam2-mamba-motion-tracking
type: mtg-entry
status: pending
used_in: null
---

## 比較手法（SambaMOTR・MOTIP）を手元で DanceTrack test に推論

- 前提：実験2の比較表に載せる値を，論文から写さず，公開コードと公開重みを手元で推論して得る
    - 2手法とも DanceTrack train だけで学習した公開重み．学習・閾値の調整はしない
    - val で動作を確かめてから test を推論し，CodaBench に提出した（12/21）
- 分かったこと：2手法とも，手元の環境で公開重みどおりに動いている
    - 同じ GPU で同じ系列を2回推論すると，出力はバイト単位で一致した（推論の揺れはない）
    - val の HOTA は SambaMOTR 61.10，MOTIP 64.07．リポジトリ付属の評価と，これまで使ってきた TrackEval で値が一致した
    - MOTIP の val は，GitHub の issue で報告された公開重みの値（HOTA 64.07）と小数2桁まで一致した．SambaMOTR は論文に val の値がない
- SambaMOTR の test 出力を，作者が公開している test 出力と比べた
    - box の 99% が IoU 0.5 以上で対応し，対応した box の IoU は平均 0.998
    - 35系列中16系列は座標の下の桁だけの違い．残りの19系列は途中から軌跡と ID の付き方が分かれる
- test の結果（CodaBench，12/21）：手元で推論しても，論文の値から大きくは落ちなかった

| 手法 | 出力 | HOTA | DetA | AssA | MOTA | IDF1 | 論文の HOTA |
|---|---|---|---|---|---|---|---|
| MOTIP | 手元の環境 | 70.06 | 80.37 | 61.26 | 90.67 | 75.24 | 69.6 |
| SambaMOTR | 手元の環境 | 67.00 | 78.62 | 57.28 | 87.95 | 71.13 | 67.2 |
| SambaMOTR | 作者の公開出力 | 67.23 | 78.63 | 57.66 | 88.07 | 71.26 | 67.2 |

    - 作者の出力は README の値と一致した．採点側の違いはない
    - SambaMOTR の手元の出力は作者の出力より HOTA −0.2．DetA は同じで，差は AssA（−0.4）に出た．軌跡が途中で分かれた系列の分と考えている
    - 参考：SAM2MOT の自分の再現は test HOTA 70.8
- 次：手法2を組み込んだ SAM2MOT の test の値と並べ，実験2の表を作る．75前後の手法（SAM2MOT の論文値，MOTIP2）は手元で動かせないので，表に入れるかは別に決める
- 詳細: [実験ログ](../../experiments/2026-12-19-sota-baselines-test-rerun.md)
