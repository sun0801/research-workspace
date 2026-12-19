"""案0a（2026-12-19）：手法1（Mamba の動き予測）に推論で入る box 列が、学習時の GT の box 列とどれだけ違うか。
手法2の有無（P-M1 と P-M12）で違い方が変わるかを見る。読み取りだけ（12/11 の val 25系列の出力と GT）。

(1) 手法1への入力：各枠で選んだ候補の外接矩形（selected_sam_bbox）。推論では選んだ候補の SAM の予測 IoU > 0.3 のときだけ
    observe に渡す（sam2_base.py）。その「渡した枠」で、自分の GT との IoU、乗っている枠（IoU≥0.5）での中心・大きさのずれ、
    連続する2枠の差分（学習の正解と同じ ×50 の尺度）の GT の差分との誤差を測る。
    P-SAM2・P-M2・P-KF・P-KFM2 は手法1に入力していないが、同じ規則で「渡したとしたら」の値を参考に並べる。
(2) 動き予測の box：直前の枠で入力が自分の GT に乗っていた枠に限って、予測と GT の IoU を測る。
    比較として、直前の入力の box をそのまま置いた場合（動きゼロ）の IoU も出す。
(3) 状態のリセット：stable==0（mark_unstable）になった枠の数（物体の最初の枠を除く）。選んだ候補の予測 IoU ≤ 0.3 だと
    その枠は observe せず、次の枠で履歴を捨てて1つの box から始め直す（stable_frames_threshold 1）。その後の4枠は
    履歴が enable_time_thresh 5 に満たないので、予測は直前の box のまま（動きゼロ）。
    ※ stateful_step==0 は、この始め直しの後の4枠でも 0 のままなので、回数には使わない。
(4) kf_score_weight w を変えたときの選択の数え直し：12/14 の (b) と同じ枠（3候補、自分の GT が見える、SAM の予測 IoU の
    最大が1つ）で、記録された候補ごとの IoU から argmax を取り直す。w=0.25 で記録の selected_idx と一致するかを先に確かめる。
    選択を変えた後の追跡の連鎖は再現できないので、1枠ごとの目安。

系列ごとの差は paired bootstrap（10,000回、seed 123、系列を引き直す）。
  python analyze_input_shift.py > analyze_input_shift.txt
"""
import collections
import configparser
import csv
import json
import math
import os
import random

import numpy as np

R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
GT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/data/DanceTrack/val/val"
MODE = {"P-SAM2": "sam2", "P-M2": "sam2", "P-KF": "samurai", "P-KFM2": "samurai",
        "P-M1": "samurai_mamba_stateful", "P-M12": "samurai_mamba_stateful"}
MOTION_ROWS = ["P-KF", "P-KFM2", "P-M1", "P-M12"]
MAMBA_ROWS = ["P-M1", "P-M12"]
TAU = 0.5
OBS_THR = 0.3  # stable_ious_threshold
W_LOGGED = 0.25
W_LIST = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
SCALE = 50.0  # 手法1の正解の尺度（scale_factor_delta）


def iou(a, b):
    if a is None or b is None:
        return 0.0
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = iw * ih
    u = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1]) + max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def load_gt(s):
    d = collections.defaultdict(dict)
    with open(f"{GT}/{s}/gt/gt.txt") as f:
        for row in csv.reader(f):
            if row:
                x, y, w, h = map(float, row[2:6])
                d[int(float(row[0]))][int(float(row[1]))] = [x, y, x + w, y + h]
    return d


def img_size(s):
    c = configparser.ConfigParser()
    c.read(f"{GT}/{s}/seqinfo.ini")
    return float(c["Sequence"]["imWidth"]), float(c["Sequence"]["imHeight"])


def xywh_norm(b, W, H):
    return np.array([b[0] / W, b[1] / H, (b[2] - b[0]) / W, (b[3] - b[1]) / H])


def jl(v):
    return json.loads(v) if v not in ("", "null") else None


seqs = sorted(f[:-4] for f in os.listdir(f"{R}/P-SAM2/sam2_small") if f.endswith(".txt") and f.startswith("dancetrack"))
assert len(seqs) == 25, len(seqs)

per = {r: {} for r in MODE}          # row -> seq -> Counter
err = {r: collections.defaultdict(list) for r in MODE}  # row -> key -> list（全系列まとめ）
wsweep = {r: {w: collections.Counter() for w in W_LIST} for r in MOTION_ROWS}
wsweep_seq = {r: {w: {} for w in W_LIST} for r in MOTION_ROWS}
verify = {r: collections.Counter() for r in MOTION_ROWS}

