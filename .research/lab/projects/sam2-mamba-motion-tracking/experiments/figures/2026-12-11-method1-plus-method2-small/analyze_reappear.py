"""見失った後の再出現：トラックが一度見失った（出力なし・誰にも重ならない）後に、再び誰かに乗ったとき、自分に戻ったか、
別の人に乗ったか。そのときの動き予測（KF／Mamba）の状態と予測の位置。読み取りだけ（MOT の .txt、candidate_debug.csv、GT）。

定義（IoU≥0.5）
- who[f]：トラック k の出力が乗っている GT の ID（最大 IoU）。出力なし・誰にも重ならないは None
- 見失い：who が k の枠のすぐ後から、who が None の枠が続く区間。終わりの枠 e は who が None でなくなった最初の枠
  - 戻った：who[e] == k、別の人：who[e] != k（e で自分の GT が見えるときと、見えないときを分ける）
- e の枠の候補の記録から：動き予測で選んだか（weighted_scores が空でない）、リセット直後か、Mamba の準備中か（fallback_mode）、
  予測の box が自分の GT に重なるか・乗った人に重なるか
系列ごとの「別の人に乗った割合」の差は paired bootstrap（10,000回、seed 123）。
  python analyze_reappear.py > analyze_reappear.txt
"""
import collections
import csv
import json
import os
import random

import numpy as np

R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
GT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/data/DanceTrack/val/val"
MODE = {"P-SAM2": "sam2", "P-M2": "sam2", "P-KF": "samurai", "P-M1": "samurai_mamba_stateful",
        "P-KFM2": "samurai", "P-M12": "samurai_mamba_stateful"}
SAMURAI = {"P-KF", "P-M1", "P-KFM2", "P-M12"}
BINS = [(1, 1), (2, 5), (6, 30), (31, 10 ** 9)]


def iou(a, b):
    if a is None or b is None:
        return 0.0
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = iw * ih
    u = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1]) + max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def load(path):
    d = collections.defaultdict(dict)
    with open(path) as f:
        for row in csv.reader(f):
            if row:
                x, y, w, h = map(float, row[2:6])
                d[int(float(row[0]))][int(float(row[1]))] = [x, y, x + w, y + h]
    return d


def on(box, gf):
    if box is None:
        return None
    best, bj = 0.5, None
    for j, b in gf.items():
        v = iou(box, b)
        if v >= best:
            best, bj = v, j
    return bj


seqs = sorted(f[:-4] for f in os.listdir(f"{R}/P-SAM2/sam2_small") if f.endswith(".txt") and f.startswith("dancetrack"))
assert len(seqs) == 25

eps = {r: [] for r in MODE}
for s in seqs:
    g = load(f"{GT}/{s}/gt/gt.txt")
    nf = max(g)
    ids = sorted({k for f in g for k in g[f]})
    for r, m in MODE.items():
        p = load(f"{R}/{r}/{m}_small/{s}.txt")
        cand = {}
        if r in SAMURAI:
            with open(f"{R}/{r}/{m}_small/{s}_candidate_debug.csv") as fh:
                for d in csv.DictReader(fh):
                    cand[(int(d["frame"]), int(d["obj_id"]))] = d
        for k in ids:
            who = {f: on(p.get(f, {}).get(k), g.get(f, {})) for f in range(1, nf + 1)}
            f = 2
            while f <= nf:
                if who[f] is None and who[f - 1] == k:
                    a = f
                    while f <= nf and who[f] is None:
                        f += 1
                    if f > nf:
                        break
                    e, j = f, who[f]
                    ep = dict(seq=s, k=k, a=a, e=e, L=e - a, j=j, back=(j == k), own_vis=(k in g.get(e, {})))
                    d = cand.get((e, k))
                    if d is not None:
                        ws = json.loads(d["weighted_scores"]) if d["weighted_scores"] else []
                        ious = json.loads(d["sam_candidate_ious"])
                        pred = json.loads(d["kf_pred_bbox"]) if d["kf_pred_bbox"] not in ("", "null") else None
                        ep.update(
                            motion_used=bool(ws),
                            sel_is_top=(int(d["selected_idx"]) == int(np.argmax(ious))) if ious else None,
                            fallback=d["fallback_mode"] or "",
                            carry=d["used_true_state_carry"],
                            pred_own=(iou(pred, g[e][k]) >= 0.5) if (pred is not None and k in g.get(e, {})) else None,
                            pred_on=on(pred, g.get(e, {})) if pred is not None else "nopred",
                        )
                    eps[r].append(ep)
                f += 1

