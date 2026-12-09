"""K・M の判定（spec 2026-12-09-sam2mot-method1-motion の「K・M の判定」）。

組ごとに2つの量を出す。
- 全体の差：TrackEval の COMBINED（25系列を合算して計算し直した値）の差
- 系列平均の差と区間：25系列を名前で対応させた差の等しい重みの平均と、paired bootstrap の 95% 区間
  （10,000 回・seed 123、random.Random(123).randrange で 10,000 x 25 を引く。2.5・97.5 百分位。
  11/26 の paired_boot3.py と同じ引き方。全ての組・指標で同じ再標本、丸める前の値）
HOTA の読み（改善／悪化／揺れと区別できない／符号の食い違い）は spec の表どおり。

使い方: python judge_km.py <名前=trackeval の JSON> ... --pairs A:B,A:B,... [--out-json path]
（差は B − A）
"""
import argparse
import json
import random

import numpy as np

METRICS = ["HOTA", "DetA", "AssA", "MOTA", "IDF1", "IDSW"]


def verdict(comb, lo, hi):
    if lo > 0 or hi < 0:
        if comb > 0 and lo > 0:
            return "改善"
        if comb < 0 and hi < 0:
            return "悪化"
        return "符号の食い違い"
    return "揺れと区別できない"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--out-json")
    a = ap.parse_args()
    res = {}
    for r in a.runs:
        name, path = r.split("=", 1)
        res[name] = json.load(open(path))["results"]
    seqs = sorted(s for s in res[next(iter(res))] if s != "COMBINED")
    assert len(seqs) == 25 and all(sorted(s for s in v if s != "COMBINED") == seqs for v in res.values())
    rng = random.Random(123)
    idx = np.array([[rng.randrange(len(seqs)) for _ in seqs] for _ in range(10000)])
    out = []
    for p in a.pairs.split(","):
        A, B = p.split(":")
        row = {"pair": f"{B} - {A}"}
        for m in METRICS:
            comb = float(res[B]["COMBINED"][m]) - float(res[A]["COMBINED"][m])
            d = np.array([float(res[B][q][m]) - float(res[A][q][m]) for q in seqs])
            bm = d[idx].mean(axis=1)
            lo, hi = np.percentile(bm, [2.5, 97.5])
            row[m] = {"combined_diff": comb, "seq_mean_diff": float(d.mean()), "ci95": [float(lo), float(hi)],
                      "seq_sd": float(d.std(ddof=1)), "n_up": int((d > 0).sum()), "n_down": int((d < 0).sum()),
                      "min": [float(d.min()), seqs[int(d.argmin())]], "max": [float(d.max()), seqs[int(d.argmax())]]}
        h = row["HOTA"]
        row["verdict_HOTA"] = verdict(h["combined_diff"], *h["ci95"])
        out.append(row)
        print(f"== {row['pair']}  HOTA の読み: {row['verdict_HOTA']}")
        for m in METRICS:
            r = row[m]
            print(f"  {m:5s} 全体 {r['combined_diff']:+.4f} | 系列平均 {r['seq_mean_diff']:+.4f} "
                  f"[{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}] sd {r['seq_sd']:.4f} "
                  f"(上 {r['n_up']}/25, 下 {r['n_down']}/25) min {r['min'][0]:+.3f} {r['min'][1]} "
                  f"max {r['max'][0]:+.3f} {r['max'][1]}")
    if a.out_json:
        json.dump(out, open(a.out_json, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
