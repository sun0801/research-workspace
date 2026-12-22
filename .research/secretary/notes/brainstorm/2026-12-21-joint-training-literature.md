---
date: 2026-12-21
project: sam2-mamba-motion-tracking
source_todo: 手法1と手法2を接続した状態でのファインチューニングを調べる。片方を固定して短い間隔で交互に更新する方法を候補にする（12/18 MTG の次やること）
topic: 手法1・手法2をつないだ学習の文献調査（交互更新・自分の出力が入力になるずれ・argmax を通す学習・動き予測の追跡の損失）
status: exploratory
tags: [brainstorm, research, literature, joint-finetune]
---

# 手法1・手法2をつないだ学習の文献調査

- 読み取りと文献調査だけ。外部リポジトリの編集、GPU ジョブ、spec の変更はしていない。
- 12/23（水）10:00 の MTG で相談するためのメモ。前提は [12/19 の検討メモ](2026-12-19-method1-method2-joint-finetune.md)、[案A の spec 案（未承認）](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-method1-ft-on-m12-outputs-spec.md)、[案0a の実験ログ](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-m1m2-input-shift.md)。
- 出典の確かめ方：12/21 に、論文の本文（PDF・arXiv HTML）、abstract、公式コードのどれかを読んで確かめた（調査用のサブエージェント4つに分けて読ませ、報告をまとめた）。各出典の後ろに【本文】【abstract】【コード】【書誌のみ】と書く。確かめていないことは（未確認）。
- 「解釈」と書いたものは、文献に書いてあることではなく、こちらの読み。

## 先に結論（MTG で話す順）

1. **先生の「片方を固定して短く交互に、収束させきらない」は、GAN の k ステップ交互と同じ形で、原論文に同じ理由が書いてある**（内側を最後まで解くと計算が重く、有限データでは過学習する）。ただし収束の保証があるのは、(a) 2つのブロックが **1つの目的関数** を下げる場合（ブロック座標降下）か、(b) 片方を十分に速く／遅く動かす（時間スケールを分ける）場合だけ。今の手法1・手法2は **データも損失も別** なので、そのままでは「ゲーム」で、交互にしても収束は保証されない。→ **「共通の目的を1つ立てるか」を先生に確認したい。**
2. **一番近い前例は Faster R-CNN の交互学習**（RPN と検出器。後段が前段の出力を入力にする）。各段を最後まで学習し、**交互を増やしても改善はわずか**、**前段の出力を定数とみなす同時学習（approximate joint training）で十分**、と書いてある。argmax を通さずに「つないで学習」する前例になる。
3. **案A（手法1を自分の経路の出力で学び直す）は DAgger／Data as Demonstrator（DaD）の1反復目にあたる。** 文献から spec 案に3つ直すところが出た：(i) 正解は「GT の差分」(a) ではなく「GT_{t+1} − 入力_t」(b) か「正解候補 − 入力_t」(c)、(ii) 元の GT のデータを捨てずに混ぜる、(iii) 1回では保証がなく、数回まわして train 側の検証で選ぶ。
4. **自分の出力を入力にする追跡器は、学習時に入力をわざと乱している**（CenterTrack・TrackFormer・MOTR）。CenterTrack は乱しを外すと MOT17 の MOTA が 66.1 → 34.4。一方、**動き予測器を単体で学習する手法（MambaTrack・MambaMOT・TrackSSM・DiffMOT）はどれも GT 軌跡で学習し、入力の乱しを書いていない**。手法1は後者と同じ形。→ 推論なしで試せる **案N（GT にノイズを入れて学び直す）** が安い対照になる。
5. **SAM2 の 3 候補から動きで選ぶ処理を学習した追跡手法は見つからなかった**（SAMURAI・HiM2SAM・DAM4SAM・SAM2MOT はどれも学習なし。網羅はしていない）。選択を学習するなら、Gumbel で勾配を通すより、**3候補の CE（正解 = GT box と一番重なる候補）で順位を学習する** ほうが安い（案S）。ただし手法1の役割が「box を当てる」から「候補に点を付ける」に変わる。
6. SAM2 自身も、複数マスクは「損失が最小の1枚だけ」を教師にし、メモリには予測 IoU の argmax で選んだマスクを入れる（選択は微分しない）。**手法1の選択を定数として扱うのは SAM2 の流儀と同じ** と言える。

## (1) データ・損失が異なる2モジュールの交互更新

### 交互更新の例と収束の扱い

