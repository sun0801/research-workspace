---
date: 2026-12-08
project: sam2-mamba-motion-tracking
type: experiment
status: done
tags: [analysis, dancetrack, memory-contamination, confidence-gate, related-work]
---

# 別の人に乗っている間も、SAM2 の信頼度は高いままか（既存の記録の事後解析）

Deep Research の結果（[レポート](../papers/2026-12-08-deep-research-long-occlusion-reappearance.md)）で、主張の軸（[12/8 brainstorm](../../../../secretary/notes/brainstorm/2026-12-08-mamba-claim-axis.md)）の最大の競合は SambaMOTR の MaskObs（信頼度 0.5 以下なら state に入力を入れない）と MeMOTR の凍結（信頼度 0.5 以下なら記憶を更新しない）だと分かった。レポートは「信頼度と可視性は違う。別の人に乗り移って信頼度が高いままなら、信頼度のゲートは開いたままになる」と指摘している。手元の失敗（[候補マスクの分析](2026-12-08-candidate-gt-coverage.md)：記憶が別の人を追い続ける）がこの型かを、既存の記録だけで確かめた。推論・GPU は使っていない。

## 条件

- 記録：候補マスクの分析と同じ `*_candidate_debug.csv`（DanceTrack val 25系列、Hiera-tiny、追加学習なし、物体スコアの閾値 −1。SAM2 と手法1）。分類（A・C2）と GT との突き合わせは同じ分析の `analyze.py` をそのまま使った（box の IoU ≥ 0.5）。
- 信頼度：選んだ候補の **SAM の予測 IoU**（`sam_candidate_ious[selected_idx]`）。SAMURAI が記憶を選ぶ条件の1つ。**SAM2 の物体スコア（object score）はこの記録に残っておらず、見ていない。** MaskObs・MeMOTR の信頼度（検出の分類スコア）とも同じものではない。
- 閾値：0.5（SAMURAI の予測 IoU の閾値、MaskObs・MeMOTR の信頼度の閾値と同じ値）と 0.8（DAM4SAM の anchor の条件）。
- スクリプト：[conf_wrong.py](figures/2026-12-08-wrong-person-confidence/conf_wrong.py)、出力：[conf_wrong_out.md](figures/2026-12-08-wrong-person-confidence/conf_wrong_out.md)

## 結果（SAM2）

| 枠の種類 | 枠数 | 予測 IoU の中央値 | > 0.5 | > 0.8 |
|---|---|---|---|---|
| 本人に正しく乗っている | 129,743 | 0.931 | 99.3% | 93.0% |
| 別の人に乗っている（全体） | 64,712 | 0.917 | 96.0% | 87.1% |
| 別の人に乗っている区間のうち、100フレーム以上続くもの | 32,387 | 0.929 | **99.6%** | **95.7%** |
| 本人が見えない（GT なし）のに何か出している | 19,014 | 0.811 | 73.9% | 51.4% |

手法1（Mamba-state）もほぼ同じ（別の人の長い区間で > 0.5 が 99.8%、> 0.8 が 96.5%）。

## 読み

- **別の人に乗っている間も、予測 IoU は本人に正しく乗っている時と同じくらい高い。** 100フレーム以上続く長い区間では、0.5 を超える枠が 99.6%、0.8 を超える枠が 95.7% で、むしろ本人に正しく乗っている時より高い。予測 IoU はマスクのできのよさの推定で、「誰のマスクか」は見ていないため。
- したがって、予測 IoU を手がかりにした信頼度のゲート（SAMURAI の記憶の選び方、閾値 0.5・0.8）では、手元の主な失敗（別の人に乗り移った後の長い区間）で書き込みが止まらない。12/8 の主張の軸のうち「書き込み制御」の半分について、MaskObs・MeMOTR・SAMURAI 型の手設計のゲートとの差分の根拠になる。
- 本人が見えないのに出力している枠では、予測 IoU が下がる（中央値 0.81）ので、「見えない間に書かない」はある程度、信頼度で拾える。拾えないのは「別の人を本人と思い込む」方。

## 気になること

- SAM2 の物体スコア（出力するかを決める値）は見ていない。MaskObs に近い比較をするには、物体スコアを (フレーム, 物体) ごとに記録する推論が要る（GPU）。
- 別の人に乗り移る瞬間は2人が重なっていて、box の IoU ではどちらに乗ったか見分けにくい（候補マスクの分析と同じ注意）。長い区間（100フレーム以上）はこの影響を受けにくい。
- GT の最初の box でプロンプトした SAM2 単体の run で、SAM2MOT（検出で追加・修正する）ではない。
