---
date: 2026-11-21
project: sam2-mamba-motion-tracking
type: experiment
status: done
tags: [experiment, analysis, mot, dancetrack, sam2mot, occlusion, id-switch]
---

# SAM2ベースのMOTは、どれくらい長く隠れるとIDを失うか（DanceTrack val、既存出力の事後解析）

11/20 の brainstorm（[主張の構造](../../../../secretary/notes/brainstorm/2026-11-20-mamba-temporal-claim-structure.md)）で、主な評価を MOT にすると決めた。MOSE（VOS）で見た「SAM2 は長く隠れた後に落ちる」が、MOT でも ID の維持として現れるかを、既存の追跡出力だけで確かめた。GPU は使っていない。spec の外の解析で、区切りは MOSE の解析（1〜2／3〜6／7〜15／16以上）にそろえた。

## 条件

- 追跡出力：SAM2MOT 再現の val 25系列、o365tococo 検出（`2026_05_aburatani_sam2mot/results/tracks/s{1..4}_o365/`。[10/13 の実験ログ](2026-10-13-sam2mot-o365tococo-val.md)、S4 HOTA 69.29）。GT を検出に使ったオラクル条件ではない
- GT：DanceTrack val の `gt/gt.txt`（20 fps）。DanceTrack は可視度の列がすべて1で、遮蔽のラベルがない
- **隠れている**の定義（代用）：GT の枠が、別の人物の GT 枠に自分の面積の50%以上重なっている（前後関係は分からない）、または GT の枠がその ID の出現期間の途中で欠けている
- イベント：ある ID が隠れている連続区間（長さ L）の前後に見えているフレームがあるもの。前＝直前の可視5フレームで最後に対応した予測 ID、後＝再び見えてから5フレームで最初に対応した予測 ID。対応は各フレームで IoU 0.5 以上のハンガリアン
- 分類：同じ ID（kept）／別の ID（switched）／対応なし（lost）。対照（L=0）は、隠れずに見えている5フレーム離れた組
- 区間：系列単位の cluster bootstrap（5,000回、seed 123）
- 集計：[mot_occlusion_idkeep.py](figures/2026-11-21-dancetrack-occlusion-id-keep/mot_occlusion_idkeep.py)、出力：[mot_occlusion_idkeep_out.txt](figures/2026-11-21-dancetrack-occlusion-id-keep/mot_occlusion_idkeep_out.txt)

## 結果（S4。S1〜S3 は出力ファイル）

| 隠れていた長さ（フレーム、20 fps） | イベント数 | 同じ ID（%） | 別の ID（%） | 対応なし（%） |
|---|---|---|---|---|
| 対照（隠れていない、5フレーム離れた組） | 23,665 | 98.5 [97.7, 99.2] | 1.1 [0.5, 1.7] | 0.4 |
| 1〜2 | 1,529 | 96.5 [94.7, 98.5] | 2.7 [1.2, 4.2] | 0.8 |
| 3〜6 | 1,439 | 95.7 [93.6, 97.7] | 3.2 [1.9, 4.4] | 1.1 |
| 7〜15 | 1,199 | 92.4 [88.1, 97.0] | 5.8 [2.4, 9.1] | 1.8 |
| 16〜40 | 723 | 85.8 [77.6, 93.2] | 10.7 [4.6, 17.4] | 3.6 |
| **41以上（2秒以上）** | 490 | **69.6 [59.6, 79.2]** | **23.9 [16.2, 31.0]** | 6.5 |

- 隠れていた時間が長いほど、別の ID に付く割合が単調に増える。41フレーム以上では約4件に1件
- 隠れた後の ID の入れ替わり（約351件）のうち、**55% は16フレーム以上隠れた後**（SAM2 の object pointer の15フレームを超える区間）に起きている
- S1〜S4 のどれでも、長く隠れるほど同じ ID の割合が下がる（41以上で 64〜70%）。ただし S1（追加なし）は、別の ID に付くより対応なし（新しい検出を追加しないので見失ったまま）が多い（41以上：別の ID 7.8%、対応なし 24.5%）。CoI（S3）は短い遮蔽の入れ替わりを大きく減らす（7〜15：S2 14.8% → S3 6.3%）が、41以上はほぼ減らない（25.7% → 23.6%）

## 読み

- MOSE で見た「SAM2 は長く隠れた後に落ちる」は、MOT（DanceTrack）でも「長く隠れた後に ID を取り違える」として現れる。「SAM2 が使わない途中の区間の情報を持たせる」動機の、MOT 側の根拠になる
- 既存の改良（CoI）は短い重なりには効くが、長い遮蔽の後の取り違えは残る。ここが狙う場所になる
- 限界：遮蔽は GT 枠の重なりによる代用で、手前にいる人も「隠れている」に数えている。L の区切りは事後に決めた。単一の追跡出力（単一 GPU・単一 run）

## 関連

- [Codex のアーキテクチャ調査（11/21）](../../../../secretary/notes/brainstorm/2026-11-21-sam2-mot-mamba-architecture-survey.md)：第一候補は「15フレームより古い object pointer を ID ごとの小さな Mamba state に持たせ、再出現時に検出と照合する」
- [MOSE での再出現の解析](2026-11-20-long-clip-state-usage.md)