| 文献 | 何を交互に | 間隔 | 収束の主張と前提 | 今回との違い |
|---|---|---|---|---|
| Goodfellow et al., "Generative Adversarial Nets", NeurIPS 2014, arXiv:1406.2661【本文】 | D を k step → G を 1 step | 実験は k = 1 | Algorithm 1 の理由として "Optimizing D to completion in the inner loop ... computationally prohibitive, and on finite datasets would result in overfitting"、D は "near its optimal solution, so long as G changes slowly enough"。収束の命題（Prop. 2）は「容量無限」「各ステップで D が最適に達する」を仮定しており、k step 版の証明はない | 目的関数は1つの minimax で、データも共有 |
| Arjovsky, Chintala, Bottou, "Wasserstein GAN", arXiv:1701.07875（ICML 2017）【本文】 | critic を n_critic = 5 回 → generator 1 回 | 5:1 | 証明なし | 同上 |
| Heusel et al., "GANs Trained by a Two Time-Scale Update Rule ...", NeurIPS 2017, arXiv:1706.08500【本文】 | 交互ではなく **同時** 更新で、学習率だけ分ける（TTUR） | — | 勾配が Lipschitz、学習率の条件（Σa=∞、Σa²<∞、a = o(b)）、ノイズが martingale 差分、反復が有界などのもとで、局所 Nash 均衡に収束（Borkar 1997 の定理による） | 2つの損失を持つゲームでも、時間スケールを分ければ局所的には言える |
| Borkar, "Stochastic approximation with two time scales", Systems & Control Letters 29(5), 1997【書誌のみ】 | — | — | 遅い側から見ると速い側は平衡にいる | 解釈：「10 step 交互」はこの時間スケール分離の粗い近似と読める |
| Mescheder, Geiger, Nowozin, "Which Training Methods for GANs do actually Converge?", ICML 2018, arXiv:1801.04406【本文】 | 同時（SimGD）と交互（AltGD）を比較 | n_g, n_d 回 | 交互でも、簡単な例で "oscillates in stable cycles ... no sign of convergence"（Lemma 2.5）。更新回数と学習率を固定した WGAN は一般に収束しない（Lemma 3.1） | **交互にするだけでは収束しない** という反例 |
| Gidel et al., "Negative Momentum for Improved Game Dynamics", AISTATS 2019, arXiv:1807.04740【abstract】 | — | — | "alternating updates are more stable than simultaneous updates" | 交互は同時より安定、までは言える |
| Balduzzi et al., "The Mechanics of n-Player Differentiable Games", ICML 2018, arXiv:1802.05642【abstract】 | 複数の損失を持つゲーム一般 | — | 損失が複数あると勾配降下の収束保証は成り立たない。ゲームの力学は potential 成分と Hamiltonian（回転）成分に分かれ、potential 成分だけなら1つの関数の勾配降下と同じ | 今回は損失が2つ。共通の目的を立てれば potential 側に寄せられる（解釈） |
| Fiez, Chasnov, Ratliff, "Convergence of Learning Dynamics in Stackelberg Games", arXiv:1906.01217【abstract】（会議版の書誌は未確認） | leader と follower の two-timescale gradient play | — | general-sum で、安定な Stackelberg 均衡の近くでの局所収束 | 「片方を固定し、もう片方を追従させる」の理論の枠組み |

### ブロック座標降下（BCD）：どれも目的関数は1つ

| 文献 | 中身 |
|---|---|
| Tseng, JOTA 109(3):475–494, 2001【書誌・要旨】 | 微分できない部分がブロックごとに分かれていれば、集積点は停留点 |
| Xu & Yin, SIAM J. Imaging Sci. 6(3), 2013【書誌のみ】 | multiconvex。ブロックの更新に prox-linear（1 step の近似更新）を含む |
| Xu & Yin, arXiv:1410.1386（J. Sci. Comput. 2017 は検索結果のみ）【本文】 | 各ブロックは1回の近似更新だけ。"each block be updated at least once in every fixed number of iterations" で、KL 条件のもと点列が臨界点に収束。**「収束させきらずに決まった間隔で交互」は、目的関数が1つならこの枠に入る** |
| Xu & Yin, "Block stochastic gradient iteration", arXiv:1408.2597【abstract】 | ミニバッチの確率的勾配でブロックを順に更新。非凸では1次の最適性の破れの期待値で収束 |
| Razaviyayn, Hong, Luo, BSUM, arXiv:1209.2385【abstract】 | 各ブロックを上界の代理関数で近似的に最小化（inexact BCD）。EM もこの形 |
| Nesterov, SIAM J. Optim. 22(2), 2012【書誌のみ】 | ランダムに座標を選ぶ方式の収束率 |
| Neal & Hinton 1998（Learning in Graphical Models）【abstract】 | E step を部分的にしかしない EM を、free energy の座標上昇として正当化 |

### 内側を打ち切る（収束させきらない）ことの扱い

- Metz et al., "Unrolled GANs", ICLR 2017, arXiv:1611.02163【本文】：D を K step 展開した代理目的で G を更新。K = 0 が普通の GAN。普通の k step 交互は、D の応答を通る勾配を落としている、と明記。
- Shaban, Cheng, Hatch, Boots, "Truncated Back-propagation for Bilevel Optimization", AISTATS 2019, arXiv:1810.10667【本文】：下位問題が局所強凸なら、K step で打ち切ったときの偏りは K について指数的に小さい（K = O(log 1/ε) で ε 近似）。仮定がなければ一定の偏りが残る反例もある。

### 一番近い前例：Faster R-CNN の交互学習

Ren, He, Girshick, Sun, "Faster R-CNN", NeurIPS 2015, arXiv:1506.01497、§3.2【本文】

- 交互に学習するもの：RPN（提案の損失）と Fast R-CNN（検出の損失）。Fast R-CNN は RPN の出力を入力にする。**前段の出力が後段の入力になる点が、手法1の選択が手法2の記憶に入る形と同じ**（解釈）。
- 4-Step Alternating Training：RPN を学習 → その proposal で Fast R-CNN を学習 → 共有 conv を固定して RPN 固有層を fine-tune → 共有 conv を固定して Fast R-CNN 固有層を fine-tune。**各段は最後まで学習**（VOC で 60k + 20k mini-batch）。10 step 交互ではない。
- "A similar alternating training can be run for more iterations, but we have observed negligible improvements." 収束の主張はない。
- Approximate joint training：proposal を固定の入力として扱い、"ignores the derivative w.r.t. the proposal boxes' coordinates"。それでも交互学習と "close results"、学習時間は 25–50% 短い。
- 違い：2つのモジュールのデータは同じ（VOC/COCO）で、共有の conv がある。今回はデータが別で、共有の層はない。

