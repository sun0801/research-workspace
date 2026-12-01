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
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-24-objscore-threshold.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-26-method2-dancetrack-prelim-eval.md
  - .research/lab/projects/sam2-mamba-motion-tracking/materials/entries/2026-11-27-method2-tiny-retrain.md
notion_url: https://app.notion.com/p/4258c1b45b60819fb301f1ce4d9bb78f
notion_export: null
tags: [meeting-materials, research]
---

# やったこと

## 16フレームの学習の結果と，物体スコアの閾値の件

- 前回の宿題「16フレームの学習（続けて8フレーム）を回し，stateが使われるようになるかを見る」への答え

### 16フレームで学習すると，stateは使われるようになるか

- 16フレームと8フレームで，同じ設定・10 epoch 学習した．評価のときに，stateを持ち越す場合と毎フレーム0に戻す場合を比べ，その差を「stateの寄与」とした（MOSE tuning 125動画，J&F）

![](figures/2026-11-27-objscore-threshold/01-clip-length-state-contribution.png)

- 図の見方：横軸が stateの寄与（pp）．点が平均，横線が95%区間，破線が0．このときの評価は，後で分かった閾値 −1 のまま
- 分かったこと：16フレームにすると state への依存は増えたが，「持ち越すと良くなる」とは言えない
    - 寄与は 8フレーム −0.18pp → 16フレーム +0.95pp で，増えた分（+1.13pp，[+0.11, +2.35]）は0を含まない．ただし16フレームの区間の下限が −0.02 で，0をわずかにまたぐ
    - stateの残り方（記憶がどのくらいの速さで薄れるか）を決めるパラメータ（`A_log`）は，16フレームでも学習中ほとんど動かなかった（epoch 2→10 の相対変化 0.2〜0.5%．8フレームでは 0.1〜0.5%）
        - 16フレームにしたのは，学習なしの計測（11/19）で，区間を延ばすと `A_log` を動かす勾配がほかのパラメータより強くなる（8→16フレームで4倍）と分かったため．勾配は強くなったが，実際の学習では動かず，記憶の長さは変わらなかった
    - 前回の方針どおり，学習区間は手法の設定として書き，アブレーションで示す．A-b（位置合わせなしの対応付け）と16フレームを組み合わせた学習はしない

### 物体スコアの閾値が −1 になっていた

- 評価の途中で，物体が見えているかの判定の閾値が，5/19 以降の MOSE の学習・評価で **−1** になっていたことが分かった（SAMURAI 対応のときに入れた値．公式の SAM2 は 0）
    - −1 だと，物体が消えたフレームでもマスクが残る．記憶を作る側は 0 のままで，基準が混ざっていた
    - コードの場所（SAM2 repo `2025_03_aburatani_sam2`，`dev` の `26268cd`）
        - 閾値の既定値：`sam2/modeling/sam2_base.py` 110行目 `min_obj_score_logits: float = -1`（4/22 の `e5e4306` で追加）．MOSE の学習・評価の設定では上書きしていない
        - マスクを空にするかの判定：同 499行目 `is_obj_appearing = object_score_logits > self.min_obj_score_logits`（`_forward_sam_heads` の中．5/19 の `84d1c98` で `> 0` から変更）．ここで空にしなかったマスクが，出力にも記憶にもそのまま使われる
        - 記憶の側（0 のまま）：同 1126行目（`_encode_new_memory` で「物体なし」の印を付ける判定），`sam2/sam2_video_predictor.py` 1139・1239行目
    - SAMURAI の公式コードも同じく既定値 −1・記憶の側は 0．論文には −1 の記載も理由もない（論文が書いているのは，元の SAM2 は物体スコア 0 を境にする，ということだけ）
- 16フレームのモデルと Mamba なし（F0）を，閾値 0 で評価し直した

![](figures/2026-11-27-objscore-threshold/02-threshold-levels.png)

- 図の見方：MOSE tuning 125動画の J&F の平均．灰色が Mamba なし，青が16フレームで学習し state を持ち越すモデル，オレンジが同じモデルで state を毎フレーム0に戻したもの．閾値 −1 では灰色とオレンジが 77.0 で重なっている
- 分かったこと：閾値を 0 にすると，Mamba なしと「毎フレーム0に戻す」は約1pp 良くなり，「持ち越す」だけが変わらない

