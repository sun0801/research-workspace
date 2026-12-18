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
notion_url: https://app.notion.com/p/43a8c1b45b60810185eaee737f9e1bc7
notion_export: null
tags: [meeting-materials, research]
---

# やったこと

## 手法1と手法2の併用

- 前提：前回の宿題「手法1と手法2を両方入れたパターンを試す」への答え
- 前提：DanceTrack val 25系列で，SAM2.1 small・物体スコアの閾値 0・穴埋めありにそろえ，各 ID を GT の初出の box で初期化した
    - 手法1は SAMURAI の動き予測をカルマンフィルタから Mamba に置き換え，手法2はマスク生成前の特徴に時系列の Mamba とブロックごとの位置合わせを入れる
    - どの系列も，6通りを同じ GPU で回した

| 条件 | HOTA（全系列集計） | AssA（全系列集計） |
|---|---|---|
| SAM2 | 54.18 | 61.46 |
| SAMURAI | 55.58 | 64.01 |
| 手法1 | 56.03 | 65.34 |
| 手法2 | **58.03** | 65.63 |
| SAMURAI＋手法2 | 57.94 | **66.79** |
| 手法1＋手法2 | 56.87 | 63.68 |

- 分かったこと：両方入れても，手法2だけより上がらなかった
    - 手法1＋手法2 は手法2だけより系列平均の HOTA が 1.08点低く，手法1だけとの差は 95%区間が0をまたいだ
- 分かったこと：2つの手法は同じ種類の誤りを直していた
    - SAM2 で外れていて手法1で直った枠のうち 48.7%（SAMURAI で直った枠では 55.5%）は，手法2でも直っていた
    - 2つの手法が無関係に直すなら 21.0% なので，約2.3〜2.7倍重なっている
    - 手法2が先に直すと，動き予測で候補を選び直して直せる枠が残らないと見ている
- 分かったこと：同じ small の条件では，SAM2 で外れた対象・フレームの 94% で3候補すべてが外れていた
    - 失敗が続く間の枠も含む集計で，取り違えが始まった瞬間の割合は別に扱う
- 気になること
    - 追跡が連鎖して変わった枠も入るため，併用で手法2だけより下がった原因の特定には至っていない
- 詳細: [比較と追加分析のログ](../experiments/2026-12-11-method1-plus-method2-small-eval.md)
- **→ 相談：修論では「2つの手法は同じ誤りを直すので足し算にならない」までを書き，Mamba とカルマンフィルタの差の仕組みは「特定できなかった」とする案でよいか**

## 空間方向の Mamba（ラスタスキャン）

- 前提：前回の宿題「空間方向の Mamba を入れる・入れないで比べる」への答え
- 前提：マスクデコーダ直前の特徴を，フレーム内で左上から行順に並べ，順方向と逆方向の Mamba で処理した（空間スキャン）
    - 空間スキャンの状態はフレームごとにリセットし，時間方向の Mamba はフレーム間で状態を持ち越す
    - MOSE tuning 125動画で比べた

| J&F（動画平均，%） | 空間スキャンなし | 空間スキャンあり |
|---|---|---|
| 時間方向の Mamba なし | 76.98 | 76.14 |
| 時間方向の Mamba あり | 77.71 | 77.56 |

- 分かったこと：時間方向の Mamba に空間スキャンを足した効果は −0.15ポイント（95%区間 −0.92〜+0.57）で，上積みは見えなかった
- 気になること
    - 1 seed の結果で，修論ではアブレーションとして載せる案
- 詳細: [空間スキャンの比較ログ](../experiments/2026-12-16-spatial-scan-2x2.md)

## object pointer への Mamba の導入

- 前提：前回の宿題「object pointer に Mamba を入れ，ID ごとの長期記憶にする案を試す」の進捗
- 前提：object pointer はマスクデコーダが出す物体ごとの特徴で，今回の SAM2 の設定では初出のプロンプトに加え，通常フレームは直近15フレーム分を直接参照する

![SAM2 の処理ループと object pointer の記憶・参照](figures/2026-12-18-pointer-mamba/SAM2_01_overview.svg)

- 図の見方：青の線が object pointer の経路
    - マスクデコーダの中で，選ばれたマスク候補の mask トークンを MLP（obj_ptr_proj）に通して，256次元の pointer を作る
    - 物体スコアが0以下（「いない」）のフレームでは，pointer を学習済みの定数 no_obj_ptr に置き換えてから memory bank に保存する
    - 次のフレームでは，各 pointer を64次元×4トークンに分け，マスクの記憶の後ろにつなげて，memory attention の key / value として読む
    - 16フレーム以上「いない」と判定し続けると，読める枠が初出のプロンプトと no_obj_ptr の定数だけになる
    - 紫の①②③は，Mamba の出力を入れる位置（下の「入れ方と本学習の途中経過」の3通り）

### 学習前の確認

- 前提：MOSE で長く消えた後に戻れなかった111区間を対象に，隠れる前に SAM2 が作った pointer を再出現時に読ませた
    - 結果を見る前に「どの見せ方でも1割未満なら，pointer の経路は弱い」と決めていた
- 分かったこと：3通りの見せ方で戻れたのは各2〜5件で，事前に決めた線に当たった
    - 消えている間も何かを追い続けた区間は，どの条件でも戻らなかった
