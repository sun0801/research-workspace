"""SAM2 の候補マスク（multimask の3つ）に正解が入っているかを、既存の candidate_debug.csv から集計する。

読み取りだけの診断。推論はやり直さない。
- 正解: DanceTrack val の gt.txt の同じ (frame, id) の box
- 候補: candidate_debug.csv の sam_candidate_bboxes（マスクから求めた box、動画座標）
- 3候補のフレームだけを数える（プロンプトを与えたフレームは候補が1つなので除く）
"""
import argparse
import csv
import json
import os
import os.path as osp
from collections import defaultdict

import numpy as np

ROOT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2"
GT_ROOT = osp.join(ROOT, "data/DanceTrack/val/val")
RUNS = {
    "SAM2": "results/sam2/sam2_tiny",
    "SAMURAI(KF)": "results/samurai/samurai_tiny",
    "Mamba-window": "results/samurai_mamba/samurai_mamba_tiny",
    "Mamba-state(Ours)": "results/sam2_stateful_minimal/20260723T_sam2_minimal_25seq/samurai_mamba_stateful_tiny",
}


def iou(a, b):
    """a, b: [x1, y1, x2, y2]。空の box（面積0）は IoU 0。"""
    if a is None or b is None:
        return 0.0
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    bb = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    u = aa + bb - inter
    return inter / u if u > 0 else 0.0


def is_empty(b):
    return b is None or (b[2] - b[0]) <= 0 or (b[3] - b[1]) <= 0


def load_gt(seq):
    gt = defaultdict(dict)  # frame -> {id: box}
    with open(osp.join(GT_ROOT, seq, "gt", "gt.txt")) as f:
        for row in csv.reader(f):
            fr, tid = int(float(row[0])), int(float(row[1]))
            x, y, w, h = map(float, row[2:6])
            gt[fr][tid] = [x, y, x + w, y + h]
    return gt


def load_rows(path):
    rows = {}
    dup = 0
    with open(path) as f:
        for r in csv.DictReader(f):
            key = (int(r["frame"]), int(r["obj_id"]))
            if key in rows:
                dup += 1
            rows[key] = r  # 重複は後の行を使う
    return rows, dup


def analyze_run(run_dir, seqs, taus):
    recs = []  # 1行 = 3候補のある (seq, frame, obj)
    n_dup = 0
    for seq in seqs:
        gt = load_gt(seq)
        rows, dup = load_rows(osp.join(ROOT, run_dir, f"{seq}_candidate_debug.csv"))
        n_dup += dup
        for (fr, oid), r in rows.items():
            cands = json.loads(r["sam_candidate_bboxes"])
            if len(cands) != 3:
                continue
            sel_idx = int(r["selected_idx"])
            pred = json.loads(r["kf_pred_bbox"]) if r["kf_pred_bbox"] not in ("", "null") else None
            g = gt.get(fr, {}).get(oid)
            others = [b for t, b in gt.get(fr, {}).items() if t != oid]
            c_iou = [iou(c, g) for c in cands] if g is not None else [0.0] * 3
            sel = cands[sel_idx]
            recs.append(dict(
                seq=seq, frame=fr, oid=oid, gt=g is not None,
                c_iou=c_iou, sel_iou=c_iou[sel_idx], best_iou=max(c_iou),
                best_idx=int(np.argmax(c_iou)), sel_idx=sel_idx,
                all_empty=all(is_empty(c) for c in cands), sel_empty=is_empty(sel),
                sel_other=max([iou(sel, b) for b in others], default=0.0),
                pred_iou=iou(pred, g) if (pred is not None and g is not None) else None,
                has_pred=pred is not None,
                sam_iou=json.loads(r["sam_candidate_ious"]),
            ))
    return recs, n_dup


