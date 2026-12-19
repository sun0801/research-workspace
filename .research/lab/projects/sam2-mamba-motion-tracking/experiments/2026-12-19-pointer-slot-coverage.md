---
date: 2026-12-19
project: sam2-mamba-motion-tracking
tags: [experiment, object-pointer, dancetrack, gt-only, cpu]
related_spec: ../specs/2026-12-19-pointer-slot-extension-spec.md
---

# pointer の枠を増やしたときに再出現の前の「最後に見えたフレーム」が窓に入る割合（DanceTrack val、GT のみ）

12/18 MTG の次やること「16枠より多くの object pointer を参照できる条件」の前提を詰めるための見積もり。GPU は使っていない（CPU、既存の GT 集計の再利用）。

## 方法

- 入力：[onoff_records.json](figures/2026-12-08-dataset-onoff-stats/onoff_records.json)（[12/08 の集計](2026-12-08-dataset-onoff-stats.md)）。DanceTrack val の25系列だけを使う。
- 区間：ある ID が見えないフレームの連続で、前後に見えるフレームがあるもの。長さ L。
  - full：GT の枠がない（spec 12/17 の ID の回復と同じ定義）
  - half：full に加え、他の GT の枠に自分の面積の50%以上が覆われる（奥行きを見ない代理）
- 窓に入る条件：再出現 r の直前の見えたフレームは r−L−1（t_diff = L+1）。SAM2 は t_diff = 1〜N−1 の pointer を読む（`sam2_base.py:1012`）。よって **L ≤ N−2 なら入る**。今の N=16 では L ≤ 14 まで。
- 母集団：L ≥ 15（今の窓から外れる区間）と L ≥ 16（指示どおりの「16フレーム以上」）。
- 95%区間：系列単位の bootstrap（2,000回、seed 0）。
- スクリプトと出力：[slot_coverage.py](figures/2026-12-19-pointer-slot-coverage/slot_coverage.py)、[slot_coverage.txt](figures/2026-12-19-pointer-slot-coverage/slot_coverage.txt)、[slot_coverage.json](figures/2026-12-19-pointer-slot-coverage/slot_coverage.json)

## 結果

full の L ≥ 16 は **226区間（21系列）**。12/17 の ID の回復（[id_recovery.py](figures/2026-12-17-pointer-mamba/id_recovery.py)）の226区間と同じ数で、定義も同じ。

| N（枠） | full・L ≥ 16（226） | full・L ≥ 15（240） | half・L ≥ 16（1,255） |
|---|---|---|---|
| 16（今） | 0% | 0% | 0% |
| 32 | 50.9% [44.2, 62.0] | 53.7% [46.0, 64.5] | 46.9% [42.0, 51.9] |
| 48 | 70.8% [63.8, 81.1] | 72.5% [64.8, 82.1] | 65.2% [60.2, 69.6] |
| 64 | 81.9% [75.5, 88.2] | 82.9% [76.8, 89.3] | 75.9% [72.1, 79.6] |
| 128 | 95.1% [91.7, 98.3] | 95.4% [92.0, 98.6] | 93.5% [90.9, 95.7] |
| 256 | 100% | 100% | 99.4% [99.0, 99.9] |

- 区間全体（full、1,370区間）の長さ：中央値4、90%点26、95%点45、99%点106。N=16 で全区間の82.5%は既に入っている。
- 226区間の長さの内訳（[12/17 の集計](2026-12-17-pointer-mamba-counts.md)）：16〜31 が123、32〜63 が64、64以上が39。上の表と矛盾しない（N=32 で 115/226、N=64 で 185/226）。

## 読み方の注意

- これは **GT の見え方** での上限。窓に入るのは「最後に GT が見えたフレームの pointer」であり、そのときモデルが本人を「いる」と判定していたとは限らない。
- P0 では、226区間のうち **162区間（71.7%）で、消えている間に予測 A が他の GT に付いた**（[12/17 ログ](2026-12-17-pointer-mamba.md)）。その間の pointer は `no_obj_ptr` ではなく別人のもので、枠を増やすと別人の pointer も増える。
- 「消えている間いない判定が続いた」割合は MOSE でだけ測っている：fit 174区間のうち 95（54.6%、95%区間 46.4〜63.2%）（[12/16](2026-12-16-pointer-noobj-mose-events.md)）。DanceTrack では測っていない。
- 「最後にいると判定したときの pointer を1個足す」は 12/17 の「Mamba なし」（lastvis）で、距離の制限なしで既に試している：DanceTrack HOTA 系列平均 +0.51（0 をまたぐ）、ID の回復 48 → 49/226。MOSE −0.46 pp [−1.16, +0.11]。
