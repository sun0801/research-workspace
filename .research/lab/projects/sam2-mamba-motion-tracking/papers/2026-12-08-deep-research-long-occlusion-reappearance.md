> 生成元：ChatGPT Deep Research（2026-12-08）。11/27 MTG の宿題「同じ問題意識（長く隠れた後の再出現）を持つ先行研究と、既存手法のアプローチを調べる」のため、12/8 の brainstorm（[主張の軸](../../../../secretary/notes/brainstorm/2026-12-08-mamba-claim-axis.md)）で決めた主張の軸（3 統合）に合わせて、Claude Code との会話で作ったプロンプト（末尾の付録）で実行した。以下はレポート本文をそのまま保存したもので、内容は書き換えていない。本文中の `citeturn...` は ChatGPT 内部の引用マーカーで、URL には解決できない。数値・採録状況・数式を使う際は一次資料で再確認すること。

# SAM2 系の多物体追跡における長い遮蔽後の再出現 — 先行研究, 記憶への書き込み制御, データセット特性

## 結論

- **既存研究で既に行われている部分はかなり多い**. 長時間消失を MOT 内の問題として扱うこと, ID ごとの長期 state / memory を持つこと, 低信頼時にその state の更新を止めること, Mamba/SSM で track history を圧縮すること, SAM2 の誤った履歴による drift を memory management で抑えることは, それぞれ Quo Vadis, MeMOTR, SambaMOTR, SAMURAI/DAM4SAM, Memory as Dynamics に先例がある. citeturn932537search3turn932537search10turn133269search0turn532610search4turn532610search5turn133269search2
- とくに **「ID ごとの Mamba state を持ち, 見えないときには observation を state に入れない」だけなら SambaMOTR の MaskObs と非常に近い**. SambaMOTR は tracklet ごとの SSM に対して detector confidence が閾値以下なら入力項をゼロにする. したがって, これ自体を中心 novelty に置くのは危険である. citeturn285999view1turn285999view2
- **SAM2 + Mamba + reliability under occlusion** も Memory as Dynamics で既に存在する. ただし同論文は SOT/VOS が中心で, reliability-aware fusion により予測 memory の悪影響を抑えるものであり, MOT の ID 再同定, ID ごとの memory contamination, 遮蔽長別の ID 保持を直接解く論文ではない. citeturn133269search2turn133269search3
- 残る有力な差分は, **SAM2-MOT において ID ごとの identity state と SAM2 の外部 memory への書き込みを一体として制御し, wrong-person contamination を直接防ぎ, 長い gap 後の ID recovery を長さ別に評価すること**である. これは SambaMOTR の observation masking と Memory as Dynamics の predictive-prior suppression の単純な組合せとは異なる設計にできる.
- 長い再出現は ReID だけの問題ではない. Quo Vadis は trajectory forecasting, MotionTrack は motion-based refinding, MeMOT/MeMOTR/SambaMOTR は track memory により, **外部 ReID モジュールを必須とせず MOT 内部で再出現を扱っている**. 一方 TrackFormer はこの機能を明示的に "track query re-identification" と呼び, 短期に限定している. citeturn932537search3turn932537search10turn328917search2turn328917search8
- 低信頼時の書き込み停止は, MeMOTR と SambaMOTR では **手設計の confidence threshold**, DAM4SAM では empty-mask と複数の固定閾値, SAMURAI では固定閾値による memory frame 選択である. 「遮蔽か否かを学習して write/no-write を決める」こと自体は, 調査した主要 MOT 文献では一般的ではない. citeturn328917search6turn285999view1turn287544search1turn996363search0
- さらに重要なのは, **これらの論文の多くが gate の全体 HOTA/IDF1 への寄与は ablation する一方, GT 遮蔽区間で gate が本当に閉じているかを直接測っていない**ことである. SambaMOTR の MaskObs ablation は明確だが, "occlusion frames における gate precision/recall" は報告されていない. citeturn285999view1
- DanceTrack, MOT17, MOT20, SportsMOT の **同一定義による occlusion-gap 分布を横断的に報告した一次研究は確認できなかった**. SportsMOT 論文の比較表は規模を比較するが, 同じ visibility/gap 定義で occlusion rate を比較してはいない. citeturn932537search42turn699797search7
- したがってユーザーの 21/40/53/24% は独自性のある dataset analysis になり得るが, **MOT17/20 と DanceTrack/SportsMOT で occlusion 定義が異なるうえ, MOTChallenge は FOV 再入場を原則新 ID にするため, 単純な絶対値比較は不可**である. citeturn932537search1turn932537search47
- 方向性としては, MOT20 が極端な密集を対象とするため MOT17 より高い, DanceTrack/SportsMOT が主として motion/appearance の難しさを狙うというユーザー分析は公式の dataset design と矛盾しない. ただし, 既存文献が同じ統計を報告しているわけではない. citeturn932537search0turn932537search2turn573938academia5

## 本表 A — 長い遮蔽・再出現に対するアプローチ

下表の「不足」は, 原則として論文が扱っていない点を記したものであり, 著者が明示した limitation と調査者の比較判断を分けた. arXiv ID を一次資料で確認できなかったものは未確認とした.

