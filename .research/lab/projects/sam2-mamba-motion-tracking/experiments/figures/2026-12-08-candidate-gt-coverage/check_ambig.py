"""乗り換えの瞬間の B（候補に正解あり）が、2人をまとめた box によるものかを確認する。"""
import os.path as osp, json
from collections import defaultdict
import numpy as np
from analyze import ROOT, RUNS, analyze_run, iou, load_gt
TAU=0.5
seqs=[s.strip() for s in open(osp.join(ROOT,"data/DanceTrack/testing_set.txt")) if s.strip()]
for name in ["SAM2","Mamba-state(Ours)"]:
    recs,_=analyze_run(RUNS[name],seqs,[TAU])
    fm=defaultdict(dict)
    for r in recs: fm[(r["seq"],r["oid"])][r["frame"]]=r
    rows=[]
    for key,m in fm.items():
        for fr,r in m.items():
            p=m.get(fr-1)
            if p is None or not p["gt"] or not r["gt"] or p["sel_iou"]<TAU or r["sel_iou"]>=TAU or r["sel_other"]<TAU: continue
            rows.append(r)
    B=[r for r in rows if r["best_iou"]>=TAU]; C=[r for r in rows if r["best_iou"]<TAU]
    for lab,S in [("B",B),("C",C)]:
        s=np.array([r["sel_iou"] for r in S]); b=np.array([r["best_iou"] for r in S])
        print(name,lab,len(S),"選んだ候補のGT IoU 分位(10/50/90)",np.round(np.percentile(s,[10,50,90]),2),
              "最良の候補のGT IoU 中央",np.round(np.median(b),2),
              "選んだ候補のGT IoU<0.3:",int((s<0.3).sum()))