### 閾値 0 では，Mamba の効果がほぼ0になる

![](figures/2026-11-27-objscore-threshold/03-threshold-diffs.png)

- 図の見方：同じ125動画を対にして比べた J&F の差．点が平均，横線が95%区間，破線が0．白抜きの灰色が閾値 −1，青が閾値 0
- 分かったこと：閾値 −1 で見えていた「Mamba を足すと良くなる」「state を持ち越すと良くなる」は，閾値 0 ではどちらもほぼ0になる
    - Mamba を足した効果：+0.94pp → +0.11pp．state を持ち越す効果：+0.95pp → −0.04pp
    - 持ち越すモデルも，閾値 0 で物体のないフレームの誤りが直る分（+0.56pp，Mamba なしの半分弱）はあったが，その後の追跡が分かれたことによる下がり（−0.55pp）と打ち消し合い，合計で変わらなかった
- 今後の学習・評価は，事前に決めた基準に当てはめて閾値 0（公式と同じ）にする
- 詳細: [16フレームの実験ログ](../experiments/2026-11-20-long-clip-state-usage.md)，[閾値の実験ログ](../experiments/2026-11-24-objscore-threshold.md)

## 手法2を DanceTrack に当てた（予備評価）

- MOSE で学習した手法2（A-b）を，DanceTrack val 25系列にそのまま当てた（DanceTrack では学習していない）．比べる相手は，それぞれ同じ SAM2 で Mamba なし．どちらも SAM2 単体の追跡（カルマンフィルタ・手法1なし）．物体スコアの閾値は，すべてこれまでと同じ −1
- SAM2 は2通りで試した
    - small：Hiera-small を MOSE で追加学習した SAM2（11/6 に報告した手法2の重み）
    - tiny：公式の Hiera-tiny をそのまま固定し，Mamba だけを同じ設定で学習し直した（ポスターの表と同じ SAM2．今朝評価が終わった）

![](figures/2026-11-27-method2-dancetrack/02-per-seq-hota-diff-small-tiny.png)

- 図の見方：棒が系列ごとの HOTA の差（手法2 − Mamba なし）で，差の小さい順に並べた．青が手法2で上がった系列，オレンジが下がった系列．破線が25系列の平均，薄い青の帯がその95%区間．左が small，右が tiny
- 分かったこと：small では手法2で追跡の指標が上がったが，tiny では上がらなかった

| SAM2 | 条件 | HOTA | DetA | AssA | IDF1 | IDSW（少ないほど良い） |
|---|---|---|---|---|---|---|
| small | Mamba なし | 57.51 | 51.08 | 65.01 | 66.48 | 1501 |
| small | 手法2 | **59.81** | **53.22** | **67.46** | **68.65** | **1303** |
| tiny | Mamba なし | 53.51 | 48.09 | 59.92 | 61.15 | 1580 |
| tiny | 手法2 | 53.26 | 47.63 | 59.85 | 60.98 | 1510 |

- 系列ごとの HOTA の差の平均：small +2.01 [+0.18, +3.81]（17系列で上），tiny −0.28 [−2.44, +1.81]（13系列で上）
    - small では DetA・IDF1・IDSW の区間も0を含まず，AssA だけ0を含む．tiny はどの指標も区間が0を含む
    - どちらも1つの学習済み重み・1回の評価での結果．系列ごとのばらつきは大きい（HOTA で small −10.95 〜 +13.65，tiny −9.99 〜 +8.15）
- 気になること
    - small と tiny では，SAM2 の大きさと MOSE での追加学習の有無が両方違うので，どちらが効いているかは分けられない
    - MOSE の上では，tiny でも学習で J&F が上がっていた（学習前 0.700 → 0.714．small は 0.781 → 0.782）．MOSE での伸びが DanceTrack に移らなかった理由は未確認
    - MOSE では，閾値を 0 に直すと Mamba の効果がほぼ0になった．DanceTrack の差も閾値 −1 での値で，閾値 0 で残るかは未確認
    - 手法2は1人あたり約 0.58 GB の state を GPU に持つ．人数の多い2系列（22・25人）は 16 GB の GPU に載らなかった