| 系統 / 論文 | 採録・実装 | memory/state の単位と更新 | 遮蔽・再出現への処理 | 長さの上限・データセット依存 | データセットごとの効き方 | 遮蔽別評価 / ablation | 本主張に対して残る不足 |
|---|---|---|---|---|---|---|---|
| **Trajectory forecasting — Quo Vadis: Is Trajectory Forecasting the Key Towards Long-Term MOT?**, NeurIPS 2022 | NeurIPS 2022 proceedings. citeturn932537search3turn932537search14 | lost target の将来位置を BEV 上で複数予測し, 再出現 detection の探索空間を絞る. appearance memory の保持ではない. | 長時間遮蔽を論文タイトルと問題設定で明示. ReID だけでなく motion future により再接続する. | 時間 gap を秒単位で扱うため, 固定 memory window より明示的に long-term. | MOTChallenge では >2 s の gap を持つ track が約19.4%と報告し, BDD100K/KITTI より長期 gap が多いと分析. | **ID recall を遮蔽時間 0–1, 1–2, 2–3, >3 s の bin で提示**. SOTA tracker は <1 s で約半数を接続する一方, >3 s では 10% 未満という分析. citeturn725154view0turn725154view1 | identity state や memory write contamination を扱わない. SAM2 ではない. |
| **Motion refinding — MotionTrack**, CVPR 2023 | CVPR 2023, CVF Open Access. citeturn152217search9turn328917search2 | 過去 trajectory から long-term motion をモデル化し, interrupted track を detection に再接続する Refind Module. | extreme occlusion を明示し, appearance ReID に依存しない motion-based refinding を提案. | fixed-window SAM2 memory とは別系統で, track history を使う. | MOT17/MOT20 で評価. crowd/occlusion 下での motion association が対象. citeturn328917search2 | 本調査で一次資料から occlusion-length bin の数値は確認できず. | appearance / identity memory contamination を扱わない. |
| **Long spatio-temporal memory — MeMOT**, CVPR 2022 | CVPR 2022, code 公開あり. citeturn932537search10 | **tracked object ごとの memory row** を持ち, Memory Encoder が長い履歴を集約, Decoder が detection と association を同時実行. | object が一時的に現れない slot を含む履歴から, 後の reappearance を association. 外部 ReID を別タスクとして切り離していない. | 実装上は有限 memory だが, 短い直近窓だけより長期. | MOT17 等. | long-term memory の有効性は評価するが, Quo Vadis 型の gap-length ID recall はない. | write gate が occlusion-aware ではない. memory size も大きい. |
| **Query ReID — TrackFormer**, CVPR 2022 | CVPR 2022, CVF. citeturn328917search8 | inactive track query を短期間保存して classification score が戻れば復活. | 論文自身が **track query re-identification** と呼ぶ. | supplement では patience 約5 frames, score threshold 0.4 の設定. 長い移動後は query の spatial prior が制約になると認識. citeturn328917search7 | MOT17. | re-identification を加えると IDF1 が約+1.4 point, MOTA はほぼ不変という ablation. citeturn328917search9 | 長期遮蔽向けではなく, ID state 圧縮なし. |
| **Per-ID long-term memory with confidence freeze — MeMOTR**, ICCV 2023 | ICCV 2023, official IEEE/CVF source, code 公開. citeturn723025search0turn723025search2 | 各 trajectory に track embedding \(E\) と long-term memory \(M\). 基本更新は \(M^{t+1}=(1-\lambda)M^t+\lambda O_t\), 論文設定 \(\lambda=0.01\). citeturn493562view2 | **confidence \(c_t>\tau_{\rm next}\) のときだけ \(E,M\) を更新, それ以下は freeze**. これは本提案に最も近い先例の1つ. citeturn328917search6 | \(\tau_{\rm miss}\) は DanceTrack 30, MOT17 15, BDD100K 10 など dataset 別. confidence thresholds は 0.5. citeturn328917search6 | dataset dynamics に応じ miss buffer を調整. | memory/update ablation はあるが, 「GT 遮蔽中に freeze が何%発火したか」の直接測定は確認できず. | Mamba/SSM ではない. write criterion は固定 confidence. SAM2 memory との干渉を扱わない. |
| **Per-track SSM — SambaMOTR**, ICLR 2025 | ICLR 2025 proceedings, arXiv **2410.01806**, official code. citeturn133269search0turn133269search1 | trajectory ごとに selective SSM/Mamba state. MaskObs は \(\bar A_t h_{t-1}+\bar B_t x_t\,1[\mathrm{conf}(x_t)>\tau]\). citeturn285999view1 | **低 confidence observation を state update の入力から除外**. ただし state 自体は \(\bar A_t h_{t-1}\) で時間発展するため, 厳密な "state freeze" ではない. \(\tau_{\rm mask}=0.5\) の手設計閾値. citeturn285999view1turn285999view2 | lost tolerance \(N_{\rm miss}\) は DanceTrack 35, BFT 20, SportsMOT 50. SSM は過去を fixed FIFO ではなく state に圧縮. citeturn285999view2 | dataset dynamics に応じ \(N_{\rm miss}\) を変える. | Table 4: SSM baseline HOTA 63.5, AssA 53.8, IDF1 67.0 → **+MaskObs HOTA 64.8, AssA 54.3, IDF1 68.1**. さらに Sync/longer training で 67.2/57.5/70.5. citeturn285999view1 | **「ID-wise Mamba + low-confidence no-write」だけではほぼ重複**. GT 遮蔽を用いた gate correctness, SAM2 memory contamination, post-gap ID retention は未評価. |
| **ID prediction — MOTIP**, CVPR 2025 | CVPR 2025, CVF. citeturn723025search4turn723025search5 | historical trajectory tokens と learnable ID embeddings を用い association を ID prediction として学習. | long history から identity を予測するが, explicit occlusion write gate は主目的でない. | context window に依存. | DanceTrack 等で高い association accuracy. DanceTrack test HOTA 69.6, AssA 60.4, IDF1 74.7 が報告される. citeturn723025search7 | 通常の HOTA/AssA/IDF1, gap-length 別ではない. | "見えない間の write contamination" を直接モデル化しない. |
| **Occlusion-aware association — OA-SORT**, CVPR 2026 | CVPR 2026, CVF. citeturn932537search8 | OAM で occlusion を推定, association を調整し, BAM で不安定な KF update を抑制する training-free plugin. | 遮蔽を明示的に観測して motion update/association を補正. | trajectory buffer 系. | DanceTrack, SportsMOT, MOT17 で評価. DanceTrack test HOTA 63.1, IDF1 64.2. citeturn932537search8 | occlusion-aware module の全体指標への寄与を評価. | long disappearance 後の identity recovery 専用ではなく, appearance/state memory の write gate ではない. |
| **SAM2 基礎 — SAM 2**, 2024 | Meta FAIR paper, arXiv **2408.00714**, official code. citeturn532610search0turn532610academia10turn532610search9 | streaming memory attention. official code の `num_maskmem=7` は **input/conditioning 相当1 + previous 6** の既定説明. `max_obj_ptrs_in_encoder=16`. citeturn702744search0turn702744search2 | 標準機構には confidence に基づく "この frame は書かない" hard write gate はない. recent non-conditioning memories を利用. | mask memory は短い fixed recent window. object pointer は最大数で制限. condition frames は別扱い. | SA-V / VOS 中心で MOT ID metric ではない. | long-gap ID retention は評価対象外. | 「15 previous pointer を必ず保持」と一般化するのは不正確. current official implementation は `max_obj_ptrs_in_encoder=16` であり, 実際の本数は available frames と設定に依存. citeturn702744search2turn702744search4 |
| **Motion-aware memory selection — SAMURAI**, TIP 2026 | IEEE TIP 2026, arXiv **2411.11922**, official code. citeturn532610search4turn532610academia11turn996363search3 | SAM2 の候補 history から predicted IoU/Mask score, object score, Kalman-consistency を使い memory frames を選択. Kalman score は predicted box と mask の IoU. citeturn996363search0 | \(s_{\rm mask}>\tau_{\rm mask}, s_{\rm obj}>\tau_{\rm obj}, s_{\rm kf}>\tau_{\rm kf}\) を全て満たす候補のみ conditioning memory に採る. **固定閾値の read/select policy** であり, recurrent state への learned write gate ではない. citeturn996363search0 | fixed recent memory の弱点と occlusion/drift を動機にする. | SOT benchmark 中心. | memory selection ablation はあるが MOT gap-length ID 指標ではない. | wrong-target memory を抑える考えは既存. ただし per-ID learned temporal state はない. |
| **Dual memory management — DAM4SAM**, CVPR 2025 | CVPR 2025, CVF/project code. citeturn532610search5turn532610search6 | RAM 3 slots + DRM 3 anchor slots + initial memory. RAM は FIFO recent appearance, DRM は distractor-resistant anchors. citeturn287544search1 | empty target mask のとき RAM/DRM を更新しない. 通常 RAM は \(\Delta=5\) frame ごと. DRM anchor は bbox ratio, predicted IoU>0.8, recent mask-area median との差<0.2 等の **固定ルール**. citeturn287544search1 | short-term recent + long-lived anchor を組み合わせる. | distractor-heavy DiDi benchmark. | Table 1: SAM2.1 Quality .649 → present/no-absence update .665 → sparse \(\Delta=5\) .667 → DAM4SAM .694, Robustness .887→.903→.914→.944. citeturn287544search3 | "見えないとき書かない" は既にかなり明示的. ただし SOT, hand rule, ID competition なし. |
| **Reliability-guided predictive Mamba memory — Memory as Dynamics**, ICML 2026 | ICML 2026, PMLR 306, Minwoo Kim & Sang Min Yoon, official code. citeturn133269search2turn133269search3 | frozen SAM2 系に state-space predictive dynamics を追加し, latent memory future を予測. official code は Mamba-based predictive dynamics を実装. | reliability-aware fusion により occlusion/rapid motion 時の unreliable prediction を抑え, prediction-induced state contamination と irreversible drift を問題化. citeturn133269search2 | long-term memory management と predictive state を併用. | SOT/VOS で評価, post-occlusion recovery 改善を主張. MOT ではない. | **今回, PMLR 一次本文から exact threshold, gap-bin table の数値を再確認できなかったため, 第三者抽出値は結論に用いていない**. | SAM2+Mamba+reliability まで既存. ただし per-MOT-ID write control, competing identities, IDF1/AssA, wrong-person memory の因果評価は残る. |
| **SAM2 MOT — SAM2MOT**, AAAI 2026 | official repo が 2025-11-08 に AAAI 2026 acceptance を明記, arXiv **2504.04519**, authors Jiang et al. citeturn268479search1turn268479academia7 | SAM2 の object propagation を MOT に展開し, trajectory manager と cross-object interaction module を追加. | cross-object interaction により occlusion を扱う. | SAM2 memory の制約を引き継ぐが trajectory lifecycle を別管理. | DanceTrack, UAVDT, BDD100K. DanceTrack で従来法比 +2.1 HOTA, +4.5 IDF1 を報告. citeturn268479academia7 | HOTA/IDF1/AssA/IDSW 等の MOT metric. **遮蔽長別 ID retention は報告されていない**. | SAM2-MOT の ID consistency 改善は既存だが, long-gap-specific memory-write analysis は残る. |

