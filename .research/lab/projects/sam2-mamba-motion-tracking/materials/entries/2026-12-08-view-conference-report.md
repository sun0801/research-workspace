---
date: 2026-12-08
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md
---

## ViEW（12/3・12/4）の報告：ポスターで受けた質問と、相談したいこと

- やったこと
    - ポスター発表（IS3-20）の質疑と、聴講した関連発表4件の知見を記録した（[参加報告](../../papers/2026-view-poster/2026-12-08-view-conference-report.md)）。
    - 受けた質問（覚えている範囲）
        - 手法1は単に Mamba を入れただけではないか
        - Mamba である必要性は非線形・学習可能なことだけか（LSTM・GRU でもよいのでは）
        - SAM3 との関係
        - 手法2で、パッチごとに state を持つのは妥当か（物体が動けば同じパッチに別の物が来る）
        - 手法1と手法2を併用すべきではないか
        - 応用先は何か
        - なぜ sliding window 型が多く使われているのか
        - Mamba は実際に何フレーム前まで覚えていられるのか
    - 聴講で得た案：遮蔽を CG で再現した学習データ（IS2-21）、フレーム補間で IDSW を減らす（IS2-18）、整数計画で全対象を同時に対応付け（IS4-11）、IoU が 0 でも比べられる距離・方向の整合性（IS3-23）。
- 相談したいこと
    - 「LSTM・GRU でもよいのでは」「何フレーム覚えているか」は、11/27 MTG の方針（入れ込み方のアブレーションで正当化）でも答えられるか。状態の初期化間隔を変える実験（5〜80 フレームごと）を足すか。
    - 「固定パッチの state」への指摘は、位置合わせ（T-BS・学習）で答える方向でよいか。物体単位の state（案D）も比較に入れるか。
    - 手法1＋手法2の併用を修論の実験に入れるか。
