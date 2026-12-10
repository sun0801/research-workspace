#!/usr/bin/env python3
"""動き予測の記録（--motion-trace）の正しさを確かめる（spec 2026-12-10-sam2mot-motion-trace の「記録の正しさ」）。

  - 行数の照合：manifest の sequences[seq].motion_stats（normal_steps・candidate_rows・reselected・predicted_rows・
    qr_entry_spatial_next / later・qr_entry_ptr_reads）と、sequences[seq] 直下の qr_triggered・coi_memory_excluded・
    coi_skipped_cond_frame
  - 配列の長さ・argmax・範囲、キーの重なり
  - 座標の整合 ①（キーとフレームの換算）②（MOT にも出た通常の行）③（選ばれた候補を直した box と MOT の box の IoU、
    同じフレームと ±1 フレームの比較）
"""
import argparse
import json
import os
from collections import Counter, defaultdict

import numpy as np


def load_mot(path):
    d = {}
    for line in open(path):
        p = line.strip().split(",")
        if len(p) < 6:
            continue
        d[(int(float(p[1])), int(float(p[0])))] = [float(x) for x in p[2:6]]   # (track_id, frame) -> xywh
    return d


def cand_to_xywh(b, W, H, S):
    """1024 座標の両端を含む xyxy → 動画座標の xywh（右下 +1 で半開区間にしてから拡大）。空は None。"""
    if b is None or list(b) == [0, 0, 0, 0]:
        return None
    x0, y0, x1, y1 = b
    sx, sy = W / S, H / S
    return [x0 * sx, y0 * sy, (x1 + 1 - x0) * sx, (y1 + 1 - y0) * sy]


def iou_xywh(a, b):
    ax2, ay2, bx2, by2 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw = max(0.0, min(ax2, bx2) - max(a[0], b[0]))
    ih = max(0.0, min(ay2, by2) - max(a[1], b[1]))
    inter = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


def argmax_first(v):
    return int(np.argmax(np.asarray(v, float)))