この系統比較から見ると, 指導教員の「state を持ち越すだけでは再出現を明示的に扱っていない」という指摘は重要である. MeMOTR や SambaMOTR は単に memory を持つだけでなく, **いつ observation を state に反映するか**まで設計している. また Quo Vadis や MotionTrack は **再出現時の search/relink operation 自体**を明示する. 従って, feature-map 各位置の Mamba state をフレーム間で持ち越すだけでは, この先行研究群との差は弱い. citeturn328917search6turn285999view1turn932537search3turn328917search2

一方, MOT における「長い遮蔽 = 外部 ReID」という二分法は成立しない. TrackFormer のように内部処理を re-identification と呼ぶ手法はあるが, MeMOT/MeMOTR/SambaMOTR は object memory, Quo Vadis/MotionTrack は trajectory dynamics によって MOT 自体の association problem として解いている. つまり論文では, **"ReID を使わない" より "appearance-only ReID では長期 gap を十分に解けないため, identity memory / motion / state を MOT 内に統合する"**という位置づけの方が先行研究に整合する. citeturn932537search10turn932537search3turn285999view3

## 書き込み制御 B — 遮蔽中・低信頼時に何を止めているか

ここでは **state 書き込み停止**, **memory 候補の read selection**, **出力 suppression**, **track を alive に保つだけの処理**を区別した. これらを同じ "memory gating" と呼ぶと novelty claim が不正確になる.

| 手法 | 制御対象 | ルール | 手設計 / 学習 | 遮蔽中に実際に作動したことを直接測定? | 本研究との関係 |
|---|---|---|---|---|---|
| SAM2 | recent mask memory / pointer selection | 基本は streaming memory の固定構成. `num_maskmem=7`, object pointer 最大16 の既定値. citeturn702744search0turn702744search2 | architecture/config | なし | baseline. wrong prediction を recent memory に残す余地がある. |
| SAMURAI | **read 時の memory-frame selection** | mask quality, object score, Kalman consistency を全て閾値以上とする. Eq. 6–9. citeturn996363search0 | 手設計 thresholds | occlusion-frame gate precision/recall はなし | 「悪い履歴を使わない」は既存だが, recurrent state write は止めていないという区別が必要. |
| DAM4SAM | RAM/DRM への **write** | predicted target mask が empty なら update なし. 通常は5 frame ごと. DRM anchor は predicted IoU>0.8 などで選択. citeturn287544search1 | 手設計 | absent-aware variant の全体 tracking ablation はあり, GT occlusion ごとの発火統計はなし | 「見えない間は書かない」に直接近い先例. |
| MeMOTR | per-ID \(E,M\) の **write/update** | confidence >0.5 なら update, otherwise freeze. citeturn328917search6 | 手設計 threshold, state representation は学習 | 直接測定なし | ID-wise memory + no-write が既に存在. |
| SambaMOTR MaskObs | per-ID SSM への **observation injection** | \(x_t\) に \(1[c_t>0.5]\) を掛ける. hidden state の transition は継続. citeturn285999view1turn285999view2 | **gate は手設計**, SSM parameters は学習 | MaskObs の HOTA/AssA/IDF1 ablation はあるが, GT occlusion との一致率はなし | 本提案との最大の競合. 「state freeze」ではなく「input write mask」である点は差分候補. |
| DAM4SAM + distractor anchor | long-term memory write | alternative/distractor 状況を見て robust anchor を保存. citeturn287544search1 | hand-crafted | DiDi robustness で間接評価 | wrong-person contamination に直接近い. |
| Memory as Dynamics | predicted memory prior の **reliability-aware fusion** | reliability が低い predicted state の影響を抑える. citeturn133269search2 | predictive Mamba は学習. exact reliability gate の threshold/learnability は今回一次本文から完全確認できず | SOT/VOS の post-occlusion robustness で評価. MOT identity contamination の直接測定はなし | 「SAM2 + Mamba + unreliable state suppression」は既存. |
| OA-SORT | Kalman/motion update と association | occlusion awareness で unreliable motion update を抑える. citeturn932537search8 | training-free / rule based | module ablation, ただし memory-state gate ではない | "occlusion detected → update suppression" という一般アイデアの先例. |

SambaMOTR との数式上の差は特に明示すべきである. MaskObs は

\[
h_t=\bar A_t h_{t-1}+\bar B_t x_t \mathbf{1}[c_t>\tau_{\mathrm{mask}}]
\]

であり, occluded/low-confidence frame では **current observation term を書かない**ものの, \(h_t=h_{t-1}\) と完全 freeze するわけではない. 論文の \(\tau_{\rm mask}\) は 0.5 で, GT visibility を教師にした learned occlusion gate ではない. Table 4 で MaskObs 単独により HOTA 63.5→64.8, AssA 53.8→54.3, IDF1 67.0→68.1 が示されるため, gate の有効性そのものは既にかなり明確である. citeturn285999view1turn285999view2

