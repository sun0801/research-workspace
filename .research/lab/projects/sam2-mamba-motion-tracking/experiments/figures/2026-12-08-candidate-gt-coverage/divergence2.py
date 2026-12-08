"""候補が初めて SAM2 と違うのは、各 ID の追跡の何フレーム目か（選択が同じままの ID）。"""
import os.path as osp, numpy as np
from collections import defaultdict
from analyze import ROOT, RUNS
from divergence import load, seqs
for name in ["SAMURAI(KF)", "Mamba-state(Ours)"]:
    pos = []
    for seq in seqs:
        a, b = load(RUNS["SAM2"], seq), load(RUNS[name], seq)
        objs = defaultdict(list)
        for k in a:
            if k in b: objs[k[0]].append(k[1])
        for o, frs in objs.items():
            frs.sort()
            fc = next((i for i, f in enumerate(frs) if a[(o, f)][0] != b[(o, f)][0]), None)
            fs = next((i for i, f in enumerate(frs) if a[(o, f)][1] != b[(o, f)][1]), None)
            if fc is not None and (fs is None or fs > fc): pos.append(fc)
    pos = np.array(pos)
    print(name, "IDs", len(pos), "追跡の何フレーム目で候補が初めて違うか（0=プロンプトの次）: 分位 10/50/90 =", np.percentile(pos, [10, 50, 90]), " ≤3フレーム目:", int((pos <= 3).sum()))
