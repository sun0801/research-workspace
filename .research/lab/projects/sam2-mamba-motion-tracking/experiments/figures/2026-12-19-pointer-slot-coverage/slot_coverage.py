"""GT-only estimate: among DanceTrack val gaps (runs of off frames with on frames on both sides),
how many have their last visible frame inside the object-pointer window of N slots?

At the reappearance frame r after a gap of L off frames, the last on frame is r-L-1 (t_diff = L+1).
SAM2 reads non-cond pointers at t_diff = 1..N-1 (sam2_base.py L1012), so the last on frame
is in the window iff L+1 <= N-1, i.e. L <= N-2.  N=16 (current) covers L <= 14.

Input: ../2026-12-08-dataset-onoff-stats/onoff_records.json (made by onoff_stats.py).
Levels: full = no GT box; half = full or >=50% of own box covered by other GT boxes (proxy).
Bootstrap: 95% interval by resampling sequences (gaps cluster within a sequence).
"""
import json, os, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(HERE, "..", "2026-12-08-dataset-onoff-stats", "onoff_records.json")
VAL = sorted(os.path.basename(p) for p in glob.glob("/mnt/HDD10TB-2/aburatani/dataset/DanceTrack/val/val/dancetrack*"))
NS = [16, 32, 48, 64, 128, 256]
MINS = [15, 16]   # L >= 15: outside the current window; L >= 16: "unseen for 16 frames or more"
rng = np.random.default_rng(0)

d = json.load(open(REC))["DanceTrack"]
assert len(VAL) == 25 and all(s in d for s in VAL), (len(VAL), [s for s in VAL if s not in d])

out = {"val_sequences": VAL, "levels": {}}
for lvl in ("full", "half"):
    per_seq = {s: np.array([g for r in d[s]["levels"][lvl] for g in r["gaps"]], int) for s in VAL}
    allg = np.concatenate(list(per_seq.values()))
    res = {"n_gaps_all": int(len(allg)),
           "gap_len_quantiles": {q: float(np.quantile(allg, q / 100)) for q in (50, 75, 90, 95, 99)} if len(allg) else {},
           "covered_all_gaps": {}, "by_min_len": {}}
    for N in NS:
        res["covered_all_gaps"][N] = float(np.mean(allg <= N - 2))
    for m in MINS:
        sub = {s: g[g >= m] for s, g in per_seq.items()}
        pop = np.concatenate(list(sub.values()))
        row = {"n_gaps": int(len(pop)), "n_seq_with_gap": int(sum(len(g) > 0 for g in sub.values())), "coverage": {}}
        for N in NS:
            hit = {s: (int((g <= N - 2).sum()), len(g)) for s, g in sub.items()}
            k = sum(h for h, _ in hit.values()); n = sum(t for _, t in hit.values())
            arr = np.array(list(hit.values()))
            bs = []
            for _ in range(2000):
                idx = rng.integers(0, len(arr), len(arr))
                nn = arr[idx, 1].sum()
                if nn: bs.append(arr[idx, 0].sum() / nn)
            row["coverage"][N] = {"covered": k, "total": n, "frac": k / n if n else None,
                                  "ci95": [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))] if bs else None}
        res["by_min_len"][m] = row
    out["levels"][lvl] = res

json.dump(out, open(os.path.join(HERE, "slot_coverage.json"), "w"), indent=1)
for lvl, res in out["levels"].items():
    print(f"[{lvl}] all gaps={res['n_gaps_all']} quantiles={res['gap_len_quantiles']}")
    print("  share of ALL gaps covered:", {N: round(v, 3) for N, v in res["covered_all_gaps"].items()})
    for m, row in res["by_min_len"].items():
        print(f"  L>={m}: n={row['n_gaps']} (seq {row['n_seq_with_gap']}/25)")
        for N, c in row["coverage"].items():
            print(f"    N={N:>3}: {c['covered']}/{c['total']} = {c['frac']:.3f}  CI95 {c['ci95'][0]:.3f}-{c['ci95'][1]:.3f}")