- 詳細: [small の実験ログ](../experiments/2026-11-25-method2-dancetrack-prelim-eval.md)，[tiny の実験ログ](../experiments/2026-11-26-method2-tiny-retrain.md)
- **→ 相談：Mamba の効果は主に DanceTrack（MOT）の追跡の指標で示し，MOSE は「SAM2 を壊していない」確認に使う形でよいか．それとも MOSE で差が出る設計を続けるべきか（DanceTrack の差は small でだけ出ていて，tiny では出ていない．どちらも閾値 −1 での値で，閾値 0 での確認はこれから）**

## Mamba を入れる理由：SAM2 が使わない「途中の区間」の情報

- SAM2 が参照する記憶は「最初のフレーム＋直近6フレーム＋物体ごとのベクトル（object pointer）直近15フレーム」で，その間の区間の情報は使われない．ここを Mamba に要約して持たせる，を動機にしたい
- MOT でもこの区間で困っているかを，SAM2MOT 再現（DanceTrack val 25系列，HOTA 69.3）の既存の出力で集計した（GPU なし）
    - DanceTrack には遮蔽のラベルがないので，「別の人の枠に自分の面積の半分以上が重なっている」を隠れているとみなした
    - 隠れる前と再び見えた後で，同じ人に付いていた予測の ID を比べた

![](figures/2026-11-27-mot-occlusion-id/01-occlusion-id-switch.png)

- 図の見方：横軸は隠れていた長さ，縦軸は再び見えたときに別の ID に付いていた割合．縦線は95%区間（系列単位の bootstrap）．破線は，物体ごとのベクトルが残る15フレームの位置
- 分かったこと：長く隠れるほど ID を取り違え，15フレームを超えると大きく増える
    - 別の ID に付いた割合：隠れていない 1.1% → 7〜15フレーム 5.8% → 16〜40フレーム 10.7% → 41フレーム以上（2秒以上）23.9%
    - 隠れた後の ID の入れ替わりの **55% は，16フレーム以上隠れた後**に起きている
    - SAM2 そのもの（正解の box から開始）でも，41フレーム以上隠れた後に同じ ID に戻るのは 52%（隠れていない場合 87%）．残りは別の ID に付く（20%）か，見失ったまま（28%）
    - SAM2MOT の改良（重なりを検出して記憶から外す CoI）は，短い重なりの入れ替わりは減らす（7〜15フレームで 14.8% → 6.3%）が，41フレーム以上の後はほとんど減らない（25.7% → 23.6%）
- 途中の区間の物体ごとのベクトルで，再び現れた人を周りの人から選べるかも学習なしで試したが，DanceTrack では「隠れている」場面をうまく定義できず，判定は保留（暫定．自分での確認がまだ）
- 気になること
    - 「隠れている」の決め方は代用で，確かめていない．上の試験で，DanceTrack では「隠れている」の決め方自体が定まらなかったので，この集計も同じ弱点を持つ
    - SAM2MOT 再現のコードも SAMURAI のコードがもとで，物体スコアの閾値は −1（`sam2/sam2/modeling/sam2_base.py` 398行目）
    - 手法2は state をマスごとに持ち，それを物体ごとに持つので，メモリが人数に比例する（1人あたり 0.58 GB）．MOT で回すには，state の単位（マスごと／物体ごと）を見直す必要がある
- 詳細: [ID の集計](../experiments/2026-11-21-dancetrack-occlusion-id-keep.md)，[途中の区間の特徴の試験](../experiments/2026-11-21-old-pointer-identity-probe.md)，[動機の整理](../../../../secretary/notes/brainstorm/2026-11-20-mamba-temporal-claim-structure.md)
- **→ 相談：「SAM2 が使わない途中の区間の情報を Mamba で持つ」を動機にする方向でよいか．MOT に向けて，state を物体ごとに持つ形（マスごとではなく）も検討してよいか**

## マスごとに state を持つ Mamba の先行研究と，本研究の位置づけ