### (1) から言えること（解釈）

- 先生の案は、**共通の目的を F(θ1, θ2) = L1(θ1; 手法2入りの出力) + λ·L2(θ2; 手法1の選択) と立てれば**、短い交互は確率的 BCD（Xu & Yin）の形に近くなる。ただし argmax を勾配が通らないので、L2 の θ1 についての勾配は落ちる（Faster R-CNN の approximate joint と同じ割り切り）。厳密には BCD ではない。
- 共通の目的を立てないなら、ゲーム。交互は同時より安定（Gidel）だが、収束は保証されない（Mescheder）。**片方の学習率を小さくする、または固定を長くする**と、時間スケールを分ける形（TTUR・Stackelberg）で説明しやすい。
- 「10 step」が「内側をほぼ最適にする」（GAN の k step）のつもりか、「どちらも少しずつ動かす」（BCD・TTUR）のつもりかで、どちらを何 step にするかが変わる。

## (2) 自分の出力が入力になるずれ（exposure bias）と案A

### 文献

- **DAgger**：Ross, Gordon, Bagnell, "A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning", AISTATS 2011, arXiv:1011.0686、Algorithm 3.1【本文】
  - 各反復で、専門家と今の方策を混ぜた方策（混ぜる割合 β_i）で走らせ、**訪れた状態に専門家のラベルを付けて**データ D_i を作る。**D ← D ∪ D_i と全反復ぶん集約** して学び直す。最後は検証で一番良い反復を返す。
  - β_1 = 1（1回目は専門家だけ）が普通。β_i = I(i=1) が「実用上しばしば最良」。
  - 保証は反復を重ねたうえでのもの（反復回数 Õ(T) で、自分が訪れる状態の上での損失 ≤ ε_N + O(1/T)）。**1回だけの反復には保証がない。** Super Tux Kart の実験では 15 反復でコースアウトがなくなり、5 反復でもほぼなくなった。
- **Data as Demonstrator（DaD）**：Venkatraman, Hebert, Bagnell, "Improving Multi-step Prediction of Learned Time Series Models", AAAI 2015, pp. 3024–3030【書誌のみ。AAAI の本文は読めなかった】。アルゴリズムは同じ著者らの workshop 版 "Data as Demonstrator with Applications to System Identification"（ALR 2014 とみられる（未確認））の Algorithm 1 で確認【本文】。
  - **時系列の予測モデル**を、自分の予測を入力にして多段予測させ、**予測した状態に「学習軌跡上の正しい次の状態」を正解として付けて** データに足す。**D は元の学習データで初期化** し、N 回繰り返す。最後は検証誤差で選ぶ。
  - DAgger への帰着で保証。新しく作った点が重なって入力どうしが矛盾すると失敗しうる、とも書いてある。
  - **手法1の状況に一番近い文献**（解釈）。
- SEARN：Daumé III, Langford, Marcu, Machine Learning 75, 2009, arXiv:0907.0786【abstract】。方策を確率的に混ぜて反復学習する（DAgger 論文での説明による）。
- **Scheduled sampling**：Bengio, Vinyals, Jaitly, Shazeer, arXiv:1506.03099（NeurIPS 2015。会議名は arXiv ページでは未確認）【本文】。トークンごとに確率 ε_i で真値、1−ε_i でモデルの出力を入力に使い、ε_i を減らしていく（linear / exponential / inverse sigmoid）。**正解は真の次トークンのまま。**
- Huszár, "How (not) to Train your Generative Model", arXiv:1511.05101【本文】：scheduled sampling の目的は "improper and leads to an inconsistent learning algorithm"。**自分の出力を入力にしたのに、元の真値の続きを正解にし続けると整合しない。**
- Professor Forcing：Lamb et al., NIPS 2016, arXiv:1610.09038【abstract】。学習時と生成時の隠れ状態の動きを敵対的学習で揃える。
- Scheduled Sampling for Transformers：Mihaylova & Martins, ACL 2019 SRW, arXiv:1906.07651【abstract】。

### 追跡で、学習時に入力を乱している例

| 文献 | 乱し方 | 効果 |
|---|---|---|
| CenterTrack：Zhou, Koltun, Krähenbühl, ECCV 2020, arXiv:2004.01177【本文・コード】 | 前フレームの heatmap の位置を λ_jt = 0.05×(w,h) の Gaussian でずらす、偽陽性を足す（λ_fp）、消す（λ_fn = 0.4、MOT17）。率は "statistics of our baseline model" に合わせる。理由は "These errors are not present in ground-truth tracklets"。コード `generic_dataset.py::_get_pre_dets` | 乱しを外すと MOT17 val の MOTA 66.1 → 34.4、KITTI 88.7 → 80.1 |
| TrackFormer：Meinhardt et al., arXiv:2101.02702（CVPR 2022 は公式 README の bibtex で確認）【本文】 | track query を p_FN = 0.4 で消す、p_FP = 0.1 で偽の query を足す。前フレームを近い範囲からランダムに選ぶ | FN を入れるのは "indispensable for a joint training"。FP と範囲の乱しを外すと MOTA が下がる |
| MOTR：Zeng et al., ECCV 2022, arXiv:2105.03247【本文】 | 5 フレームの clip 単位で学習し、track query は前フレームの自分の出力。p_drop = 0.1、p_insert で偽陽性 | clip 長は 2 → 5 と徐々に伸ばす |

