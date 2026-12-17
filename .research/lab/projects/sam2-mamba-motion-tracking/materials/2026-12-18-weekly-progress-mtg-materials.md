---
date: 2026-12-18
project: sam2-mamba-motion-tracking
type: meeting-materials
status: ready
target_meeting: 2026-12-18
previous_meeting: 2026-12-11
entries:
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-16-master-thesis-intro-draft.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-17-master-thesis-review-followup.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-12-method1-plus-method2-small-eval.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-14-method1-plus-method2-mechanism.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-16-pointer-plan-pre-measurements.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-17-pointer-mamba-implementation-pilot.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-17-pointer-last-visible-control.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-18-pointer-last-slot-training-complete.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-17-spatial-scan-2x2.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-12-12-reappearance-failure-types.md
notion_url: null
notion_export: null
tags: [meeting-materials, research]
---

# やったこと

## 修論の構成と12/21の中間発表

- 前回の宿題「はじめに・関連研究・データセットの分析を書く」を進め，12/17のレビューを受けて構成案を6章に整理した
    - 長い遮蔽は手法の動機とし，DanceTrackの遮蔽の長さは関連研究で短く触れる
    - 候補マスクの分析は実験の章に置き，候補を選ぶ手法1から，候補を作る前に介入する手法2へつなげる
    - Mambaの定式化は手法の章に移し，信頼度が下がらない問題と記憶の汚染は考察と今後の課題に置く
- 組版に使う本文には，独立した遮蔽分析の章がまだ残っている
- 12/21のスライドを作成中で，修論発表を想定した11分＋質疑2分で準備している
    - 手法1・手法2の挿入箇所を示し，DanceTrackの同条件の比較表で単独と併用の結果を示す案
- **→ 相談：修論題目は「時系列特徴表現を用いたSAM2ベースの複数物体追跡」で進めるか，手法2の確定後に題目を詰めるか**
- **→ 相談：12/21は結果がそろっている手法を中心に話すか，object pointer案も進行中の実験として短く紹介するか**
- 詳細は[修論の構成案](../papers/master-thesis/2026-12-16-master-thesis-outline.md)と[原稿レビュー](../papers/master-thesis/2026-12-17-thesis-draft-review-astra.md)

## 手法1と手法2は，併用しても手法2単独を超えなかった

- 前回の宿題「手法1と手法2を両方入れたパターンを試す」への答え
- DanceTrack val 25系列で，SAM2.1 small・物体スコア閾値0・穴埋めありにそろえ，各IDを正解の初出boxで初期化した
    - 手法1はSAMURAIの動き予測をカルマンフィルタからMambaに置き換え，手法2はマスク生成前の特徴に時系列Mambaとブロックごとの位置合わせを入れる

| 条件 | HOTA（全系列集計） | AssA（全系列集計） |
|---|---:|---:|
| SAM2 | 54.18 | 61.46 |
| SAMURAI | 55.58 | 64.01 |
| 手法1 | 56.03 | 65.34 |
| 手法2 | **58.03** | 65.63 |
| SAMURAI＋手法2 | 57.94 | **66.79** |
| 手法1＋手法2 | 56.87 | 63.68 |

- 両方入れた場合は手法2単独より系列平均HOTAが1.08点低く，手法1単独との差は95%区間が0をまたいだ
- 2つの手法は同じ種類の誤りを直していた
    - SAM2で外れていて手法1で直った枠のうち48.7%（SAMURAIで直った枠では55.5%）は，手法2でも直っていた
    - 2つの手法が無関係に直すなら21.0%なので，約2.3〜2.7倍重なっている
    - 手法2が先に直すと，動き予測で候補を選び直して直せる枠が残らないと見ている
    - ただし，追跡が連鎖して変わった枠も入るため，併用で手法2単独より下がった原因の特定には至っていない
- **→ 相談：修論では「2つの手法は同じ誤りを直すので足し算にならない」までを書き，Mambaとカルマンフィルタの差の仕組みは「特定できなかった」とする案でよいか**
- 同じsmallの条件では，SAM2で外れた対象・フレームの94%で3候補すべてが外れていた
    - 失敗が続く間の枠も含む集計で，取り違えが始まった瞬間の割合は別に扱う
- 詳細は[比較と追加分析のログ](../experiments/2026-12-11-method1-plus-method2-small-eval.md)

## object pointer に ID ごとの長期記憶を持たせる

- 前回の宿題「object pointer に Mamba を入れ，ID ごとの長期記憶にする案を試す」の進捗

### 昔の pointer をそのまま読ませた場合

- object pointerはマスクデコーダが出す物体ごとの特徴で，今回のSAM2の設定では初出のプロンプトに加え，通常フレームは直近15フレーム分を直接参照する
- MOSEで長く消えた後に戻れなかった111区間を対象に，隠れる前にSAM2が作ったpointerを再出現時に読ませた
- 3通りの見せ方で戻れたのは各2〜5件で，消えている間も何かを追い続けた区間はどの条件でも戻らなかった
    - 結果を見る前に「どの見せ方でも1割未満なら，pointerの経路は弱い」と決めており，その線に当たった
- それでも学習まで進めたのは，SAM2は昔のpointerを読むように学習されておらず，学習すれば読み方が変わる余地があるため
- 詳細は[消失中の挙動](../experiments/2026-12-16-pointer-noobj-mose-events.md)と[学習前の介入実験](../experiments/2026-12-16-pointer-oracle-upper-bound.md)

### Mamba の出力を戻す位置と本学習の途中経過