for s in seqs:
    g = load_gt(s)
    W, H = img_size(s)
    for r, m in MODE.items():
        c = collections.Counter()
        prev = {}  # obj -> (frame, observed box, on_target)
        seen = set()
        ws_c = {w: collections.Counter() for w in W_LIST}
        with open(f"{R}/{r}/{m}_small/{s}_candidate_debug.csv") as f:
            for d in csv.DictReader(f):
                fr, k = int(d["frame"]), int(d["obj_id"])
                gk = g.get(fr, {}).get(k)
                sel_box = jl(d["selected_sam_bbox"])
                sel_iou = float(d["selected_sam_iou"])
                observed = sel_box is not None and sel_iou > OBS_THR
                # (3) リセット
                if r in MAMBA_ROWS:
                    if k in seen and d["stable"] == "0":  # mark_unstable の枠。次の枠で履歴を捨てて始め直す
                        c["reset"] += 1
                    c["rows"] += 1
                seen.add(k)
                pv = prev.get(k)
                healthy_prev = pv is not None and pv[0] == fr - 1 and pv[2]
                # (2) 動き予測
                pred = jl(d["kf_pred_bbox"])
                if pred is not None and any(math.isnan(v) for v in pred):
                    c["pred_nan"] += 1  # 動き予測が NaN の枠（重み付きスコアも NaN になり、argmax は候補0）
                    pred = None
                if r in MOTION_ROWS and gk is not None and healthy_prev and pred is not None:
                    c["pred_n"] += 1
                    pi = iou(pred, gk)
                    c["pred_iou"] += pi
                    c["pred_ok"] += pi >= TAU
                    zi = iou(pv[1], gk)
                    c["zero_iou"] += zi
                    c["zero_ok"] += zi >= TAU
                    c["pred_beats_zero"] += pi > zi
                # (1) 入力
                on = False
                if gk is not None and observed:
                    io = iou(sel_box, gk)
                    on = io >= TAU
                    c["obs_n"] += 1
                    c["obs_iou"] += io
                    c["obs_on"] += on
                    if on:
                        a, b = xywh_norm(sel_box, W, H), xywh_norm(gk, W, H)
                        err[r]["dcx"].append(((a[0] + a[2] / 2) - (b[0] + b[2] / 2)) / b[2])
                        err[r]["dcy"].append(((a[1] + a[3] / 2) - (b[1] + b[3] / 2)) / b[3])
                        err[r]["lw"].append(math.log(a[2] / b[2]))
                        err[r]["lh"].append(math.log(a[3] / b[3]))
                        if healthy_prev:
                            gprev = g.get(fr - 1, {}).get(k)
                            if gprev is not None:
                                ds = (xywh_norm(sel_box, W, H) - xywh_norm(pv[1], W, H)) * SCALE
                                dg = (xywh_norm(gk, W, H) - xywh_norm(gprev, W, H)) * SCALE
                                e = ds - dg
                                c["d_n"] += 1
                                c["d_se"] += float((e ** 2).sum())
                                c["d_gt2"] += float((dg ** 2).sum())
                                for j, nm in enumerate("xywh"):
                                    err[r]["de_" + nm].append(e[j])
                                    err[r]["dg_" + nm].append(dg[j])
                if gk is not None and sel_box is not None and not observed:
                    c["unobs_visible"] += 1
                if observed:
                    prev[k] = (fr, sel_box, on)
                # (4) w の数え直し
                if r in MOTION_ROWS:
                    cands = jl(d["sam_candidate_bboxes"])
                    sious = jl(d["sam_candidate_ious"]) or []
                    kious = jl(d["kf_candidate_ious"]) or []
                    if gk is None or cands is None or len(cands) != 3 or len(kious) != 3:
                        continue
                    if any(math.isnan(v) for v in kious):
                        verify[r]["nan_skipped"] += 1
                        continue
                    mx = max(sious)
                    if sum(1 for v in sious if v == mx) != 1:
                        continue
                    top, sel = sious.index(mx), int(d["selected_idx"])
                    wl = [W_LOGGED * kv + (1 - W_LOGGED) * sv for kv, sv in zip(kious, sious)]
                    verify[r]["n"] += 1
                    verify[r]["argmax_match"] += int(np.argmax(wl)) == sel
                    logged = jl(d["weighted_scores"]) or []
                    if len(logged) == 3:
                        verify[r]["max_abs_diff_x1e6"] = max(verify[r]["max_abs_diff_x1e6"],
                                                             int(max(abs(x - y) for x, y in zip(wl, logged)) * 1e6))
                    others = [b for j, b in g.get(fr, {}).items() if j != k]
                    t_ok = iou(cands[top], gk) >= TAU
                    for w in W_LIST:
                        sc = [w * kv + (1 - w) * sv for kv, sv in zip(kious, sious)]
                        nsel = int(np.argmax(sc))
                        cc = ws_c[w]
                        cc["n3"] += 1
                        if nsel == top:
                            continue
                        cc["ov"] += 1
                        s_ok = iou(cands[nsel], gk) >= TAU
                        key = {(True, False): "rescue", (False, True): "harm", (True, True): "both_ok", (False, False): "both_ng"}[(s_ok, t_ok)]
                        cc[key] += 1
                        if key == "harm" and any(iou(cands[nsel], b) >= TAU for b in others):
                            cc["harm_other"] += 1
        per[r][s] = c
        if r in MOTION_ROWS:
            for w in W_LIST:
                wsweep[r][w] += ws_c[w]
                wsweep_seq[r][w][s] = ws_c[w]

