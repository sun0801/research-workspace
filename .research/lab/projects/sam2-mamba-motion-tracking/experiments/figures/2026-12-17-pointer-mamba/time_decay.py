"""Recall (a GT box with some predicted box of IoU >= 0.5 in the same frame, any ID) and predicted boxes per GT box,
by frame range (1-100, 100-300, 300-600, 600+), P0 vs resid_all (or env ROWS=a,b,...), for the given DanceTrack val sequences (12/18 check
of the resid_all collapse). Usage: python time_decay.py SEQ [SEQ ...]"""
import numpy as np, collections, sys
GT="/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/val/val"
RES="/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/pointer_mamba_20261217"
def load(p):
    d=collections.defaultdict(list)
    for l in open(p):
        v=l.split(','); d[int(float(v[0]))].append([float(x) for x in v[2:6]])
    return d
def iou(a,b):
    a=np.array(a);b=np.array(b)
    if len(a)==0 or len(b)==0: return np.zeros((len(a),len(b)))
    ax2=a[:,0]+a[:,2];ay2=a[:,1]+a[:,3];bx2=b[:,0]+b[:,2];by2=b[:,1]+b[:,3]
    iw=np.clip(np.minimum(ax2[:,None],bx2[None])-np.maximum(a[:,0][:,None],b[:,0][None]),0,None)
    ih=np.clip(np.minimum(ay2[:,None],by2[None])-np.maximum(a[:,1][:,None],b[:,1][None]),0,None)
    I=iw*ih; U=(a[:,2]*a[:,3])[:,None]+(b[:,2]*b[:,3])[None]-I
    return I/np.maximum(U,1e-9)
import os
ROWS=os.environ.get("ROWS","P0,resid_all").split(",")
for seq in sys.argv[1:]:
    g=load(f"{GT}/{seq}/gt/gt.txt"); n=max(g)
    out=[]
    for row in ROWS:
        p=load(f"{RES}/{row}/sam2_small/{seq}.txt")
        bins=[(0,100),(100,300),(300,600),(600,n+1)]
        r=[]
        for lo,hi in bins:
            m=t=fp=0
            for f in range(lo+1,min(hi,n+1)):
                M=iou(g.get(f,[]),p.get(f,[]))
                t+=len(g.get(f,[])); m+=int((M.max(1)>=0.5).sum()) if M.size else 0; fp+=len(p.get(f,[]))
            r.append(f"{m/max(t,1):.2f}/{fp/max(t,1):.2f}")
        out.append(f"{row}: "+" ".join(r))
    print(seq, n, "| recall/pred-per-gt by frames 1-100,100-300,300-600,600+ |", " || ".join(out))
