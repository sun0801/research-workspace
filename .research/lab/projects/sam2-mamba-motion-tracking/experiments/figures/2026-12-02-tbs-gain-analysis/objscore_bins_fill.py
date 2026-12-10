"""Sum the object-score logit bins (eval_thr_mot.py STATS_JSON) over the 25 DanceTrack val sequences per condition
(threshold 0, fill_hole post-processing on). Looks in <cond>_fill, <cond>_fill_pro4500 and from141/<cond>_fill.
  python objscore_bins_fill.py > objscore_bins_fill.txt
"""
import glob, json, os, collections
R = os.path.dirname(os.path.abspath(__file__))
K = ["le_-1", "-1_to_0", "0_to_1", "gt_1"]
for c in ["T0", "TAb", "TBS", "TBdec", "TCdec"]:
    fs = {}
    for d in [f"{R}/{c}_fill", f"{R}/{c}_fill_pro4500", f"{R}/from141/{c}_fill"]:
        for p in glob.glob(f"{d}/**/*_objscore_bins.json", recursive=True):
            s = os.path.basename(p).split("_")[0]
            assert s not in fs, (c, s, p, fs[s])
            fs[s] = p
    assert len(fs) == 25, (c, len(fs))
    tot = collections.Counter()
    for s, p in fs.items():
        j = json.load(open(p))
        assert j["threshold"] == 0.0, p
        tot.update(j["logit_bins"])
    n = sum(tot[k] for k in K)
    print(f"{c:6} total {n}  " + "  ".join(f"{k} {tot[k]} ({tot[k] / n * 100:.2f}%)" for k in K))