### 案A との対応（spec 案への影響）

| spec 案の論点 | 文献から言えること |
|---|---|
| 決めてほしい点1：正解 | **(a) GT の差分 `GT_{t+1} − GT_t` は Huszár の指摘と同じ不整合**（ずれた入力に、別の状態の続きを正解として付ける）。**(b) `GT_{t+1} − 入力_t` は DaD の正解と同じ形**（予測した状態から正しい次の状態へ）。(c) `正解候補_{t+1} − 入力_t` は「取りうる行動（3候補）の中での専門家ラベル」と読める（解釈）。spec 案の推奨 (c) は文献と矛盾しない。(b) と (c) の違いは、box の形を GT に合わせるか候補（幅が約7%狭い）に合わせるか |
| データ | spec 案は新しいデータだけで 2 epoch。**DAgger も DaD も元のデータを残して足している**（DaD は D を元データで初期化）。元の GT のデータを混ぜる案を足したい。spec 案のリスク「忘れ」への対処にもなる |
| 反復 | spec 案は1往復だけ。**1回では保証がない**。DAgger の実験では 5〜15 反復。「1往復目」と位置づけるのは文献と合う。2往復目以降を回すかは結果を見て決める |
| 選び方 | DAgger・DaD は検証で一番良い反復を選ぶ。spec 案は val を選択に使わない方針なので、train から分ける4系列で選ぶ形に合う |
| もっと安い代わり | CenterTrack 型：GT の入力履歴に、推論での誤差の統計（案0a：幅が約7%狭い、差分の誤差 RMS が GT の動きの 0.81〜0.91 倍）に合わせたノイズを入れて学習する。**train での推論（約5時間）が要らない**。実際の誤差の形（取り違え、候補の偏り）は再現しきれない |

## (3) argmax の選択を通す同時学習

### 文献

- Gumbel-Softmax：Jang, Gu, Poole, ICLR 2017, arXiv:1611.01144【本文】。ST 版は順伝播で one-hot、勾配は連続緩和から。著者自身が Bengio et al. (2013) の偏りのある推定に似ていると書いている。
- Concrete：Maddison, Mnih, Teh, ICLR 2017, arXiv:1611.00712【abstract】。
- Straight-through：Bengio, Léonard, Courville, arXiv:1308.3432, 2013【本文】。勾配をそのまま写す heuristic。
- 偏りと分散：Paulus, Maddison, Krause, "Rao-Blackwellizing the Straight-Through Gumbel-Softmax Gradient Estimator", ICLR 2021, arXiv:2010.04838【abstract】。不偏な推定は分散が大きく、今の推定は偏り・複数回の評価・学習した baseline のどれかで補っている。ST-GS の偏りの大きさを示した箇所は（未確認）。
- REINFORCE：Williams, Machine Learning 8, 1992【書誌のみ】。
- 微分できる並べ替え・組合せ：Blondel et al. ICML 2020 (arXiv:2002.08871)、Cuturi et al. NeurIPS 2019 (arXiv:1905.11885)、Berthet et al. NeurIPS 2020 (arXiv:2002.08676)、Vlastelica et al. ICLR 2020 (arXiv:1912.02175)【abstract】。**候補は3つしかないので、softmax か Gumbel で足り、これらを使う利点は小さい**（解釈）。
- 順位の損失：RankNet（Burges et al. ICML 2005）、ListNet（Cao et al. ICML 2007）、ListMLE（Xia et al. ICML 2008）【abstract】。3候補・正解1つの softmax CE は ListNet の top-1 版にあたる（解釈）。
- **SAM**：Kirillov et al., arXiv:2304.02643【本文】："During training, we backprop only the minimum loss over masks."（引用先に Multiple Choice Learning, Guzman-Rivera et al. NIPS 2012）。IoU ヘッドは予測 IoU と実 IoU の MSE。
- **SAM2**：arXiv:2408.00714【本文・コード】："for multi-mask predictions, we only supervise the mask with the lowest segmentation loss"。IoU の損失は L1。推論では予測 IoU 最大のマスクだけを伝える。学習コードでもメモリには argmax で選んだマスクを入れる（`sam2/modeling/sam2_base.py`、選択は微分しない）。
- sMCL：Lee et al., NIPS 2016, arXiv:1606.07839【abstract】。

### SAM2 の候補を選ぶ追跡手法（学習しているか）