したがって, **「Mamba の state を持ち, confidence が低いとき書かない」では SambaMOTR と差別化できない**. 差を作るには少なくとも, `(i)` confidence ではなく visibility/identity contamination を予測する learned write gate, `(ii)` SAM2 の mask memory/object pointer と ID-state の双方を制御, `(iii)` occlusion 中の gate precision/recall と wrong-ID write rate を直接評価, `(iv)` gap 後の再出現 ID recovery を長さ別に評価, のいずれか複数が必要である. これは先行研究比較に基づく調査者の推論である.

Memory as Dynamics との差も同様である. 同研究は predictive dynamics 自体を Mamba 系 state-space model で学習し, SAM2 を凍結したまま reliability-aware prediction を加えるという点で, 「SAM2 の短い記憶を時系列 state で補う」という大枠まで重なる. citeturn133269search2turn133269search3 ただし **prediction prior の信頼度を落とすこと**と **MOT の特定 ID に対する observation/memory 書き込みを停止すること**は同義ではない. 前者では競合する別人物 A/B の identity assignment が主問題ではないため, 「別人に乗り移った observation が ID-A の state と SAM2 memory に書かれる」という MOT 固有の contamination を実証できれば, 明確な差分になる.

## データセット C — 遮蔽・消失・再出現の性質と注釈

### 四データセットの比較

| Dataset | 公式に示される性質 | 遮蔽 / visibility の定義と annotation | FOV 外・再出現時 ID | 公開された occlusion-gap 統計 | ユーザー独自値との比較 |
|---|---|---|---|---|---|
| **DanceTrack**, CVPR 2022 | 100 videos, uniform appearance, diverse/non-linear motion, frequent relative-position changeを狙った MOT benchmark. citeturn932537search0 公式 dataset description では 105K frames, 877K boxes, 990 instances, average video length 約52.9 s とされる. citeturn699797search0 | 論文は MOTChallenge の visibility<0.5 のような統一 occlusion variable を主統計として提供していない. | 本調査で, MOTChallenge 論文ほど明確な「FOV 再入場 = new ID」という公式規則を一次資料から確認できなかった. | **>=16 frame の half-occluded-return rate に対応する公式値は見つからず**. | **ユーザー分析 21%, median 20 occlusion-return events/person**. GT box overlap / self-area >=50% という独自定義なので MOT17/20 visibility と同一視不可. 長い動画中に repeated crossing が起こる dataset design とは整合するが, published statistic の再現ではない. |
| **MOT17**, MOTChallenge, IJCV 2021 | pedestrian MOT benchmark. MOT17 は MOT16 の sequences を精密に再annotationし, 3 detector で評価. 全 object に visibility level を付与. citeturn932537search1turn932537academia48 | visible fraction / visibility ratio を annotation から算出. annotation は位置を曖昧なく推定できる occlusion 中は継続する. 長く完全に隠れ位置が不明確になると track を終了できる. citeturn932537search1 | **target が FOV を離れ, 後に戻る場合は unseen target として new ID**. prolonged ambiguous occlusion 後も new ID になり得る. citeturn932537search47 | dataset paper 自体はユーザーと同じ `visibility<0.5, gap>=16, same-ID return` の割合を主指標として報告していない. | **ユーザー分析 40%**. visibility<0.5 は公式 annotation variable を使うため意味は明瞭だが, FOV leave/re-entry や非常に長い ambiguous disappearance が ID split されるため, "再出現" の universe が DanceTrack/SportsMOT と異なる. |
| **MOT20** | crowded pedestrian MOT を強く意識した benchmark. MOTChallenge family の中でも非常に密集した scenes が中心. citeturn573938academia5 | MOTChallenge annotation format/rules を継承するが, MOT20 論文の検索可能本文では MOT17 IJCV paper ほど全規則を再掲していない. | MOTChallenge family の ID convention を前提に解釈すべきで, FOV return の扱いがユーザーの box-overlap datasets と同じとは限らない. citeturn932537search1turn932537search47 | matching definition の long-gap percentage は確認できず. | **ユーザー分析 53%**, 四 dataset 中最大. dense crowd を目的とする dataset design とは**方向が一致**する. ただし 53% が既存報告値と一致するという意味ではない. |
| **SportsMOT**, ICCV 2023 | 240 sequences, 150,379 frames, 1,629,490 boxes, 3,401 tracks, football/basketball/volleyball. fast/complex motion と類似 appearance を重視. citeturn932537search42turn932537search43 | **occluded athlete も body part が見えていれば bbox を推定して付与**. 一方, torso の半分程度以上が view 外なら annotation を skip する方針が記載される. citeturn932537search42 | 各 athlete に clip 全体で unique ID を与える方針. したがって一時的な annotation gap 後の同一 player を同一 identity として扱う設計と解釈できる. citeturn932537search42 | official repository には sport 別 track-gap-length などの descriptive statistics があるが, これはユーザーの「>=16 frames, >=50% overlap occlusion → return」と同じ定義ではない. citeturn699797search5 | **ユーザー分析 24%, 長い disappearance の約90%が out-of-view**. 公式の「half torso outside なら skip」という annotation rule と整合的な方向だが, 90% 自体はユーザー独自結果. |

ここで最も重要な交絡は, **annotation policy が "long disappearance" の観測可能性そのものを変える**ことである. MOT17/MOTChallenge は FOV を離れて戻った人物を new ID とするため, "同じ GT ID が長い gap 後に戻る" event を構造的に減らす. citeturn932537search47 一方 SportsMOT は選手の clip-level identity を重視しつつ, view 外では annotation が切れるので, FOV-driven gap が同一人物の tracking challenge として現れやすい. citeturn932537search42 従って, ユーザーの 40/53% と 21/24% の絶対値をそのまま「MOT17/20 の方が occlusion が多い」と読むには注意が必要である.

さらにユーザーの `16 frames` は時間として同じ長さではない. DanceTrack は 20 fps なので 16 frames は約0.8 s, SportsMOT は 25 fps なので約0.64 sである. DanceTrack の frame rate は公式 dataset specification, SportsMOT は dataset construction に基づく. citeturn699797search0turn932537search42 MOT17/20 は sequence ごとに frame rate が異なり得るため, Quo Vadis のような秒単位の gap 分析と比較するときは `gap_seconds = gap_frames / fps(sequence)` に正規化すべきである. Quo Vadis が 0–1, 1–2, 2–3, >3 s で ID recall を出しているのは, この観点で有用な先例である. citeturn725154view0turn725154view1

### 複数データセット比較研究との対応

SportsMOT 論文の Table 1 は MOT17, MOT20, DanceTrack, SportsMOT などについて videos, frames, duration, boxes, tracks といった **規模の統計**を横断比較するが, 統一された occlusion/reappearance rate は示さない. citeturn699797search7turn932537search42