tot = {r: sum(per[r].values(), collections.Counter()) for r in MODE}

print("== (1) 手法1への入力（選んだ候補の外接矩形。予測 IoU > 0.3 で observe に渡す枠、自分の GT が見える枠）")
print(f"{'row':8s}{'渡した枠':>10s}{'平均IoU':>9s}{'IoU≥0.5':>9s}{'渡さず':>9s}")
for r in MODE:
    c = tot[r]
    print(f"{r:8s}{c['obs_n']:>10d}{c['obs_iou'] / c['obs_n']:>9.3f}{c['obs_on'] / c['obs_n'] * 100:>8.1f}%{c['unobs_visible']:>9d}")

print("\n== (1) 乗っている枠（IoU≥0.5）での GT とのずれ（平均 ± 標準偏差）。中心は GT の幅・高さで割る。大きさは log 比")
print(f"{'row':8s}{'中心x':>18s}{'中心y':>18s}{'log幅':>18s}{'log高さ':>18s}")
for r in MODE:
    e = err[r]
    print(f"{r:8s}" + "".join(f"{np.mean(e[k]):>+9.3f}±{np.std(e[k]):<8.3f}" for k in ["dcx", "dcy", "lw", "lh"]))

print("\n== (1) 連続2枠の差分（×50、手法1の正解の尺度）の GT の差分との誤差。2枠とも渡した・乗っている枠")
print(f"{'row':8s}{'枠':>9s}{'誤差RMS':>9s}{'GT差分RMS':>11s}{'比':>7s}" + "".join(f"{'誤差RMS_' + n:>10s}" for n in "xywh") + "".join(f"{'GT_RMS_' + n:>10s}" for n in "xywh"))
for r in MODE:
    c, e = tot[r], err[r]
    rms = math.sqrt(c["d_se"] / c["d_n"])
    grms = math.sqrt(c["d_gt2"] / c["d_n"])
    print(f"{r:8s}{c['d_n']:>9d}{rms:>9.4f}{grms:>11.4f}{rms / grms:>7.2f}"
          + "".join(f"{math.sqrt(np.mean(np.square(e['de_' + n]))):>10.4f}" for n in "xywh")
          + "".join(f"{math.sqrt(np.mean(np.square(e['dg_' + n]))):>10.4f}" for n in "xywh"))
print("  ※ 学習（GT の box 列を入力）ではこの誤差は 0。")

print("\n== (2) 動き予測の box と自分の GT（直前の枠で入力が自分の GT に乗っていた枠）")
print(f"{'row':8s}{'枠':>9s}{'予測IoU':>9s}{'≥0.5':>8s}{'動きゼロIoU':>12s}{'≥0.5':>8s}{'予測>ゼロ':>10s}")
for r in MOTION_ROWS:
    c = tot[r]
    n = c["pred_n"]
    print(f"{r:8s}{n:>9d}{c['pred_iou'] / n:>9.4f}{c['pred_ok'] / n * 100:>7.1f}%{c['zero_iou'] / n:>12.4f}{c['zero_ok'] / n * 100:>7.1f}%{c['pred_beats_zero'] / n * 100:>9.1f}%")

print("\n== (2') 動き予測が NaN だった枠（全枠）")
for r in MOTION_ROWS:
    print(f"- {r}: {tot[r]['pred_nan']}")

print("\n== (3) Mamba の状態のリセット（物体の最初の枠を除く）")
for r in MAMBA_ROWS:
    c = tot[r]
    print(f"- {r}: {c['reset']} 回 / {c['rows']} 枠（1,000枠あたり {c['reset'] / c['rows'] * 1000:.2f}）")

