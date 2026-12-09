"""手法2の側（T-0・T-BS、閾値 0・bf16）で、analyze.py・segments.py と同じ表を作る。
注釈：dancetrack0041・0094 だけ RTX PRO 4500、残り23系列は RTX A4000（各系列で T-0 と T-BS は同じ機種）。"""
import os
import os.path as osp
import analyze
from analyze import ROOT, summarize
from segments_lib import seg_rows

# 12/09: M2_R / M2_TAG / M2_OUT / M2_NOTE で、後処理ありの回し直し（m2_tiny_20261209_fill、<cond>_fill）にも使う
R = os.environ.get("M2_R", "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_tiny_20261126")
TAG = os.environ.get("M2_TAG", "_thr0_cand")
OUT = os.environ.get("M2_OUT", "summary_m2.md")
NOTE = os.environ.get("M2_NOTE", "")


def csv_path(cond, seq):
    suf = "_pro4500" if seq in ("dancetrack0041", "dancetrack0094") else ""
    for base in (R, osp.join(R, "from141")):
        p = osp.join(base, f"{cond}{TAG}{suf}", "sam2_tiny", f"{seq}_candidate_debug.csv")
        if osp.exists(p):
            return p
    raise FileNotFoundError(f"{cond} {seq}")


def main():
    seqs = [s.strip() for s in open(osp.join(ROOT, "data/DanceTrack/testing_set.txt")) if s.strip()]
    out = ["# 候補マスクに正解が入っているか：手法2の側（DanceTrack val 25 系列、Hiera-tiny、物体スコア閾値 0、bf16）" + NOTE,
           "", "注釈：dancetrack0041・0094 だけ RTX PRO 4500、残り23系列は RTX A4000（各系列で T-0 と T-BS は同じ機種）。"]
    seg = {}
    for name, cond in [("SAM2 (T-0)", "T0"), ("手法2 (T-BS)", "TBS")]:
        # analyze_run は ROOT/run_dir/<seq>_candidate_debug.csv を読むので、系列ごとの場所に差し替える
        recs = []
        for seq in seqs:
            p = csv_path(cond, seq)
            d = osp.relpath(osp.dirname(p), ROOT)
            r, _ = analyze.analyze_run(d, [seq], [0.5])
            recs += r
        summarize(name, recs, [0.3, 0.5, 0.7], out)
        seg[name] = recs
    out += ["", "## 外れている区間ごとの、候補に正解があったフレームの割合（IoU≥0.5）", "",
            "| 手法 | 区間の長さ | 区間数 | 区間のフレーム数 | 候補に正解があったフレーム | 1度でも候補に正解があった区間 | 区間の先頭フレームで候補に正解 |",
            "|---|---|---|---|---|---|---|"]
    for name, recs in seg.items():
        out += seg_rows(name, recs)
    text = "\n".join(out) + "\n"
    open(osp.join(osp.dirname(osp.abspath(__file__)), OUT), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
