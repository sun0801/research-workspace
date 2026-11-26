---
date: 2026-11-27
project: sam2-mamba-motion-tracking
type: meeting-materials
status: ready
target_meeting: 2026-11-27
previous_meeting: 2026-11-20
entries:
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-16-alignment-correspondence-design.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-17-state-design-serial-vs-parallel.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-18-alignment-correspondence-stage0-results.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-19-clip-length-grad-probe.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-20-long-clip-result-and-claim-structure.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-20-mamba-state-prior-work-positioning.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-20-temporal-mamba-long-clip-state-usage-spec-review.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-21-dancetrack-occlusion-id-keep.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-21-old-pointer-identity-probe.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-21-old-pointer-identity-probe-review.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-23-view-poster-methods-layout.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-24-objscore-threshold.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-26-method2-dancetrack-prelim-eval.md
notion_url: null
notion_export: null
tags: [meeting-materials, research]
---

# やったこと

## 16フレームの学習の結果と、物体スコアの閾値の件

- 前回の宿題「16フレームの学習（続けて8フレーム）を回し、stateが使われるようになるかを見る」への答え

### 16フレームで学習すると、stateは使われるようになるか

- 16フレームと8フレームで、同じ設定・10 epoch 学習した。評価のときに、stateを持ち越す場合と毎フレーム0に戻す場合を比べ、その差を「stateの寄与」とした（MOSE tuning 125動画、J&F）

![](figures/2026-11-27-objscore-threshold/01-clip-length-state-contribution.png)

- 図の見方：横軸が stateの寄与（pp）。点が平均、横線が95%区間、破線が0。このときの評価は、後で分かった閾値 −1 のまま
- 分かったこと：16フレームにすると state への依存は増えたが、「持ち越すと良くなる」とは言えない
    - 寄与は 8フレーム −0.18pp → 16フレーム +0.95pp で、増えた分（+1.13pp、[+0.11, +2.35]）は0を含まない。ただし16フレームの区間の下限が −0.02 で、0をわずかにまたぐ
    - stateの残り方を決めるパラメータ（`A_log`）は、16フレームでもほぼ初期値のまま（相対変化 0.2〜0.5%）
    - 前回の方針どおり、学習区間は手法の設定として書き、アブレーションで示す。A-b（位置合わせなしの対応付け）と16フレームを組み合わせた学習はしない

### 物体スコアの閾値が −1 になっていた

- 評価の途中で、物体が見えているかの判定の閾値が、5/19 以降の MOSE の学習・評価で **−1** になっていたことが分かった（SAMURAI 対応のときに入れた値。公式の SAM2 は 0）
    - −1 だと、物体が消えたフレームでもマスクが残る。記憶を作る側は 0 のままで、基準が混ざっていた
- 16フレームのモデルと Mamba なし（F0）を、閾値 0 で評価し直した

![](figures/2026-11-27-objscore-threshold/02-threshold-levels.png)

- 図の見方：MOSE tuning 125動画の J&F の平均。灰色が Mamba なし、青が16フレームで学習し state を持ち越すモデル、オレンジが同じモデルで state を毎フレーム0に戻したもの。閾値 −1 では灰色とオレンジが 77.0 で重なっている
- 分かったこと：閾値を 0 にすると、Mamba なしと「毎フレーム0に戻す」は約1pp 良くなり、「持ち越す」だけが変わらない

### 閾値 0 では、Mamba の効果がほぼ0になる

![](figures/2026-11-27-objscore-threshold/03-threshold-diffs.png)

- 図の見方：同じ125動画を対にして比べた J&F の差。点が平均、横線が95%区間、破線が0。白抜きの灰色が閾値 −1、青が閾値 0
- 分かったこと：閾値 −1 で見えていた「Mamba を足すと良くなる」「state を持ち越すと良くなる」は、閾値 0 ではどちらもほぼ0になる
    - Mamba を足した効果：+0.94pp → +0.11pp。state を持ち越す効果：+0.95pp → −0.04pp
    - これまでの差は、閾値 −1 で他の条件が「物体の消えたフレーム」で損をしていた分とほぼ同じ大きさ。持ち越した state がその損を避けていた可能性がある（未確認）
- 今後の学習・評価は、事前に決めた基準に当てはめて閾値 0（公式と同じ）にする
- 詳細: [16フレームの実験ログ](../experiments/2026-11-20-long-clip-state-usage.md)、[閾値の実験ログ](../experiments/2026-11-24-objscore-threshold.md)

## 手法2を DanceTrack に当てた（予備評価）