Quo Vadis は長期 tracking の dataset analysis を行い, MOTChallenge で >2 s の occlusion gap を経験する track が約19.4%で, BDD100K 約0.6%, KITTI 約4%より多いと報告する. また既存 tracker の post-occlusion ID recall が gap とともに急落することを示している. citeturn725154view0turn725154view1 これはユーザーの「遮蔽が長いほど ID を失う」という方向性を強く支持するが, **対象 dataset, 分母, gap 定義, 秒単位の bin が異なるので 21/40/53/24% と数値比較はできない**.

本調査範囲では, **DanceTrack, MOT17, MOT20, SportsMOT の4つを全て, 同一 visibility/overlap/FOV rule で再解析して long-gap reappearance を報告した CVPR/ICCV/ECCV/NeurIPS/ICLR/ICML/AAAI/TPAMI/IJCV/TIP 論文は確認できなかった**. このため, definition を明示して annotation-policy bias まで議論すれば, ユーザーの dataset analysis 自体が論文の有力な empirical contribution になり得る.

## 評価方法 D — ID の一貫性と遮蔽長別評価

一般の MOT 指標では, **IDF1** は identity-aware precision/recall をまとめ, **HOTA の AssA** は detection と分離して association accuracy を表し, **IDSW** は GT identity に対応する predicted identity が切り替わった回数を見る. SAM2MOT, SambaMOTR, MeMOTR などはこれらで identity quality を評価しているが, これだけでは「41 frame 以上の遮蔽後に何%誤 ID になるか」は分からない. SAM2MOT は DanceTrack で HOTA/IDF1 の改善を示し, SambaMOTR は HOTA/AssA/IDF1 を報告するが, いずれも main evaluation では gap-length-conditioned ID retention を出していない. citeturn268479academia7turn285999view1

**Quo Vadis の ID recall by occlusion duration が最も直接的な先例**である. target が遮蔽後に戻ったとき identity が正しく継続している割合を, 0–1 s, 1–2 s, 2–3 s, >3 s に分けて比較する. この分析により, short-gap の平均 IDF1 では隠れる「long-gap failure」を直接可視化している. citeturn725154view0turn725154view1

SAM2 系 MOT について今回確認できた accepted work では, **SAM2MOT が ID consistency を通常の MOT metrics で改善したとする主要例**である. trajectory manager と cross-object interaction を入れ, DanceTrack で従来法より +2.1 HOTA, +4.5 IDF1 と報告する. citeturn268479academia7 しかし「遮蔽長 1–15 / 16–40 / >=41 frames ごとの correct-ID survival」のような評価は報告していない. したがって, ユーザーの DanceTrack-val 解析, とくに **>=41 frames 後の wrong-ID rate 約24%**は, 既存 SAM2-MOT literature が見せていない failure axis である. この24%はユーザー独自分析であり, 外部報告値ではない.

論文では, 通常 metric に加えて次を同時に報告するのが最も説得的である. これは調査者の推論である.

| 指標 | 定義案 | 何を分離できるか |
|---|---|---|
| **Post-Occlusion ID Recall@L** | gap 長 \(L\) の再出現 event のうち, 再出現直後の prediction が遮蔽前 ID と一致する割合 | Quo Vadis と直接思想を合わせられる |
| **ID Survival@K after reappearance** | 再出現後 K frames の間, same ID を維持できた event の割合 | 一瞬だけ正しく戻って再 drift するケースを除外 |
| **Wrong-target takeover rate** | 遮蔽後 target A の tracker が他 GT B と IoU-match する割合 | SAM2 特有の "乗り移り" 仮説を測る |
| **Contaminated-memory write rate** | GT A が invisible/low-visible の間に, A の memory/state へ B に対応する feature/mask/pointer を書いた割合 | proposed mechanism の直接 evidence |
| **Write-gate precision / recall** | `should not write` を GT visibility, wrong-target match 等で定義し, gate prediction と比較 | gate が本当に遮蔽中に機能しているか |
| **Recovery after contamination** | 一度 wrong-person memory が入った event で元 ID に回復する率 | 「記憶汚染が不可逆化する」という因果仮説 |
| **Metric vs gap seconds** | frame 数ではなく秒単位でも binning | fps の異なる datasets を横断比較可能 |

とくに最後の2つは重要である. SAMURAI/DAM4SAM/SambaMOTR は module ablation で性能改善を示すが, **write gate が GT occlusion と対応して動いたか**と **wrong memory write が downstream ID failure を引き起こしたか**を直接測るわけではない. citeturn996363search0turn287544search3turn285999view1 ここを測れば, 単なる architecture ablation より強い mechanistic evidence になる.

## 本主張への含意

以下は文献の報告ではなく, **上記先行研究を踏まえた調査者の推論**である.

第一に, 現在の主張をそのまま

> 「ID ごとの Mamba state を足し, 見えない間は書かない」

とすると, SambaMOTR の MaskObs と MeMOTR の confidence freeze が極めて近い. MeMOTR は per-ID memory の low-confidence freeze を既に行い, SambaMOTR はそれを SSM/Mamba 型の long-range state に持ち込んでいる. citeturn328917search6turn285999view1 さらに Memory as Dynamics は SAM2 に state-space predictive memory と reliability suppression を入れている. citeturn133269search2turn133269search3 従って, **Mamba, long memory, confidence gating の各要素単独は novelty になりにくい**.

より安全な中心主張は, 例えば次の形である.

> **SAM2-based MOT では, 長期遮蔽中の誤った object-specific memory write が identity drift を自己強化する. そこで SAM2 の短期 segmentation memory と分離した persistent ID state を設け, visibility / identity reliability に基づいて observation と SAM2 memory の write を共同制御する. この設計により, fixed memory horizon を越える再出現でも pre-occlusion identity を保持する.**

この書き方なら差は3層になる. まず **task-level** では SOT/VOS ではなく multi-ID competition を持つ SAM2-MOT, **mechanism-level** では unreliable prediction の fusion suppression だけでなく wrong-ID observation の **actual write prevention**, **evaluation-level** では HOTA/IDF1 だけでなく long-gap post-occlusion identity survival と contamination を直接測る.

実験では, 最低でも次の比較が必要になる.

1. SAM2MOT reproduction baseline.
2. baseline + 現在の **feature-map position-wise Mamba** のみ.
3. baseline + **ID/object-pointer-wise Mamba** のみ.
4. ID-state + **always write**.
5. ID-state + SambaMOTR 型 **fixed confidence MaskObs**.
6. ID-state + DAM4SAM 型 **absence/no-mask write stop**.
7. ID-state + 提案する **visibility/identity-aware learned gate**.
8. SAM2 memory だけ gate, ID-state だけ gate, **両方 gate**.
9. Oracle visibility gate.
10. Oracle wrong-target gate.

この ablation で特に重要なのは 4 vs 5 vs 7 vs 9 である. 4→5 が大きければ SambaMOTR の既知効果を再確認しただけになる. 5→7 が長い gap でさらに伸び, かつ 7 が GT occlusion/wrong-write を高精度で検出すれば, **"固定 confidence threshold ではなく, identity-preserving write decision を学習する必要がある"**という新しい主張が成立する. 9 が大きく, 7 が9に近づくなら, 問題設定自体の妥当性も示せる.

