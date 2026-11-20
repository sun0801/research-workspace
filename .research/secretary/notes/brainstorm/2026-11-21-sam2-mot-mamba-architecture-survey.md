---
date: 2026-11-21
project: sam2-mamba-motion-tracking
source_todo: null
topic: SAM2ベースMOTで中間区間の履歴を持つMambaの配置と検証
status: exploratory
tags: [brainstorm, research, sam2, mot, mamba, association, memory]
---

<!-- Codex（gpt-6.2-astra、reasoning effort high）が 2026-11-20 深夜に作成した調査報告。Codex の sandbox ではファイルを書けなかったため、最終メッセージを Claude Code が保存した。冒頭の要約は Codex の最終メッセージから。本文中の数値・論文の確認状況は Codex の記載のまま（Claude 側では未検証）。依頼文：今日の brainstorm「2026-11-20-mamba-temporal-claim-structure.md」の追記 23:37 を前提に、SAM2 を MOT に使う研究・物体ごとの再帰 state・配置案・安い検証を調べる。 -->

# SAM2ベースMOTで中間区間の履歴を持つMambaの配置と検証

## 要約（Codex）

**第一候補は、直近15フレームから外れたobject pointerをIDごとの小さなMamba stateに取り込み、再出現時に現在の検出と照合する案です。**  
最初の判別試験は、DanceTrackで正しい人物履歴を与えても、古いpointerが「本人と、すぐ隣にいる別人」を区別できるかどうかです。SAM2を再学習せずに試せます。  
最大のリスクは、pointerがマスク生成には役立っても人物識別には弱く、誤対応のたびに他人の外観を書き込むことです。既存のbbox動き予測、信頼時だけ更新するEMA、過去の良質な1枚を対照にします。  
現行A16の密なstateは、コードから計算すると64段だけで144 MiB、実際の3段合計で**576 MiB／物体**です。20体ならstateだけで11.25 GiBになるため、機構を調べる対照に位置づけます。

## 1. SAM2のどの履歴を補うのか

初出フレームを \(b\)、現在を \(t\) とします。初出に一度だけpromptを与え、順方向・stride 1の通常のSAM2を使う場合、条件フレームは期限なし、非条件の空間記憶は直近6フレーム、非条件のpointerは直近最大15フレームです。したがって、**初出を除き、空間記憶とpointerの両方から直接参照されなくなるのは \(b<s<t-15\) の区間**です。7〜15フレーム前にはpointerによる直接参照が残ります。また、直近特徴は過去に条件付けられているため、古い情報が間接的に残る余地もあります。手元のコードでは、評価時のstrideが広げるのは空間記憶の参照範囲で、pointerは1フレーム刻みです。追加promptやSAMURAIの記憶選別を使う実験では、実際に読んだフレーム番号を比較する必要があります。[SAM2の記憶選択処理](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:880)

この区間に狙いを絞る理由は手元の結果にもあります。MOSEの既存の事後解析では、不在7〜15フレーム後のA16−F0はJ&F **−3.5 pp**、記録された区間は **[−8.3, −0.5]** でした。一方、A16の動画平均はstate持ち越し77.95%、毎フレームreset 77.00%です。持ち越す方が平均で良くても、遮蔽後の本人を見つけるために古い履歴が使われたかは分かりません。A16対A8の既存specの判定とは独立に、**中間区間だけを消す試験**を置く理由です。[23:37の収束と事後解析](/mnt/HDD10TB-2/aburatani/research-workspace/.research/secretary/notes/brainstorm/2026-11-20-mamba-temporal-claim-structure.md)・[A16実験ログ](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-20-long-clip-state-usage.md)

## 2. SAM系をMOTに使った研究

