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

## 追記（2026-11-27）：SAM2 そのもの・SAMURAI・手法1・手法2 の出力でも集計した

MTG 資料の手直しの中で，SAM2MOT ではなく SAM2 そのものでも長く隠れた後に ID を失うかを見るため，手法1の評価のときの既存の出力と，11/26 の手法2の DanceTrack 評価の出力に，同じスクリプト（`mot_occlusion_idkeep.py`，変更なし）をかけた．GPU は使っていない．出力：[mot_occlusion_idkeep_out_20261127.txt](figures/2026-11-21-dancetrack-occlusion-id-keep/mot_occlusion_idkeep_out_20261127.txt)

- GT：`SAM2-Animal-Tracking/data/dancetrack/val`（25系列の `gt/gt.txt`）
- 追跡出力（すべて DanceTrack val 25系列）
    - `SAM2_tiny`：`TrackEval/data/trackers/dancetrack/val/my_sam2_model/data`（SAM2.1 Hiera-tiny，追加学習なし．ポスターの SAM2 HOTA 51.27 と同じ出力）
    - `SAMURAI_tiny`：同 `my_samurai_model/data`（HOTA 54.11）
    - `M1_state`：同 `sam2_stateful_minimal_20260723T_sam2_minimal_25seq_epoch100/data`（手法1，HOTA 55.52）
    - `F0_small`・`Ab_small`：`2025_03_aburatani_sam2_dt/results/m2_dancetrack_20261125/{F0,Ab}/sam2_small/` と `{F0,Ab}_pro4500/sam2_small/` を1つのフォルダにまとめたもの（Hiera-small，MOSE で追加学習．Mamba なし／手法2 A-b）
    - `S4`：上と同じ SAM2MOT 再現（11/21 の値が再現した）
- 上の5条件のうち S4 以外は，各人物が最初に出てくるフレームで正解の box を与えて追跡を始め，新しい人の追加はない．物体スコアの閾値はすべて −1

同じ ID に戻った割合（%，[95%区間]，系列単位の cluster bootstrap）

| 隠れていた長さ | SAM2（tiny） | SAMURAI | 手法1 | Mamba なし（small） | 手法2（small） | S4 |
|---|---|---|---|---|---|---|
| 隠れていない | 87.3 [82.6, 91.5] | 87.7 | 89.2 | 90.0 | 92.4 | 98.5 |
| 7〜15 | 75.7 | 77.7 | 77.6 | 81.2 | 84.3 | 92.4 |
| 16〜40 | 60.6 | 68.3 | 69.0 | 71.8 | 76.1 | 85.8 |
| 41以上 | 52.2 [41.9, 62.3] | 53.9 | 58.0 | 59.0 [48.6, 69.3] | 67.5 [58.6, 76.4] | 69.6 |

- SAM2（tiny）の41以上の内訳：同じ ID 52.2%，別の ID 19.6% [14.6, 25.2]，見失い 28.2%（316件，24系列）
- 読み
    - SAM2 そのもの（正解の box から開始）でも，長く隠れるほど同じ ID に戻らなくなる．S4 だけの現象ではない
    - 正解の box から始める条件は，隠れていない場面でも別の ID に付く割合が 7〜11% あり（S4 は 1.1%），見失いも多い（新しい人を追加しないため）
    - 手法2はどの長さでも Mamba なしより同じ ID に戻る割合が高く，差は長く隠れるほど大きく見える（隠れていない +2.4 → 41以上 +8.5 ポイント）．ただし区間は条件ごとのもので，同じ出来事を対にした比較ではない．「長い遮蔽に特に効く」かは，対にした比較をしないと言えない
