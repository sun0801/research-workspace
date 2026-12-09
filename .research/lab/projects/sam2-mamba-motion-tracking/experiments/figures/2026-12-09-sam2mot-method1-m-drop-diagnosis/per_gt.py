#!/usr/bin/env python3
"""M − K の系列差を GT の人ごとに分解する（読み取りだけ）。

各 run・各系列で:
  - HOTA と同じマッチ（global alignment score × IoU を Hungarian、α=0.5）で GT ID ごとの AssA の寄与
    ass_g = Σ_p TPA(g,p)^2 / (|g| + |p| − TPA(g,p))。Σ_g ass_g / TP = AssA@0.5
  - IDF1 と同じ ID の対応（IoU≥0.5 の重なりフレーム数で GT ID と出力 ID を1対1に Hungarian）で GT ID ごとの IDTP
    IDF1 の寄与 = 2·IDTP_g / (GT の box 数 + 出力の box 数)
  - CLEAR 型の毎フレームのマッチ（直前と同じ組を優先）で、GT ID ごとにマッチした出力 ID の列と切り替わり
マッチの関数は再現リポジトリ sam2mot_repro/scripts/diag_coi_assa.py と同じ（写し）。
"""
import argparse
import json
import os
from collections import defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment


def load_mot(path, is_gt):
    by_frame = defaultdict(list)
    for line in open(path):
        p = line.strip().split(",")
        if len(p) < 6:
            continue
        f, i = int(float(p[0])), int(float(p[1]))
        box = [float(x) for x in p[2:6]]
        if is_gt and len(p) > 6 and float(p[6]) == 0:
            continue
        by_frame[f].append((i, box))
    return by_frame


def iou_matrix(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax2, ay2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3]
    bx2, by2 = b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    inter = iw * ih
    union = (a[:, 2] * a[:, 3])[:, None] + (b[:, 2] * b[:, 3])[None] - inter
    return inter / np.maximum(union, 1e-9)


def hota_match(gt, tr, frames, alpha):
    sims = {}
    pmc, gcnt, pcnt = defaultdict(float), defaultdict(int), defaultdict(int)
    for f in frames:
        g_list, t_list = gt.get(f, []), tr.get(f, [])
        for g, _ in g_list:
            gcnt[g] += 1
        for p, _ in t_list:
            pcnt[p] += 1
        if not g_list or not t_list:
            continue
        sim = iou_matrix([b for _, b in g_list], [b for _, b in t_list])
        sims[f] = sim
        den = sim.sum(0)[None, :] + sim.sum(1)[:, None] - sim
        si = np.where(den > np.finfo(float).eps, sim / np.maximum(den, 1e-12), 0.0)
        for i, (g, _) in enumerate(g_list):
            for j, (p, _) in enumerate(t_list):
                if si[i, j] > 0:
                    pmc[(g, p)] += si[i, j]
    match = defaultdict(dict)
    for f, sim in sims.items():
        g_list, t_list = gt[f], tr[f]
        gas = np.array([[pmc.get((g, p), 0.0) / (gcnt[g] + pcnt[p] - pmc.get((g, p), 0.0))
                         for p, _ in t_list] for g, _ in g_list])
        r, c = linear_sum_assignment(-(gas * sim))
        for i, j in zip(r, c):
            if sim[i, j] >= alpha - np.finfo(float).eps:
                match[g_list[i][0]][f] = t_list[j][0]
    return match, gcnt, pcnt


def clear_match(gt, tr, frames, thr=0.5):
    match, prev = defaultdict(dict), {}
    for f in frames:
        g_list, t_list = gt.get(f, []), tr.get(f, [])
        if not g_list or not t_list:
            continue
        m = iou_matrix([b for _, b in g_list], [b for _, b in t_list])
        ok = m >= thr
        score = np.where(ok, m, 0.0)
        for i, (g, _) in enumerate(g_list):
            for j, (p, _) in enumerate(t_list):
                if ok[i, j] and prev.get(g) == p:
                    score[i, j] += 1000.0
        r, c = linear_sum_assignment(-score)
        for i, j in zip(r, c):
            if ok[i, j]:
                g, p = g_list[i][0], t_list[j][0]
                match[g][f] = p
                prev[g] = p
    return match


