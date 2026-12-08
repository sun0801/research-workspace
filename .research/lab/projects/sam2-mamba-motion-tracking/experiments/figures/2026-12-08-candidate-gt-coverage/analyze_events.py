"""崩れた瞬間を絞り込んで、候補に正解があったかを見る（analyze.py の続き）。

- 持続する崩れ: 直前フレームが正解（IoU≥tau）で、このフレームから正解ありのフレームが K 個続けて外れる
- 別の人への乗り換え: 直前フレームが正解で、このフレームで選んだ候補が別の正解の人に重なる（IoU≥tau）
それぞれ、その瞬間に 3 候補のどれかが正解に当たっていたか（B）、どれも当たっていなかったか（C）を数える。
B は、選んだ候補がまだ同じ人に部分的に重なっているか（粒度の違い）、別の人・背景か、も分ける。
"""
import os.path as osp
from collections import defaultdict

import numpy as np

from analyze import ROOT, RUNS, analyze_run

TAU = 0.5
KS = [1, 10, 30]


def main():
    seqs = [s.strip() for s in open(osp.join(ROOT, "data/DanceTrack/testing_set.txt")) if s.strip()]
    out = [f"# 崩れた瞬間の内訳（DanceTrack val {len(seqs)} 系列、IoU≥{TAU}）"]
    for name, d in RUNS.items():
        recs, _ = analyze_run(d, seqs, [TAU])
        by_obj = defaultdict(dict)
        for r in recs:
            by_obj[(r["seq"], r["oid"])][r["frame"]] = r
        out.append(f"\n## {name}")
        out.append("| 崩れの定義 | 回数 | B 候補にあった | うち粒度（選んだ候補も同じ人に IoU≥0.3） | うち別の人を選んだ | C 候補になかった | うち別の人 | うち空 | 動き予測が正解に当たっていた（B / C） |")
        out.append("|---|---|---|---|---|---|---|---|---|")
        for mode in [f"持続 K={k}" for k in KS] + ["別の人へ乗り換え", "別の人へ乗り換え＋K=30持続"]:
            cnt = dict(n=0, B=0, Bg=0, Bo=0, C=0, Co=0, Ce=0, pB=[0, 0], pC=[0, 0])
            for key, fm in by_obj.items():
                frames = sorted(f for f, r in fm.items() if r["gt"])
                for i, fr in enumerate(frames):
                    r = fm[fr]
                    p = fm.get(fr - 1)
                    if p is None or not p["gt"] or p["sel_iou"] < TAU or r["sel_iou"] >= TAU:
                        continue
                    if mode.startswith("持続"):
                        k = int(mode.split("=")[1])
                        nxt = frames[i:i + k]
                        if len(nxt) < k or any(fm[f]["sel_iou"] >= TAU for f in nxt):
                            continue
                    else:
                        if r["sel_other"] < TAU:
                            continue
                        if "持続" in mode:
                            nxt = frames[i:i + 30]
                            if len(nxt) < 30 or any(fm[f]["sel_iou"] >= TAU for f in nxt):
                                continue
                    cnt["n"] += 1
                    has_pred = r["pred_iou"] is not None
                    if r["best_iou"] >= TAU:
                        cnt["B"] += 1
                        if r["sel_other"] >= TAU:
                            cnt["Bo"] += 1
                        elif r["sel_iou"] >= 0.3:
                            cnt["Bg"] += 1
                        if has_pred:
                            cnt["pB"][1] += 1
                            cnt["pB"][0] += int(r["pred_iou"] >= TAU)
                    else:
                        cnt["C"] += 1
                        if r["all_empty"]:
                            cnt["Ce"] += 1
                        elif r["sel_other"] >= TAU:
                            cnt["Co"] += 1
                        if has_pred:
                            cnt["pC"][1] += 1
                            cnt["pC"][0] += int(r["pred_iou"] >= TAU)
            n = cnt["n"]
            P = lambda x: f"{x} ({100 * x / n:.0f}%)" if n else "0"
            pr = lambda a: f"{a[0]}/{a[1]}" if a[1] else "—"
            out.append(f"| {mode} | {n} | {P(cnt['B'])} | {P(cnt['Bg'])} | {P(cnt['Bo'])} | {P(cnt['C'])} | {P(cnt['Co'])} | {P(cnt['Ce'])} | {pr(cnt['pB'])} / {pr(cnt['pC'])} |")
    text = "\n".join(out) + "\n"
    open(osp.join(osp.dirname(osp.abspath(__file__)), "events.md"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
