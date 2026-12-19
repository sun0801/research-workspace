---
date: 2026-12-19
project: sam2-mamba-motion-tracking
source_todo: 手法1と手法2を接続した状態でのファインチューニングを調べる。片方を固定して短い間隔で交互に更新する方法を候補にする（12/18 MTG の次やること）
topic: 手法1と手法2を接続した状態でのファインチューニングの前提と案
status: exploratory
tags: [brainstorm, research]
---

# 手法1と手法2を接続した状態でのファインチューニングの前提と案

読み取り専用の調査と検討だけ。外部リポジトリの編集、GPU ジョブ、spec 化はしていない。
「確認済み」はコード・設定・ログで確かめたこと、「（未確認）」は推測。

## 読み込んだ文脈

- 12/18 MTG の議事録（[2026-12-18-mtg.md](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md)）：先生の指摘「今の併用は、DanceTrack の box で学習した動き予測と MOSE のマスクで学習した特徴を推論時につないだだけ。つないだ状態でファインチューニングし、片方を固定して交互に更新する（step 単位、例：10ステップ程度で切り替え、収束させきらない）」。SAMURAI＋手法2 も手法2を学び直す余地がある。
- 併用評価：[2026-12-11-method1-plus-method2-small-eval.md](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-11-method1-plus-method2-small-eval.md)、spec `specs/2026-12-11-method1-plus-method2-small-eval-spec.md`
- 手法2の学習：[2026-12-09-alignment-p0-training.md](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md)、run の `config_resolved.yaml`
- 手法1の学習リポジトリ `2025_09_aburatani_Mamba_Trackers/ssm_tracker`、推論側 SAM2 リポジトリ `sam2/modeling/sam2_base.py`・`sam2/utils/mamba_stateful_motion_filter.py`・`training/model/sam2.py`

## 相談の出発点

- 併用（DanceTrack val 25系列、HOTA）：手法2 58.03、手法1＋手法2 56.87（−1.08 [−2.31, −0.02]）、SAMURAI＋手法2 57.94。
- 手法2があると、手法1の Mamba が SAM の第1候補を覆したときに「壊す」側に傾く（救った 554・壊した 711。SAMURAI＋手法2 は 678・641）。手法1で直った枠の 48.7% は手法2だけでも直っていた。
- 12/18 の振り返り：案の前提と詳細を詰めてから動く。

## 対象TODO

12/18 MTG「次やること」：手法1と手法2を接続した状態でのファインチューニングを調べる（交互更新を候補にする）。

## 問い

1. 手法1・手法2は、それぞれ何を入力に、どのデータ・損失で学習しているか。
2. 接続した状態で学習するとき、共通のデータと損失はあるか。勾配はどこを通るか。
3. 交互更新（ブロック座標降下に近い）はそのまま組めるか。
4. 一番安い1手は何か。水曜（12/23 10:00）までに何ができるか。

## 確認した事実

### 手法1（状態を持ち越す Mamba の動き予測）の学習

| 項目 | 中身（確認済み） |
|---|---|
| コード | `2025_09_aburatani_Mamba_Trackers/ssm_tracker`。`train.py`・`train_stateful.py`・`train_mamba_stateful.py`（TBPTT の unroll）・`train_mamba_window.py`。epoch100 をどれで作ったかは未確認（設定の `manner: stateful_bbox` は window 方式なので `train_stateful.py` と見ている（未確認）） |
| データ | `traj_anno_data/dancetrack_train.json`：DanceTrack train の **GT の box** の軌跡 419本（40系列）。xywh を画像サイズで正規化 |
| 入力と正解 | `dataset/stateful_dataset.py`：長さ12の窓。`condition = traj[:-1]`（scale 1）、`label = (traj[1:] − traj[:-1]) × 50`。入力も正解も GT の box |
| 損失 | smooth L1（`loss_start_index 4`、窓の先頭4ステップは損失に入れない） |
| 主な設定 | MambaStateful、d_m 256、d_state 16、L 3、head mlp、Adam lr 1e-4、batch 64、100 epoch、grad clip 1.0 |
| checkpoint | `saved_ckpts/mamba_stateful_dancetrack/epoch100.pth`（sha256 先頭 `ee3e2b70b85e`、併用評価と一致）。optimizer の step 538,100（5,381 step/epoch × 100）。6/30 20:35 作成 |
| 学習時間 | 100 epoch で 2〜3.6 時間程度と見ている（comet のログ 16:59 開始・約1.8時間分の記録と、保存時刻 20:35 から。同じ run かは未確認） |