| 手法 | 選び方 | 学習 |
|---|---|---|
| SAMURAI：Yang et al., arXiv:2411.11922【本文・コード】 | 式 (7)：argmax α_kf·s_kf + (1−α_kf)·s_mask | なし（"does not require fine-tuning"）。α_kf の最良値は本文で 0.2、Table 4 で 0.15 と食い違う。公式 config は `kf_score_weight: 0.15` |
| HiM2SAM：Chen et al., arXiv:2507.07603【abstract・本文の一部】 | KF の IoU と SAM2 の IoU の重み付き和＋CoTracker3 | なし（training-free） |
| DAM4SAM（SAM2.1++）：Videnović et al., arXiv:2411.17576【abstract】 | 出力は SAM2 のまま。残りの候補は distractor の検出に使う | なし |
| SAM2MOT：arXiv:2504.04519【abstract】 | — | なし |
| SatSAM2（arXiv:2511.18264）、MoSAM（arXiv:2505.00739）、SAMITE（arXiv:2507.21732） | — | 学習の有無は（未確認） |
| 参考：SOLA（Kim et al., arXiv:2412.01136、参照表現の動画分割）【本文】 | SAM2 固定、候補トラックを軽いモジュールで選ぶ | 正解との mIoU がしきい値を超える候補を正例にした BCE＋対照損失。動きは使わない |

**SAM2 の3候補から動きで選ぶ処理を学習した例は、今回の範囲では見つからなかった**（網羅はしていない）。

## (4) 動き予測ベースの追跡の損失と、end-to-end の例

### 動き予測器を単体で学習する手法

| 手法 | 構造 | 入力 → 出力 | 学習データ・入力の乱し | 損失 | 検出器との関係 |
|---|---|---|---|---|---|
| SAMURAI（arXiv:2411.11922） | Kalman filter（状態 x,y,w,h と速度） | — | 学習なし | — | SAM2 固定 |
| MambaMOT / MambaMOT+：Huang, Yang, Chai, Jiang, Hwang, arXiv:2403.10826（ICASSP 2025。旧題 "Exploring Learning-based Motion Models in MOT"）【本文】 | Mamba 2 ブロック＋MLP | 過去 n フレームの xywh → 次の box | MOT17・DanceTrack・SportsMOT の GT 軌跡。乱しの記述なし | **GIoU + MSE**（+版は cosine embedding を追加） | 別に学習（YOLOX） |
| MambaTrack：Xiao, Cao, Luo, Lan, arXiv:2408.09178（ACM MM 2024）【本文】 | 双方向 Mamba 3 層 → pooling → FC | 過去10ステップの正規化した変化量 → 次の変化量 | DanceTrack train。GT か検出か、乱しの有無は（未確認） | **smooth L1**（4成分の平均、Eq. 7） | 別に学習。推論では見失った区間を自分の予測で埋めるが、学習でそうしているとは書いていない |
| TrackSSM：Hu et al., arXiv:2409.00487【本文・コード】 | Mamba encoder → Flow-SSM decoder 6層。各層を線形補間した擬似ラベルで教師付け | 過去5ステップの box と差分 → 次の box | GT 軌跡（コードは GT を読むだけ） | 論文：smooth L1 + GIoU（DanceTrack は smooth L1 のみ）。公開コードは 1:1 で、層の間は `detach()` | 別に学習 |
| DiffMOT：Lv et al., CVPR 2024, arXiv:2403.02075【本文・コード】 | 拡散モデル（D²MP）、推論は1ステップ | 過去5フレーム → 次の差分 | GT 軌跡（コードは GT を読むだけ） | **smooth L1**（Eq. 12） | 別に学習（YOLOX-X） |
| ETTrack（arXiv:2405.15755）、MotionTrack（arXiv:2303.10404） | — | — | — | （未確認） | — |

- **手法1（GT 軌跡、差分 ×50、smooth L1）はこの表の手法と同じ作り**。単体で学習する動き予測器は、推論での入力の誤差を学習で扱っていない。
- MambaMOT と SAMURAI は同じグループ（Yang・Chai・Hwang）。

### end-to-end で学習する追跡

| 手法 | 確認したこと |
|---|---|
| MOTR（ECCV 2022） | 5 フレームの clip 全体の損失（focal + L1 + GIoU）を物体数で割る（Collective Average Loss）【本文】 |
| MOTRv2：Zhang et al., CVPR 2023, arXiv:2211.09791【本文】 | 検出と関連付けを一緒に学習すると衝突する、として YOLOX を別に学習し、その出力を anchor にする。DanceTrack val で DetA 66.2 → 74.8、AssA 49.5 → 49.6。**切り離した効果は検出側に出て、関連付けはほぼ変わらない** |
| TrackFormer（CVPR 2022） | フレーム対で学習、track query を乱す（上の表） |
| SambaMOTR：Segu et al., ICLR 2025, arXiv:2410.01806【本文の一部】 | Mamba 系の系列モデルを検出器と end-to-end で学習。信頼度 0.5 未満の観測では状態を更新しない（MaskObs）。10 フレームの clip のうち **最後の 5 フレームだけ逆伝播**。損失の式は（未確認） |
| SAM2（arXiv:2408.00714） | 8 フレームの系列を順に予測（MOSE の finetune 設定も `num_frames: 8`）。損失 focal : dice : IoU(L1) : 物体スコア = 20 : 1 : 1 : 1【本文・コード】 |
| MASA（CVPR 2024） | SAM のマスクで関連付けを学習。動きのモデルではない |
| MeMOTR、CO-MOT | 中身は（未確認） |

## 案ごとの整理（MTG 用）

案の名前：A・B・C は 12/19 のメモと同じ。N と S はこのメモで足した案。

