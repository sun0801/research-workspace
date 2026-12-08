---
date: 2026-12-08
project: sam2-mamba-motion-tracking
type: literature-survey
tags: [survey, temporal-mamba, sam2, alignment, correspondence, 2025, 2026]
---

# 2025〜2026年の関連研究：state の位置合わせと、SAM2 に足す時間モジュール

手法2の位置合わせ（[spec](../specs/2026-11-17-alignment-correspondence-adapter-spec.md)）の段階2（学習ベースのヘッド）に進む前に、方向が見当違いでないかを確かめるための調査。12/8 に Claude Code のサブエージェントが Web 検索で行った。[11/2 のサーベイ](2026-11-02-deep-research-spatial-correspondence-mamba-state.md)（主に2024年まで）に載っている論文は、扱いが変わるものを除いて再掲していない。

- 数値は、サブエージェントが原典を開いて確かめたと報告したもの。メインの会話では原典を開いていない。会場・数値が未確認のものは「不確かな点」に書いた。
- 網羅的な調査ではない。

## 要約

- **凍結した SAM2 の中で、Mamba/SSM のマスごとの state をフローや対応で運ぶ研究は、2025〜26年の範囲では見つからなかった。**近いのは次の3系統。
  - 凍結した基盤モデルに、点追跡の軌跡に沿った時間処理を足す（Tracktention）
  - フローで揃えてから Mamba に通す動画超解像（Gather-Scatter Mamba、VSRM、TS-Mamba）
  - 粗いフロー＋小さな conv の残差＋SEA-RAFT の擬似正解で特徴を伝播する（VeloDepth）
- **位置合わせの学習は、学習済みのフローから始めて本体と同時に学習するのが主流。**「代理の損失で別に学習して固定し、そのあと本体を学習する」と end-to-end を直接比べた研究は見つからなかった。別に学習して固定するのは、市販の追跡器を使う場合（Tracktention）だけ。
- **位置を固定した（揃えない）時間モジュールでも効いている例は多い**（TV3S、FlashDepth、Video Depth Anything）。ただし動きの小さい課題か、時間的な安定性が目的の場合。動きの大きい Sintel では、位置固定や普通の時間 attention は凍結したベースより悪くなり、軌跡で揃えたときだけ良くなった（Tracktention Table 4）。
- **SAM2 の memory の上に再帰の state を足した効果は、2025〜26年でも小さいか不明。**SAM2-tiny に Mamba の長期記憶を足した修論で MOSE J&F 71.0 → 71.4。SAM2 系の改善はほとんどが、学習なしの memory の選び方か、物体どうしの重複の処理から来ている（SAM2Long、SENTRY、HiM2SAM、SAM2MOT）。

## 論文表