def summarize(name, recs, taus, out):
    P = lambda x, n: f"{100.0 * x / n:5.1f}%" if n else "  n/a"
    g = [r for r in recs if r["gt"]]
    ng = [r for r in recs if not r["gt"]]
    out.append(f"\n## {name}")
    out.append(f"3候補のフレーム: {len(recs)}（正解あり {len(g)}、正解なし {len(ng)}）")
    for tau in taus:
        A = [r for r in g if r["sel_iou"] >= tau]
        B = [r for r in g if r["sel_iou"] < tau <= r["best_iou"]]
        C = [r for r in g if r["best_iou"] < tau]
        C_empty = [r for r in C if r["all_empty"]]
        C_other = [r for r in C if not r["all_empty"] and r["sel_other"] >= tau]
        C_rest = [r for r in C if not r["all_empty"] and r["sel_other"] < tau]
        out.append(f"\n### 閾値 IoU≥{tau}（正解ありの {len(g)} フレーム）")
        out.append(f"- A 選んだ候補が正解: {len(A)} ({P(len(A), len(g))})")
        out.append(f"- B 正解は候補にあるが選び損ねた: {len(B)} ({P(len(B), len(g))})")
        out.append(f"- C 候補に正解がない: {len(C)} ({P(len(C), len(g))})")
        out.append(f"    - C1 3候補とも空（物体なしの判定）: {len(C_empty)} ({P(len(C_empty), len(g))})")
        out.append(f"    - C2 選んだ候補が別の正解の人に重なる: {len(C_other)} ({P(len(C_other), len(g))})")
        out.append(f"    - C3 それ以外（ずれ・部分・背景）: {len(C_rest)} ({P(len(C_rest), len(g))})")
        # 崩れた瞬間: 直前フレームが A で、このフレームが B か C
        by_obj = defaultdict(dict)
        for r in recs:
            by_obj[(r["seq"], r["oid"])][r["frame"]] = r
        ev = {"B": 0, "C1": 0, "C2": 0, "C3": 0}
        ev_pred_ok = {"B": [0, 0], "C": [0, 0]}
        for key, fr_map in by_obj.items():
            for fr, r in fr_map.items():
                p = fr_map.get(fr - 1)
                if p is None or not p["gt"] or not r["gt"] or p["sel_iou"] < tau:
                    continue
                if r["sel_iou"] >= tau:
                    continue
                if r["best_iou"] >= tau:
                    k, kk = "B", "B"
                elif r["all_empty"]:
                    k, kk = "C1", "C"
                elif r["sel_other"] >= tau:
                    k, kk = "C2", "C"
                else:
                    k, kk = "C3", "C"
                ev[k] += 1
                if r["pred_iou"] is not None:
                    ev_pred_ok[kk][1] += 1
                    ev_pred_ok[kk][0] += int(r["pred_iou"] >= tau)
        n_ev = sum(ev.values())
        nC = ev["C1"] + ev["C2"] + ev["C3"]
        out.append(f"- 崩れた瞬間（直前は正解→このフレームで外れた）: {n_ev} 回")
        out.append(f"    - B 選び損ね: {ev['B']} ({P(ev['B'], n_ev)}) / C 候補に正解なし: {nC} ({P(nC, n_ev)})"
                   f" [C1 空 {ev['C1']}, C2 別の人 {ev['C2']}, C3 その他 {ev['C3']}]")
        for kk in ("B", "C"):
            ok, n = ev_pred_ok[kk]
            if n:
                out.append(f"    - {kk} のうち動き予測の box が正解に当たっていた: {ok}/{n} ({P(ok, n)})")
    # 動き予測だけの精度
    gp = [r for r in g if r["pred_iou"] is not None]
    if gp:
        pi = np.array([r["pred_iou"] for r in gp])
        si = np.array([r["sel_iou"] for r in gp])
        bi = np.array([r["best_iou"] for r in gp])
        out.append(f"\n### 動き予測の box だけの精度（予測があり正解ありの {len(gp)} フレーム）")
        out.append(f"- 平均 IoU: 予測 {pi.mean():.3f} / 選んだ候補 {si.mean():.3f} / 最良の候補（oracle） {bi.mean():.3f}")
        for tau in taus:
            out.append(f"- IoU≥{tau}: 予測 {P((pi >= tau).sum(), len(pi))} / 選んだ候補 {P((si >= tau).sum(), len(si))}"
                       f" / 最良の候補 {P((bi >= tau).sum(), len(bi))}")
    # oracle の上限
    si = np.array([r["sel_iou"] for r in g])
    bi = np.array([r["best_iou"] for r in g])
    agree = np.mean([r["sel_idx"] == r["best_idx"] for r in g if r["best_iou"] > 0]) if g else 0
    out.append(f"\n### 選択の上限（正解ありの全フレーム）")
    out.append(f"- 平均 IoU: 選んだ候補 {si.mean():.3f} / 最良の候補 {bi.mean():.3f}（差 {bi.mean() - si.mean():+.3f}）")
    out.append(f"- 選んだ候補 = 最良の候補: {100 * agree:.1f}%（最良の IoU>0 のフレーム）")
    # 正解なしのフレーム
    fp = sum(1 for r in ng if not r["sel_empty"])
    out.append(f"\n### 正解なしのフレーム（{len(ng)}）: マスクを出した {fp} ({P(fp, len(ng))})")
    return dict(A=None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=osp.join(osp.dirname(__file__), "summary.md"))
    args = ap.parse_args()
    seqs = [s.strip() for s in open(osp.join(ROOT, "data/DanceTrack/testing_set.txt")) if s.strip()]
    taus = [0.3, 0.5, 0.7]
    out = [f"# 候補マスクに正解が入っているか（DanceTrack val {len(seqs)} 系列、Hiera-tiny、物体スコア閾値 −1）"]
    for name, d in RUNS.items():
        recs, n_dup = analyze_run(d, seqs, taus)
        out.append(f"\n<!-- {name}: {d}, 重複行 {n_dup} -->")
        summarize(name, recs, taus, out)
    text = "\n".join(out) + "\n"
    with open(args.out, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
