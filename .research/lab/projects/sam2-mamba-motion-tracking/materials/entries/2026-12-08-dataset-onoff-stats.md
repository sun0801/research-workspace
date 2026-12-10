---
date: 2026-12-08
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md
---

## データセットの傾向：16フレーム以上隠れてから戻ることは、どのデータセットでも珍しくない

11/27 MTG の宿題「Mamba の理由をデータセットの傾向分析に組み直す（再出現までの長さ、映り続ける長さ、ID ごとの on/off）。DanceTrack 以外（MOTChallenge、SportsMOT）でも見る」への答え。

- やったこと：GT だけを数えた。DanceTrack train+val 65系列、MOT17 train 7系列、MOT20 train 4系列、SportsMOT train+val 90系列（SportsMOT は今回 GT だけ取得）。
    - DanceTrack・SportsMOT は見えない間は枠がなく、MOT17/20 は遮蔽中も枠が付いて visibility がある。そこで「見えない」を2段階で定義した：完全に見えない（枠なし／visibility 0）と、半分以上隠れる（他の枠に50%以上覆われる／visibility < 0.5）。
    - SAM2 の object pointer は直近15フレームなので、16フレーム以上見えないと、最後に見えたフレームが pointer の外に出る。

![ID ごとの見える・見えない](../../experiments/figures/2026-12-08-dataset-onoff-stats/onoff_survival.png)

| | DanceTrack | MOT17 | MOT20 | SportsMOT |
|---|---|---|---|---|
| 完全に見えない区間のうち16フレーム以上 | 16% | 33% | 30% | 85%（9割は画面の外から戻る） |
| 半分以上隠れる区間のうち16フレーム以上 | 21% | 40% | 53% | 24% |
| 16フレーム以上隠れることが1回以上ある ID | 91% | 36% | 67% | 70% |
| 1人が隠れて戻る回数（中央値） | 20回 | 1回 | 2回 | 4回 |
| on/off の1周期（中央値） | 17フレーム | 25 | 56 | 26 |

- 分かったこと
    - 16フレーム以上隠れてから戻ることは、どのデータセットでも珍しくない。「15フレームでは足りない」はデータの性質として言える。
    - 長く見えなくなる理由はデータセットで違う。DanceTrack は1回は短めだが1人が何度も隠れる。MOT17/20 は1回の遮蔽が長い。SportsMOT は長く見えないのはほぼ画面の外に出て戻るもので、遮蔽より ReID に近い。
    - on/off の1周期は8フレームに収まらないことが多い（8フレーム以内は 17〜27%）。直近8フレームでは1周期の一部しか見えない。
    - 映っている時間の大部分（87〜98%）は、64フレーム以上続く区間に属する。
- 気になること
    - 「半分以上隠れる」は、DanceTrack・SportsMOT では GT 枠どうしの重なりによる代用で、MOT17/20 の visibility とは同じ物差しではない。
    - MOT17・MOT20 は系列が少なく、ばらつきが大きい。
    - これはデータの性質で、Mamba の長い状態がこれを扱えることはまだ示していない。
- 詳細：[実験ログ](../../experiments/2026-12-08-dataset-onoff-stats.md)
