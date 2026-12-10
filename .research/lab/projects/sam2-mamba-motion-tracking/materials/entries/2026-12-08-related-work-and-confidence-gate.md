---
date: 2026-12-08
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md
---

## 長い遮蔽後の再出現の先行研究：「ID ごとの Mamba state ＋ 見えない間は書かない」はすでにある。差分は「別の人を本人と思い込む」汚染

11/27 MTG の宿題「同じ問題意識（長く隠れた後の再出現）を持つ先行研究と、既存手法のアプローチを調べる」への答え（Deep Research で調べ、主要な3本は本文で確かめた）。

- 分かったこと（先行研究）
    - 長い再出現は、ReID だけの問題としては扱われていない。軌跡の予測（Quo Vadis、NeurIPS'22）、ID ごとの長期記憶（MeMOTR、ICCV'23）、ID ごとの Mamba の state（SambaMOTR、ICLR'25）が、MOT の中で扱っている。
    - **「ID ごとの state を持ち、信頼度が低い間は書き込まない」は既存。** SambaMOTR は信頼度 0.5 以下の観測を Mamba の state に入れない（DanceTrack で HOTA +1.3。ただし伸びは主に検出側で、AssA は +0.5）。MeMOTR は信頼度 0.5 以下で記憶を凍結する。SAM2 に Mamba を足して信頼度で抑える研究（Memory as Dynamics、ICML'26。SOT・VOS）もある。
    - どれも閾値は手設計で、遮蔽中に本当に止まっているかは測っていない。SAM2 系の MOT で、遮蔽の長さ別に ID の保持を評価した研究もない。
    - Quo Vadis：MOTChallenge では2秒を超える遮蔽を持つ track が 19.4%。従来手法は3秒を超える遮蔽の10%未満しかつなげない。長い遮蔽は数が少ないので、改善しても HOTA にほとんど出ない（彼らの上乗せは +0.09）。
    - 4つのデータセットを同じ定義で比べた遮蔽の統計は見つからなかった（12/8 の分析は新しい貢献になりうる）。SambaMOTR は限界として「SportsMOT では選手が数秒カメラの外に出る」と書いている（12/8 の分析と同じ現象）。
- 手元で確かめたこと：信頼度のゲートで、手元の失敗は止まるか
    - 候補マスクの分析と同じ記録で、別の人に乗っている枠の SAM の予測 IoU（信頼度の代わり）を見た。

| | 予測 IoU > 0.5 の枠 | > 0.8 の枠 |
|---|---|---|
| 本人に正しく乗っている | 99.3% | 93.0% |
| 別の人に乗っている区間（100フレーム以上） | 99.6% | 95.7% |
| 本人が見えないのに出力している | 73.9% | 51.4% |

- → 別の人に乗っている間も、信頼度は本人の時と同じくらい高い。信頼度の閾値で書き込みを止める既存の方法では、手元の主な失敗（別の人を本人と思い込んで書き込み続ける）は防げない。ここが主張の差分になる。
- 気になること
    - 見たのは予測 IoU で、SAM2 の物体スコアは記録になく見ていない。SambaMOTR・MeMOTR の信頼度（検出の分類スコア）とも同じではない。
    - ID ごとの state は、レポートでも「マスごとより筋が通る」とされた。今は「マスごとで進め、余力があれば ID ごと」の順にしている。
- 詳細：[Deep Research のレポートと本文の照合](../../papers/2026-12-08-deep-research-long-occlusion-reappearance.md)、[信頼度の分析](../../experiments/2026-12-08-wrong-person-confidence.md)、[主張の軸の brainstorm](../../../../../secretary/notes/brainstorm/2026-12-08-mamba-claim-axis.md)