| タイトル | 年・会場 | arXiv/URL | 何をしたか | 位置合わせの学習 | 有無のアブレーションと差 | 手法2との関係 |
|---|---|---|---|---|---|---|
| Tracktention | CVPR 2025 | 2503.19904 | 点追跡の軌跡上で特徴を取り出し、時間方向に transformer で処理して画像トークンへ戻す層。動画の深度推定では元のモデルを固定 | 市販の CoTracker3 を固定で使う | Table 4（AbsRel、Sintel/ScanNet/T&T）：ベース 0.325/0.130/0.104、位置固定の軌跡 0.352/0.099/0.085、時間 attention 0.363/0.097/0.081、Tracktention 0.295/0.087/0.073 | 固定したモデル＋時間 adapter の一番近い例。動きの大きいデータでは、位置固定だと悪くなる |
| Gather-Scatter Mamba | arXiv 2025-10 | 2510.00862 | 窓の中の特徴をフローで中心フレームへ寄せてから Mamba で走査し、逆向きに各フレームへ戻す（動画超解像） | SpyNet を最初の 5k iter は固定し、その後は学習率 0.125 倍で同時に学習 | Table 3（REDS）：揃えない 30.55 dB、前のフレーム基準 31.74、中心基準 31.83、中心＋戻す 31.93（走査順の違いも混ざる） | 「Mamba の1次元の走査はずれに弱い」と明言。揃える必要の根拠 |
| TS-Mamba | ICLR 2026（arXiv のコメント） | 2508.10453 | 軽いフロー網で軌跡を更新し、過去15フレームから似たトークン上位3つを集めて走査（state を持ち越すのではなく集める） | 同時に学習。軌跡の損失 λ=0.1 | Table 2（REDS4）：完全版 30.73、軌跡なし 30.45（別のモジュールも同時に外している）、軌跡の損失なし 30.70 | 代理の損失による上積みは +0.03 dB と小さい |
| VSRM | ICCV 2025 | 2506.22762 | 変形できる cross-Mamba による位置合わせ。学習済みの SpyNet を使う | 固定か微調整かは記載なし | Table 4：位置合わせなし 30.87、FGDA 30.92、IA 31.00、DCA 31.09 | 揃える効果はあるが +0.22 dB と小さめ |
| VeloDepth（Video Depth Propagation） | arXiv 2025-12 | 2512.10725 | 固定した基盤モデルの前フレームの特徴を、直したフローで寄せて残差を足して伝播 | 初期のフローは DIS。2層の conv が直しを出し、SEA-RAFT の擬似正解への L1 で監督。損失の合計で同時に学習 | Table 6：伝播なし → あり δ1 70.6 → 75.8。Table 5：直しあり/なしで DIS 81.8 → 84.7 | 段階2のヘッドとほぼ同じ形。ただし別に学習せず、同時に学習 |
| TV3S | CVPR 2025 | 2503.20824 | パッチの位置ごとに Mamba の state をフレーム間で持ち越す。位置合わせなし（連続フレームの変化は小さいという前提） | なし | state の共有を外したモデルはない。Table 6（推論のフレーム数）1 → 16：mIoU 37.9 → 39.7 | 位置固定の state の直接の先行例。動きの小さい課題では効く |
| FlashDepth | ICCV 2025 | 2504.07093 | Depth Anything v2 の特徴を縮小し、Mamba で再帰処理。出力層は0から | 位置合わせなし | Mamba の有無のアブレーションなし | 0 から始める残差の設計を支持 |
| Video Depth Anything | arXiv 2025-01（CVPR 2025 とされるが未確認） | 2501.12375 | エンコーダを固定し、位置ごとに時間方向だけの self-attention のヘッドを学習 | 位置合わせなし。フローを使う損失は動く場面で破綻すると論じる | ヘッドの有無のアブレーションなし | 固定＋位置固定の時間ヘッドが、安定性には効く例 |
| TRecViT / TAPNext | TMLR 2025-12（検索結果による）／arXiv 2025-04 | 2412.14294 / 2504.05579 | トークンの位置ごとの LRU が時間方向を担い、空間は attention で混ぜる。点追跡が end-to-end で身につく | 明示的な位置合わせなし。全体を end-to-end で学習 | ― | 位置固定の state でも、全体を学習すれば追跡は学べる。固定した SAM2 ではこの条件を満たせない |
| SAM2MOT | AAAI 2026（検索結果による） | 2504.04519 | 検出器で初期化し、SAM2.1-L で追跡（微調整なし） | ― | Table 3（DanceTrack test）：Baseline 62.9、+Add 67.9、+Add+CoI 73.8、完全版 75.5 HOTA | DanceTrack での伸びは重複・遮蔽の処理から来る。T-BS の伸び（出力の抑制）と同じ向き |
| Toward Reliable VOT and Segmentation Leveraging SAM2（修論） | 2025-06（査読なし） | diva-portal diva2:1988427 | SAM2-tiny の長期記憶を Mamba で更新。Kalman の動き予測のマスクも融合 | ― | Table 5.5（MOSE J&F）：公式 71.8、手元のベースライン 71.0、+Mamba 71.4、KF の融合で 65.9 に悪化 | SAM2＋Mamba は微増のみ。動きの手がかりに頼りすぎると悪くなった例 |
| SENTRY | ECCV 2026（arXiv のコメント） | 2606.24449 | 学習なし。短い tracklet の整合性で memory に書くかを決める | ― | 要旨に数値なし | SAM2 の改善が memory の選び方から来る例（SAM2Long、HiM2SAM 2507.07603 も同じ系統） |
| When Predicting Nothing Beats SAM 3 | NeurIPS 2026 E&D | 2610.02946 | 対象が映っていないフレームで空の予測が J&F を稼ぎ、空マスクの予測器が SAM 3 を上回ることを示す | ― | ― | 「出力を控えると指標が上がる」ことへの注意 |
| ReSurgSAM2 | MICCAI 2025 | 2505.08581 | SAM2 の直近2フレームの特徴に Mamba を当て、対象の検出と初期フレームの選択に使う | ― | 未確認 | SAM2＋Mamba だが、追跡の state ではない |
| MGMVFI | ECCV 2026（arXiv のコメント） | 2608.22861 | フローで SSM の走査順を決める（フレーム補間） | 未確認 | 要旨に数値なし | state を寄せるのではなく、走査順を動きに合わせる別案 |