推論側（`sam2_base.py` 560〜650 行あたり、確認済み）：

- 候補マスク3つの外接矩形と、動き予測の box の IoU を取り、`weighted = w × IoU(予測box, 候補box) + (1−w) × 予測IoU` の argmax で選ぶ。併用評価では w = `kf_score_weight` 0.25（コードの既定は 0.15）。
- 選んだ候補の **外接矩形** を `observe` に渡して状態を進める（`ious[best] > 0.3` のとき。そうでなければ `mark_unstable`）。
- つまり **学習では GT の box 列、推論では SAM2（＋手法2）が選んだマスクの box 列** を入力にしている。入力の分布が学習と推論で違う。
- `MambaStatefulMotionFilter` は `nn.Module` ではなく、推論専用の包み。`mamba_ssm` は CUDA でしか動かない（12/11 のログ）。

### 手法2（時間方向の Mamba＋ブロック平行移動の位置合わせ）の学習

| 項目 | 中身（確認済み。run `runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446` の `config_resolved.yaml`） |
|---|---|
| trainer | `training/short_clip_trainer.py`。モデルは学習用の `training/model/sam2.py`（SAM2Train） |
| データ | MOSE train のマスク。`RandomUniformSampler`、**8フレームの区間**、物体1つ、batch 1 |
| 入力の与え方 | 初期の条件フレーム1つ（点 0.5・box 0.5 の確率）、訂正のクリック1フレーム（7点）。SAM2 の通常の対話的学習と同じ |
| 損失 | `MultiStepMultiMasksAndIous`：focal（重み 20）＋ dice（1）＋ IoU の L1（1）＋物体スコア（1）。複数マスクのときは損失が最小のマスクだけを学習する（SAM2 の標準） |
| 学習する重み | `trainable_modules: [temporal_mamba_adapter]` だけ（57万パラメータ）。土台 P0（公式 SAM2.1 small）は固定、image encoder も固定 |
| 設定 | adapter lr 3e-4、10 epoch（11,210 更新）、seed 123、`min_obj_score_logits` 0、activation checkpointing あり |
| checkpoint | `checkpoints/checkpoint_10.pt`（sha256 `e6892462…`） |
| 学習時間 | PRO 4500 で 1 更新 約1.03秒、全体 約4.9時間（12/09 23:12〜12/10 04:07）。A4000 では 1.7〜1.9 秒／更新で 7.5〜8 時間 |

学習側の経路（確認済み）：`training/model/sam2.py` には SAMURAI の選び方（`samurai_mode`、`motion_filter`）が入っていない。学習中の候補の選び方は SAM2 の標準（予測IoU）で、SAMURAI の記憶の選び方（iou > 0.5 かつ obj_score > 0）も入っていない。

### 評価の所要時間（確認済みの実績から）

- 6行×DanceTrack val 25系列を 142 の2枚（A4000・PRO 4500）で回して 16.5 時間（12/11 18:38〜12/12 11:05）。1行あたり 2枚で約2.75時間（adapter の行は重く、約3時間強と見ている（未確認））。
- DanceTrack train は 40系列・41,796 フレーム、val は 25系列・25,508 フレーム（数えた）。train を1行回すと、2枚で約5時間と見ている（val の 1.64 倍で計算。未確認）。

## 前提の検討

### 1. 共通のデータと損失がない

- 手法1は DanceTrack の **box**、手法2は MOSE の **マスク**。
- DanceTrack にはマスクがないので、手法2を DanceTrack で直接学習するには、(a) 出力マスクの外接矩形と GT box の損失（微分できる形にするには soft な外接矩形などの工夫が要る）、(b) GT box をプロンプトにした SAM2 の擬似マスク、のどちらかが要る。
- 逆に MOSE のマスクから box を作れば手法1を MOSE で学習できるが、MOSE は人以外が多く、目的（DanceTrack の人）からずれる。
- → 「同じ損失を2つのブロックで交互に下げる」という意味のブロック座標降下は、このままでは組めない。データと損失を揃えるところが本体の作業になる。

### 2. 勾配の通り道（argmax）