- それでも学習まで進めたのは，SAM2 は昔の pointer を読むように学習されておらず，学習すれば読み方が変わる余地があるため
- 詳細: [消失中の挙動](../experiments/2026-12-16-pointer-noobj-mose-events.md)，[学習前の介入実験](../experiments/2026-12-16-pointer-oracle-upper-bound.md)

### 入れ方と本学習の途中経過

- 前提：SAM2.1 small を固定し，物体の特徴と物体らしさを毎フレーム受け取る Mamba だけを，MOSE の長い遮蔽と再出現を含む区間で学習する

![object pointerの読み出しへの3通りの入れ方](figures/2026-12-18-pointer-mamba/pointer-memory-paths.svg)

- 図の見方：青は SAM2 の pointer 枠，緑は Mamba の出力を加えた枠で，矢印は出力を戻す位置を示す
    - 上段は枠を追加し，中段は時刻ごとの出力を各 pointer に足して保存し，下段は直前に対象が「いない」と判定されたときだけ読み出し時に足す
- 前提：枠を追加する案が誤検出の基準で一度停止し，その後は3通りとも自動停止を外して，監視を続けながら学習を再開した

| 入れ方 | MOSE 監視用25動画の J&F（%） | 12/18 朝の状況 |
|---|---|---|
| 枠を1つ追加 | 78.91 → 72.28 → 76.52 | 学習中 |
| 全枠に残差を足す | 78.85 → 77.40 → 75.35 → 73.93 | 学習中（下がり続けている） |
| 直前1枠だけ補う | 78.85 → 79.05（途中）→ 78.55（最終） | 08:08 に学習終了，DanceTrack を評価中 |

- 表の右端は各条件で記録がある時点の値で，更新数は条件間で異なる
- 分かったこと：枠を1つ追加する案（本線）は崩れ方が大きい
    - 停止時は Mamba の出力が pointer の2〜3倍の大きさになっていた
    - 再開後も誤検出が基準（+47フレーム）を超えている（3,000更新で +238，3,500更新で +119）
- 分かったこと：全枠に残差を足す案は，監視用の J&F が学習とともに下がり続けている
- 分かったこと：直前1枠を補う案では，誤検出が17回の測定のうち8回で基準を超え，終了時は元の SAM2 より45フレーム多かった（基準は47フレーム）
- 分かったこと：学習なしの対照として，モデルが最後に「いる」と判定した pointer を1枠足すと，DanceTrack の全体の HOTA は 53.85 から 54.60 になった
    - この比較は全系列を RTX A4000 にそろえ，手法1・2の併用の表とは別に元の SAM2 を測り直した
    - 系列平均の差は +0.51点で 95%区間は0をまたぎ，同じ ID に戻れた区間は48件から49件になった（全226件）
- 気になること
    - 学習済みの DanceTrack 評価は未確認
    - 長期の履歴の寄与を調べるには，同じ重みで履歴を直近15フレームに制限する対照が要る
- 詳細: [実装・学習・評価ログ](../experiments/2026-12-17-pointer-mamba.md)
- **→ 相談：本線の「枠を1つ追加」が戻らなかった場合，設定（学習率，Mamba の出力の大きさの制限など）を直してやり直すか，監視用の J&F が元の SAM2 とほぼ同じ（−0.30ポイント）に保たれた「直前1枠だけ補う」案を本線に替えるか**

## 修論と中間発表

- 前提：前回の宿題「はじめに・関連研究・データセットの分析を書く」を進め，12/17 のレビューを受けて構成案を6章に整理した
- 分かったこと：分析と論点の置き場所を，次のように決めた
    - 長い遮蔽は手法の動機とし，DanceTrack の遮蔽の長さは関連研究で短く触れる
    - 候補マスクの分析は実験の章に置き，候補を選ぶ手法1から，候補を作る前に介入する手法2へつなげる
    - Mamba の定式化は手法の章に移し，信頼度が下がらない問題と記憶の汚染は考察と今後の課題に置く
- 12/18 朝の確認時点では，組版用の本文に独立した遮蔽分析の章が残っていた
- 12/21 のスライドを作成中で，修論発表を想定した 11分＋質疑2分で準備している
    - 手法1・手法2の挿入箇所を示し，DanceTrack の同条件の比較表で単独と併用の結果を示す案
- 詳細: [修論の構成案](../papers/master-thesis/2026-12-16-master-thesis-outline.md)，[原稿レビュー](../papers/master-thesis/2026-12-17-thesis-draft-review-astra.md)
- **→ 相談：修論題目は「時系列特徴表現を用いたSAM2ベースの複数物体追跡」で進めるか，手法2の確定後に題目を詰めるか**
- **→ 相談：12/21 は結果がそろっている手法を中心に話すか，object pointer 案も進行中の実験として短く紹介するか**

# 次やること

- 12/21 の中間発表に向けて，発表スライドを仕上げる
- 修論の6章構成に沿って，手法と実験の章を進める
- pointer 案の学習後の成績と誤検出を確認し，手法2の構成と修論での扱いを決める
- SAM2MOT に SAM 3 の処理を移した基準を作り，その上で手法2を組み込んで比べる
- 余裕があれば sliding window の窓の大きさを比べる
- 位置合わせのヘッドへの損失の追加は，pointer 案と空間スキャンを優先して保留し，手が空いたら1本だけ試す