print("\n== (4) w を変えたときの数え直し（12/14 の (b) と同じ枠）")
for r in MOTION_ROWS:
    v = verify[r]
    print(f"- {r}: w=0.25 で記録の selected_idx と一致 {v['argmax_match']}/{v['n']}、記録の重み付きスコアとの差の最大 {v['max_abs_diff_x1e6'] / 1e6:.2e}、"
          f"動き予測が NaN で除いた枠 {v['nan_skipped']}")
print(f"{'row':8s}{'w':>6s}{'覆した':>9s}{'救った':>8s}{'壊した':>8s}{'救−壊':>8s}{'壊→別人':>9s}")
for r in MOTION_ROWS:
    for w in W_LIST:
        c = wsweep[r][w]
        print(f"{r:8s}{w:>6.2f}{c['ov']:>9d}{c['rescue']:>8d}{c['harm']:>8d}{c['rescue'] - c['harm']:>+8d}{c['harm_other']:>9d}")


def boot(fn):
    vals = np.array([fn(s) for s in seqs])
    rng = random.Random(123)
    ms = sorted(float(np.mean([vals[rng.randrange(len(vals))] for _ in vals])) for _ in range(10000))
    return vals.mean(), ms[249], ms[9749], int((vals > 0).sum())


def rate(r, s, num, den):
    c = per[r][s]
    return c[num] / c[den] if c[den] else 0.0


def drms(r, s):
    c = per[r][s]
    return math.sqrt(c["d_se"] / c["d_n"]) if c["d_n"] else 0.0


def net_w(r, w, s):
    c = wsweep_seq[r][w][s]
    return (c["rescue"] - c["harm"]) / c["n3"] * 1000 if c["n3"] else 0.0


print("\n== 系列ごとの差の平均（paired bootstrap 10,000回・seed 123、95%区間、0より大きい系列の数）")
items = [
    ("入力 IoU≥0.5 P-M12 − P-M1 (pt)", 100, lambda s: rate("P-M12", s, "obs_on", "obs_n") - rate("P-M1", s, "obs_on", "obs_n")),
    ("入力 IoU≥0.5 P-M2 − P-SAM2 (pt)", 100, lambda s: rate("P-M2", s, "obs_on", "obs_n") - rate("P-SAM2", s, "obs_on", "obs_n")),
    ("差分の誤差RMS P-M12 − P-M1", 1, lambda s: drms("P-M12", s) - drms("P-M1", s)),
    ("差分の誤差RMS P-M2 − P-SAM2", 1, lambda s: drms("P-M2", s) - drms("P-SAM2", s)),
    ("予測IoU(直前健全) P-M12 − P-M1", 1, lambda s: rate("P-M12", s, "pred_iou", "pred_n") - rate("P-M1", s, "pred_iou", "pred_n")),
    ("予測IoU − 動きゼロIoU P-M1", 1, lambda s: rate("P-M1", s, "pred_iou", "pred_n") - rate("P-M1", s, "zero_iou", "pred_n")),
    ("予測IoU − 動きゼロIoU P-M12", 1, lambda s: rate("P-M12", s, "pred_iou", "pred_n") - rate("P-M12", s, "zero_iou", "pred_n")),
    ("予測IoU − 動きゼロIoU P-KF", 1, lambda s: rate("P-KF", s, "pred_iou", "pred_n") - rate("P-KF", s, "zero_iou", "pred_n")),
    ("予測IoU − 動きゼロIoU P-KFM2", 1, lambda s: rate("P-KFM2", s, "pred_iou", "pred_n") - rate("P-KFM2", s, "zero_iou", "pred_n")),
    ("リセット/1000枠 P-M12 − P-M1", 1000, lambda s: rate("P-M12", s, "reset", "rows") - rate("P-M1", s, "reset", "rows")),
    ("救−壊/1000枠 P-M12: w0.15 − w0.25", 1, lambda s: net_w("P-M12", 0.15, s) - net_w("P-M12", 0.25, s)),
    ("救−壊/1000枠 P-M1: w0.15 − w0.25", 1, lambda s: net_w("P-M1", 0.15, s) - net_w("P-M1", 0.25, s)),
]
for name, scale, fn in items:
    m, lo, hi, npos = boot(fn)
    print(f"- {name:34s}: {m * scale:+.4f} [{lo * scale:+.4f}, {hi * scale:+.4f}]（{npos}/25 系列で正）")