- 前々回（11/13）の宿題「Mamba の入れ方（シリアル／並列）を検討し，Vision Mamba 系の先行研究を調べる」への答え

### シリアルか並列か

- 前提：今の手法2（V3）は，特徴マップのマスごとに state を持ち，次のフレームの同じマスへ持ち越す（並列）．Vision Mamba の主流は，画面のマスを1列に並べ，1本の系列として読む（シリアル）

![](figures/2026-11-13-a-b-candidates/00-per-cell-vs-one-sequence.png)

- 図の見方：水色が特徴のマス，オレンジが Mamba の state，青の矢印がシリアルで読む順．4×4 に簡略化した説明用の図（実際は 64×64）．左が並列（マスごとに state があり，次のフレームの同じマスへ持ち越す），右がシリアル（全マスを順に読み，1つの state を次のフレームへ渡す）
- 分かったこと：今の場所（デコーダの入口）は，並列のままにする
    - 位置合わせ（state を物体の動きに合わせて運ぶ）をするには，state がマスに結び付いている必要がある．シリアルでは state が画面全体で1つなので，運ぶ先がない
    - 今の重みのまま見積もると，シリアルでは前のフレームの情報が次のフレームの同じマスまで届かない（state が半分になるまで約11ステップで，1フレーム＝4,096マス先に残るのは最大2%）．ただし，シリアルで学習し直した値ではない

### 先行研究との位置づけ

- 前提：マスごとに state を持つ Mamba と，位置ごとの記憶を動きに合わせて運ぶ手法を，論文と公式コードで確かめた

![](figures/2026-11-20-state-transport-positioning/00-state-transport-positioning.png)

- 図の見方：濃い青が物体で，t−1 → t で右へ1マス動く．オレンジは Mamba の state，紫は RNN の hidden state，線はそのマスの記憶が次のフレームでどこへ行くか．黒の両矢印は空間方向に混ぜる部品（attention）．4×4 に簡略化した説明用の図
- 分かったこと：マスごとに state を持つ Mamba（左：AUSM など）は，記憶を位置に貼り付けたままにしている．記憶を動きに合わせて運ぶのは RNN（中：BasicVSR など）．Mamba の state を運ぶ例（右）は見つからなかった（検索は数回で，「ない」とは断定できない）
- 気になること
    - 新しさを「state を運ぶ」に置くと，比べる相手は RNN で記憶を運ぶ手法になる．RNN との違い（長い記憶，選択的な更新）を示す必要がある
    - 検討した場所はデコーダの周りだけで，画像エンコーダの中やメモリの側などは見ていない
- 詳細: [検討メモ](../../../../secretary/notes/brainstorm/2026-11-17-state-design-serial-vs-parallel.md)
- **→ 相談（時間があれば）：手法2の新しさを「Mamba の state を動きに合わせて運ぶ」とし，比べる相手を RNN で記憶を運ぶ手法（BasicVSR など）に置く，でよいか（修論の関連研究）**

## 位置合わせ付きの対応付け：基準案の判定と，学習ベースの対応ヘッドの作り方

- 前提：今の A-b は，前のフレームの窓（±7マス）の中の見た目の類似度から重み W を作り，W に沿って state を運ぶ．位置合わせ付きの対応付けも，W を作る部分だけを差し替える（運び方と Mamba は変えない）

### 基準案（学習なし）は関門で落ちた

- 前提：11/13 の方針で，学習なしの基準案（9×9 のブロックごとに平行移動を1つ選ぶ）を作り，事前に決めた関門5つで判定した（MOSE）
- 分かったこと：関門のうち2つで落ちたので，基準案のまま Mamba の学習はしない
    - 遅い動きで「動かさない」を下回れない（RAFT とのずれ 0.61マス 対 0.32マス）
    - マスク全体の IoU で A-b に負ける（0.666 対 0.737）
- 学習済みの A-b の重みのまま，推論のときだけ対応付けを RAFT などに差し替えても J&F は上がらなかった．ただし Mamba は A-b の対応付けで学習しているので，学習し直さないと意味のある比較にならない

### 学習ベースの対応ヘッドの作り方（spec 改訂中．未承認）

