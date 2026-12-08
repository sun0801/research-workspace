"""外れている区間（正解ありで選んだ候補が IoU<0.5 の連続フレーム）ごとに、候補に正解が入っていたフレームの割合を見る。"""
import os.path as osp
from collections import defaultdict
import numpy as np
from analyze import ROOT, RUNS, analyze_run
TAU=0.5
seqs=[s.strip() for s in open(osp.join(ROOT,"data/DanceTrack/testing_set.txt")) if s.strip()]
out=["# 外れている区間ごとの、候補に正解があったフレームの割合（IoU≥0.5）","",
     "| 手法 | 区間の長さ | 区間数 | 区間のフレーム数 | 候補に正解があったフレーム | 1度でも候補に正解があった区間 | 区間の先頭フレームで候補に正解 |","|---|---|---|---|---|---|---|"]
for name,d in RUNS.items():
    recs,_=analyze_run(d,seqs,[TAU])
    fm=defaultdict(dict)
    for r in recs:
        if r["gt"]: fm[(r["seq"],r["oid"])][r["frame"]]=r
    segs=[]
    for key,m in fm.items():
        fr=sorted(m); cur=[]
        for f in fr:
            r=m[f]
            if r["sel_iou"]<TAU and (not cur or f==cur[-1]["frame"]+1): cur.append(r)
            else:
                if cur: segs.append(cur)
                cur=[r] if r["sel_iou"]<TAU else []
        if cur: segs.append(cur)
    for lo,hi,lab in [(1,9,"1〜9"),(10,99,"10〜99"),(100,10**9,"100以上")]:
        S=[s for s in segs if lo<=len(s)<=hi]
        nf=sum(len(s) for s in S); nb=sum(sum(r["best_iou"]>=TAU for r in s) for s in S)
        any_b=sum(any(r["best_iou"]>=TAU for r in s) for s in S); first=sum(s[0]["best_iou"]>=TAU for s in S)
        out.append(f"| {name} | {lab} | {len(S)} | {nf} | {nb} ({100*nb/max(nf,1):.1f}%) | {any_b} ({100*any_b/max(len(S),1):.0f}%) | {first} ({100*first/max(len(S),1):.0f}%) |")
t="\n".join(out)+"\n"; open("segments.md","w").write(t); print(t)
