"""別の人に乗っている枠で、SAM の予測 IoU（信頼度の代わり）が高いままかを見る。既存の candidate_debug.csv を読むだけ。"""
import sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, "/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-08-candidate-gt-coverage")
import analyze as A

seqs = sorted(d for d in __import__("os").listdir(A.GT_ROOT) if d.startswith("dancetrack"))
TAU = 0.5
for name in ("SAM2", "Mamba-state(Ours)"):
    recs, _ = A.analyze_run(A.RUNS[name], seqs, [TAU])
    for r in recs:
        r["conf"] = r["sam_iou"][r["sel_idx"]]
    # 長く外れる区間：同じ物体で C2 が連続する長さ
    by = defaultdict(list)
    for r in recs:
        by[(r["seq"], r["oid"])].append(r)
    runlen = {}
    for k, rs in by.items():
        rs.sort(key=lambda r: r["frame"])
        i = 0
        while i < len(rs):
            r = rs[i]
            isc2 = r["gt"] and r["best_iou"] < TAU and not r["all_empty"] and r["sel_other"] >= TAU
            if not isc2:
                i += 1; continue
            j = i
            while j + 1 < len(rs) and rs[j + 1]["frame"] == rs[j]["frame"] + 1:
                q = rs[j + 1]
                if q["gt"] and q["best_iou"] < TAU and not q["all_empty"] and q["sel_other"] >= TAU:
                    j += 1
                else:
                    break
            for t in range(i, j + 1):
                runlen[id(rs[t])] = j - i + 1
            i = j + 1
    groups = {
        "A 本人に正しく乗っている": [r for r in recs if r["gt"] and r["sel_iou"] >= TAU],
        "C2 別の人に乗っている（全体）": [r for r in recs if id(r) in runlen],
        "C2 のうち100フレーム以上続く区間": [r for r in recs if runlen.get(id(r), 0) >= 100],
        "GT なし（本人が見えない）で何か出している": [r for r in recs if not r["gt"] and not r["sel_empty"]],
    }
    print(f"\n## {name}（DanceTrack val 25系列、tiny、閾値 −1 の run）")
    print("| 枠の種類 | 枠数 | 予測 IoU 中央値 | > 0.5 の割合（SAMURAI・MaskObs の閾値） | > 0.8 の割合（DAM4SAM の閾値） |")
    print("|---|---|---|---|---|")
    for g, rs in groups.items():
        c = np.array([r["conf"] for r in rs])
        print(f"| {g} | {len(c)} | {np.median(c):.3f} | {100*np.mean(c>0.5):.1f}% | {100*np.mean(c>0.8):.1f}% |")
