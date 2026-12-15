"""手法1＋手法2の評価（small，P0，閾値0）で，動き予測が SAM の第1候補を覆して壊した枠（harm）の前後に，
トラックが別の人へ乗り移ったかを見る。読み取りだけ（MOT の .txt，candidate_debug.csv，GT）。

定義（IoU≥0.5）
- harm：3候補・自分の GT が見える・SAM の予測 IoU の最大が1つ・選んだ候補 ≠ 第1候補で，選んだ候補は自分の GT に
  重ならず，第1候補は重なる枠（analyze_mechanism.py と同じ）
- 乗り移り（hop）：MOT の出力で，フレーム f−1 に自分の GT に乗り（ok），フレーム f に別の人 j に乗り，
  f〜f+14 の15フレームのうち10フレーム以上で j に乗っている
- 持続：hop の後，j に乗り続けたフレーム数（途中で j 以外になったら止める，最大300）

(1) harm の後：harm の枠 f から f+3 の間に hop が始まった割合，そのときの乗り移り先が選んだ候補の重なる人か
(2) hop の前：hop の開始 f の f−3〜f に harm があった割合（hop のうち，動き予測の覆しがきっかけと見られるもの）
(3) 事例：P-M12 で harm がきっかけの hop を持続の長い順に並べ，同じ (系列, ID, フレーム) の P-KFM2 の様子も並べる
  python analyze_hops.py > analyze_hops.txt
"""
import collections
import csv
import json
import os

R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
GT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/data/DanceTrack/val/val"
MODE = {"P-KF": "samurai", "P-M1": "samurai_mamba_stateful", "P-KFM2": "samurai", "P-M12": "samurai_mamba_stateful"}
TAU = 0.5


def iou(a, b):
    if a is None or b is None:
        return 0.0
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = iw * ih
    u = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1]) + max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def load_mot(path):
    d = collections.defaultdict(dict)
    with open(path) as f:
        for row in csv.reader(f):
            if row:
                x, y, w, h = map(float, row[2:6])
                d[int(float(row[0]))][int(float(row[1]))] = [x, y, x + w, y + h]
    return d


def on_whom(box, gframe):
    """box が IoU≥0.5 で重なる GT の ID（最大のもの）。なければ None"""
    if box is None:
        return None
    best, bj = TAU, None
    for j, b in gframe.items():
        v = iou(box, b)
        if v >= best:
            best, bj = v, j
    return bj


seqs = sorted(f[:-4] for f in os.listdir(f"{R}/P-SAM2/sam2_small") if f.endswith(".txt") and f.startswith("dancetrack"))
assert len(seqs) == 25

res = {}
for r, m in MODE.items():
    harms, hops, who = [], [], {}
    for s in seqs:
        g = load_mot(f"{GT}/{s}/gt/gt.txt")
        p = load_mot(f"{R}/{r}/{m}_small/{s}.txt")
        nf = max(g)
        ids = sorted({k for f in g for k in g[f]})
        # 各フレームで、トラック k の出力が誰に乗っているか
        for k in ids:
            who[(s, k)] = {f: on_whom(p.get(f, {}).get(k), g.get(f, {})) for f in range(1, nf + 1)}
        for k in ids:
            w = who[(s, k)]
            for f in range(2, nf + 1):
                j = w.get(f)
                if w.get(f - 1) != k or j is None or j == k:
                    continue
                if sum(1 for t in range(f, f + 15) if w.get(t) == j) < 10:
                    continue
                dur = 0
                for t in range(f, min(f + 300, nf + 1)):
                    if w.get(t) != j:
                        break
                    dur += 1
                hops.append(dict(seq=s, k=k, f=f, j=j, dur=dur))
        with open(f"{R}/{r}/{m}_small/{s}_candidate_debug.csv") as fh:
            for d in csv.DictReader(fh):
                fr, k = int(d["frame"]), int(d["obj_id"])
                gk = g.get(fr, {}).get(k)
                cands, ious = json.loads(d["sam_candidate_bboxes"]), json.loads(d["sam_candidate_ious"])
                if gk is None or len(cands) != 3:
                    continue
                mx = max(ious)
                if sum(1 for v in ious if v == mx) != 1:
                    continue
                top, sel = ious.index(mx), int(d["selected_idx"])
                if sel == top or iou(cands[sel], gk) >= TAU or iou(cands[top], gk) < TAU:
                    continue
                pred = json.loads(d["kf_pred_bbox"]) if d["kf_pred_bbox"] not in ("", "null") else None
                others = {j: b for j, b in g.get(fr, {}).items() if j != k}
                sel_on = on_whom(cands[sel], others)
                pred_on = on_whom(pred, g.get(fr, {}))
                harms.append(dict(seq=s, k=k, f=fr, sel_on=sel_on, pred_on=pred_on,
                                  sam_ious=[round(v, 3) for v in ious], top=top, sel=sel,
                                  kf_ious=json.loads(d["kf_candidate_ious"]) if d["kf_candidate_ious"] else [],
                                  pred_iou_own=round(iou(pred, gk), 3) if pred else None,
                                  pred_iou_selon=round(iou(pred, others[sel_on]), 3) if (pred and sel_on is not None) else None))
    res[r] = dict(harms=harms, hops=hops, who=who)

