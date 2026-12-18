---
date: 2026-12-18
project: sam2-mamba-motion-tracking
source_todo: null
topic: SAM2のマスクメモリの参照期間を延ばす比較
status: exploratory
tags: [brainstorm, research, sam2, memory-bank, occlusion]
---

# SAM2のマスクメモリの参照期間を延ばす比較

## 相談の出発点

12/18 MTG では、古い object pointer を参照できるようにして性能への影響を確かめる案が出た。MTG後に、マスク由来の空間特徴を保持する memory bank の方を延ばす価値があるかを相談した。

## 確認したこと

- 現行の SAM2.1 small は、初出プロンプトのほか、通常フレームのマスクメモリを最大6枚、object pointer を最大15個参照する。マスクメモリには空間情報があり、この設定では1枚4,096トークン。pointer は1個4トークン。参照枚数と時間範囲は独立に考えられる。[SAM2の実装](https://github.com/facebookresearch/sam2/blob/main/sam2/modeling/sam2_base.py)
- 11/04 の MOSE tuning では、F0で pointer を維持しつつ通常フレームのマスクメモリを6枚から1枚にすると、J&F が77.01%から74.38%に下がった（−2.63ポイント、95%区間 −4.25〜−1.20）。これは現行のマスクメモリが効くという結果で、6枚を超えて増やす効果は未検証。[11/04のアブレーション](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-04-temporal-mamba-spatial-mixing.md)
- Mambaを使わずに最後に「いる」と判定した pointer を1枠足した比較では、DanceTrackの再出現226区間の同一ID復帰は48件から49件になった。系列平均 HOTA の差は +0.51点（95%区間 −0.34〜+1.45）。[12/17のpointer実験](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-17-pointer-mamba.md)

## 比較案

- 仮説は、遮蔽前の本人のマスクに対応する空間特徴を読めると、再出現時の復帰率が上がること。古いマスクが外見や姿勢の変化に合わない場合や、別人への取り違えを含む場合は、追跡を悪化させうる。長い履歴の中から実際にどのフレームを読めたか確認する。
- 最初は SAM2.1 small の重みと pointer の設定を固定する。現行のマスクメモリ6枚と、直前の1枚を保ったまま残りを時間的に間引く6枚を比べる。標準経路の `memory_temporal_stride_for_eval` が候補。通常フレームの古い出力を削除する評価経路があるため、意図した時刻に必要な出力が残り、実際に cross-attention へ渡ることを確かめる。
- 寄与を比べるため、pointer だけ長く読む条件を別に置く。参照期間の拡大とトークン数の増加を区別したい場合は、マスクメモリの枠数そのものを増やす条件を追加する。`num_maskmem` の変更では学習済み時間位置埋め込みの形状と読み方が変わるので、既存重みを使う際の扱いを決める必要がある。
- 主な評価は、基準出力で遮蔽直前まで本人を追えていた同じ区間を使い、遮蔽長別に同じIDへ復帰できた割合を見る。既存のDanceTrackのHOTA・AssAと、別IDへの誤復帰、実際の参照時刻、推論時間・ピークVRAMも比較する。MOSEでは再出現区間の回復件数と、全体のJ&Fを確認する。

## 今回見えた方向性

短期の追跡を維持しながら遮蔽前に届く参照設定を、マスクメモリ側で先に調べる価値がある。等間隔に選ぶ方法で効果が見えない場合、遮蔽直前に本人を捉えた枠が読み出されていたかで結果を解釈する。比較する期間、評価入口、十分な改善とみなす基準は未決定。

[12/18 MTG議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md)・[pointer案のspec](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-17-pointer-mamba-long-memory-spec.md)