def check_seq(trace_path, man_seq, mot_path):
    rows = [json.loads(l) for l in open(trace_path)]
    meta = rows[0]
    res = {"problems": []}
    P = res["problems"]
    if meta.get("type") != "meta":
        P.append("先頭の行が meta でない")
    W, H, S = meta["W"], meta["H"], meta["image_size"]
    seq_len = man_seq["seq_length"]
    body = rows[1:]
    keys = Counter((r["seq"], r["track_id"], r["mot_frame"], r["type"]) for r in body)
    dup = [k for k, c in keys.items() if c > 1]
    if dup:
        P.append(f"キーの重なり {len(dup)} 件（例 {dup[:3]}）")
    types = Counter(r["type"] for r in body)
    res["types"] = dict(types)
    normal = [r for r in body if r["type"] == "normal"]
    ms = man_seq.get("motion_stats") or {}

    # ---- 行数の照合 ----
    cand = [r for r in normal if r["sam_candidate_ious"] and len(r["sam_candidate_ious"]) >= 2]
    resel = [r for r in cand if r["selected_idx"] != argmax_first(r["sam_candidate_ious"])]
    pred = [r for r in cand if r["kf_pred_bbox"] is not None]
    qr_ok = [r for r in body if r["type"] == "qr" and r["success"]]
    coi = [r for r in body if r["type"] == "coi"]
    coi_rm = [r for r in coi if r["removed_noncond"]]
    coi_cond = [r for r in coi if not r["removed_noncond"] and r["in_cond"]]
    sp_next = sp_later = ptr = 0
    for r in normal:
        for q in r["qr_reads"] or []:
            d = r["frame_idx"] - q["ref_frame_idx"]
            if "maskmem_features" in q["uses"]:
                if d == 1:
                    sp_next += 1
                elif d >= 2:
                    sp_later += 1
            if "obj_ptr" in q["uses"]:
                ptr += 1
    count = {
        "normal_steps": (len(normal), ms.get("normal_steps")),
        "candidate_rows": (len(cand), ms.get("candidate_rows")),
        "reselected": (len(resel), ms.get("reselected")),
        "predicted_rows": (len(pred), ms.get("predicted_rows")),
        "qr_triggered": (len(qr_ok), man_seq.get("qr_triggered")),
        "coi_memory_excluded": (len(coi_rm), man_seq.get("coi_memory_excluded")),
        "coi_skipped_cond_frame": (len(coi_cond), man_seq.get("coi_skipped_cond_frame")),
        "qr_entry_spatial_next": (sp_next, ms.get("qr_entry_spatial_next")),
        "qr_entry_spatial_later": (sp_later, ms.get("qr_entry_spatial_later")),
        "qr_entry_ptr_reads": (ptr, ms.get("qr_entry_ptr_reads")),
    }
    res["counts"] = {k: {"trace": a, "manifest": b, "ok": a == b} for k, (a, b) in count.items()}
    for k, v in res["counts"].items():
        if not v["ok"]:
            P.append(f"行数の不一致 {k}: 記録 {v['trace']} / manifest {v['manifest']}")
    res["coi_other_types"] = {t: c for t, c in types.items() if t.startswith("coi_")}

    # ---- 配列 ----
    bad = Counter()
    for r in normal:
        if not r["has_candidate_debug"]:
            bad["no_candidate_debug"] += 1
            continue
        if len(r["sam_candidate_bboxes"]) != 3 or len(r["sam_candidate_ious"]) != 3:
            bad["sam_len_not_3"] += 1
        nk, nw = len(r["kf_candidate_ious"] or []), len(r["weighted_scores"] or [])
        scored = r["kf_pred_bbox"] is not None
        if (scored and (nk, nw) != (3, 3)) or (not scored and (nk, nw) != (0, 0)):
            bad["scored_len"] += 1
        if nw == 3 and argmax_first(r["weighted_scores"]) != r["selected_idx"]:
            bad["weighted_argmax_ne_selected"] += 1
        if nw == 0 and r["selected_idx"] != argmax_first(r["sam_candidate_ious"]):
            bad["unscored_not_top1"] += 1
        if not (0 <= r["selected_idx"] < len(r["sam_candidate_bboxes"])):
            bad["selected_out_of_range"] += 1
        if r["selected_sam_bbox"] != r["sam_candidate_bboxes"][r["selected_idx"]]:
            bad["selected_bbox_mismatch"] += 1
        if r["post"] is None:
            bad["post_missing"] += 1
    res["array_problems"] = dict(bad)
    for k, c in bad.items():
        P.append(f"配列 {k}: {c} 行")

    # ---- 座標の整合 ----
    mf = [r["mot_frame"] for r in body]
    res["coord1_frame_range_ok"] = all(1 <= f <= seq_len for f in mf) and all(
        r["mot_frame"] == r["frame_idx"] + 1 for r in body)
    if not res["coord1_frame_range_ok"]:
        P.append("① mot_frame の範囲・換算の誤り")
    mot = load_mot(mot_path)
    in_mot = [r for r in normal if (r["track_id"], r["mot_frame"]) in mot and r["has_candidate_debug"]]
    res["coord2"] = {"normal_rows": len(normal), "in_mot": len(in_mot),
                     "frac": len(in_mot) / max(len(normal), 1), "mot_rows": len(mot),
                     "manifest_rows_written": man_seq.get("rows_written")}
    same, prev, nxt = [], [], []
    for r in in_mot:
        b = cand_to_xywh(r["selected_sam_bbox"], W, H, S)
        if b is None:
            same.append(0.0)
            continue
        t, f = r["track_id"], r["mot_frame"]
        same.append(iou_xywh(b, mot[(t, f)]))
        if (t, f - 1) in mot:
            prev.append((iou_xywh(b, mot[(t, f - 1)]), same[-1]))
        if (t, f + 1) in mot:
            nxt.append((iou_xywh(b, mot[(t, f + 1)]), same[-1]))
    same = np.asarray(same)
    res["coord3"] = {
        "n": int(len(same)),
        "median": float(np.median(same)) if len(same) else None,
        "p01": float(np.percentile(same, 1)) if len(same) else None,
        "frac_lt_0_9": float((same < 0.9).mean()) if len(same) else None,
        "prev_better_frac": float(np.mean([p > s for p, s in prev])) if prev else None,
        "next_better_frac": float(np.mean([n > s for n, s in nxt])) if nxt else None,
        "median_prev": float(np.median([p for p, _ in prev])) if prev else None,
        "median_next": float(np.median([n for n, _ in nxt])) if nxt else None,
    }
    c3 = res["coord3"]
    if c3["median"] is not None and (c3["median"] < 0.9 or (c3["median_prev"] or 0) > c3["median"]
                                     or (c3["median_next"] or 0) > c3["median"]):
        P.append("③ 座標の整合の停止条件（中央値 0.9 未満、または ±1 フレームの方が高い）")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace-dir", required=True)
    ap.add_argument("--manifest", required=True, help="行数を照合する manifest（P は自身、T は前回の run）")
    ap.add_argument("--mot-dir", required=True)
    ap.add_argument("--sequences", required=True)
    ap.add_argument("--out-json", required=True)
    a = ap.parse_args()
    man = json.load(open(a.manifest))["sequences"]
    out = {"trace_dir": a.trace_dir, "manifest": a.manifest, "mot_dir": a.mot_dir, "seqs": {}}
    leftovers = [f for f in os.listdir(a.trace_dir) if f.endswith(".partial")]
    out["partial_left"] = leftovers
    ok = not leftovers
    for s in a.sequences.split(","):
        p = os.path.join(a.trace_dir, f"{s}.jsonl")
        if not os.path.exists(p):
            out["seqs"][s] = {"problems": ["記録のファイルが無い"]}
            ok = False
            continue
        r = check_seq(p, man[s], os.path.join(a.mot_dir, f"{s}.txt"))
        out["seqs"][s] = r
        ok = ok and not r["problems"]
        c2, c3 = r["coord2"], r["coord3"]
        print(f"== {s}: types {r['types']}")
        for k, v in r["counts"].items():
            print(f"   {k}: 記録 {v['trace']} / manifest {v['manifest']} {'OK' if v['ok'] else 'NG'}")
        print(f"   配列の問題 {r['array_problems'] or 'なし'}、① {r['coord1_frame_range_ok']}")
        print(f"   ② 通常の行 {c2['normal_rows']}、MOT にも出た {c2['in_mot']}（{c2['frac']:.3f}）、MOT の行 {c2['mot_rows']}"
              f"（manifest rows_written {c2['manifest_rows_written']}）")
        print(f"   ③ n {c3['n']}、IoU 中央値 {c3['median']}、1% 点 {c3['p01']}、0.9 未満 {c3['frac_lt_0_9']}、"
              f"前フレームの中央値 {c3['median_prev']}、次フレームの中央値 {c3['median_next']}")
        print(f"   問題: {r['problems'] or 'なし'}")
    out["pass"] = ok
    print(f"\npartial の残り: {leftovers or 'なし'}  /  総合: {'PASS' if ok else 'FAIL'}")
    json.dump(out, open(a.out_json, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