print("== (1) harm の後に乗り移りが始まったか（harm の枠 f〜f+3 に hop の開始）")
print(f"{'row':8s}{'harm':>7s}{'→hop':>7s}{'割合':>8s}{'→選んだ人へ':>12s}{'持続中央値':>10s}{'持続≥30':>9s}")
for r in MODE:
    H, hops = res[r]["harms"], res[r]["hops"]
    idx = collections.defaultdict(list)
    for h in hops:
        idx[(h["seq"], h["k"])].append(h)
    n_hop = n_same = 0
    durs = []
    for h in H:
        hs = [x for x in idx[(h["seq"], h["k"])] if h["f"] <= x["f"] <= h["f"] + 3]
        if hs:
            n_hop += 1
            x = hs[0]
            n_same += x["j"] == h["sel_on"]
            durs.append(x["dur"])
            h["hop"] = x
    durs.sort()
    med = durs[len(durs) // 2] if durs else 0
    print(f"{r:8s}{len(H):>7d}{n_hop:>7d}{n_hop / max(len(H), 1) * 100:>7.1f}%{n_same:>12d}{med:>10d}{sum(d >= 30 for d in durs):>9d}")

print("\n== (2) 乗り移り（hop）のうち、直前（f−3〜f）に harm があったもの")
print(f"{'row':8s}{'hop':>7s}{'harm起点':>9s}{'割合':>8s}{'hopの持続合計':>14s}{'うちharm起点':>13s}")
for r in MODE:
    H, hops = res[r]["harms"], res[r]["hops"]
    hidx = collections.defaultdict(list)
    for h in H:
        hidx[(h["seq"], h["k"])].append(h["f"])
    trig = [x for x in hops if any(x["f"] - 3 <= f <= x["f"] for f in hidx[(x["seq"], x["k"])])]
    print(f"{r:8s}{len(hops):>7d}{len(trig):>9d}{len(trig) / max(len(hops), 1) * 100:>7.1f}%"
          f"{sum(x['dur'] for x in hops):>14d}{sum(x['dur'] for x in trig):>13d}")

print("\n== (3) 事例：P-M12 で harm がきっかけの乗り移り（持続の長い順、上位15）と、同じ枠の P-KFM2")
cases = sorted([h for h in res["P-M12"]["harms"] if "hop" in h], key=lambda h: -h["hop"]["dur"])
w2 = res["P-KFM2"]["who"]
for h in cases[:15]:
    s, k, f = h["seq"], h["k"], h["f"]
    x = h["hop"]
    kf = w2[(s, k)]
    win = lambda w: "".join("o" if w.get(t) == k else ("x" if w.get(t) is None else ("j" if w.get(t) == x["j"] else "?"))
                             for t in range(f - 5, f + 25))
    print(f"- {s} ID {k} フレーム {f}: 選んだ候補→ID {h['sel_on']}、Mamba の予測→ID {h['pred_on']}"
          f"（予測と自分の GT の IoU {h['pred_iou_own']}、選んだ人との IoU {h['pred_iou_selon']}）、"
          f"SAM の IoU {h['sam_ious']}（第1 {h['top']}、選択 {h['sel']}）、動きの IoU {[round(v, 3) for v in h['kf_ious']]}")
    print(f"    乗り移り先 ID {x['j']}、開始 {x['f']}、持続 {x['dur']} フレーム")
    print(f"    f−5〜f+24  P-M12 : {win(res['P-M12']['who'][(s, k)])}")
    print(f"               P-KFM2: {win(kf)}   （o 自分、j 乗り移り先、? 別の人、x 出力なし・誰にも重ならない）")

print("\n== 補足：harm 時の Mamba の予測は誰に乗っていたか（P-M12 の harm 全体）")
c = collections.Counter()
for h in res["P-M12"]["harms"]:
    if h["pred_on"] is None:
        c["誰にも重ならない・予測なし"] += 1
    elif h["pred_on"] == h["k"]:
        c["自分"] += 1
    elif h["pred_on"] == h["sel_on"]:
        c["選んだ候補の人"] += 1
    else:
        c["別の人"] += 1
for k_, v in c.most_common():
    print(f"- {k_}: {v}")
c = collections.Counter()
for h in res["P-KFM2"]["harms"]:
    if h["pred_on"] is None:
        c["誰にも重ならない・予測なし"] += 1
    elif h["pred_on"] == h["k"]:
        c["自分"] += 1
    elif h["pred_on"] == h["sel_on"]:
        c["選んだ候補の人"] += 1
    else:
        c["別の人"] += 1
print("（P-KFM2）" + "、".join(f"{k_} {v}" for k_, v in c.most_common()))