print("== 見失いの区間と、再び誰かに乗ったときの行き先（自分の GT が e で見える区間）")
print(f"{'row':8s}{'区間':>7s}{'戻った':>8s}{'別の人':>8s}{'別の人の割合':>12s} | 見失いの長さ別の別の人の割合: 1 | 2-5 | 6-30 | 31-")
for r in MODE:
    E = [x for x in eps[r] if x["own_vis"]]
    n, nb = len(E), sum(x["back"] for x in E)
    by = []
    for lo, hi in BINS:
        b = [x for x in E if lo <= x["L"] <= hi]
        by.append(f"{sum(not x['back'] for x in b) / max(len(b), 1) * 100:5.1f}%({len(b)})")
    print(f"{r:8s}{n:>7d}{nb:>8d}{n - nb:>8d}{(n - nb) / n * 100:>11.1f}% | " + " | ".join(by))
print("（e で自分の GT が見えない区間：" + "、".join(f"{r} {sum(not x['own_vis'] for x in eps[r])}" for r in MODE) + "）")


def boot(fn):
    vals = np.array([fn(s) for s in seqs])
    rng = random.Random(123)
    ms = sorted(float(np.mean([vals[rng.randrange(len(vals))] for _ in vals])) for _ in range(10000))
    return vals.mean(), ms[249], ms[9749], int((vals > 0).sum())


def wrong_rate(r, s):
    E = [x for x in eps[r] if x["own_vis"] and x["seq"] == s]
    return sum(not x["back"] for x in E) / len(E) if E else 0.0


def n_wrong(r, s):
    return sum(1 for x in eps[r] if x["own_vis"] and x["seq"] == s and not x["back"])


print("\n== 系列ごとの差の平均（95%区間、0より大きい系列の数）")
for a, b in [("P-M12", "P-KFM2"), ("P-M1", "P-KF"), ("P-KFM2", "P-M2"), ("P-M12", "P-M2"), ("P-KF", "P-SAM2"), ("P-M2", "P-SAM2")]:
    m, lo, hi, npos = boot(lambda s: wrong_rate(a, s) - wrong_rate(b, s))
    m2, lo2, hi2, npos2 = boot(lambda s: n_wrong(a, s) - n_wrong(b, s))
    print(f"- {a} − {b}: 別の人の割合 {m * 100:+.2f}pt [{lo * 100:+.2f}, {hi * 100:+.2f}]（{npos}/25）、"
          f"別の人に乗った区間の数 {m2:+.1f} [{lo2:+.1f}, {hi2:+.1f}]（{npos2}/25）")

print("\n== 再出現の枠 e で、動き予測がどう効いたか（SAMURAI 系の4行、自分の GT が e で見える区間）")
for r in ["P-KF", "P-M1", "P-KFM2", "P-M12"]:
    E = [x for x in eps[r] if x["own_vis"] and "motion_used" in x]
    for lab, sub in [("戻った", [x for x in E if x["back"]]), ("別の人", [x for x in E if not x["back"]])]:
        n = len(sub)
        mu = sum(x["motion_used"] for x in sub)
        ov = sum(1 for x in sub if x["motion_used"] and x["sel_is_top"] is False)
        po = [x for x in sub if x["pred_own"] is not None]
        p_own = sum(x["pred_own"] for x in po)
        p_j = sum(1 for x in sub if x["pred_on"] not in (None, "nopred") and x["pred_on"] == x["j"] and not x["back"])
        fb = collections.Counter(x["fallback"] for x in sub if x["motion_used"])
        print(f"- {r:7s} {lab}: {n:5d} 区間。動き予測で選んだ {mu / max(n, 1) * 100:5.1f}%"
              f"（うち SAM の第1候補を覆した {ov}）、予測が自分に重なる {p_own}/{len(po)}"
              + (f"、予測が乗った人に重なる {p_j}" if lab == "別の人" else "")
              + (f"、fallback {dict(fb)}" if r in ("P-M1", "P-M12") else ""))