また現在の feature-map の各マスごとの Mamba state は, long-range temporal context としては有用でも, **ある spatial cell の state が誰の identity を表しているかは object motion で変わる**. したがって長い再出現の identity mechanism としては, per-ID object pointer state の方が概念的に筋が通る. これは SambaMOTR/MeMOTR が object/tracklet 単位 state を使う理由とも整合する. citeturn493562view2turn285999view1 feature-map state を残す場合は, 「局所 temporal segmentation prior」と「persistent identity memory」を別モジュール, 別 ablation として説明すると主張が明確になる.

dataset analysis も contribution に組み込める. ただし現在の `>=16 frames` は dataset 間で秒数が異なり, MOTChallenge と SportsMOT で ID policy も異なる. そのため frame-bin と time-bin の両方を示し, `occlusion by overlap`, `low visibility`, `not annotated/out-of-view` を別 category に分けるべきである. MOT17 の FOV re-entry = new ID rule を考えると, **"long-gap same-ID events" の dataset 間差には scene property と annotation policy の両方が寄与する**からである. citeturn932537search47turn932537search42

最も説得力のある因果実験は, user analysis で見つかった failure sequence に対して memory contents を追跡し, `pre-occlusion correct → target invisible → other person written → post-occlusion follows other person` の順を定量化することである. さらに contaminated write を oracle で禁止したとき 41+ frame の wrong-ID rate 約24%が大きく下がれば, 「有限窓」だけでなく **wrong memory write が原因の一つ**であることを介入的に示せる. 現状の24%と failure categorization はユーザー独自分析であり, この因果解釈はまだ検証前である.

## 別枠 — プレプリント, 遮蔽ベンチマーク, VOS/SOT 参考

**MOSE**, ICCV 2023 は, crowded scene, heavy occlusion, disappearance-reappearance を明示的に benchmark design に入れた VOS dataset である. 2,149 clips, 5,200 objects, 431,725 masks を含み, 従来 VOS が DAVIS では約90% J&F に達するのに MOSE では当時の最高値が59.4%程度まで下がると報告した. citeturn268479search8turn268479search3 MOT ID competition はないが, **「遮蔽中に target evidence がなくなり, reappearance で長期記憶が必要」という task design の根拠**には使える.

**LVOS**, ICCV 2023 は long-term VOS を正面から扱い, 220 videos, total 421 minutes の初版 benchmark を構築した. Figure 1 でも `ABSENT (OUT OF VIEW)` と `ABSENT (OCCLUSION)` を区別し, long-term reappearing と cross-temporal similar objects を challenge attribute に含める. citeturn268479search9 現在の LVOS V2 はさらに大規模化されているが, original ICCV 2023 と V2 の統計は混同しない方がよい. 公式サイトは V2 が TPAMI に採録されたことも示している. citeturn268479search5

**OVIS** は occluded video instance segmentation を目的とする benchmark で, 296K instance masks, 25 classes を含む. IJCV 2022 版は occlusion severity による詳細分析, temporal context, NMS handling, oracle/error analysis を追加しており, heavy occlusion で current methods が大きく低下することを示す. citeturn268479search6 MOT の ID assignment とは異なるものの, partial/heavy occlusion の定量評価を論文設計に取り入れる参考になる.

**SAMURAI** と **DAM4SAM** は SOT/VOS 側の重要な比較対象であり, 前者は unreliable history の **selection**, 後者は absent-target 時の **write suppression + distractor-resistant long-term anchor** を行う. citeturn996363search0turn287544search1 提案論文では, これらを "SAM2 memory-management baselines" として SambaMOTR/MeMOTR の "MOT state-update baselines" とは別群に置くと比較が整理しやすい.

**DTPTrack: Drift-Resilient Temporal Priors for Visual Tracking**, CVPR 2026 も参考になる. 同論文は noisy historical predictions を素朴に集約すると model drift が生じることを問題化し, temporal prior の信頼性を制御する module を複数 SOT architecture に導入している. citeturn932537search26 SAM2/MOT ではないが, 「歴史を長く持てばよいのではなく, 何を history に取り込むかが重要」という論拠を補強する.

2026年には **Hypergraph-State Collaborative Reasoning for MOT** も CVPR に採録され, MOT17/MOT20/DanceTrack/SportsMOT の4 benchmark で occlusion 下の trajectory fragmentation を motion-state reasoning で扱っている. citeturn932537search24 これは今回の4 dataset を全て評価する新しい比較相手だが, 本調査で確認した公開 abstract からは統一 occlusion-gap statistics や explicit memory-write gate は確認できない. 従って dataset-statistics の一次根拠としてではなく, 2026年時点の occlusion-aware MOT competitor と位置付けるのが適切である.

採録未確認の SAM2-MOT / SAM2 tracking preprints については, 今回は accepted target venues と結論を混同しないため主表から除外した. **SAM2MOT は official repository が AAAI 2026 acceptance を明記し, arXiv 2504.04519 を対応付けているため主表に含めた**. citeturn268479search1turn268479academia7

## 不確実な点・矛盾する証拠

第一に, **SAM2 の memory horizon の表現には実装依存性がある**. ユーザー背景の「直近6 frame の mask memory」は current official code の `num_maskmem=7`, すなわち1 current/input相当 + 6 previous という説明と整合する. 一方, object pointer について current upstream は `max_obj_ptrs_in_encoder=16` としており, 「常に直近15 frame」とは限らない. condition frames も別に扱われ, `max_cond_frame_num=-1` なら全 condition frames を使える設定がある. citeturn702744search2turn702744search4 論文では「SAM2 は15 frame を超えると情報を失う」と断定せず, **non-conditioning mask memory と object-pointer budget が有限であり, exact horizon は config/implementation dependent** と書く方が正確である.

第二に, 「SAM2 系は遮蔽後に ID を失う」の **原因**については, 外部文献が contamination/drift を一般的問題として支持しているものの, ユーザーの SAM2MOT reproduction における「別人に乗り移る → その人が memory に入り → 長く追い続ける」が支配的原因だという点は, 現時点ではユーザー独自観察である. SAMURAI, DAM4SAM, Memory as Dynamics はいずれも unreliable memory/prediction が drift を悪化させるという近接した問題を扱うが, SAM2-MOT の multi-person identity contamination の因果を実証したわけではない. citeturn996363search0turn287544search2turn133269search2

第三に, **confidence と visibility は同じではない**. SambaMOTR/MeMOTR の gate は predicted confidence を proxy にするため, heavy occlusion で confidence が下がれば期待通り働くが, wrong person に乗り移って高 confidence のまま追跡するケースでは gate が開いたままになり得る. citeturn285999view1turn328917search6 ユーザーが観測した failure がこの型なら, fixed-confidence MaskObs に対する強い差分になる可能性がある. ただしこれは実験で確認する必要がある.

第四に, **dataset 統計の比較には annotation-policy confound が大きい**. MOTChallenge は FOV return を new ID とする一方, SportsMOT は clip-level athlete identity を重視し, view 外の程度によって bbox annotation を skip する. citeturn932537search47turn932537search42 そのため, ユーザーの MOT20 53% vs SportsMOT 24%を scene-level occlusion prevalence の直接比較と解釈してはいけない. 同一 metric を作るなら, `(a)` annotated low-visibility, `(b)` pairwise box-overlap occlusion, `(c)` annotation gap/out-of-view, `(d)` ID split at re-entry を別々に集計する必要がある.

