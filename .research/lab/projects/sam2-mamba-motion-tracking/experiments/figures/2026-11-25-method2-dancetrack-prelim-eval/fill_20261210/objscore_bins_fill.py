"""Sum the object-score logit bins (eval_thr_mot.py STATS_JSON) over the 25 sequences for S-F0 / S-Ab (threshold 0, fill).
  python objscore_bins_fill.py > objscore_bins_fill.txt
"""
import glob, json, os, collections
R = os.path.dirname(os.path.abspath(__file__))
K = ["le_-1", "-1_to_0", "0_to_1", "gt_1"]
for c in ["SF0", "SAb"]:
    fs = {}
    for d in [f"{R}/{c}_fill", f"{R}/{c}_fill_pro4500"]:
        for p in glob.glob(f"{d}/sam2_small/*_objscore_bins.json"):
            s = os.path.basename(p).split("_")[0]
            assert s not in fs, (c, s)
            fs[s] = p
    assert len(fs) == 25, (c, len(fs))
    tot = collections.Counter()
    for p in fs.values():
        j = json.load(open(p)); assert j["threshold"] == 0.0, p
        tot.update(j["logit_bins"])
    n = sum(tot[k] for k in K)
    print(f"{c:4} total {n}  " + "  ".join(f"{k} {tot[k]} ({tot[k] / n * 100:.2f}%)" for k in K))