- MOSE で学習した手法2（A-b、11/6 に報告した重み）を、DanceTrack val 25系列にそのまま当てた（DanceTrack では学習していない）。比べる相手は同じ SAM2（Hiera-small、MOSE で追加学習）で Mamba なし。どちらも SAM2 単体の追跡（カルマンフィルタ・手法1なし）
- 分かったこと：DanceTrack では手法2で追跡の指標が上がり、ID の入れ替わりが減った
    - HOTA 57.51 → 59.81（系列ごとの差の平均 +2.01、95%区間 [+0.18, +3.81]、25系列中17系列で上）
    - IDF1 66.48 → 68.65、IDSW 1501 → 1303。AssA の区間は0を含む
    - 1つの学習済み重み・1回の評価。系列ごとの差は −10.95 〜 +13.65 とばらつく
- 気になること
    - 手法2は1人あたり約 0.58 GB の state を GPU に持つ。人数の多い2系列（22・25人）は 16 GB の GPU に載らなかった
    - 閾値は、DanceTrack の評価でもコードの既定値（−1）のままだったとみられる（設定での上書きは見つからない。実行時の値は未確認）。両方の条件で同じ値
    - ポスターの表（Hiera-tiny・追加学習なし）とは条件が違い、直接比べられない。tiny で学習し直したものを今回っている（学習は今朝終わる見込み、DanceTrack の評価はこれから）
- 詳細: [実験ログ](../experiments/2026-11-25-method2-dancetrack-prelim-eval.md)
- **→ 相談：MOSE（J&F）では閾値を直すと Mamba の効果がほぼ0、DanceTrack（HOTA・IDSW）では差が出ている。Mamba の効果は主に DanceTrack の追跡の指標で示し、MOSE は「SAM2 を壊していない」確認に使う形でよいか。それとも MOSE で差が出る設計を続けるべきか**

## Mamba を入れる理由：SAM2 が使わない「途中の区間」の情報

- SAM2 が参照する記憶は「最初のフレーム＋直近6フレーム＋物体ごとのベクトル（object pointer）直近15フレーム」で、その間の区間の情報は使われない。ここを Mamba に要約して持たせる、を動機にしたい
- MOT でもこの区間で困っているかを、SAM2MOT 再現（DanceTrack val 25系列、HOTA 69.3）の出力で集計した（既存の出力の集計、GPU なし）
    - DanceTrack には遮蔽のラベルがないので、「別の人の枠に自分の面積の半分以上が重なっている」を隠れているとみなした
    - 隠れていた長さ別に、同じ ID のまま戻った割合：隠れていない 98.5%、7〜15フレーム 92.4%、16〜40フレーム 85.8%、41フレーム以上（2秒以上）69.6%
    - 隠れた後の ID の入れ替わりの **55% は、16フレーム以上隠れた後**（物体ごとのベクトルが残る15フレームを超えた区間）
    - SAM2MOT の改良（重なりを検出して記憶から外す CoI）は、短い重なりの入れ替わりは減らす（7〜15フレームで 14.8% → 6.3%）が、41フレーム以上の後はほとんど減らない
- 「途中の区間」の物体ごとのベクトルで、再び現れた人を周りの人から選べるかも、学習なしで試した。DanceTrack では「隠れている」の決め方が定まらず、判定は保留（暫定）
    - 決め方を3案作り、各100件を2つの AI に「本当に隠れているか」を判定させたが、どの案も採用の線（70%）に届かなかった（0〜12%）
    - 参考：MOT17 では、最初の1枚に途中の区間の特徴を足すと本人を選ぶ割合が +8.3 ポイント（[3.2, 11.5]）。DanceTrack の判定の代わりにはしない
- 気になること：手法2は state をマスごとに持ち、それを物体ごとに持つので、メモリが人数に比例する（上の 0.58 GB/人）。MOT で回すには、state の単位（マスごと／物体ごと）を見直す必要がある
- 詳細: [ID の集計](../experiments/2026-11-21-dancetrack-occlusion-id-keep.md)、[途中の区間の特徴の試験](../experiments/2026-11-21-old-pointer-identity-probe.md)、[動機の整理](../../../../secretary/notes/brainstorm/2026-11-20-mamba-temporal-claim-structure.md)
- **→ 相談：「SAM2 が使わない途中の区間の情報を Mamba で持つ」を動機にする方向でよいか。MOT に向けて、state を物体ごとに持つ形（マスごとではなく）も検討してよいか**

## マスごとに state を持つ Mamba の先行研究と、本研究の位置づけ