- 前回の方針「物体の中のパッチの位置同士を対応づけるヘッドを作って学習する．見た目ベースの対応も」を，次のように具体化した
- 前提：基準案の移動を出発点に，小さなネットワークで1マス未満の直しを足す（移動 ＝ 基準案の移動 ＋ 直し）．W を作る部分だけを差し替え，運び方と Mamba は今と同じ

![](figures/2026-11-27-learned-correspondence/01a-learned-head-structure.png)

- 図の見方：箱が部品，矢印がデータの流れ．灰色が固定・学習なしの部品，オレンジが新しく学習する部品．図の箱の順に説明する
    - 上の段（今の A-b と基準案のまま）：画像の特徴から窓 ±7マスの類似度の表を作り，基準案の移動 $u_0$（9×9 ブロックの平行移動）を出す
    - ヘッドへの入力：$u_0$ の周り ±2マス（5×5）の類似度，今のフレームの見た目の特徴（256 ch を 32 ch に落とす），$u_0$，類似度の1位と2位の差（移動が決まりにくいマスを見分ける）
    - 3×3 畳み込み ×4：64×64 の上で動く小さなネットワーク（約12万パラメータ）．ここだけを学習する
    - 出力：直し Δu（±1マスまで）と信頼度 c．c は記録して分析に使うだけで，W には使わない．Δu の最後の層は0から始めるので，学習前は基準案と同じ
    - 下の段：u ＝ $u_0$ ＋ Δu から W を作り，今と同じく W に沿って state を運ぶ．推論のときはマスクを使わず，画面全体で1つの W を作る

![](figures/2026-11-27-learned-correspondence/01b-learned-head-cell.png)

- 図の見方：1つのマス p について，前のフレームのどこから state を引くかを描いた説明用の例（移動の値は例）．黒の破線の枠がマス p の位置，灰色の破線が基準案の移動 $u_0$，オレンジが学習で足す直し Δu，青がその和の移動 u
- 分かってほしいこと：基準案はブロック単位で同じ移動を選ぶが，ヘッドがマスごとに1マス未満の直しを足す．移動先は小数の位置になるので，周りの4マス（青い枠）から距離に応じた重みで引く．これが W になる
- 学習：Mamba とは分けて先に学習し，固定してから Mamba を学習する
    - 教師：合成した変形（平行移動・回転と拡大縮小・ゆがみ）の真の移動と，実際の動画では RAFT と DIS の結果が一致したマスの移動
    - 損失：移動の誤差と，前のフレームの正解マスクを W で運んだときの今のフレームとの重なり．どちらも物体のマスで計算する（「物体の中の対応」は損失で扱う）
    - データ：MOSE の学習用の動画（判定に使う動画を除く 821本），5,000更新
- 判定：基準案と比べて，運んだマスクの重なりが下がらない，flow が食い違うマスで上がる，隣と1マス以上ずれる辺が増えない．作り直しは2回まで．通ったら Mamba を学習して追跡で評価する
- 気になること
    - 重なった物体が違う向きに動く所は，画面全体で1つの W では表せない
    - 判定に使う合成の変形は，学習と同じ種類（値だけ変えたもの）で，学習で見ていない種類の変形での評価にはならない
    - 先頭のトピックのとおり，今の Mamba は state をほとんど使っていない．対応付けを良くしても，Mamba が state を使わなければ追跡の性能には効かない
- 次は前回の方針どおり，このヘッドを実装する．A-a（optical flow と SAM2 の信頼度で切り替える）は，本線を学習ベースの対応に置くので当面やらない
- 詳細: [実験ログ](../experiments/2026-11-18-alignment-correspondence-stage0-method.md)，[spec](../specs/2026-11-17-alignment-correspondence-adapter-spec.md)（段階2）

# 次やること

- 学習ベースの動きの対応ヘッド：spec を改訂して承認をもらい，実装する（8フレームの学習）
- 閾値を公式と同じ 0 に揃え，本線の比較（Mamba なし・A-b）を MOSE と DanceTrack で評価し直す（学習はやり直さない）
- 途中の区間の特徴の試験：自分で60枚を判定してから，続けるかを決める