| 案 | 中身 | 文献上の位置づけ | 前提 | 実装量・GPU（見積もり、未確認） |
|---|---|---|---|---|
| **A**（12/19 の spec 案） | 手法2を固定し、手法1＋手法2の経路を DanceTrack train で回した出力で、手法1を学び直す | DAgger / DaD の1反復目。Faster R-CNN の交互の1段 | 正解は (b) か (c)。元の GT のデータを混ぜる（spec 案から変更）。保証は反復を重ねてから | 実装 半日、train の推論 約5時間、学習 1時間未満、val 評価 約3時間 |
| **A を反復** | A を2〜3回まわし、データを集約する | DAgger / DaD そのもの | 反復ごとに train の推論が要る | 1反復ごとに GPU 約6時間 |
| **N**（ノイズ） | GT の入力履歴に、案0a の誤差の統計（幅 −7%、差分の誤差）に合わせたノイズを入れて手法1を学び直す | CenterTrack の乱し（率はベースラインの統計に合わせる） | 推論なし。実際の誤差の形は再現しきれない | 実装 半日以下、学習 1時間未満、val 評価 約3時間 |
| **S**（スコア） | 3候補の重み付きスコア（または w だけ）を、CE（正解 = GT box と一番重なる候補）で学習する。smooth L1 は補助に残す | MCL（SAM の最小損失）・ListNet の top-1・SOLA の擬似ラベル | 手法1の役割が「box を当てる」から「候補に点を付ける」に変わる。候補が GT とどれも重ならない枠、IoU が並ぶ枠は除く | 候補は A の train の推論（`candidate_debug.csv`）で取れるので、A とデータを共有できる。学習は軽い |
| **B** | 手法1を固定し、手法2を接続した状態で学び直す | Faster R-CNN の approximate joint（選択を定数とする） | SAM2Train に選び方を移す。データと損失（MOSE のマスクか DanceTrack の box か）を決める。系列を伸ばすなら SambaMOTR の「最後の数フレームだけ逆伝播」が参考 | 実装と照合 1〜2日、学習 約5時間〜 |
| **C** | A と B を短い間隔で交互に | GAN の k step、BCD（目的が1つなら）、TTUR / Stackelberg（2つの損失なら） | 共通の目的を立てるか。同じループに両方を入れる。収束の保証はない（Mescheder）。Faster R-CNN では交互を増やしても改善はわずか | 数日以上 |
| G（参考、推奨しない） | Gumbel / ST で選択に勾配を通し、手法2の損失から手法1を学習する | Gumbel-Softmax、ST | 記憶を通した複数フレームの逆伝播。学習時の soft と推論時の hard がずれる | 大きい |

## 先生に聞く点（12/23）

1. **「交互に更新」は、共通の目的（例：L1 + λ·L2）を1つ立てたうえでのブロック座標降下のつもりか、それとも各自の損失のまま交互に動かす（ゲーム）つもりか。** 後者は交互にしても収束の保証がない（Mescheder 2018）。前者なら、何を共通の損失にするかが本体の作業になる。
2. **「10 step・収束させきらない」は、どちらを速く動かすつもりか。** GAN の k step は「内側（D）をほぼ最適に保つ」ため。TTUR・Stackelberg は「片方を遅く動かす」。どちらの読みかで、各ブロックの step 数と学習率の比が決まる。
3. **選択に勾配を通すことまで求めているか。** Faster R-CNN の approximate joint、SAM2 自身の argmax と同じく、選択を定数として扱う（勾配は通さない）形で足りるか。
4. 案A は DAgger / DaD の1反復目にあたる。**1往復目の結果を見て反復を続ける、という位置づけでよいか。** 正解は (b) と (c) のどちらが「つないだ状態」の意図に近いか。
5. **案N（GT にノイズを入れる）を、案A の対照として並べてよいか。** 「実際の出力で学び直す」効果と「入力をきれいでなくする」効果を分けられる。
6. **案S（手法1を候補のスコア付けで学習する）は、修論での手法1の位置づけを変えるが、それでもよいか。**
7. 評価に「選んだ候補が GT と一番重なる候補と一致した割合」（選択の正解率）を足すか。

## spec 案（案A）への反映候補（未反映、ユーザー判断）

- 決めてほしい点1：(a) を外す根拠（Huszár、DaD）を書き足す。
- 決めてほしい点3：「新しいデータだけ 2 epoch」を、「元の GT のデータと混ぜて 2 epoch」に変える案を足す。
- リスク：1反復では保証がないこと（DAgger）を明記する。
- 対照：案N を任意の行として足すか。

## 確かめていないこと

- DaD の AAAI 版の本文（workshop 版で代わりに確認）、SEARN の本文、Borkar 1997 の本文。
- MambaTrack の学習入力が GT か検出か。ETTrack・MotionTrack・SambaMOTR の損失の式。MeMOTR・CO-MOT の中身。
- MoSAM・SAMITE・SatSAM2 が選択を学習しているか。
- 検出器と追跡器を交互に学習した論文（今回は見つからなかった）、co-training（Blum & Mitchell 1998）。
- SAM2 の学習で、勾配が記憶を通ってフレームをまたいで流れること（本文に記述なし。コードで detach がないことだけ確認）。
- ListNet という名前が Cao et al. 2007 の本文にあるか。

## 関連ファイル

- [12/19 の検討メモ](2026-12-19-method1-method2-joint-finetune.md)
- [案A の spec 案（未承認）](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-method1-ft-on-m12-outputs-spec.md)
- [案0a の実験ログ](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-m1m2-input-shift.md)
- [12/18 MTG 議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md)