第五に, Quo Vadis の結果は「長い gap ほど identity recovery が悪化する」という外部 evidence として非常に強いが, その gap bins は秒単位で, ユーザーの >=16 / >=41 frame bins と一致しない. citeturn725154view0turn725154view1 よって論文では「既存研究と同じ方向を確認した」と表現できるが, 「既存統計を再現した」とは書けない.

最後に, **最も厳しい novelty risk は SambaMOTR + Memory as Dynamics + MeMOTR の組合せ**である. MeMOTR が per-ID long-term memory の confidence-gated freeze, SambaMOTR が per-track SSM/Mamba と MaskObs, Memory as Dynamics が SAM2 + predictive Mamba + reliability suppression をそれぞれ既に持つ. citeturn328917search6turn285999view1turn133269search2 したがって採択可能性を高めるには, 「Mamba を入れた」ではなく, **multi-object SAM2 に固有の identity contamination を定義し, actual memory write を ID 単位で選択制御し, long-gap reappearance を直接測り, contamination prevention が改善原因であることを介入実験で示す**ところまでを主張の核にするのが最も根拠の強い位置づけである.

---

## 付録：使用したプロンプト（確定版）

````text
# 調査依頼：SAM2 系の多物体追跡における長い遮蔽後の再出現 — 先行研究のアプローチ、記憶への書き込み制御、データセットの性質

## 目的と成果物
次の主張で論文を書く予定です。この主張に対して、どこまでが既存研究で済んでいて、どこに差分が残るかを、根拠付きで整理してほしいです。データセットの性質との対応も、手法ごとに書いてほしいです。

> SAM2 系の追跡は、遮蔽の後に ID を失う。主な原因は、記憶に別の人が書き込まれることと、窓の外の情報を持たないこと。ID ごとの選択的な時系列 state（Mamba）を足し、「見えない間は書き込まず、見えている間は要約する」ことで、長い遮蔽をまたいだ ID の一貫性を上げる。

答えてほしい問いは次の4つです。
(A) 長い遮蔽・再出現を問題として明示的に扱っている追跡の研究と、そのアプローチの系統。それぞれ何が足りないか。ReID と分けて扱っているか。
(B) 遮蔽中や信頼度が低いときに、記憶・state への書き込みを止める、または選ぶ仕組み。手設計の閾値か学習か。実際に遮蔽中に働いていることを測っているか。
(C) DanceTrack・MOT17・MOT20・SportsMOT について、遮蔽・消失・再出現の統計を報告・解析した研究（データセット論文と、複数のデータセットを比べた解析研究）。統計の定義と注釈の方針。
(D) SAM2 系の MOT で「ID の一貫性」を改善したと主張する研究と、その評価方法。遮蔽の長さ別に ID の保持を測る指標があるか。

## 背景
- 研究：SAM2 ベースの物体追跡（主な評価は MOT、DanceTrack）。SAM2 のマスクデコーダの入口に、マス（特徴マップの位置）ごとの Mamba の state を置き、フレーム間で持ち越している。余力があれば、ID ごとの小さな state（object pointer の系列を Mamba に通す）も試す予定。
- SAM2 の記憶：条件フレーム（期限なし）、直近6フレームのマスク記憶、直近15フレームの object pointer。SAMURAI は、予測 IoU・物体スコア・カルマンフィルタのスコアで、過去のフレームから記憶を選ぶ。
- 自分の分析の結果（参考。照合に使ってほしい）
  - GT の統計：16フレーム以上「半分以上隠れて」から戻る区間の割合は、DanceTrack 21%、MOT17 40%、MOT20 53%、SportsMOT 24%。DanceTrack は1人が中央値20回隠れて戻る。SportsMOT の長い消失は、9割が画面の外から戻るもの。「半分以上隠れる」は、DanceTrack・SportsMOT では GT 枠どうしの重なり（自分の面積の50%以上）、MOT17/20 では visibility < 0.5 で数えた。
  - SAM2 系の MOT（SAM2MOT の再現、DanceTrack val）では、遮蔽が長いほど別の ID に付く割合が増え、41フレーム以上の遮蔽の後では約24%。失敗の主因は、別の人に乗り移った後に、記憶がその人を長く追い続けること。
- 指導教員の指摘
  - 「state を持ち越すだけでは、再出現を明示的に扱うアーキテクチャになっていない」
  - 「長い遮蔽は ReID という別のタスクになっているのでは。MOT 単独の手法で対処している人はいるか」
  - 「従来手法の結果ではなく、タスク・データセットの性質から根拠を作れ。DanceTrack 以外でも同じ傾向か、従来手法はどうアプローチしてきたか、何が足りないかまで言えると説得力が増す」
- 比較の軸にする論文（結論の判断に必ず含めること。採録や内容は確認済みなので、要約は短くてよい）
  - SAM2、SAMURAI（記憶の選び方）、DAM4SAM（記憶の管理）、SAM2MOT（SAM2 系の MOT）
  - SambaMOTR（MaskObs：遮蔽中に SSM の state を更新しない）、Memory as Dynamics（ICML 2026：凍結した SAM2 に、信頼度で重みを付けた Mamba の予測を足す）
- これら以外の論文は、本表の行を増やす形で探してほしい。新しい論文を見つけることを、上の論文を結論から外す理由にしないこと。

## 範囲
- 期間：手法は 2019〜2026年11月（2023年以降を優先）。データセット論文・解析研究は年を問わない。
- 会議・論文誌：CVPR, ICCV, ECCV, NeurIPS, ICLR, ICML, AAAI, TPAMI, IJCV, TIP。採録が確認できないプレプリントは別枠に。
- タスク：MOT を中心にする。VOS・SOT（SAM2 系の記憶の設計）、MOT と ReID を組み合わせた手法は比較のために含める。
- 対象外：単一のアプリケーション（医療など）への単純な適用、backbone の性能比較だけの論文

## 各論文について抽出してほしいこと
- タイトル、著者、会議・年、採録の根拠URL（CVF Open Access、OpenReview、proceedings など）、arXiv ID、コードの有無
- 記憶・state の単位（box／物体 query・ID ごとの埋め込み／特徴マップのマスごと）と、更新の式の要点
- 遮蔽中の扱い：書き込みを止める・選ぶ・減衰させる・何もしない。判定は手設計の閾値か学習か。何を手がかりにするか
- 対応できる消失の長さ：設計上の上限やハイパラ（track buffer、記憶の窓の長さ）と、その根拠（データセットの統計に基づくか）
- 評価したデータセットと、データセットごとの効き方の違い（著者がそれをデータセットの性質でどう説明しているか）
- 遮蔽の長さ別・再出現時の評価をしているか。指標・区切り・数値（表・図の番号付き）
- 本主張に効くアブレーション：「記憶・state の有無」「書き込みゲートの有無・種類」の差（表番号付き）
- 著者が認めている限界

