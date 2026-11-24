"""Step 5: aggregate. Usage: report.py <cand> -> results_<cand>.json and printed tables (train main, val check, MOT17 description)."""
import json, pickle, sys
import numpy as np
import analysis as an

RUNS = an.RUNS
BINS = [("7-15", 7, 15), ("16-40", 16, 40), ("41+", 41, 10**9)]
M = an.METHODS


def sel(ev, ds, lo=16, hi=10**9):
    return [e for e in ev if e["ds"] == ds and lo <= e["L"] <= hi]


def top1(ev, m, tag="mean"):
    return float(np.mean([e[f"{tag}:{m}:ok"] for e in ev])) if ev else None


def block(ev):
    out = dict(n=len(ev), n_series=len({e["seq"] for e in ev}))
    if not ev:
        return out
    out["top1"] = {m: top1(ev, m) for m in M}
    out["top1_max"] = {m: top1(ev, m, "max") for m in M}
    out["margin_mid"] = float(np.mean([e["mean:first+mid:margin"] for e in ev]))
    out["margin_first"] = float(np.mean([e["mean:first:margin"] for e in ev]))
    nb = [e for e in ev if e["neighbor_in_cands"]]
    out["neighbor"] = dict(n=len(nb), win={m: float(np.mean([e[f"nbwin:{m}"] for e in nb])) if nb else None for m in M})
    out["old_empty_frac"] = float(np.mean([e["n_old"] == 0 for e in ev]))
    out["all_valid"] = dict(n=sum(e["all_valid"] for e in ev), top1_first=top1([e for e in ev if e["all_valid"]], "first"), top1_mid=top1([e for e in ev if e["all_valid"]], "first+mid"))
    out["self_invalid"] = sum(not e["self_valid"] for e in ev); out["others_invalid_events"] = sum(e["others_invalid"] > 0 for e in ev)
    with_old = [e for e in ev if e["n_old"] >= 1]
    out["with_old"] = dict(n=len(with_old), first=top1(with_old, "first"), mid=top1(with_old, "first+mid"), pre=top1(with_old, "first+pre"), old=top1(with_old, "first+old"))
    five = [e for e in ev if e["n_pre"] == 5 and e["n_sp"] == 5]
    out["five"] = dict(n=len(five), spread5=top1(five, "first+spread5"), pre=top1(five, "first+pre"))
    pos = [e for e in ev]
    both = sum(1 for e in pos if e["mean:first+mid:ok"] and e["pos_ok"]); po = sum(1 for e in pos if e["mean:first+mid:ok"] and not e["pos_ok"])
    xo = sum(1 for e in pos if (not e["mean:first+mid:ok"]) and e["pos_ok"]); nn = len(pos) - both - po - xo
    out["pos_breakdown"] = dict(both=both, pointer_only=po, position_only=xo, neither=nn, pos_undeterminable=sum(e["pos_ok"] is None for e in pos))
    out["by_bin"] = {n: dict(n=len([e for e in ev if lo <= e["L"] <= hi]), **{m: top1([e for e in ev if lo <= e["L"] <= hi], m) for m in M}) for n, lo, hi in BINS}
    out["hist_logit_mean"] = float(np.mean([e["hist_logit"] for e in ev]))
    return out


def main(name):
    ev, cnts = pickle.load(open(f"{RUNS}/events_{name}.pkl", "rb"))
    R = dict(cand=name, counts={f"{k[0]}/{k[1]}": v for k, v in cnts.items()})
    for ds in sorted({e["ds"] for e in ev}):
        sub = sel(ev, ds)
        R[ds] = block(sub)
        if len(sub) >= 2:
            R[ds]["d1_mid_minus_first"] = an.boot(sub, "first+mid", "first")
            R[ds]["d2_mid_minus_pre"] = an.boot(sub, "first+mid", "first+pre")
            R[ds]["ref_old_minus_first"] = an.boot(sub, "first+old", "first")
            five = [e for e in sub if e["n_pre"] == 5 and e["n_sp"] == 5]
            if len(five) >= 2:
                R[ds]["ref_spread5_minus_pre"] = an.boot(five, "first+spread5", "first+pre")
        R[ds]["all_L>=7"] = block(sel(ev, ds, 7))
    json.dump(R, open(f"{RUNS}/results_{name}.json", "w"), indent=1, default=float)
    return R


if __name__ == "__main__":
    R = main(sys.argv[1])
    for ds in R:
        if isinstance(R[ds], dict) and "n" in R[ds]:
            print(ds, "n=", R[ds]["n"], "series=", R[ds]["n_series"])
            for k in ("d1_mid_minus_first", "d2_mid_minus_pre"):
                if k in R[ds]:
                    r = R[ds][k]; print("  ", k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in r.items()}, an.reading(r))