| 論文・年・確認箇所 | 構成と失敗への対処 | 本文で確認した結果 |
|---|---|---|
| **SAM2MOT: A Novel Paradigm of Multi-Object Tracking by Segmentation**（AAAI 2026）。Cross-object Interaction、Trajectory Manager System、Tables 1–3、Limitation。[本文](https://ojs.aaai.org/index.php/AAAI/article/download/37455/41417) | 各IDのSAM2マスクから追跡boxを生成。検出boxとHungarianで照合し、既存マスクが覆っていない高信頼の未対応検出から新規IDを開始する。誤った初期promptは偽トラックとして残りやすい。マスクが大きく重なる場合はlogitの履歴を使い、混同した側の記憶書込みを除外する。 | DanceTrack **test** でCo-DINO-LはHOTA 75.5／AssA 71.3／IDF1 83.4、Grounding-DINO-Lは75.8／72.2／83.9。BDD100K-MOTの8クラス・Co-DINO-LはMOTA 57.5／IDF1 70.8／IDSW 5,587。物体数別FPSは同論文では未確認。 |
| **SAMIDARE: Advanced Tracking-by-Segmentation for Dense Scenarios**（CVPR Workshops 2026）。§§3.2–3.4、4.1–4.5、Tables 1–3、失敗例の図。[本文](https://arxiv.org/html/2604.22162v1) | SAM2MOTに、密集度に応じたマスク再生成と選択的な記憶更新を追加。奥の選手のマスクが手前の選手まで広がると、信頼度だけでは書込みを止める側を取り違える。現在のマスク、最後に対応した検出box、画面外トラックの順に照合し、最後まで余った検出から新IDを作る。画面外扱いの間はマスク生成も省く。 | SportsMOT用YOLOX-Xを固定。**val**でSAM2MOT→SAMIDAREのHOTA 83.7→86.2／IDF1 82.9→87.1。**test**では76.4→77.3／76.5→78.6。再出現した人に新IDを振る失敗を扱う直接の比較対象。 |
| **LiAM-SAM: Lifecycle-Aware Memory for Robust SAM2-Based MOT**（arXiv 2026）。§§3–4、Tables 1・5、補足の実行時間分析。[本文](https://arxiv.org/html/2609.28078v1) | 重なった他IDを負の点として与える初期化、動き・幾何による補正、ID別の参照記憶を組み合わせる。重複した新規登録、接触中の記憶汚染、再入場時の参照不足を区別している。主設定はデータに合わせて学習したRF-DETR-Lと、凍結したSAM2.1-large。 | DanceTrack **test** でHOTA 79.55／AssA 72.59／IDF1 83.6。Table 5の**val・A100・深度なし**では、4体→30体で通常版 **5→2 FPS**、空間tokenを削減した版 **10→5 FPS**。履歴を小さくしても、物体ごとのattentionと復号は残る。 |
| **SAM2Auto: Auto Annotation Using FLASH**（arXiv 2025）。§III、§IV-B/D、Table V。[本文](https://arxiv.org/pdf/2506.07850) | 自動アノテーションを目的に、SMART-ODで候補を生成し、FLASHが検出とマスク伝播でIDをつなぐ。完全遮蔽時に出力を出さない設計は、boxの連続性を求める評価で不利になる。 | **MOT17 private**で全自動のSAM2AutoはHOTA 40.5／IDF1 50.0、別途用意した検出を与えるFLASHは43.4／56.5。検出入力が違うため、この差を記憶の差には帰せない。 |

**SAMURAI++** の *Extending Segment Anything Model 2 to Multi-Object Tracking by Optimizing Hierarchical Trajectory Memory*（CVPR Findings 2026）は関連候補です。会議の書誌・要旨まで確認しましたが、本文・結果表・公式実装は**未確認**です。MOT17の数値や長期記憶の内部規則は採用していません。[会議記録](https://openaccess.thecvf.com/content/CVPR2026F/html/Yang_Extending_Segment_Anything_Model_2_to_Multi-Object_Tracking_by_Optimizing_CVPRF_2026_paper.html)

手元でも物体数の影響は大きく、Hiera-tiny・A4000・初出GT boxの手法1は、4人の系列で6.07 FPS、20人で1.72 FPSでした。別のHiera-large・13体・101フレームの測定では、まとめてforwardすると6.23 FPS／4.03 GiB、逐次forwardでは1.18 FPS／3.26 GiBです。したがって人数別に**FPSとピークVRAMの両方**が必要です。また、これらは初出の正解を与えた速度試験で、新規出現の検出やID回復の根拠には使えません。[tinyの速度計測](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-10-26-view-speed-memory-benchmark.md)・[13体の構成比較](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-09-08-sam2mot-a1-instance-mode-vram.md)

## 3. MOTが物体ごとに運ぶ情報

| 論文・年・確認箇所 | stateの単位と遮蔽中の扱い | 学習区間と今回の比較点 |
|---|---|---|
| **Samba: Synchronized Set-of-Sequences Modeling for Multiple Object Tracking**（ICLR 2025）。§§4.2–4.3、Table 4。[本文](https://proceedings.iclr.cc/paper_files/paper/2025/file/4a32a646254d2e37fc74a38d65796552-Paper-Conference.pdf) | track queryとbbox位置符号を入力し、trackletごとのSSMを物体間で同期。MaskObsは低信頼の観測入力項を消す。過去stateの遷移と他軌跡の影響は残り、lost判定までは更新が続く。 | 長区間設定はforward 10枚、勾配は末尾5枚。物体別SSMと低信頼時の入力遮断は既出。今回問える差は、SAM2が直接読まなくなった区間がID識別に効くか。 |
| **MambaTrack: A Simple Baseline for Multiple Object Tracking with State Space Model**（Xiaoら、arXiv 2024）。§§4.3–4.5、5.2。[本文](https://arxiv.org/html/2408.09178) | 過去窓のbbox差分を双方向Mambaで符号化し、予測boxと検出をIoUで対応付ける。lost中は自己予測を窓へ足して補間する。 | 最大look-backは差分10トークン。観測済みの窓を再符号化する手法で、1ステップずつstateを継続する手法1の対照になる。 |
| **TrackSSM: A General Motion Predictor by State-Space Model**（arXiv 2024）。§§III-A–D、IV-A–C、公式`BYTETracker.py`。[本文](https://arxiv.org/html/2409.00487)・[公式コード](https://raw.githubusercontent.com/Xavier-Lin/TrackSSM/main/tracker/BYTETracker.py) | bboxと差分をMambaで符号化し、Flow-SSMで次位置を回帰。公式コードではtrackedとlostをまとめて予測し、予測boxと差分を各履歴に追加。再対応時に末尾を観測値で修正する。 | 学習入力は5フレーム。デコーダ内の状態遷移と、動画全体をまたいで運ぶキャッシュは区別が必要。ByteSSMはMOT17 testでHOTA 61.4／IDF1 74.1。同条件の元のByteTrackをわずかに下回る。 |
| **MOTR: End-to-End Multiple-Object Tracking with Transformer**（ECCV 2022）。§§3–4、Table 6b。[本文](https://arxiv.org/pdf/2105.03247v4) | 既存IDはtrack queryを伝播し、新規はdetect queryから開始。連続してexit閾値を下回ったqueryを除去する。 | クリップ長を2→3→4→5と延ばす。queryの再帰だけでどこまで識別できるかを見る基準。 |
| **MeMOTR: Long-Term Memory-Augmented Transformer for Multi-Object Tracking**（ICCV 2023）。§§3–4.2。[本文](https://openaccess.thecvf.com/content/ICCV2023/papers/Gao_MeMOTR_Long-Term_Memory-Augmented_Transformer_for_Multi-Object_Tracking_ICCV_2023_paper.pdf) | IDごとの長期特徴を移動平均で保持し、隣接観測と統合。低信頼ならtrack embeddingと長期記憶の更新を止める。DanceTrackのinactive猶予は30フレーム。 | DanceTrackの学習は2→5枚、MOT17は2→4枚、サンプル間隔1〜10。**信頼時だけ更新するEMA**をMambaと同じ入出力で比較する根拠になる。 |
| **Multiple Object Tracking as ID Prediction**（MOTIP、CVPR 2025）。§§3.2–3.4、4.2、補足B.1。[本文](https://openaccess.thecvf.com/content/CVPR2025/papers/Gao_Multiple_Object_Tracking_as_ID_Prediction_CVPR_2025_paper.pdf)・[補足](https://openaccess.thecvf.com/content/CVPR2025/supplemental/Gao_Multiple_Object_Tracking_CVPR_2025_supplemental.pdf) | 過去T枚の検出特徴にID埋め込みを付け、現在の検出に既存IDまたは新規を予測。学習時に連続tokenの除去とID交換を行い、欠測・誤履歴を模擬する。明示履歴の保持量は観測数に比例する。 | DanceTrackはT=29、SportsMOTはT=59。現在込み30／60枚を間隔1〜4でサンプルし、DETRに勾配を戻すのは4枚。古い特徴を直接参照する比較相手になる。 |

SAM2に再帰記憶を入れること自体にも先例があります。*SAM 2: Segment Anything in Images and Videos*（2024、Model Architecture・付録Table 11）は、記憶特徴をGRUへ通す実験で、LVOSv2の小幅改善を除いて改善を認めていません。Chenの修論 *Toward Reliable Video Object Tracking and Segmentation Leveraging SAM2*（2025、第5章・Table 5.5）では、SAM2-tinyのMOSE J&Fはlocal baseline 71.0、Mamba記憶71.4、再出現データ追加版71.3、公式モデル71.8です。従って研究上の差は、**どの時期の、どの物体の情報が、どの誤対応を防いだか**に置くのが妥当です。[SAM2本文](https://arxiv.org/html/2408.00714v2)・[KTH修論本文](https://kth.diva-portal.org/smash/get/diva2%3A1988427/FULLTEXT01.pdf)

検索型の対照も一種類ではありません。*SAM2Long: Enhancing SAM 2 for Long Video Segmentation with a Training-Free Memory Tree*（ICCV 2025、§3）は複数のマスク履歴を分岐・枝刈りします。*A Distractor-Aware Memory for Visual Object Tracking with SAM2*（CVPR 2025、§3）は初回に加え、紛らわしい物体を背景として正しく捉えた時点を保持します。*HiM2SAM: Enhancing SAM2 with Hierarchical Motion Estimation and Memory Optimization towards Long-term Tracking*（2025年公開稿、memory optimization節）は短期のmotion filterと長期のdistance filterで記憶を選びます。第一候補に対して最も安くて厳しい対照は、**同じ予算で過去の高信頼pointerをそのまま保持する方法**です。[SAM2Long本文](https://arxiv.org/html/2410.16268)・[DAM4SAM本文](https://arxiv.org/html/2411.17576)・[HiM2SAM本文](https://openreview.net/pdf/875c590147bb4c53f8b65284024e9b5771241f73.pdf)

*Memory as Dynamics: Learning Reliability-Guided Predictive Models for Online Video Perception*（ICML 2026）は、公式リポジトリのTraining・Acknowledgementsで、凍結SAM2にMambaによる予測promptを学習し、長期記憶管理にHiM2SAMを使うことを確認しました。論文本文・定量値は今回**未確認**です。[公式実装](https://github.com/minwookim01/memory-as-dynamics)

## 4. 配置の4案

| 案 | 持てる情報・人数に対するコスト | 遮蔽中の更新 | 改修量・VOSで分かる範囲 |
|---|---|---|---|
| **A　窓外のobject pointerをID別Mambaに入れ、検出と照合** | 姿勢・向きなどpointerに残る外観。速度や局所形状は保証されない。1層・入力幅128の例で**18 KiB／ID**。N個のIDとD個の検出の全照合はO(ND)。検出ごとのpointer生成にも復号費用がかかる。 | 観測時に信頼性を記録し、その観測が直近15枚から外れたときだけ書く。現在が遮蔽中でも、今ちょうど窓外へ出た過去の正常観測は書ける。完全凍結の条件ではSSMとcausal convの両方を止める。 | **中**。SAM2のpointer出力とMambaCell、追跡側のID管理を再利用。MOSEでは再出現時の本人特徴の順位を検証できる。照合にだけ使う段階ではJ&Fは変化しない。 |
| **B　マスク由来bboxの動きをID別stateで予測（手法1）** | 軌道・サイズ・変位。外観は持たない。state O(N)、全照合O(ND)。既存checkpointがあり、等速・KF・固定窓との比較が容易。 | 手元の実装は受理した観測で1回進み、予測を読むだけではキャッシュが進まない。欠測中の自己予測再入力は別条件にする。 | **小**。保存検出を読む入口と`all/trusted`更新がある。MOSEでは中心誤差、マスク候補順位まで。交差時のID維持はMOTで測る。MambaTrack／TrackSSMとの重なりが大きい。 |
| **C　デコーダ入口のマスごとにstateを置く（現行手法2）** | 局所外観と境界を保持できる。状態量は解像度×人数に比例。64段単独で144 MiB、A16の3段で**576 MiB／ID**。 | 更新すると遮蔽物の特徴が入り、凍結すると古い位置に残る。位置合わせによるstate輸送と、観測の書込み停止を別々に操作する。 | **MOSEでは小、多ID化は大**。既存重みで再出現J&Fとresetを比較できる。SAM2原論文のGRU、KTH修論が再帰的な視覚記憶の対照。 |
| **D　バンクから外れるマスク付き特徴を、物体内2×2の再帰tokenに圧縮** | マスク内部の色・形の変化を粗く保持。bbox相対座標を使えば移動後も参照しやすい。Aと同じ幅で4区画なら**72 KiB／ID**＋読出し4 tokens。pooling時は元特徴を読む。 | 空区画・低信頼・他人と重なった区画を更新しない。別人を高信頼で含むマスクや、人物の回転で区画が入れ替わる場合は弱い。 | **中〜大**。SAM2の空間記憶・位置符号・attention入力に変更が要る。MOSEで局所外観とマスク回復を検証しやすい。KTH修論、DAM4SAMのアンカー、LiAM-SAMの空間token選別が近い。 |

**Aで特に重要なのは、現在の候補pointerの作り方です。** 各検出boxを独立したpromptとして、共有画像特徴から候補pointerを一度だけ作ります。過去IDの記憶で既に追跡したマスクを候補にすると、「その人に似ている」のか「そのIDで生成したから似ている」のかを分けられません。全候補を採点し、対応が決まった後に受理観測を一度だけ登録します。また、手元のSAM2では物体不在時に`no_obj_ptr`を混ぜる経路があるため、これを人物の外観として書き込まない扱いが必要です。[pointer生成と不在処理](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/sam2_base.py:726)・[既存のID別対応付け](/mnt/HDD10TB-2/aburatani/2025_09_aburatani_Mamba_Trackers/ssm_tracker/track_utils/stateful_tracker.py)

容量は**推論時の追加stateテンソルのみ**の試算です。手元のMambaCellはSSMをfp32、convを計算dtypeで持ちます。convをbf16、state幅16、conv幅4とすると、Cの1段は `H × W × 2C × (16×4 + 4×2)` bytes／物体。64²・幅256で144 MiB、128²・幅64で144 MiB、256²・幅32で288 MiBです。A・Dの試算も同じdtypeを使っています。SAM2本体、直近窓、遅延バッファ、勾配、割当行列、allocatorは別です。[MambaCellとPyramidAdapter](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/modeling/temporal_adapters.py)・[A16が継承する3段設定](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/configs/sam2.1_training/short_clip/A_v3.yaml)・[手法1の観測更新契約](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/utils/mamba_stateful_motion_filter.py)

## 5. 各案を最も安く判別する試験

以下は**未実施のGPU時間見積もり**です。根拠は、手元のtinyが5,516フレームで約2.95 FPS、MOSEの既存評価が21,919対象フレームで約80分、16枚学習が約1.9秒／更新だったことです。とくにAは検出ごとの追加復号があるため、最初の100フレームで予算を補正します。[MOT速度ログ](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-10-26-view-speed-memory-benchmark.md)・[MOSE速度ログ](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-20-long-clip-state-usage.md)

| 案 | 最初の試験・予算 | 判断材料 |
|---|---|---|
| **A　pointer** | DanceTrackの交差あり・少ない系列から計2,000〜4,000枚を事前選定。検出単独pointerの抽出 **0.5〜2 GPU時**。キャッシュ後のcosine・最新値・EMA・過去1枚はCPU、小型Mambaと同幅GRUの学習は **0.2〜1 GPU時**。trainで学習しvalで判別。 | 初回・直近・現在の候補・位置事前分布を固定。正解の人物履歴を与えても、古い履歴で「本人スコア－最も似た他人のスコア」とtop-1正答率が改善しなければ、Aの統合を見送る。正解履歴では勝ち、実履歴で消えるなら、次に調べるのは誤書込み。 |
| **B　bbox動き** | 保存検出と予測ログで、最終観測、等速、KF、既存state carryを同じ割当器で再生。ログが足りれば **0 GPU時**、Mamba推論のみなら **0.1〜0.5 GPU時**。 | 次位置の誤差が縮んだ同じ交差イベントで、元IDへの復帰率とAssAも上がるか。位置だけ改善するなら、BはAに足す動き情報として残す。 |
| **C　密なstate** | 既存F0・A16・resetログの再集計は **0 GPU時**。不足分はMOSE tuning 25動画程度で持ち越し・reset各1 pass、**計0.5〜1 GPU時**。採用候補になった場合の1／4／8体の容量測定は **0.1〜0.3 GPU時**。 | 毎フレームresetに加え、中間区間だけ消した条件で再出現後J&Fが悪化するか。長い不在でF0に劣り、目標人数で容量制約も超える場合は、MOT用の追加学習を見送る。 |
| **D　4区画token** | 同じ候補群に、古い高信頼マスク1枚と2×2局所特徴を使う。Aの画像passに同乗できれば追加 **0.1〜0.5 GPU時**、再抽出なら **0.5〜2 GPU時**。差が出た場合に限り200〜500更新とMOSE 25動画評価で **0.5〜2 GPU時**。 | Aで区別できなかった人物を4区画で分けられるか。正解マスクでだけ勝つ場合は書込み品質が律速。推定マスクでも同じ4枠の検索に勝つ場合にbank統合へ進む。 |

**採否を分ける条件は三つです。**

1. **古い履歴を使える長さで学ぶ。** 初期stateを毎回空にして16枚だけ学ぶと、Aの中間区間には書くものがほぼありません。凍結特徴の32〜64枚以上の系列を作り、中間区間の書込みまで勾配を通す条件を設けます。長くforwardして末尾だけ逆伝播する設定では、古い観測を書き込む方法に学習信号が届くかを別に確認します。
2. **履歴の存在と、変化の順序を切り分ける。** 初回・直近・現検出を固定し、古い自ID履歴あり／なし、古い履歴の順序シャッフル、別IDの履歴への置換を比べます。順序を崩しても同じなら、「古い姿の実例が役立つ」とは言えても、「途中の変化をMambaが学んだ」という根拠にはなりません。
3. **最後は検出付きの閉ループMOTで判定する。** 検出・出生・消滅・閾値を固定し、HOTA、AssA、IDF1、IDSWとともにDetA、FP、FNを報告します。再出現は「元IDに復帰／他人のID／新ID／未検出」に分けます。track ageと不在長を区別し、7〜15、16以上の各区分のイベント数と系列数も示します。手元のSAM2には初出GT boxを読む入口があり、Mamba_Trackersには保存検出から追跡する入口があります。一次選別後の5系列×2条件は**2〜5 GPU時**が目安です。[SAM2の初出GT読込](/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/scripts/main_inference_mot.py:97)・[保存検出からの追跡](/mnt/HDD10TB-2/aburatani/2025_09_aburatani_Mamba_Trackers/ssm_tracker/track_stateful.py)

**最初に比較する組合せは、Bの既存動き予測と、Aの正解履歴を使った識別試験です。** これで、似た人物の交差に「位置だけで解ける事例」「古いpointerで初めて解ける事例」「pointerでは解けない事例」が実際にどれだけあるかを見られます。2番目が十分あればA、3番目を局所特徴で救えるならDが次の候補です。高信頼な過去1枚で同じ利得が出るなら、23:37の方針どおり記憶選別とstrideを優先して比較し、密なstateの学習に進む前に判断できます。