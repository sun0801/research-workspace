"""Aggregate C1 (spec 2026-11-17): J&F per condition, dependence (cond - identity), paired difference vs A-b softmax.
Rows are objects (one J&F per object = mean over its scored frames); video = mean over its objects; bootstrap over
videos (agg.py: 10,000, seed 123). Checks that every condition has the same objects, prompts and scored frames."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agg  # noqa: E402

CONDS = ("softmax", "identity", "raft", "dis", "base3", "base9")
ap = argparse.ArgumentParser(); ap.add_argument("--runs", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
rows = {}
for c in CONDS:
    for l in (a.runs / c / "objects.jsonl").read_text().splitlines():
        r = json.loads(l)
        k = (r["video"], r["object_id"])
        x = rows.setdefault(k, {"video": r["video"], "object": r["object_id"], "sig": (r["prompt_seed"], r["frames_scored"])})
        assert x["sig"] == (r["prompt_seed"], r["frames_scored"]), (c, k)
        x[c] = r["J&F"]
rows = [r for r in rows.values() if all(c in r for c in CONDS)]
jf = lambda c: (lambda r: None if r[c] is None else 100 * r[c])
L = [f"objects {len(rows)}, videos {len({r['video'] for r in rows})}", "",
     "| 条件 | J&F（動画平均、%） | 依存（条件 − identity、pp） | 条件 − softmax（pp） | W の期待移動距離（マス、全マス） |", "|---|---|---|---|---|"]
for c in CONDS:
    st = a.runs / c / "corr_stats.jsonl"
    disp = [x["displacement"] for x in map(json.loads, st.read_text().splitlines()) if "displacement" in x] if st.exists() else []
    d = f"{sum(disp)/len(disp):.2f}" if disp else "—（輸送なし）"
    L.append(f"| {c} | {agg.fmt(agg.summary(rows, jf(c)), nd=2)} | {agg.fmt(agg.paired(rows, jf(c), jf('identity')), True, 2)} | "
             f"{agg.fmt(agg.paired(rows, jf(c), jf('softmax')), True, 2)} | {d} |")
L.append("")
for c in ("raft", "dis"):
    m, lo, hi, n = agg.paired(rows, jf(c), jf("softmax"))
    L.append(f"- {c} − softmax の下限 {lo:+.2f}: " + ("下回らない（下限 ≥ 0）" if lo >= 0 else "下回るか 0 をまたぐ"))
ok = all(agg.paired(rows, jf(c), jf("softmax"))[1] >= 0 for c in ("raft", "dis"))
L.append("- 読み方（spec）：" + ("「並びを直すと state の使われ方が良くなりうる」" if ok else "「学習済みの Mamba には、並びの改善はそのままは効かない」"))
a.out.write_text("\n".join(L) + "\n"); print("\n".join(L))
