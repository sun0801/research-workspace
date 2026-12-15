"""手法1＋手法2（small、P0、閾値0）の6行の出力から、組み合わせで伸びが足し算にならない理由を調べる。読み取りだけ。

(a) 直した枠の重なり: P-SAM2 で外れて、P-KF（または P-M1）で正しくなった枠と、P-M2 で正しくなった枠がどれだけ重なるか。
    「枠」= (系列, GT の ID, その ID の初出から最後のフレームまでの各フレーム)。MOT の .txt（最終の出力）で分類する。
      ok    自分の GT に IoU≥0.5
      swap  自分の GT が見えていて、出力が別の人の GT に IoU≥0.5
      bad   自分の GT が見えていて、出力はあるが ok でも swap でもない
      miss  自分の GT が見えていて、出力なし
      ghost 自分の GT がなく、出力あり / none 自分の GT がなく、出力なし
    重なりは、独立なら期待される割合（SAM2 で外れた枠のうち P-M2 で直った割合）と比べる。
(b) 動き予測が SAM の第1候補を覆した枠（3候補、自分の GT が見える、SAM の IoU の最大が1つだけ）で、
    覆した選択が正しかったか（選んだ候補・第1候補と自分の GT の IoU≥0.5）。候補の記録（candidate_debug.csv）で見る。
(c) 動き予測の box（kf_pred_bbox）と自分の GT の IoU、予測が別の人に乗っている割合（自分 <0.5、別の人 ≥0.5）。

系列ごとの値の差は paired bootstrap（10,000回、seed 123、系列を引き直す）で区間を出す。
  python analyze_mechanism.py > analyze_mechanism.txt
"""
import collections
import csv
import json
import os
import random

import numpy as np

R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
GT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/data/DanceTrack/val/val"
MODE = {"P-SAM2": "sam2", "P-KF": "samurai", "P-M1": "samurai_mamba_stateful",
        "P-M2": "sam2", "P-KFM2": "samurai", "P-M12": "samurai_mamba_stateful"}
SAMURAI_ROWS = ["P-KF", "P-M1", "P-KFM2", "P-M12"]
TAU = 0.5


def xywh2xyxy(b):
    return [b[0], b[1], b[0] + b[2], b[1] + b[3]]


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
            if not row:
                continue
            d[int(float(row[0]))][int(float(row[1]))] = xywh2xyxy(list(map(float, row[2:6])))
    return d


def classify(gk, pk, gframe, k):
    if gk is None:
        return "none" if pk is None else "ghost"
    if pk is None:
        return "miss"
    if iou(pk, gk) >= TAU:
        return "ok"
    if any(j != k and iou(pk, b) >= TAU for j, b in gframe.items()):
        return "swap"
    return "bad"


seqs = sorted(f[:-4] for f in os.listdir(f"{R}/P-SAM2/sam2_small") if f.endswith(".txt") and f.startswith("dancetrack"))
assert len(seqs) == 25, len(seqs)

# ---------- (a) ----------
cats = {}  # row -> seq -> list of categories (same slot order for all rows)
for s in seqs:
    g = load_mot(f"{GT}/{s}/gt/gt.txt")
    nf = max(g)
    first = {}
    for f in sorted(g):
        for k in g[f]:
            first.setdefault(k, f)
    slots = [(k, f) for k, f0 in sorted(first.items()) for f in range(f0, nf + 1)]
    for r, m in MODE.items():
        p = load_mot(f"{R}/{r}/{m}_small/{s}.txt")
        cats.setdefault(r, {})[s] = [classify(g.get(f, {}).get(k), p.get(f, {}).get(k), g.get(f, {}), k) for k, f in slots]

print("== (a) 枠の分類（25系列の合計。自分の GT が見える枠の ok/swap/bad/miss と、GT がない枠の ghost）")
print(f"{'row':8s}" + "".join(f"{c:>10s}" for c in ["ok", "swap", "bad", "miss", "ghost"]))
for r in MODE:
    c = collections.Counter(x for s in seqs for x in cats[r][s])
    print(f"{r:8s}" + "".join(f"{c[k]:>10d}" for k in ["ok", "swap", "bad", "miss", "ghost"]))


def fixes(base, new, s):
    """base で ok でない（GT が見える枠）→ new で ok になった枠の index の集合と、base で外れた枠の集合"""
    b, n = cats[base][s], cats[new][s]
    wrong = {i for i, x in enumerate(b) if x in ("swap", "bad", "miss")}
    return {i for i in wrong if n[i] == "ok"}, wrong


