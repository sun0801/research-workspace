"""SAMURAI を今のコードで回し直した run（12/08、A4000・fp16・閾値 −1）で、analyze.py・segments.py と同じ表を作る。
比べるために、手法1の表の SAM2・SAMURAI(5/20)・手法1 も並べる。"""
import os.path as osp
from analyze import ROOT, RUNS, analyze_run, summarize
from segments_lib import seg_rows
seqs = [s.strip() for s in open(osp.join(ROOT, "data/DanceTrack/testing_set.txt")) if s.strip()]
runs = {"SAMURAI(12/08 再実行)": "results/samurai_rerun_20261208/samurai_tiny",
        "SAMURAI(5/20, 表の行)": RUNS["SAMURAI(KF)"], "SAM2": RUNS["SAM2"], "Mamba-state(Ours)": RUNS["Mamba-state(Ours)"]}
out = ["# SAMURAI の回し直し（12/08、今のコード、A4000・fp16・閾値 −1）"]
seg = {}
for name, d in runs.items():
    recs, _ = analyze_run(d, seqs, [0.5])
    summarize(name, recs, [0.5], out)
    seg[name] = recs
out += ["", "## 外れている区間（IoU≥0.5）", "", "| 手法 | 区間の長さ | 区間数 | 区間のフレーム数 | 候補に正解があったフレーム | 1度でも候補に正解があった区間 | 区間の先頭フレームで候補に正解 |", "|---|---|---|---|---|---|---|"]
for name, recs in seg.items():
    out += seg_rows(name, recs)
t = "\n".join(out) + "\n"
open(osp.join(osp.dirname(osp.abspath(__file__)), "summary_samurai_rerun.md"), "w").write(t)
print(t)
