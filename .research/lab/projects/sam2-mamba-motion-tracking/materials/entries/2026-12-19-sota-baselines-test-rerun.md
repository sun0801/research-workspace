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
    - val で動作を確かめてから test を推論し，CodaBench に出す zip を作った（提出はこれから）
- 分かったこと：2手法とも，手元の環境で公開重みどおりに動いている
    - 同じ GPU で同じ系列を2回推論すると，出力はバイト単位で一致した（推論の揺れはない）
    - val の HOTA は SambaMOTR 61.10，MOTIP 64.07．リポジトリ付属の評価と，これまで使ってきた TrackEval で値が一致した
    - MOTIP の val は，GitHub の issue で報告された公開重みの値（HOTA 64.07）と小数2桁まで一致した．SambaMOTR は論文に val の値がない
- SambaMOTR の test 出力を，作者が公開している test 出力と比べた
    - box の 99% が IoU 0.5 以上で対応し，対応した box の IoU は平均 0.998
    - 35系列中16系列は座標の下の桁だけの違い．残りの19系列は途中から軌跡と ID の付き方が分かれる
- 気になること：分かれた系列の分だけ，AssA・HOTA が作者の出力と多少ずれるかもしれない
    - 作者の出力と自分の出力を両方提出し，差を見る
- 次：CodaBench に3件提出（SambaMOTR の作者の出力，SambaMOTR の自分の出力，MOTIP の自分の出力）
- 詳細: [実験ログ](../../experiments/2026-12-19-sota-baselines-test-rerun.md)