def breaks(base, new, s):
    b, n = cats[base][s], cats[new][s]
    return {i for i, x in enumerate(b) if x == "ok" and n[i] in ("swap", "bad", "miss")}


print("\n== (a) 直した枠の重なり（P-SAM2 で外れた枠が基準）")
for sel in ["P-KF", "P-M1"]:
    fs = fm = both = wrong_n = 0
    swap_fs = swap_fm = swap_both = 0
    for s in seqs:
        f_sel, wrong = fixes("P-SAM2", sel, s)
        f_m2, _ = fixes("P-SAM2", "P-M2", s)
        fs += len(f_sel); fm += len(f_m2); both += len(f_sel & f_m2); wrong_n += len(wrong)
        sw = {i for i in wrong if cats["P-SAM2"][s][i] == "swap"}
        swap_fs += len(f_sel & sw); swap_fm += len(f_m2 & sw); swap_both += len(f_sel & f_m2 & sw)
    exp = fm / wrong_n
    print(f"- {sel}: SAM2 で外れた枠 {wrong_n}。{sel} で直った {fs}、P-M2 で直った {fm}、両方で直った {both}")
    print(f"    {sel} で直った枠のうち P-M2 でも直った割合 {both / fs * 100:.1f}%（独立なら {exp * 100:.1f}%、比 {both / fs / exp:.2f}）")
    print(f"    うち SAM2 で swap だった枠：{sel} で直った {swap_fs}、P-M2 で直った {swap_fm}、両方 {swap_both}")

print("\n== (a) 直した・壊した枠の数（基準 → 比べる行。GT が見える枠）")
for base, new in [("P-SAM2", "P-KF"), ("P-SAM2", "P-M1"), ("P-SAM2", "P-M2"), ("P-M2", "P-KFM2"), ("P-M2", "P-M12"),
                  ("P-KF", "P-M1"), ("P-KFM2", "P-M12")]:
    fx = sum(len(fixes(base, new, s)[0]) for s in seqs)
    br = sum(len(breaks(base, new, s)) for s in seqs)
    print(f"- {base:7s} → {new:7s}: 直した {fx:6d}、壊した {br:6d}、差 {fx - br:+6d}")

# ---------- (b), (c) ----------
def load_gt_xyxy(s):
    return load_mot(f"{GT}/{s}/gt/gt.txt")


per = {r: {} for r in SAMURAI_ROWS}  # row -> seq -> Counter
for s in seqs:
    g = load_gt_xyxy(s)
    for r in SAMURAI_ROWS:
        c = collections.Counter()
        with open(f"{R}/{r}/{MODE[r]}_small/{s}_candidate_debug.csv") as f:
            for d in csv.DictReader(f):
                fr, k = int(d["frame"]), int(d["obj_id"])
                gk = g.get(fr, {}).get(k)
                cands = json.loads(d["sam_candidate_bboxes"])
                ious = json.loads(d["sam_candidate_ious"])
                pred = json.loads(d["kf_pred_bbox"]) if d["kf_pred_bbox"] not in ("", "null") else None
                if gk is None or len(cands) != 3:
                    continue
                others = [b for j, b in g.get(fr, {}).items() if j != k]
                # (c) 動き予測の box
                if pred is not None:
                    pi = iou(pred, gk)
                    c["pred_n"] += 1
                    c["pred_iou_sum"] += pi
                    c["pred_ok"] += pi >= TAU
                    c["pred_other"] += (pi < TAU) and any(iou(pred, b) >= TAU for b in others)
                # (b) 覆した選択
                mx = max(ious)
                if sum(1 for v in ious if v == mx) != 1:
                    continue
                top, sel = ious.index(mx), int(d["selected_idx"])
                c["n3"] += 1
                if sel == top:
                    continue
                c["ov"] += 1
                s_ok, t_ok = iou(cands[sel], gk) >= TAU, iou(cands[top], gk) >= TAU
                key = {(True, False): "rescue", (False, True): "harm", (True, True): "both_ok", (False, False): "both_ng"}[(s_ok, t_ok)]
                c[key] += 1
                if key == "harm" and any(iou(cands[sel], b) >= TAU for b in others):
                    c["harm_other"] += 1
                if key == "harm" and pred is not None and any(iou(pred, b) >= TAU for b in others) and iou(pred, gk) < TAU:
                    c["harm_pred_other"] += 1
        per[r][s] = c