- 候補の選択は argmax で微分できない。手法1の出力（box）は「どの候補を選ぶか」にしか効かないので、手法2側の損失から手法1へ勾配は流れない。
- 手法1を接続した状態で学び直すには、損失を手法1自身の予測（次の box）に置くのが自然。勾配の問題は起きない。
- 手法2を接続した状態で学び直すには、手法1が選んだ候補に損失を置けばよい（選択は定数として扱う）。ただし学習側（SAM2Train）に SAMURAI の選び方を移す実装が要る。
- 選択も含めて学習するなら softmax などで緩める必要があるが、手法1の役割を変えることになるので、今回は候補にしない。

### 3. 区間長が合わない

- 手法2の学習は 8 フレームの区間。手法1は窓12、損失は5ステップ目から。8 フレームでは動き予測が働く前に区間が終わる。
- 接続した状態で手法2を学ぶなら、区間を長くする（メモリと時間が増える。A4000 で 8 フレームでも 1.7〜1.9 秒／更新）か、手法1の状態を前の区間から持ち越す仕組みが要る。

### 4. 交互更新の間隔

- 先生の案（約10ステップで切り替え、収束させきらない）は、2つのブロックが **同じデータの流れ** の上にあるときに素直に組める。
- 今の構成では、手法1の入力は「手法2を入れた SAM2 の出力」なので、手法2を更新するたびに手法1の学習データ（入力の box 列）が変わる。手法1の入力をオンラインで作り直すと、手法1の1ステップのたびに SAM2 の推論が要り、手法1の学習が SAM2 の推論の速さに縛られる。
- 現実的には「数百〜数千ステップごとに、固定した相手の出力でデータを作り直す」粗い交互になると見ている（未確認）。10ステップ単位にするには、両方を1つの学習ループに入れる実装が要る。

### 5. 既存の結果とのつながり

- 手法2があると第1候補の正しさが上がる（手法1で直る枠の約半分を手法2が先に直している）。それなのに手法1は GT の box で学習した、いわば「入力がきれいな」動き予測のままで、SAM の第1候補を覆す。壊す側に傾く理由の一つは、入力の分布のずれ（手法2入りの出力の box は GT よりぶれる／ずれ方が違う）と見ている（未確認）。
- この見方が正しければ、手法1を「手法2入りの SAM2 の出力の box」で学び直す（案A）か、覆す強さ（w）を下げる（案0b）で −1.08 が縮むはず。どちらも検証すべき仮説で、まだ確かめていない。

## アイデア候補・実験・実装案

### 案0a：学習なしで前提を測る（オフライン分析）

- 何をするか：既存の val の出力（`results/m1m2_small_20261211/P-M1・P-M12` の `candidate_debug.csv`：各フレームの選んだ候補の box、動き予測の box、候補3つの box と予測IoU、重み付きスコア）と GT で、(i) 動き予測の box と GT の IoU、(ii) 選んだ候補の box（＝手法1の入力）と GT の ずれ、を P-M1 と P-M12 で比べる。手法2で入力のぶれが減るのか、ずれ方が変わるのかを見る。
- 必要なもの：分析スクリプト（Research Workspace の figures 側に置ける。外部リポジトリの編集なし）。GPU 不要。
- 前提が成り立つか：CSV の列は確認済み（`kf_pred_bbox`、`selected_sam_bbox`、`sam_candidate_bboxes` など）。GT との対応は 12/14 の分析と同じ方法で取れる。
- 所要時間：半日以内。
- リスク：結果が閉じたループの中の値なので、「入力のずれ」と「選び方の結果」を分けきれない。案Aの必要性を判断する材料にとどまる。

### 案0b：覆す強さを下げる（推論時の `kf_score_weight`）

- 何をするか：P-M12 を w = 0.15（コードの既定）などで回し直す。学習なし。
- 必要なもの：既存の `run_m1m2.py` の引数（変えられるかは未確認）。val 25系列 1〜2行。
- 前提が成り立つか：w は val を見て選ぶことになり、テスト集合での調整になる。結論は「w を下げれば壊さない」までで、接続学習の代わりにはならない。
- 所要時間：1値あたり 142 の2枚で約3時間。
- リスク：接続学習の問いに答えない。先生の意図からずれる。

### 案A：手法2を固定し、手法1を手法2入り SAM2 の出力の box で学び直す（一番安い接続学習）

- 何をするか：
  1. 手法2入りの SAM2（P-M2 の経路。動き予測なし、または P-M12 の経路）を DanceTrack **train** 40系列で回し、各物体の毎フレームの出力 box（または選んだ候補の box）を保存する。物体は GT の初出の box で初期化する評価の形なので、物体 ID が GT と対応する。
  2. 入力 = 出力の box 列、正解 = GT の box の次ステップの差分（×50）で、epoch100 から短くファインチューニングする。
  3. P-M12' として val 25系列を回し、P-M2・P-M12 と系列で対にして比べる。
