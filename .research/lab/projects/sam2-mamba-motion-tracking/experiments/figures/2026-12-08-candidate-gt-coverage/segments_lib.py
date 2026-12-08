"""segments.py の区間の集計を関数にしたもの（analyze_m2.py から使う）。定義は segments.py と同じ。"""
from collections import defaultdict
TAU = 0.5


def seg_rows(name, recs):
    fm = defaultdict(dict)
    for r in recs:
        if r["gt"]:
            fm[(r["seq"], r["oid"])][r["frame"]] = r
    segs = []
    for key, m in fm.items():
        cur = []
        for f in sorted(m):
            r = m[f]
            if r["sel_iou"] < TAU and (not cur or f == cur[-1]["frame"] + 1):
                cur.append(r)
            else:
                if cur:
                    segs.append(cur)
                cur = [r] if r["sel_iou"] < TAU else []
        if cur:
            segs.append(cur)
    rows = []
    for lo, hi, lab in [(1, 9, "1〜9"), (10, 99, "10〜99"), (100, 10**9, "100以上")]:
        S = [s for s in segs if lo <= len(s) <= hi]
        nf = sum(len(s) for s in S)
        nb = sum(sum(r["best_iou"] >= TAU for r in s) for s in S)
        any_b = sum(any(r["best_iou"] >= TAU for r in s) for s in S)
        first = sum(s[0]["best_iou"] >= TAU for s in S)
        rows.append(f"| {name} | {lab} | {len(S)} | {nf} | {nb} ({100*nb/max(nf,1):.1f}%) | {any_b} ({100*any_b/max(len(S),1):.0f}%) | {first} ({100*first/max(len(S),1):.0f}%) |")
    return rows