tot = {r: sum(per[r].values(), collections.Counter()) for r in SAMURAI_ROWS}
print("\n== (b) 動き予測が SAM の第1候補を覆した枠（3候補、自分の GT が見える、第1候補が1つに決まる枠）")
print(f"{'row':8s}{'枠':>9s}{'覆した':>9s}{'割合':>7s}{'救った':>8s}{'壊した':>8s}{'両方正':>8s}{'両方誤':>8s}{'救−壊':>8s}{'壊→別人':>9s}{'壊&予測別人':>11s}")
for r in SAMURAI_ROWS:
    c = tot[r]
    print(f"{r:8s}{c['n3']:>9d}{c['ov']:>9d}{c['ov'] / c['n3'] * 100:>6.1f}%{c['rescue']:>8d}{c['harm']:>8d}{c['both_ok']:>8d}{c['both_ng']:>8d}"
          f"{c['rescue'] - c['harm']:>+8d}{c['harm_other']:>9d}{c['harm_pred_other']:>11d}")

print("\n== (c) 動き予測の box と自分の GT（予測があり、3候補で、自分の GT が見える枠）")
for r in SAMURAI_ROWS:
    c = tot[r]
    print(f"- {r:7s}: {c['pred_n']} 枠、平均 IoU {c['pred_iou_sum'] / c['pred_n']:.3f}、IoU≥0.5 {c['pred_ok'] / c['pred_n'] * 100:.1f}%、"
          f"別の人に乗る {c['pred_other'] / c['pred_n'] * 100:.2f}%")


# ---------- 系列の paired bootstrap ----------
def rate(r, s, num, den):
    c = per[r][s]
    return c[num] / c[den] if c[den] else 0.0


def net(r, s):  # 覆した選択の 救った − 壊した（3候補の枠 1,000 あたり）
    c = per[r][s]
    return (c["rescue"] - c["harm"]) / c["n3"] * 1000 if c["n3"] else 0.0


def boot(fn):
    vals = np.array([fn(s) for s in seqs])
    rng = random.Random(123)
    ms = sorted(float(np.mean([vals[rng.randrange(len(vals))] for _ in vals])) for _ in range(10000))
    return vals.mean(), ms[249], ms[9749], int((vals > 0).sum())


print("\n== 系列ごとの差の平均（paired bootstrap 10,000回・seed 123、95%区間、0より大きい系列の数）")
items = [
    ("覆した割合 P-KFM2 − P-KF", lambda s: rate("P-KFM2", s, "ov", "n3") - rate("P-KF", s, "ov", "n3")),
    ("覆した割合 P-M12 − P-M1", lambda s: rate("P-M12", s, "ov", "n3") - rate("P-M1", s, "ov", "n3")),
    ("救−壊/1000枠 P-KFM2 − P-KF", lambda s: net("P-KFM2", s) - net("P-KF", s)),
    ("救−壊/1000枠 P-M12 − P-M1", lambda s: net("P-M12", s) - net("P-M1", s)),
    ("救−壊/1000枠 P-M12 − P-KFM2", lambda s: net("P-M12", s) - net("P-KFM2", s)),
    ("救−壊/1000枠 P-M1 − P-KF", lambda s: net("P-M1", s) - net("P-KF", s)),
    ("予測が別人 P-M12 − P-M1", lambda s: rate("P-M12", s, "pred_other", "pred_n") - rate("P-M1", s, "pred_other", "pred_n")),
    ("予測が別人 P-KFM2 − P-KF", lambda s: rate("P-KFM2", s, "pred_other", "pred_n") - rate("P-KF", s, "pred_other", "pred_n")),
    ("予測 IoU≥0.5 P-M12 − P-M1", lambda s: rate("P-M12", s, "pred_ok", "pred_n") - rate("P-M1", s, "pred_ok", "pred_n")),
    ("予測 IoU≥0.5 P-KFM2 − P-KF", lambda s: rate("P-KFM2", s, "pred_ok", "pred_n") - rate("P-KF", s, "pred_ok", "pred_n")),
]
for name, fn in items:
    m, lo, hi, npos = boot(fn)
    scale = 1 if "救" in name else 100
    unit = "" if "救" in name else "pt"
    print(f"- {name:30s}: {m * scale:+.3f}{unit} [{lo * scale:+.3f}, {hi * scale:+.3f}]（{npos}/25 系列で正）")
