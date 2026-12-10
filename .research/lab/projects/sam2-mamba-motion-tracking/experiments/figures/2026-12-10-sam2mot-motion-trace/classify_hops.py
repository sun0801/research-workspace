#!/usr/bin/env python3
"""乗り移りの始まりを、動き予測の記録で分類する（spec 2026-12-10-sam2mot-motion-trace の「解析」）。

対象：診断の hops.json で stay >= 20 かつ not other の乗り移り。主の集計は 0014・0063・0004、対照は 0073。
規則・閾値・判断表は spec に固定したものをそのまま実装する（τ、窓、分類の順番、付帯の印、p・L・U）。
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

DIAG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-12-09-sam2mot-method1-m-drop-diagnosis")
sys.path.insert(0, os.path.abspath(DIAG))
from per_gt import load_mot  # noqa: E402  （GT は旧診断と同じ有効な行）
from hops import run_hops  # noqa: E402

MAIN = ["dancetrack0014", "dancetrack0063", "dancetrack0004"]
CTRL = ["dancetrack0073"]
CLASSES = ["判定不能", "a不可視・bと重なる", "候補なし", "動き主導", "SAM主導", "中立からb"]


def iou(a, b):
    if a is None or b is None:
        return 0.0
    ax2, ay2, bx2, by2 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw = max(0.0, min(ax2, bx2) - max(a[0], b[0]))
    ih = max(0.0, min(ay2, by2) - max(a[1], b[1]))
    inter = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


class Conv:
    def __init__(self, W, H, S):
        self.sx, self.sy = W / S, H / S

    def cand(self, b):
        """候補の box（1024 座標・両端を含む xyxy）→ 動画座標の xywh。[0,0,0,0] は空（None）"""
        if b is None or list(b) == [0, 0, 0, 0]:
            return None
        x0, y0, x1, y1 = b
        return [x0 * self.sx, y0 * self.sy, (x1 + 1 - x0) * self.sx, (y1 + 1 - y0) * self.sy]

    def pred(self, b):
        """予測 box（1024 座標の連続値 xyxy）→ 動画座標の xywh（+1 はしない）"""
        if b is None:
            return None
        x0, y0, x1, y1 = b
        return [x0 * self.sx, y0 * self.sy, (x1 - x0) * self.sx, (y1 - y0) * self.sy]


def side(box, ga, gb, tau):
    """候補の側：'a'・'b'・'b_ainv'（a 不可視で b）・'none'。同値は ('none', tie=True)"""
    if ga is not None and gb is not None:
        ia, ib = iou(box, ga), iou(box, gb)
        if ia >= tau and ia > ib:
            return "a", False
        if ib >= tau and ib > ia:
            return "b", False
        return "none", (ia == ib and ia >= tau)
    if gb is not None:
        return ("b_ainv" if iou(box, gb) >= tau else "none"), False
    if ga is not None:
        return ("a" if iou(box, ga) >= tau else "none"), False
    return "none", False


def is_b(s):
    return s in ("b", "b_ainv")


def top1(r):
    v = r["sam_candidate_ious"]
    return int(np.argmax(np.asarray(v, float)))


def took_obs(r, motion):
    """観測を取り込んだ行か（spec：M は作り直しの行か last_update_reliable、K は初期化の行か stable ≥ 1）"""
    if r["kf_pred_bbox"] is None:
        return True
    post = r["post"] or {}
    if motion == "mamba_stateful":
        return bool(post.get("last_update_reliable"))
    return (post.get("stable") or 0) >= 1


def load_trace(path):
    rows = [json.loads(l) for l in open(path)]
    meta = rows[0]
    normal = defaultdict(dict)   # tid -> {mot_frame: row}
    qr = defaultdict(dict)
    coi = defaultdict(dict)
    for r in rows[1:]:
        t = r["type"]
        if t == "normal":
            normal[r["track_id"]][r["mot_frame"]] = r
        elif t == "qr":
            qr[r["track_id"]][r["mot_frame"]] = r
        elif t.startswith("coi"):
            coi[r["track_id"]][r["mot_frame"]] = r
    return meta, normal, qr, coi


def stay_end(p2g_seq, t_star, b):
    """t* から p が b に対応し続けた最後のフレーム（hops の stay と同じ数え方）"""
    end = t_star
    started = False
    for f, g in p2g_seq:
        if f < t_star:
            continue
        if g != b:
            break
        started = True
        end = f
    return end if started else t_star


def analyze_hop(h, seq, run, motion, tr, gt, conv, p2g, tau, lead_win=(5, 3, 3)):
    """1件の乗り移りの判定。lead_win = (窓の長さ, 有効なフレームの最小数, 陽性に要るフレーム数)"""
    normal, qr, coi = tr
    p, a, b, fprev, tstar = h["p"], h["a"], h["b"], h["f_prev"], h["f"]
    rows = normal.get(p, {})
    G = lambda f, g: gt.get(f, {}).get(g)  # noqa: E731
    sel = lambda r: conv.cand(r["selected_sam_bbox"])  # noqa: E731
    out = {"seq": seq, "run": run, "p": p, "a": a, "b": b, "f_prev": fprev, "t_star": tstar, "stay": h["stay"],
           "diverge": h.get("diverge")}
    interval = list(range(fprev + 1, tstar + 1))
    have = [f for f in interval if f in rows]
    out["missing_rows"] = len(interval) - len(have)
    sides = {}
    for f in range(fprev, tstar + 1):
        if f in rows:
            sides[f] = side(sel(rows[f]), G(f, a), G(f, b), tau)[0]
    out["side_at_f_prev"] = sides.get(fprev)
    b_visible = any(G(f, b) is not None for f in interval)
    fb = next((f for f in have if is_b(sides[f])), None)
    out["f"] = fb
    if not have or not b_visible or fb is None:
        out["class"] = "判定不能"
        out["reason"] = ("区間に通常の行なし" if not have else "区間で b が見えない" if not b_visible
                         else "選ばれた候補が一度も b 側にならない")
        out["attributable"] = False
        return out
    f = fb
    out["last_a_before_f"] = max((x for x in have if x < f and sides[x] == "a"), default=None)
    out["returned_to_a"] = any(sides[x] == "a" for x in have if f < x <= tstar)
    rows_full = all(x in rows for x in range(fprev, f + 1))
    out["attributable"] = (out["side_at_f_prev"] == "a" and rows_full and not out["returned_to_a"])
    out["f_minus_diverge"] = None if h.get("diverge") is None else f - h["diverge"]
    r = rows[f]
    ga, gb = G(f, a), G(f, b)
    cands = [conv.cand(c) for c in r["sam_candidate_bboxes"]]
    csides = [side(c, ga, gb, tau) for c in cands]
    out["cand_sides"] = [s for s, _ in csides]
    out["tie_any"] = any(t for _, t in csides)
    out["top1"] = top1(r)
    out["selected_idx"] = r["selected_idx"]
    if ga is None:
        out["class"] = "a不可視・bと重なる"
    elif not any(s == "a" for s, _ in csides):
        out["class"] = "候補なし"
    else:
        ts = csides[out["top1"]][0]
        if ts == "a":
            out["class"] = "動き主導"
        elif is_b(ts):
            out["class"] = "SAM主導"
            out["b_reassign"] = r["selected_idx"] != out["top1"]
        else:
            out["class"] = "中立からb"
    # ---- 付帯の印 ----
    out["pre_pending_at_f"] = r.get("pre_pending")
    out["scored3_at_f"] = len(r.get("kf_candidate_ious") or []) == 3
    out["sam_ious_at_f"] = r["sam_candidate_ious"]
    out["weighted_at_f"] = r.get("weighted_scores")
    out["kf_ious_at_f"] = r.get("kf_candidate_ious")
    pf = conv.pred(r.get("kf_pred_bbox"))
    out["pred_iou_a_at_f"] = iou(pf, ga) if pf else None
    out["pred_iou_b_at_f"] = iou(pf, gb) if pf else None
    # 予測の先行
    L, vmin, need = lead_win
    det = []
    for x in range(f - L, f):
        rx = rows.get(x)
        if rx is None or rx.get("kf_pred_bbox") is None:
            continue
        gax, gbx = G(x, a), G(x, b)
        if gax is None or gbx is None:
            continue
        px = conv.pred(rx["kf_pred_bbox"])
        det.append({"frame": x, "iou_a": iou(px, gax), "iou_b": iou(px, gbx)})
    n_valid = len(det)
    n_b = sum(d["iou_b"] > d["iou_a"] for d in det)
    out["lead_valid"] = n_valid
    out["lead_b_frames"] = n_b
    out["lead_detail"] = det
    if n_valid < vmin:
        out["lead"] = "情報不足"
    else:
        out["lead"] = (n_b >= need) if need is not None else (n_b > n_valid / 2)
    # b 側の観測の取り込み
    all_frames = sorted(rows)

    def intake(lo, hi):
        last_reset = max((x for x in all_frames if x <= hi and rows[x]["kf_pred_bbox"] is None), default=None)
        start = lo if last_reset is None else max(lo, last_reset)
        obs = [x for x in all_frames if start <= x <= hi]
        nb = sum(1 for x in obs if took_obs(rows[x], motion)
                 and is_b(side(sel(rows[x]), G(x, a), G(x, b), tau)[0]))
        return {"b_intake": nb, "observed_frames": len(obs), "from": start, "to": hi}

    out["intake_pre"] = intake(fprev - 29, fprev)
    out["intake_post"] = intake(f, stay_end(p2g, tstar, b))
    # M の cache の作り直し（作り直しの行でないのに seqlen_offset が下がった）
    rebuild = []
    prev_off = None
    for x in all_frames:
        rx = rows[x]
        off = (rx.get("post") or {}).get("seqlen_offset")
        if motion == "mamba_stateful" and prev_off is not None and off is not None and \
                rx["kf_pred_bbox"] is not None and off < prev_off:
            rebuild.append(x)
        prev_off = off
    out["cache_rebuild_frames"] = [x for x in rebuild if fprev - 29 <= x <= tstar]
    # Q-R の先行
    qrs = []
    for x in range(f - 5, f):
        q = qr.get(p, {}).get(x)
        if q is None or not q["success"]:
            continue
        pre = sel(rows[x]) if x in rows else None
        post = conv.cand(q["corrected_selected_sam_bbox"]) if q["corrected_selected_sam_bbox"] else None
        nxt = next((rows[y] for y in all_frames if y > x and rows[y].get("kf_pred_bbox") is not None), None)
        npred = conv.pred(nxt["kf_pred_bbox"]) if nxt else None
        e = {"frame": x, "pre_post_iou": iou(pre, post) if post else None,
             "next_pred_post_iou": iou(npred, post) if (post and npred) else None,
             "det_pre_iou": iou(q["det_box_xywh"], pre) if pre else None}
        if post is None:
            e["kind"] = "検出との差"
        elif e["pre_post_iou"] < 0.5:
            e["kind"] = "Q-Rでboxが変わった"
            e["lag"] = (e["next_pred_post_iou"] is not None and e["next_pred_post_iou"] < 0.5)
        else:
            e["kind"] = "Q-Rでboxはほぼ同じ"
        qrs.append(e)
    out["qr_lead"] = qrs
    out["qr_changed"] = any(e["kind"] == "Q-Rでboxが変わった" for e in qrs)
    out["qr_lag"] = any(e.get("lag") for e in qrs)
    out["coi_lead"] = [x for x in range(f - 5, f) if x in coi.get(p, {})]
    out["qr_same_frame"] = f in qr.get(p, {})
    out["coi_same_frame"] = f in coi.get(p, {})
    # 補助：f の前 30 フレームに読まれた Q-R の補正エントリ
    reads = []
    for x in range(f - 30, f):
        rx = rows.get(x)
        for q in (rx or {}).get("qr_reads") or []:
            reads.append(q["ref_mot_frame"])
    out["qr_reads_total"] = len(reads)
    out["qr_reads_distinct"] = len(set(reads))
    ent = []
    for ref in sorted(set(reads)):
        q = qr.get(p, {}).get(ref)
        mot_box = None
        corr = conv.cand(q["corrected_selected_sam_bbox"]) if q and q["corrected_selected_sam_bbox"] else None
        if ref in rows:
            mot_box = sel(rows[ref])
        ent.append({"ref_mot_frame": ref,
                    "before_side": side(mot_box, G(ref, a), G(ref, b), tau)[0] if mot_box else None,
                    "after_side": side(corr, G(ref, a), G(ref, b), tau)[0] if corr else None})
    out["qr_read_entries"] = ent
    return out


def base_freq(tr):
    """同じトラックの通常の行全体で、直前 5 フレームに Q-R・CoI がある割合"""
    normal, qr, coi = tr
    res = {}
    for p, rows in normal.items():
        ev = set(qr.get(p, {})) | set(coi.get(p, {}))
        n = len(rows)
        k = sum(1 for x in rows if any(y in ev for y in range(x - 5, x)))
        res[p] = (k, n)
    return res


def summarize(items, run_label):
    N = len(items)
    cls = Counter(i["class"] for i in items)
    D = cls["動き主導"]
    X = cls["判定不能"] + cls["a不可視・bと重なる"]
    J = N - X
    att = [i for i in items if i.get("attributable")]
    attJ = [i for i in att if i["class"] not in ("判定不能", "a不可視・bと重なる")]
    stayJ = sum(i["stay"] for i in items if i["class"] not in ("判定不能", "a不可視・bと重なる"))
    stayD = sum(i["stay"] for i in items if i["class"] == "動き主導")
    return {"run": run_label, "N": N, "J": J, "D": D, "X": X, "classes": {c: cls[c] for c in CLASSES},
            "p": D / J if J else None, "L": D / N if N else None, "U": (D + X) / N if N else None,
            "attributable_N": len(att), "attributable_J": len(attJ),
            "p_attributable": (sum(i["class"] == "動き主導" for i in attJ) / len(attJ)) if attJ else None,
            "p_stay": stayD / stayJ if stayJ else None,
            "sam_b_reassign": sum(1 for i in items if i.get("b_reassign"))}


def marks(items):
    sel = [i for i in items if i["class"] in ("動き主導", "中立からb")]
    out = {}
    for c in ("動き主導", "中立からb"):
        s = [i for i in sel if i["class"] == c]
        out[c] = {
            "n": len(s),
            "pre_pending": sum(1 for i in s if i.get("pre_pending_at_f")),
            "scored3": sum(1 for i in s if i.get("scored3_at_f")),
            "lead_pos": sum(1 for i in s if i["lead"] is True),
            "lead_neg": sum(1 for i in s if i["lead"] is False),
            "lead_insufficient": sum(1 for i in s if i["lead"] == "情報不足"),
            "b_intake_pre_any": sum(1 for i in s if i["intake_pre"]["b_intake"] > 0),
            "b_intake_post_any": sum(1 for i in s if i["intake_post"]["b_intake"] > 0),
            "qr_lead_any": sum(1 for i in s if i["qr_lead"]),
            "qr_changed": sum(1 for i in s if i["qr_changed"]),
            "qr_lag": sum(1 for i in s if i["qr_lag"]),
            "qr_det_only": sum(1 for i in s if any(e["kind"] == "検出との差" for e in i["qr_lead"])),
            "coi_lead": sum(1 for i in s if i["coi_lead"]),
            "qr_same_frame": sum(1 for i in s if i["qr_same_frame"]),
            "coi_same_frame": sum(1 for i in s if i["coi_same_frame"]),
            "cache_rebuild": sum(1 for i in s if i["cache_rebuild_frames"]),
        }
    return out


def decide(sM, sK, mM):
    """spec の判断表"""
    pM, pK = sM["p"], sK["p"]
    if sM["U"] is not None and sM["U"] < 0.30:
        return "U_M < 0.30：動き予測の選び直しは乗り移りの主な始まり方には見えない → 候補の選び直しと記憶の選び方の寄与を分ける実験"
    if sM["J"] == 0 or sK["J"] == 0 or pM is None or pK is None:
        return "上のどれにも当たらない（J が 0）→ 保留"
    common = (pM >= 0.5 and pM - pK >= 0.20 and sM["L"] > sK["U"]
              and (sM["p_stay"] or 0) > (sK["p_stay"] or 0))
    if not common:
        return "上のどれにも当たらない（共通の条件を満たさない）→ 保留（ユーザー判断）"
    m = mM["動き主導"]
    denom = m["n"] - m["lead_insufficient"]
    if m["lead_insufficient"] > m["n"] / 2:
        return "共通の条件を満たすが、付帯の印の情報不足が半数を超える → 保留"
    lead_half = m["lead_pos"] >= denom / 2
    lag_half = m["qr_lag"] >= denom / 2
    if lead_half and not lag_half:
        return "B1（予測が先に b へ寄る）"
    if lag_half and not lead_half:
        return "B2（Q-R の後に予測が追いつかない）"
    if lead_half and lag_half:
        return "B1・B2 とも候補"
    return "C（重みが候補の順位を覆している）"


def run_all(a, tau, lead_win, drop_longest=False):
    hops = json.load(open(a.hops))
    res = {}
    for seq in MAIN + CTRL:
        gt_raw = load_mot(os.path.join(a.data_root, seq, "gt", "gt.txt"), True)
        gt = {f: {g: b for g, b in L} for f, L in gt_raw.items()}
        for run, tdir, mdir, motion in (("K", a.trace_K, a.mot_K, "kf"), ("M", a.trace_M, a.mot_M, "mamba_stateful")):
            meta, normal, qr, coi = load_trace(os.path.join(tdir, f"{seq}.jsonl"))
            conv = Conv(meta["W"], meta["H"], meta["image_size"])
            tr_mot = load_mot(os.path.join(mdir, f"{seq}.txt"), False)
            _, cm, _ = run_hops(gt_raw, tr_mot)
            p2g = defaultdict(list)
            for g, d in cm.items():
                for f, p in d.items():
                    p2g[p].append((f, g))
            for p in p2g:
                p2g[p].sort()
            for h in hops[seq][run]:
                if h["stay"] < 20 or h["other"]:
                    continue
                r = analyze_hop(h, seq, run, motion, (normal, qr, coi), gt, conv, p2g[h["p"]], tau, lead_win)
                res.setdefault(run, []).append(r)
            res.setdefault("_freq", {})[(seq, run)] = base_freq((normal, qr, coi))
    if drop_longest:
        for run in ("K", "M"):
            main = [i for i in res[run] if i["seq"] in MAIN]
            if main:
                longest = max(main, key=lambda i: i["stay"])
                res[run] = [i for i in res[run] if i is not longest]
    return res


def report(res, title):
    lines = [f"\n### {title}"]
    S = {}
    for grp, seqs in (("主の集計（0014・0063・0004）", MAIN), ("対照（0073）", CTRL)):
        lines.append(f"\n#### {grp}")
        lines.append("| run | N | J | D | X | " + " | ".join(CLASSES) + " | p | L | U | 帰属できる N / J | p（帰属できる例） | p（stay 重み） |")
        lines.append("|---|" + "---|" * (len(CLASSES) + 10))
        for run in ("K", "M"):
            items = [i for i in res[run] if i["seq"] in seqs]
            s = summarize(items, run)
            S[(grp, run)] = (s, marks(items))
            f = lambda v: "—" if v is None else f"{v:.2f}"  # noqa: E731
            lines.append(f"| {run} | {s['N']} | {s['J']} | {s['D']} | {s['X']} | " +
                         " | ".join(str(s["classes"][c]) for c in CLASSES) +
                         f" | {f(s['p'])} | {f(s['L'])} | {f(s['U'])} | {s['attributable_N']} / {s['attributable_J']} | "
                         f"{f(s['p_attributable'])} | {f(s['p_stay'])} |")
    return lines, S


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hops", required=True)
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--trace-K", required=True)
    ap.add_argument("--trace-M", required=True)
    ap.add_argument("--mot-K", required=True)
    ap.add_argument("--mot-M", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    out_lines = []
    allres = {}
    base = run_all(a, 0.3, (5, 3, 3))
    allres["base"] = base
    lines, S = report(base, "本判定（τ = 0.3、予測の先行の窓 f−5〜f−1）")
    out_lines += lines
    sM, mM = S[("主の集計（0014・0063・0004）", "M")]
    sK, mK = S[("主の集計（0014・0063・0004）", "K")]
    stop = any(s["X"] > s["N"] / 2 for s in (sM, sK))
    out_lines.append(f"\n判定不能と a 不可視の合計が N の半数を超える run: {'あり（止まる条件）' if stop else 'なし'}")
    out_lines.append("\n#### 付帯の印（主の集計）")
    for run, m in (("K", mK), ("M", mM)):
        for c, v in m.items():
            out_lines.append(f"- {run} {c}: {v}")
    dec = decide(sM, sK, mM)
    out_lines.append(f"\n**判断表**: {dec}")
    # 系列ごと
    out_lines.append("\n#### 系列ごとの内訳")
    out_lines.append("| 系列 | run | N | " + " | ".join(CLASSES) + " |")
    out_lines.append("|---|---|---|" + "---|" * len(CLASSES))
    for seq in MAIN + CTRL:
        for run in ("K", "M"):
            items = [i for i in base[run] if i["seq"] == seq]
            c = Counter(i["class"] for i in items)
            out_lines.append(f"| {seq} | {run} | {len(items)} | " + " | ".join(str(c[x]) for x in CLASSES) + " |")
    # 頻度の目安
    out_lines.append("\n#### 直前 5 フレームに Q-R・CoI がある通常の行の割合（トラック全体）")
    for (seq, run), d in base["_freq"].items():
        k = sum(v[0] for v in d.values())
        n = sum(v[1] for v in d.values())
        out_lines.append(f"- {seq} {run}: {k}/{n} = {k / max(n, 1):.3f}")
    # 感度
    sens = {}
    for label, kw in (("τ = 0.2", dict(tau=0.2, lead_win=(5, 3, 3))),
                      ("τ = 0.5", dict(tau=0.5, lead_win=(5, 3, 3))),
                      ("予測の先行の窓 f−10〜f−1（有効 5 以上・過半数）", dict(tau=0.3, lead_win=(10, 5, None))),
                      ("各 run の主の集計から stay 最長の1件を除く", dict(tau=0.3, lead_win=(5, 3, 3), drop_longest=True))):
        r = run_all(a, **kw)
        allres[label] = r
        lines, S2 = report(r, f"感度（参考）：{label}")
        out_lines += lines
        sM2, mM2 = S2[("主の集計（0014・0063・0004）", "M")]
        sK2, _ = S2[("主の集計（0014・0063・0004）", "K")]
        m = mM2["動き主導"]
        out_lines.append(f"- M 動き主導の印: 先行 {m['lead_pos']}／否 {m['lead_neg']}／情報不足 {m['lead_insufficient']}、"
                         f"Q-R の後に追いつかない {m['qr_lag']}")
        out_lines.append(f"- 判断表に当てはめると（参考）: {decide(sM2, sK2, mM2)}")
        sens[label] = decide(sM2, sK2, mM2)
    os.makedirs(a.out_dir, exist_ok=True)
    allres_out = {k: {r: v for r, v in d.items() if r != "_freq"} for k, d in allres.items()}
    json.dump({"items": allres_out, "decision": dec, "sensitivity_decisions": sens},
              open(os.path.join(a.out_dir, "classify_hops.json"), "w"), indent=1, ensure_ascii=False, default=str)
    txt = "\n".join(out_lines)
    open(os.path.join(a.out_dir, "classify_hops.txt"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
