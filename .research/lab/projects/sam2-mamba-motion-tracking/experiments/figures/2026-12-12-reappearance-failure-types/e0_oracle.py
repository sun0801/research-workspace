"""E0 oracle: fix only the failed events of a given class by swapping pred IDs a<->b from the reappearance frame r on
(a = ID given to GT g after the hidden run, b = ID g had before). Lost events (no a) are not fixable this way and are left as is.
Events touching an ID already used by an earlier fixed event in the same sequence are skipped (counted).
Usage: python -I e0_oracle.py <e0_json> <track_dir> <out_root> <Lmin>
"""
import json, os, sys
from collections import defaultdict
E, TR, OUT, LMIN = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
ev = [x for x in json.load(open(E))["events"] if x["L"] >= LMIN and x["outcome"] == "switched"]

def cls(x):
    if x["state"] in ("absent_back", "gone"):
        return "absent_overlap" if x.get("iou_static", 0) > 0.1 else "absent_nooverlap"
    return "riding"  # hijack / drift / on_g: original track still output at r

groups = {"absent_overlap": ["absent_overlap"], "absent_nooverlap": ["absent_nooverlap"], "riding": ["riding"],
          "absent_all": ["absent_overlap", "absent_nooverlap"], "all": ["absent_overlap", "absent_nooverlap", "riding"]}
stats = {}
seqs = sorted(f[:-4] for f in os.listdir(TR) if f.endswith(".txt"))
for gname, cl in groups.items():
    d = os.path.join(OUT, gname); os.makedirs(d, exist_ok=True); used, skipped = 0, 0
    for s in seqs:
        lines = [l.rstrip("\n").split(",") for l in open(os.path.join(TR, s + ".txt")) if l.strip()]
        es = sorted([x for x in ev if x["seq"] == s and cls(x) in cl], key=lambda x: x["r"])
        touched = set()
        for x in es:
            a, b = x["a"], x["b"]
            if a in touched or b in touched: skipped += 1; continue
            touched |= {a, b}; used += 1
            # reappearance frame r = first frame where a is matched to g after the run; approximate with a's frames
            r = x["r"]
            for p in lines:
                f, i = int(float(p[0])), int(float(p[1]))
                if f >= r and i == a: p[1] = str(b)
                elif f >= r and i == b: p[1] = str(a)
        open(os.path.join(d, s + ".txt"), "w").write("".join(",".join(p) + "\n" for p in lines))
    stats[gname] = dict(applied=used, skipped=skipped)
print(json.dumps(stats))