(C) については、統計の値に加えて、定義（何を遮蔽・消失と数えたか、visibility の閾値、画面外の扱い）、注釈の方針（遮蔽中も枠を付けるか、画面外から戻ったときに同じ ID を使うか）、自分の数値と比べられるかを抽出してほしい。

## 出力形式
1. 結論（15行以内）：次の4点に答える
   - 本主張のうち、既存研究ですでにやられている部分と、差分が残る部分
   - 長い再出現を MOT の問題として扱う研究はあるか。ReID と分けて扱っているか
   - 遮蔽中の書き込み制御は、どこまで学習で行われ、働いていることが測られているか
   - データセットの性質と手法の効き方を結びつけた先行研究はあるか。既存の統計は自分の数値と同じ向きか
2. 本表 (A)：アプローチの系統ごとに、抽出項目を並べる（データセットごとの効き方の列を含める）
3. 書き込み制御の表 (B)
4. データセットの表 (C)：データセットごとの統計、定義、注釈の方針、自分の数値との対応。複数のデータセットを比べた解析研究があれば、その方法と結論
5. 評価方法 (D)：ID の一貫性・遮蔽の長さ別の指標と、採用している論文
6. 本主張への含意：主張を強めるために示すべき実験と、比較すべき相手（あなたの推論として明記する）
7. 別枠：採録が未確認のプレプリント、遮蔽を目的にしたベンチマーク（MOSE、LVOS、OVIS など）、VOS・SOT の参考
8. 不確実な点・矛盾する証拠

## 引用ルール
- 主張と数値には一次資料（論文本文、公式 proceedings、データセットの公式ページ）の URL を付け、可能なら表・節・図の番号も付ける。
- 第三者の要約サイトは補助にとどめ、使った場合は明記する。
- 論文の報告値とあなたの推論は区別して書く。
````

---

## 一次資料での照合（Claude Code、2026-12-08）

レポート本文とは別に、判断に効く3本を arXiv の本文（pdftotext で抽出）で確かめた。式・表の数値はテキスト抽出の結果で、数式の添字などは崩れている可能性がある。

### SambaMOTR（Segu et al., ICLR 2025, arXiv 2410.01806）

- **式 (4) は確認した**：`h_t^i = Ā^i(t) h_{t-1}^i + B̄^i(t) x_t^i · 1[conf(x_t^i) > τ_mask]`。conf は対応する bbox の予測信頼度、τ_mask = 0.5（§4・§5.2。τ_det = τ_track = τ_mask = 0.5）。
- **state 自体は遮蔽中も更新し続ける**：「MeMOTR と違い、遮蔽中も含め、lost と判定されるまですべての tracklet の memory と track query を更新する（過去の履歴と他の軌跡から遮蔽中の軌跡を推測する）」（§4）。レポートの「厳密な freeze ではない」は正しい。
- **Table 4（DanceTrack test）は確認した**：(a) SSM 63.5 / AssA 53.8 / DetA 75.1 / IDF1 67.0 / MOTA 81.7 → (b) +MaskObs 64.8 / 54.3 / 77.7 / 68.1 / 85.7 → (c) +Sync 65.9 / 55.6 / 78.4 / 68.7 / 87.4 → (d) +Longer 67.2 / 57.5 / 78.8 / 70.5 / 88.1。**MaskObs の伸びは主に DetA（+2.6）と MOTA（+4.0）で、AssA は +0.5 だけ**（レポートはこの点に触れていない）。
- N_miss は DanceTrack 35、BFT 20、SportsMOT 50（§5.2）。学習は10フレームの区間で、勾配は後ろの5フレームだけ。「Longer」で AssA +1.9。
- **限界（§6）**：「SportsMOT ではサッカー選手が数秒間カメラの外に出て N_miss を超える。tracking-by-propagation を長期の ReID で補うのは今後の課題」。12/8 のデータ分析（SportsMOT の長い消失の9割は画面外から戻る、中央値 2.7秒）と同じ現象を、著者自身が限界として挙げている。
- ゲートが GT の遮蔽と一致しているかを測った箇所は、本文の検索では見つからなかった。

### MeMOTR（Gao & Wang, ICCV 2023, arXiv 2307.15700）

- **式 (1)（長期記憶の EMA）は確認した**：`M̃_{t+1} = (1 − λ) M_t + λ · O_t`、λ = 0.01（Table 7 で 0.005〜0.04 を比較し、0.01 が HOTA 63.9 で最良）。λ = 0.01 の EMA の半減期は約69フレーム（ln 2 / 0.01）。
- **式 (3)（信頼度での凍結）は確認した**：c_t > τ_next のときだけ track embedding と長期記憶を更新し、c_t ≤ τ_next なら前の値のまま。τ_det = τ_tck = τ_next = 0.5。
- T_miss は DanceTrack 30、MOT17 15、BDD100K 10。
- 凍結（τ_next）だけを外したアブレーションは、本文の検索では見つからなかった（Table 6 は長期記憶と memory-attention の有無）。

### Quo Vadis（Dendorfer et al., NeurIPS 2022, arXiv 2210.07681）

- **データセットの統計は確認した（§2.1）**：「2秒を超える遮蔽の gap を持つ track は、BDD100K 0.6%、KITTI 4%。MOTChallenge では 19.4%」。gap の正確な定義（visibility の閾値など）は、確認した範囲では書かれていない。
- **遮蔽の長さ別の ID recall は確認した（Fig. 1b）**：区切りは 0–1、1–2、2–3、3 秒以上。「SOTA は1秒以内の遮蔽の50%をつなぐが、3秒を超えると10%未満」。
- **長い遮蔽は全体の指標に効かない、という指摘（§2.1）**：「遮蔽の大半は2秒以下なので、まれな長い遮蔽を解いても性能はあまり変わらず、長期の追跡は見過ごされてきた」。実際、彼らの手法の上乗せは MOT17 で HOTA +0.09、MOT20 で +0.10（IDSW は −93、−36）。
- 長い遮蔽用の指標 IDlost：追跡器が物体を見失い、再出現時に新しい track を始めたときの IDSW。2秒を境に S（短）と L（長）に分ける。

### 照合から分かったこと（解釈）

- **信頼度で書き込みを止める既存のゲートは、ID の一貫性への効果が小さい可能性がある**：SambaMOTR の MaskObs は AssA +0.5 で、伸びの大半は検出側（DetA・MOTA）。ID の一貫性を狙ったゲートには余地がある。ただし1つのアブレーションからの読みで、seed のばらつきは不明。
- **「なぜ EMA でなく Mamba か」は避けられない**：MeMOTR の EMA（半減期 約69フレーム）は、手元の学習済み Mamba（半減期 約11フレーム、11/17）より長く情報を持つ。
- **評価は遮蔽の長さ別の ID 保持を中心にする必要がある**：Quo Vadis の示すとおり、長い遮蔽の改善は HOTA にほとんど出ない。区切りは秒単位（0–1、1–2、2–3、3秒以上）もそろえると、Quo Vadis と比べられる。
- **SportsMOT の画面外からの再出現は、SambaMOTR の限界と同じ現象**：データ分析の引用先として使える。
