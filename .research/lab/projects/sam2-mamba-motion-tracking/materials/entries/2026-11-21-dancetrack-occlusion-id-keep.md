---
date: 2026-11-21
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-11-27-weekly-progress-mtg-materials.md
---

## MOT でも、SAM2 ベースの追跡は長く隠れた後に ID を取り違える（DanceTrack val、既存出力の集計）

- 主な評価を MOT にするにあたり、MOSE で見た「SAM2 は長く隠れた後に落ちる」が MOT でも起きるかを、SAM2MOT 再現（val 25系列、実際の検出、HOTA 69.3）の出力で集計した。GPU は使っていない
- DanceTrack には遮蔽のラベルがないので、「別の人の枠に自分の面積の半分以上が重なっている」を隠れているとみなした

| 隠れていた長さ（20 fps） | 同じ ID のまま | 別の ID に付いた |
|---|---|---|
| 隠れていない | 98.5% | 1.1% |
| 7〜15フレーム | 92.4% | 5.8% |
| 16〜40フレーム | 85.8% | 10.7% |
| 41フレーム以上（2秒以上） | 69.6% | 23.9% |

- 隠れた後の ID の入れ替わりの **55% は、16フレーム以上隠れた後**（SAM2 の物体ごとのベクトルが残る15フレームを超えた区間）に起きている
- SAM2MOT の改良（重なりの検出で記憶を除外する CoI）は、短い重なりの入れ替わりは減らすが、41フレーム以上の後はほとんど減らない
- → SAM2 が使わない途中の区間の情報を持たせる、という動機の MOT 側の根拠になる
- 次の候補（Codex の調査）：15フレームより古い物体ごとのベクトルを、ID ごとの小さな Mamba state に持たせ、再び現れたときに検出と照合する。まず「正しい履歴を与えれば本人と隣の人を区別できるか」を SAM2 の再学習なしで試す
- 詳細: [実験ログ](../../experiments/2026-11-21-dancetrack-occlusion-id-keep.md)、[Codex の調査](../../../../../secretary/notes/brainstorm/2026-11-21-sam2-mot-mamba-architecture-survey.md)