def idf1_parts(gt, tr, frames, thr=0.5):
    pot = defaultdict(int)
    for f in frames:
        g_list, t_list = gt.get(f, []), tr.get(f, [])
        if not g_list or not t_list:
            continue
        m = iou_matrix([b for _, b in g_list], [b for _, b in t_list])
        for i, j in zip(*np.nonzero(m >= thr)):
            pot[(g_list[i][0], t_list[j][0])] += 1
    gids = sorted({g for f in frames for g, _ in gt.get(f, [])})
    pids = sorted({p for f in frames for p, _ in tr.get(f, [])})
    gcnt = defaultdict(int)
    pcnt = defaultdict(int)
    for f in frames:
        for g, _ in gt.get(f, []):
            gcnt[g] += 1
        for p, _ in tr.get(f, []):
            pcnt[p] += 1
    # TrackEval Identity と同じく、FN+FP を最小化する割り当て（ダミー行・列つき）
    ng, np_ = len(gids), len(pids)
    fp_mat = np.zeros((ng + np_, ng + np_))
    fn_mat = np.zeros((ng + np_, ng + np_))
    fp_mat[ng:, :np_] = 1e10
    fn_mat[:ng, np_:] = 1e10
    for gi, g in enumerate(gids):
        fn_mat[gi, :np_] = gcnt[g]
        fn_mat[gi, np_ + gi] = gcnt[g]
    for pj, p in enumerate(pids):
        fp_mat[:ng, pj] = pcnt[p]
        fp_mat[ng + pj, pj] = pcnt[p]
    for gi, g in enumerate(gids):
        for pj, p in enumerate(pids):
            c = pot.get((g, p), 0)
            fn_mat[gi, pj] -= c
            fp_mat[gi, pj] -= c
    r, c = linear_sum_assignment(fn_mat + fp_mat)
    idtp = {}
    idpair = {}
    for i, j in zip(r, c):
        if i < ng and j < np_:
            idtp[gids[i]] = pot.get((gids[i], pids[j]), 0)
            idpair[gids[i]] = pids[j]
    n_gt = sum(gcnt.values())
    n_tr = sum(pcnt.values())
    return idtp, idpair, n_gt, n_tr


def analyze(gt_path, tr_path):
    gt, tr = load_mot(gt_path, True), load_mot(tr_path, False)
    frames = sorted(set(gt) | set(tr))
    hm, gcnt, pcnt = hota_match(gt, tr, frames, 0.5)
    tp = sum(len(d) for d in hm.values())
    pair = defaultdict(int)
    for g, d in hm.items():
        for p in d.values():
            pair[(g, p)] += 1
    ass_g = defaultdict(float)
    for (g, p), t in pair.items():
        ass_g[g] += t * t / (gcnt[g] + pcnt[p] - t)
    idtp, idpair, n_gt, n_tr = idf1_parts(gt, tr, frames)
    cm = clear_match(gt, tr, frames)
    p_first = {}
    for f in frames:
        for p, _ in tr.get(f, []):
            p_first.setdefault(p, f)
    per = {}
    for g in sorted(gcnt):
        seq = sorted(cm[g].items())
        sw = [(f, p1, p2) for (fp, p1), (f, p2) in zip(seq, seq[1:]) if p1 != p2]
        per[g] = {
            "n": gcnt[g], "det_tp": len(hm[g]), "ass": ass_g[g], "ass_contrib": ass_g[g] / max(tp, 1),
            "idtp": idtp.get(g, 0), "idf1_contrib": 2 * idtp.get(g, 0) / (n_gt + n_tr),
            "id_partner": idpair.get(g), "switches": sw,
            "ids": sorted({p for _, p in seq}),
        }
    assa = sum(ass_g.values()) / max(tp, 1)
    idf1 = 2 * sum(idtp.values()) / (n_gt + n_tr)
    return {"tp": tp, "assa50": assa, "idf1": idf1, "n_gt": n_gt, "n_tr": n_tr, "per_gt": per,
            "p_first": p_first}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--sequences", required=True)
    ap.add_argument("--out-json", required=True)
    a = ap.parse_args()
    runs = dict(r.split("=", 1) for r in a.runs)
    out = {}
    for s in a.sequences.split(","):
        out[s] = {}
        for name, d in runs.items():
            out[s][name] = analyze(os.path.join(a.data_root, s, "gt", "gt.txt"), os.path.join(d, f"{s}.txt"))
        names = list(runs)
        print(f"\n## {s}  " + "  ".join(f"{n}: AssA@0.5 {out[s][n]['assa50']*100:.2f} IDF1 {out[s][n]['idf1']*100:.2f}"
                                       for n in names))
        print("| GT | n | " + " | ".join(f"{n} ass寄与" for n in names) + " | " +
              " | ".join(f"{n} IDF1寄与" for n in names) + " | " + " | ".join(f"{n} 切替/ID数" for n in names) + " |")
        gids = sorted(out[s][names[0]]["per_gt"])
        base, comp = "K", "M"
        gids.sort(key=lambda g: out[s][comp]["per_gt"][g]["ass_contrib"] - out[s][base]["per_gt"][g]["ass_contrib"])
        for g in gids:
            row = [out[s][n]["per_gt"][g] for n in names]
            print(f"| {g} | {row[0]['n']} | " + " | ".join(f"{r['ass_contrib']*100:.2f}" for r in row) + " | " +
                  " | ".join(f"{r['idf1_contrib']*100:.2f}" for r in row) + " | " +
                  " | ".join(f"{len(r['switches'])}/{len(r['ids'])}" for r in row) + " |")
    json.dump(out, open(a.out_json, "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