## 手法2への示唆（サブエージェントの整理）

- 学習済みのモデルに推論のときだけ良い位置合わせを入れても変わらなかった（C1）のは、先行研究と矛盾しない。位置合わせは学習のときから入れる必要がある（Tracktention、Gather-Scatter Mamba、VeloDepth）。RAFT で state を運んで Mamba を学習し直す「上限の確認」が未実施で、最優先。
- 位置合わせの効果が大きく出たのは、動きの大きいデータ（Sintel、REDS）。DanceTrack 全体ではなく、動きの大きい区間・データで確かめるべき。
- DanceTrack の伸びが出力の抑制から来たことは、SAM2MOT（CoI だけで +5.9 HOTA）と合う。学習なしの重複の抑制を比較の基準に並べると、Mamba の寄与を切り分けやすい。空の予測を高く評価する指標の偏り（2610.02946）にも触れておく。
- 「別に学習して固定」は少数派。主流は学習済みのフローから始めて同時に微調整（Gather-Scatter Mamba：最初は固定し後から低い学習率、VeloDepth：擬似正解の flow L1 を補助の損失にして同時に学習）。TS-Mamba では代理の損失を外しても −0.03 dB。
- ヘッドの形（初期値＋小さな conv で残差、SEA-RAFT/RAFT の擬似正解）は VeloDepth が支持する。0 から始める残差は FlashDepth も採用。
- 動きの手がかりに頼りすぎると悪くなる危険がある（修論の KF の融合で MOSE 71.0 → 65.9）。
- より単純な代わりの案：state を寄せずに軌跡に沿って集めて戻す（Tracktention、TS-Mamba）、走査順を動きに合わせる（MGMVFI）、まず市販のフロー（DIS・SEA-RAFT）でそのまま寄せ、学習ベースのヘッドはその後にする。

## 不確かな点

- 会場を確認できなかったもの：TAPNext、Video Depth Anything、FlowFeat（2511.07696）、SAM2MOT（AAAI 2026 は検索結果のみ）。Gather-Scatter Mamba と VeloDepth は arXiv のみ。
- Gather-Scatter Mamba の Table 3 は HTML が崩れていて、列の読み取りは推定。VeloDepth の Table 6 は伝播のモジュール全体の有無で、寄せる処理だけの効果ではない。
- 要旨だけ確認したもの：SAMOFT（2605.09417）、StreamDAM（2608.03912）。SportMamba・TrackSSM は物体（box）単位の動き予測で、位置ごとの state ではない。
- 線形 attention・RWKV・xLSTM の state を動画で位置合わせする例は見つからなかった。
- 修論の MOSE の差（+0.4）が試行のばらつきの範囲かは不明。

## 主な出典

arxiv.org/abs/2503.19904, 2510.00862, 2508.10453, 2506.22762, 2512.10725, 2503.20824, 2504.07093, 2501.12375, 2412.14294, 2504.05579, 2504.04519, 2606.24449, 2610.02946, 2505.08581, 2608.22861, 2507.07603、https://www.diva-portal.org/smash/get/diva2:1988427/FULLTEXT01.pdf