- 必要なもの：
  - train での推論：既存の評価スクリプトを train の系列で回せるか（パスの指定）は未確認。
  - 手法1のデータセット：今の `stateful_dataset.py` は入力と正解が同じ軌跡。入力と正解を分ける小さな Dataset と、出力→json の変換が要る（外部リポジトリの変更なので spec と承認が要る）。
  - 出力が消えたフレーム（物体スコアが 0 以下）の扱い：推論では `mark_unstable`（予測のみで進む）なので、学習でも同じにするか、その区間を損失から外す。
- 前提が成り立つか：勾配の問題なし。データと損失は手法1の既存のものを入力だけ差し替える形で揃う。手法2の学習データ（MOSE）は触らない。
- 所要時間（見積もり）：実装・照合 半日、train の推論 142 の2枚で約5時間（未確認の見積もり）、ファインチューニング 1時間未満、val の評価 1行 約3時間。合計 GPU 9時間程度＋実装。
- 安い代わり：train ではなく **既存の val の出力** を使い、val を2つに分けて交差で学習・評価する（推論が要らない）。ただし系列が半分になり、HOTA の差の信頼区間がさらに広がる（今でも ±1.1 程度）。
- リスク：
  - 1回目の推論は「今の手法1が入った経路」か「手法1なし」の出力なので、学び直した手法1を入れると分布がまた動く（＝これが交互更新の1往復目にあたる）。
  - 出力に追従しすぎると、ずれた出力を追いかけて同じ誤りを強める可能性（未確認）。
  - 改善しても、効いたのが「入力の分布合わせ」か「単に予測が SAM の出力に寄って覆さなくなった」かは、案0a・0b と並べないと分からない。

### 案B：手法1を固定し、手法2を接続した状態で学び直す

- 何をするか：学習用の SAM2Train に SAMURAI の選び方（動き予測による候補の選択、記憶の選び方）を移し、手法1が選んだ候補に損失を置いて `temporal_mamba_adapter` だけを学習する。
- 必要なもの：
  - SAM2Train への選び方の移植（学習用の経路と推論用の経路の一致確認を含む）。
  - 区間を長くする（8 → 16〜24 フレームなど）か、手法1の状態の持ち越し。
  - データと損失の選択：MOSE のマスク（目的のドメインとずれ、人以外では動き予測の性質が違う）か、DanceTrack の box からの損失（外接矩形の損失、または擬似マスク）。
- 前提が成り立つか：データと損失をどちらにしても新しい学習設定になり、12/09 の基準案との比較が「接続したか」以外の差も含む。
- 所要時間（見積もり）：実装と照合 1〜2日、学習 約5時間（PRO 4500、8フレームの場合。区間を伸ばすとさらに増える）、評価 約3時間。
- リスク：水曜までに終わらない。比較の条件を揃えるのが難しい。SAMURAI＋手法2 にも同じ枠組みが使える点は利点。

### 案C：A と B を交互に更新する（先生の案）

- 何をするか：同じ学習ループで、片方を固定して一定ステップずつ交互に更新する。
- 必要なもの：B の実装すべて＋手法1を同じループで学習する部分（`MambaStatefulMotionFilter` は推論専用の包みなので、学習できる形にする）。共通のデータと損失（DanceTrack の box からの損失が候補）。
- 前提が成り立つか：上の「1. 共通のデータと損失がない」「4. 間隔」の問題を解く必要がある。10ステップ単位は、両方を1ループに入れたときだけ意味を持つ。
- 所要時間：数日以上。
- リスク：水曜までには無理。設計を先生とすり合わせてからにすべき。粗い交互（A を1往復ずつ）なら A の延長として組める。

## 比較・評価軸

- 主指標：DanceTrack val 25系列の HOTA（全系列集計）。P-M2・P-M12 と系列で対にした bootstrap（12/11 と同じ 10,000回、seed 123）。
- 補助：第1候補を覆したときの救った／壊した、AssA、案0a の入力のずれ。
- 比較の条件：変えるのは手法1の重み（案A）または w（案0b）だけ。手法2の checkpoint（`e6892462…`）、閾値 0、FP32 の動き予測、GPU の割り当ては 12/11 と同じにする。

## 今回見えた方向性

推奨の順番：

