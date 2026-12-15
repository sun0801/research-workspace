"""harm_followup.py の続き：P-M12 の harm のうち 30 フレーム以内に別人区間が始まったものについて、
同じ (系列, ID) の同じ窓で P-KFM2 でも別人区間が始まったか（共通）、P-KFM2 ではその窓の間ずっと自分に乗っていたか。
逆向き（P-KFM2 の harm → P-M12）も出す。読み取りだけ。
  python harm_followup_shared.py > harm_followup_shared.txt
"""
import collections, csv, json, os
import harm_followup as H  # noqa: 同じ定義を使う（import 時に表も出力される）
print("\n== 共通か")
for a, b in [("P-M12", "P-KFM2"), ("P-KFM2", "P-M12"), ("P-M1", "P-KF"), ("P-KF", "P-M1")]:
    n = shared = b_ok = 0
    for s in H.seqs:
        g = H.load(f"{H.GT}/{s}/gt/gt.txt"); nf = max(g)
        pa = H.load(f"{H.R}/{a}/{H.MODE[a]}_small/{s}.txt"); pb = H.load(f"{H.R}/{b}/{H.MODE[b]}_small/{s}.txt")
        cache = {}
        for d in csv.DictReader(open(f"{H.R}/{a}/{H.MODE[a]}_small/{s}_candidate_debug.csv")):
            fr, k = int(d["frame"]), int(d["obj_id"])
            gk = g.get(fr, {}).get(k)
            cands, ious = json.loads(d["sam_candidate_bboxes"]), json.loads(d["sam_candidate_ious"])
            if gk is None or len(cands) != 3: continue
            mx = max(ious)
            if sum(1 for v in ious if v == mx) != 1: continue
            top, sel = ious.index(mx), int(d["selected_idx"])
            if sel == top or H.iou(cands[top], gk) < 0.5 or H.iou(cands[sel], gk) >= 0.5: continue
            if k not in cache:
                cache[k] = ({f: H.on(pa.get(f, {}).get(k), g.get(f, {})) for f in range(1, nf + 1)},
                            {f: H.on(pb.get(f, {}).get(k), g.get(f, {})) for f in range(1, nf + 1)})
            wa, wb = cache[k]
            if not H.swap_start_within(wa, k, fr): continue
            n += 1
            shared += H.swap_start_within(wb, k, fr)
            b_ok += all(wb.get(t) == k or (g.get(t, {}).get(k) is None) for t in range(fr, fr + H.W + 1))
    print(f"- {a} の harm → 別人区間 {n} 件：{b} でも同じ窓で別人区間 {shared}（{shared/n*100:.0f}%）、{b} ではずっと自分 {b_ok}（{b_ok/n*100:.0f}%）")
