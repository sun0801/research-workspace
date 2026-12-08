"""手法1の表で、候補（3つの box）が SAM2 とどこまで同じかを確かめる。
(seq, ID) ごとに、候補が初めて SAM2 と違ったフレームと、選んだ候補の番号が初めて SAM2 と違ったフレームを比べる。"""
import csv, json, os.path as osp
from collections import defaultdict
from analyze import ROOT, RUNS
seqs = [s.strip() for s in open(osp.join(ROOT, "data/DanceTrack/testing_set.txt")) if s.strip()]
def load(d, seq):
    out = {}
    for r in csv.DictReader(open(osp.join(ROOT, d, f"{seq}_candidate_debug.csv"))):
        out[(int(r["obj_id"]), int(r["frame"]))] = (r["sam_candidate_bboxes"], int(r["selected_idx"]))
    return out
if __name__ == "__main__":
    base = RUNS["SAM2"]
    for name in ["SAMURAI(KF)", "Mamba-window", "Mamba-state(Ours)"]:
        same = tot = 0
        order = defaultdict(int)
        for seq in seqs:
            a, b = load(base, seq), load(RUNS[name], seq)
            objs = defaultdict(list)
            for k in a:
                if k in b:
                    objs[k[0]].append(k[1])
                    tot += 1; same += a[k][0] == b[k][0]
            for o, frs in objs.items():
                frs.sort()
                fc = next((f for f in frs if a[(o, f)][0] != b[(o, f)][0]), None)  # 候補が初めて違う
                fs = next((f for f in frs if a[(o, f)][1] != b[(o, f)][1]), None)  # 選択が初めて違う
                if fc is None: order["候補が最後まで同じ"] += 1
                elif fs is not None and fs < fc: order["選択が先に違い、その後で候補が違う"] += 1
                elif fs == fc: order["同じフレームで候補も選択も違う"] += 1
                else: order["選択が同じまま候補が違う"] += 1
        print(f"{name}: 候補が SAM2 と完全に同じ行 {same}/{tot} ({100*same/tot:.1f}%)")
        for k, v in order.items(): print(f"   ID数 {k}: {v}")