## 追記（2026-12-21）：ChatGPT のレビューとの照合

- 出典：ユーザーが ChatGPT にエントリと前提のファイルをレビューさせた返答（12/21）。
- 照合のしかた：arXiv の API と HTML 本文、リポジトリのファイル（12/11 の実験ログ・候補の分析・spec、手法2の run の設定）で確かめた。確かめられなかったものは（未確認）。

### 指摘ごとの照合

| # | 指摘 | 照合した結果 | 判定 |
|---|---|---|---|
| 1 | 手法1に近い先行研究 SAMOSA が抜けている | [arXiv:2605.22538](https://arxiv.org/abs/2605.22538)（2026-05）【本文】。軽量の非線形の動き予測（MP）を **SAM2 と別に、GT の box 軌跡だけで** 学習（MSE ＋ CIoU）。推論で SAM2 の候補の選択と記憶の絞り込みに使う。選択には動きのスコア（予測 box との IoU）と形のスコア（縦横比・面積の近さ）を使う。評価は単一物体の VOT（LaSOT_ext・OTB・TrackingNet・Anti-UAV）で、MOT は今後の課題 | **妥当**。手法1に一番近い先行研究。メモ (3) の「SAM2 の3候補から動きで選ぶ処理を学習した例は見つからなかった」は訂正が要る。学習した動き予測で候補を選ぶ例はある。見つからないのは「選択の損失で動き予測（または選択）を学習する例」。修論の関連研究にも要る |
| 2 | 交互更新の説明が断定しすぎ | メモでは F = L1 ＋ λ·L2 を書いていたが、エントリの「データ・損失が別のまま交互に更新すると，収束の保証はない」は言い過ぎ。データ・損失が別でも、和として1つの目的は立てられる。問題は、各更新がその目的の勾配に当たるか（手法1の損失は手法2の出力に、手法2の損失は手法1の選択に依存し、argmax で勾配を切るので厳密には当たらない）。10ステップずつ同じ回数の交互は TTUR ではない | **一部妥当**。修論では収束の保証を主張せず、「相手の出力に適応させる交互ファインチューニング」と書けば足りる、に同意 |
| 3 | 「DAgger そのもの」ではなく「考え方を応用」 | 間に候補の選択が入るので、DAgger・DaD の保証はそのまま移らない | **妥当**。ただし ChatGPT の「DaD の AAAI 版本文も確認できた」は、付いていたリンクが DAgger の arXiv で、確かめられない。扱わない |
| 4 | 正解 (a) を外す根拠が弱い | Huszár の批判は scheduled sampling の目的の不整合で、(a) が不適切だという証明ではない。(a) には「観測の誤差に左右されない動き」を学ぶ意味がある | **妥当**。ChatGPT の推奨は「(b) を基本、(c) を比較」。spec 案の推奨 (c) とずれる（ユーザー判断） |
| 5 | 案N の根拠は Beyond Kalman Filters のほうが近い | [arXiv:2402.09865](https://arxiv.org/abs/2402.09865)【本文】。付録 A.3：学習の軌跡に Gaussian ノイズ（σ は box の幅・高さの 0.05・0.10・0.25 を確率 0.20・0.05・0.01）と、観測の欠損を入れる。Table 11：ノイズを入れて学習すると、ノイズのある評価で 53.52 → 68.10、きれいな評価はほぼ同じ（91.79 → 91.69）。この表は LaSOT での filter の頑健性の評価（DanceTrack ではない） | **妥当**。動き予測器そのものに乱しを入れる例で、CenterTrack より手法1に近い。誤差を「幅の縮み・揺れ・数フレーム続く欠損」に分ける提案も妥当 |
| 6 | MATR：動き予測を追跡と一緒に学習 | [arXiv:2509.21715](https://arxiv.org/abs/2509.21715)【本文】。動き予測（MAT）を軌跡の L1 損失で、decoder と一緒に学習。DanceTrack で MOTR より HOTA ＋9 以上（abstract） | **妥当**。動き予測の損失を残したまま全体を学習する例 |
| 7 | SENTRY | [arXiv:2606.24449](https://arxiv.org/abs/2606.24449)【abstract・本文】。学習なし。記憶に書く前に候補を短い tracklet にして時間の整合性を確かめる。SAMURAI にも適用 | 妥当。11/06 の論文紹介の候補で既出 |
| 8 | SAM2RL：記憶の更新を強化学習で学ぶ | [arXiv:2507.08548](https://arxiv.org/abs/2507.08548)【abstract・本文】。**動画ごとに別の agent を過学習させた上限の見積もり**（overfitting setup）で、汎化する学習ではない | 参考止まり。ChatGPT の説明にはこの点がない |
| 9 | 実験結果の読み直し（60.9% など） | リポジトリと一致。`experiments/figures/2026-12-11-method1-plus-method2-small/candidate_coverage_small.md` の P-M12（IoU≥0.5）：選べた 143,068（63.6%）、選び損ね 5,309（2.4%）、候補に正解なし 76,498（34.0%）。崩れた瞬間 1,758 回のうち選び損ね 1,070（60.9%）。`candidate_segments_small.md`：P-M12 の100枠以上の失敗区間 198 のうち、先頭で正解候補があったのは 43（22%）。12/11 ログの (b) の表（P-M12 救 554・壊 711・差 −157 など）も一致 | **妥当**。追加で、同じファイルに「崩れた瞬間の選び損ねのうち 51.0%（535/1,048）は、動き予測の box が正解に当たっていた」とある。予測が当たっていても選べていない枠が半分ある（下の 0c を支持） |
| 10 | 0c：今の選択の式では，予測が完璧でも選べない枠がある | 例の計算を確かめた（候補1 0.900、候補2 0.895）。Jaccard 距離の三角不等式（[arXiv:1612.02696](https://arxiv.org/abs/1612.02696)）から、候補どうしの IoU が 0.9 なら、予測 box をどう動かしても2候補との IoU の差は 0.1 以下で、逆転に要る 0.12 に届かない | **妥当**。候補の CSV（box・予測 IoU）だけでできる。GPU なし |
| 11 | 0d：候補の選択と記憶の選択を分ける | 12/11 の spec（38行）：手法1の行は SAMURAI の記憶の選び方（予測 IoU > 0.5・物体スコア > 0・動き予測の IoU > 0）も含む。動き予測の IoU の条件があるので、KF を Mamba にすると記憶の選び方も変わる | **妥当**。ただし新しい評価の行（val 1行 約3時間、2枚）が要り、選択と記憶を別々に切り替えられるかはコード未確認。実装量「小〜中」は楽観的 |
| 12 | SAM2 の IoU の教師は全候補 | 公式の MOSE の設定と手法2の run（`config_resolved.yaml` 334行）は `supervise_all_iou: true`。マスクの損失は最小の1枚、IoU の損失は全候補 | **妥当**。エントリの「損失が最小の1枚だけを教師にする」は「マスクの損失は」と限定して直す |

- （未確認）：LOLS（Chang et al. 2015）、SAM2Long、BoxInst の中身。案D・E・F の効果（ChatGPT の提案で、文献の結果ではない）。

### ChatGPT が足した案（未検証）

| 案 | 中身 | こちらの見立て |
|---|---|---|
| 0c | 正解候補の box をそのまま予測 box に入れても、ほかの候補にスコアで負ける枠を、既存の CSV で数える | 最優先。GPU なしで数時間。多ければ、手法1の予測を良くする（案A）より、選択の式・重みを変える（案D）が要る |
| 0d | 選択（SAM2／Mamba）× 記憶の選び方（SAM2／SAMURAI）の 2×2 で、手法2の上に足したときの低下の原因を分ける | 意味はある。GPU と、切り替えの実装の確認が要る |
| D | 重み w を固定 0.25 ではなく、MLP で状況ごとに出す（入力：Mamba の隠れ状態、SAM の予測 IoU、候補間の差、直近の予測と観測のずれ）。損失は smooth L1 ＋ λ·選択の損失。Mamba を固定して MLP だけ学習もできる | 0c の結果しだい。「いつ動き予測を信じて SAM の第1候補を覆すか」を学ぶ、は救−壊 −157 の読みと合う |
| E | 選択の損失を、正解候補の CE ではなく期待損失 Σ p_i(1 − q_i)（q_i は候補 i と GT の box の IoU）にする | 案S の改良版。候補の質の差（どれを選んでも大差ない枠と、外すと大きい枠）を使える |
| F | q_i を数フレーム先までの IoU の平均にする | 教師を作るのが重い。優先度は低い |
| C改 | MOSE の同じ動画で両方を交互に学習する（手法1の教師は GT マスクの外接矩形）。手法2の損失はそのままで、記憶に入れる候補の選び方だけを手法1にする | 先生の案を一番素直に組める。区間 8 フレームと窓 12 のずれ、人以外が多いこと、DanceTrack の人の動きを忘れることが課題。DanceTrack の GT 軌跡を混ぜる案あり。DanceTrack だけでやるなら BoxInst 型の射影の損失 |

- ChatGPT の進め方：0c → 0d → 案A（＋案N と比べる）→ 案D＋E → 案C改。先生の案の検証（案C改）は今の損失のままで行い、案D・E とは分けて評価する（何が効いたか分けるため）。
- ChatGPT の MTG での相談（4点）：MOSE の同じ動画で交互に学習してよいか／選択は argmax のまま、選択を記憶に反映することを「接続学習」としてよいか／手法1に選択の損失を足してよいか／動き予測をどれだけ信じるかを決める仕組みを足す余地はあるか。

### エントリへの反映候補（2026-12-21 に1〜6をすべて反映。6は案0c を先頭に、案0d・D・E・C（MOSE）を足した。正解は (a)〜(c) を比べる形にし、(b)・(c) のどちらを基本にするかは未定）

1. (3) の「見つからなかった」を訂正し、SAMOSA を足す（手法1との違い：MOT か単一物体か、state を持ち越すか、損失）。
2. (1) の「収束の保証はない」を、「共通の目的は立てられるが、argmax で勾配を切るので各更新がその勾配にならない。修論では収束を主張しない」に直す。
3. (2) を「DAgger・DaD の考え方を応用」に直し、(a) は外さず比較に残す。
4. (2) の案N の根拠に Beyond Kalman Filters を足す。
5. (3) の SAM2 の教師を「マスクの損失は最小の1枚、IoU は全候補」に直す。
6. 「考えている進め方」に 0c（と 0d）を先頭に入れるか、案D・E を足すか。