- 前々回（11/13）の宿題「Mamba の入れ方（シリアル／並列）を検討し、Vision Mamba 系の先行研究を調べる」への答え
- 今の場所（デコーダの入口）は、今のまま、マスごとに state を持つ形（並列）にする
    - シリアル（画面を1列に読む）にすると、学習済みの重みでは state が約11ステップで半分になり、64×64 の1フレーム（4,096マス）先に残るのは最大2%。前のフレームの情報がほぼ届かない

![](figures/2026-11-20-state-transport-positioning/00-state-transport-positioning.png)

- 図の見方：濃い青が物体で、t−1 → t で右へ1マス動く。オレンジは Mamba の state、紫は RNN の hidden state、線はそのマスの記憶が次のフレームでどこへ行くか。黒の両矢印は空間方向に混ぜる部品（attention）。4×4 に簡略化した説明用の図
- 読み取ってほしいこと：マスごとに state を持つ Mamba（左：AUSM など）は記憶を位置に貼り付けたままで、記憶を動きに合わせて運ぶのは RNN（中：BasicVSR など）。Mamba の state を運ぶ例（右）は見つからなかった（検索は数回で、「ない」とは断定できない）
- 詳細: [検討メモ](../../../../secretary/notes/brainstorm/2026-11-17-state-design-serial-vs-parallel.md)
- **→ 相談（時間があれば）：手法2の新しさを「Mamba の state を動きに合わせて運ぶ」とし、比べる相手を RNN で記憶を運ぶ手法（BasicVSR など）に置く、でよいか（修論の関連研究）**

## 位置合わせ付きの対応付け：平行移動の基準案は関門で落ちた

- 11/13 の方針で作った基準案（9×9 のブロックごとに平行移動を1つ選ぶ、学習なし）を、事前に決めた関門5つで判定した（MOSE）
    - 遅い動きで「動かさない」を下回れない（RAFT とのずれ 0.61マス 対 0.32マス）、マスク全体の IoU で A-b に負ける（0.666 対 0.737）の2つで落ちた → 基準案のまま Mamba の学習はしない
- 学習済みの A-b の重みのまま、推論のときだけ対応付けを差し替えた（tuning 125動画、J&F。閾値 −1 のときの評価）

![](figures/2026-11-20-weekly-recap/02-correspondence-swap.png)

- 図の見方：横軸は J&F の「動かさない場合」との差（pp）。点が平均、横線が95%区間、破線が0
- 読み取ってほしいこと：どの対応付けも横線が0をまたぎ、「動かさない」と区別できない。RAFT・DIS のような良い flow に替えても上がらない（並びを良くしても、学習済みの Mamba にはそのままは効かない）
- 次は前回の方針どおり、学習ベースの動きの対応ヘッド（物体の中のパッチ同士を対応づける）に進む。spec を改訂中（未承認）
- A-a（optical flow と SAM2 の信頼度で切り替える）は、本線を学習ベースの対応に置くので当面やらない
- 詳細: [実験ログ](../experiments/2026-11-18-alignment-correspondence-stage0-method.md)

## ViEW のポスター

- 前回の宿題「2手法を1つの図にまとめ、手法2は未実験と書く。11/24 朝に先生と相談する」への答え
- 中段を1つの枠「提案手法」にまとめ、上段と同じ並びの SAM2 の図に、Mamba を入れる場所を2か所（外側＝手法1、内側＝手法2）足した。手法2は未実験と2か所で書いた
- 11/24 朝のフィードバックを反映した：課題1を「複雑な動きを予測しにくい（SAMURAI）」に、課題2の写真を模式図に、中段は SAM2 の部品をグレーにして提案の Mamba だけ色付き（手法1 青・手法2 橙）に、表の SAM2 の値を8ページ版原稿の値（HOTA 51.27）に直した
- 手法2の数字は、ポスターの表と同じ Hiera-tiny で学習し直した結果を待っている（上の DanceTrack の予備評価は small なので並べられない）
- 詳細: [プレビュー PDF](../papers/2026-view-poster/ViEW2026_油谷ポスター_プレビュー.pdf)

# 次やること

- 手法2（Hiera-tiny）の DanceTrack の評価（学習は今朝終わる見込み）。ポスターの表と同じ条件で、tiny の SAM2 と比べる
- 学習ベースの動きの対応ヘッド：spec を改訂して承認をもらい、実装する（8フレームの学習）
- 閾値を 0 にして、本線の比較（Mamba なし・A-b）を評価し直す
- 途中の区間の特徴の試験：自分で60枚を判定してから、続けるかを決める