1. **案0a**（GPU なし、半日以内）：手法2で手法1の入力のずれ方が変わるかを確かめる。案Aの前提の確認になる。
2. **案A**（一番安い接続学習。交互更新の1往復目にあたる）：train での推論から始める本筋と、val を2分割する安い版のどちらにするかを決めてから。
3. 余裕があれば **案0b** を対照として並べる（「覆す強さを下げただけ」と区別するため）。
4. **案B・案C** は水曜の MTG で、データと損失（MOSE のマスクか、DanceTrack の box か）と交互の粒度を先生とすり合わせてから spec にする。

水曜（12/23 10:00）までに現実的にできること：

- 確実：案0a の分析と、このメモの前提の整理（案B・C の論点）を MTG 資料に載せる。
- 条件付き：案A は、spec の承認が 12/20（日）までに出れば、実装半日＋GPU 9時間程度で 12/22（火）中に結果が出る見込み（未確認の見積もり。12/21 は中間発表）。val を2分割する安い版ならさらに短い。
- 無理：案B・案C の学習と評価。

## 次アクション候補

- 案0a の分析（Research Workspace 内のスクリプトで、既存の CSV と GT だけを使う）。
- 案A を進めるなら spec を作る（train での推論の可否、Dataset の変更範囲、比較の条件）。
- 水曜の MTG 資料に「接続学習の前提（データ・損失・区間長・勾配）」を1枚で載せ、案B・C の進め方を先生に確認する。

## Spec化候補

- 案A：「手法2入り SAM2 の出力の box で手法1をファインチューニングする」spec。承認が要るのは、外部リポジトリ（`Mamba_Trackers` の Dataset、SAM2 の評価スクリプトを train で回す部分）の変更と GPU の使用。
- 案B・C は、MTG で方針が決まってから。

## 未解決の問い（ユーザー・先生に決めてもらう点）

1. 案A を水曜前に進めるか。進めるなら、train での推論（本筋、GPU 約5時間）と、既存の val の出力を2分割して使う安い版のどちらにするか。
2. 案A の入力にする出力はどちらの経路か：手法1なし（P-M2）か、今の手法1入り（P-M12）か。前者は単純、後者は今の閉じたループに近い。
3. 案0b（w を下げる）を対照として回すか。val での調整になる点を許すか。
4. （先生に）案B・C のデータと損失：MOSE のマスクのままか、DanceTrack の box からの損失（外接矩形・擬似マスク）にするか。
5. （先生に）交互の粒度：10ステップ単位（1つの学習ループに両方を入れる、数日の実装）か、「相手を固定してデータを作り直す」粗い交互（案A の延長）でよいか。
6. SAMURAI＋手法2 についても手法2を学び直すか（案B の枠組みで KF を固定する形になる）。
7. 手法1の epoch100 がどのスクリプトで作られたか（`train_stateful.py` と見ているが未確認）。案A でファインチューニングの設定を揃えるために確かめる必要がある。

## 関連ファイル

- `.research/lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-18-mtg.md`
- `.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-11-method1-plus-method2-small-eval.md`
- `.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md`
- `.research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-11-method1-plus-method2-small-eval-spec.md`
- 手法1：`/mnt/HDD10TB-2/aburatani/2025_09_aburatani_Mamba_Trackers/ssm_tracker/`（`dataset/stateful_dataset.py`、`saved_ckpts/mamba_stateful_dancetrack/`）
- 手法2：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/short_clip_trainer.py`、`training/model/sam2.py`、`runs/short_clip/P0_bs_f8_e10/20261209T231210+0900_f1fa446/`
- 推論での選び方：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py`（560〜650 行あたり）
- 既存の出力：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211/`（`P-M12/samurai_mamba_stateful_small/*_candidate_debug.csv` など）

## 決定（2026-12-19、ユーザー）

- 案A は水曜（12/23）前に進める。学習データは DanceTrack train で推論して作る（本筋）。入力の経路は P-M12（併用のまま）。
- 案0b は案0a の結果次第にした。案0a の結果を見て、回さないことを提案した（P-M12 はどの w でも覆すと損になり、w を下げると P-M2 に近づくだけと見込めるため）。
- 手法1の epoch100 は 6/30 版の `train_stateful.py` で作った（確認済み）。学習データは train の 417本で、val は含まない。詳細は [案0a の実験ログ](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-19-m1m2-input-shift.md)。
- 案A の spec 案：[2026-12-19-method1-ft-on-m12-outputs-spec.md](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-19-method1-ft-on-m12-outputs-spec.md)（未承認）。