- SAM2.1 smallを固定し，物体の特徴と物体らしさを毎フレーム受け取るMambaだけを，MOSEの長い遮蔽と再出現を含む区間で学習する

![object pointerの読み出しへの3通りの入れ方](figures/2026-12-18-pointer-mamba/pointer-memory-paths.svg)

- 青はSAM2のpointer枠，緑はMambaの出力を加えた枠で，矢印は出力を戻す位置を示す
    - 上段は枠を追加し，中段は時刻ごとの出力を各pointerに足して保存し，下段は直前に対象が「いない」と判定されたときだけ読み出し時に足す
- 枠を追加する案が誤検出の基準で一度停止し，その後は3通りとも自動停止を外して監視を続けながら学習を再開した

| 入れ方 | MOSE監視用25動画のJ&F（%） | 12/18朝の状況 |
|---|---|---|
| 枠を1つ追加 | 78.91 → 72.28 → 76.52 | 学習中 |
| 全枠に残差を足す | 78.85 → 77.40 → 75.35 → 73.93 | 学習中（下がり続けている） |
| 直前1枠だけ補う | 78.85 → 79.05（途中）→ 78.55（最終） | 08:08に学習終了，DanceTrackを評価中 |

- 表の右端は各条件で記録がある時点の値で，更新数は条件間で異なる
- 枠を1つ追加する案（本線）は崩れ方が大きい
    - 停止時はMambaの出力がpointerの2〜3倍の大きさになっていた
    - 再開後も誤検出が基準（+47フレーム）を超えている（3,000更新で+238，3,500更新で+119）
- 全枠に残差を足す案は，監視用のJ&Fが学習とともに下がり続けている
- **→ 相談：本線の「枠を1つ追加」が戻らなかった場合，設定（学習率，Mambaの出力の大きさの制限など）を直してやり直すか，監視用のJ&Fが元のSAM2とほぼ同じ（−0.30ポイント）に保たれた「直前1枠だけ補う」案を本線に替えるか**
- 直前1枠を補う案では，誤検出が17回の測定のうち8回で基準を超え，終了時は元のSAM2より45フレーム多かった（基準は47フレーム）
- 学習なしの対照として，モデルが最後に「いる」と判定したpointerを1枠足すと，DanceTrackの全体HOTAは53.85から54.60になった
    - この比較は全系列をRTX A4000にそろえ，手法1・2の併用表とは別に元のSAM2を測り直した
    - 系列平均差は+0.51点で95%区間は0をまたぎ，同じIDに戻れた区間は48件から49件になった（全226件）
- 学習済みのDanceTrack評価は未確認で，長期履歴の寄与を調べるには，同じ重みで履歴を直近15フレームに制限する対照が要る
- 詳細は[実装・学習・評価ログ](../experiments/2026-12-17-pointer-mamba.md)

## 空間スキャンは，時間方向の Mamba に上積みが見えなかった

- 前回の宿題「空間方向の Mamba を入れる・入れないで比べる」への答え
- マスクデコーダ直前の特徴を，フレーム内で左上から行順に並べ，順方向と逆方向のMambaで処理した
    - 空間スキャンの状態はフレームごとにリセットし，時間方向のMambaはフレーム間で状態を持ち越す
- MOSE tuning 125動画で比較した

| 条件 | 空間スキャンなし | 空間スキャンあり |
|---|---:|---:|
| 時間方向の Mamba なし | 76.98 | 76.14 |
| 時間方向の Mamba あり | 77.71 | 77.56 |

- 表はJ&F（動画平均，%）で，時間方向のMambaへの追加効果は −0.15 ポイント（95%区間 −0.92〜+0.57）だった
- 今回の1 seedでは上積みを確認できず，修論ではアブレーションとして載せる案
- 詳細は[空間スキャンの比較ログ](../experiments/2026-12-16-spatial-scan-2x2.md)

## SAM2MOT で長く隠れた後に ID を失う型を分類した

- 前回の宿題「手法2をSAM2MOTに組み込み，最先端手法と比べる」の下調べで，手法2の組み込みと評価はまだ行っていない
- SAM2MOT再現（S4）の既存のDanceTrack val出力を事後解析した（GPUは不使用）
- 16フレーム以上隠れた後にIDを失った252件のうち，56%で元のトラックが別人やずれた位置に残っていた
    - 別の人の上 26%，元の人の上に重複 18%，その他にずれ 12%，消えた 44%
- その型だけを事後的に直した場合の全体HOTAの上限（S4との差）
    - 消えて，再出現位置と重なる型：+0.93（トラックを消さずに残して検出で拾い直す処理で直る見込み）
    - 消えて，再出現位置と重ならない型：+0.46（再出現時のIDの照合でしか直らない）
    - 上限はIDの入れ替えによる近似で，単一のrun
- 次は，SAM 3のトラッカーの処理（トラックを消さない，拾い直す，新規の確定を遅らせる，最近隠れた方を抑える）をSAM2MOTに移した基準を先に作り，その上で手法2を組み込む
- 詳細は[再出現の失敗分析](../experiments/2026-12-12-reappearance-failure-types.md)

# 次やること

- 12/21の中間発表に向けて，発表スライドを仕上げる
- 修論の本文を6章の構成案に合わせ，手法と実験の章を進める
- pointer案の学習後の成績と誤検出を確認し，手法2の構成と修論での扱いを決める
- SAM2MOTにSAM 3の処理を移した基準を作り，その上で手法2を組み込んで比較する
- 余裕があればsliding windowの窓幅を比較する
- 位置合わせヘッドの補助損失は今回見送る
