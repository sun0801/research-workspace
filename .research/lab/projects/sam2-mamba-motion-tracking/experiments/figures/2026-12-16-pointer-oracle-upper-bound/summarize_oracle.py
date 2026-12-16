"""Aggregate oracle_events.py output (2026-12-16 brief). Definitions fixed before looking at results.

- recovered: mean J over GT-visible frames among r..r+7 (inside the video) >= 0.5 (same as summarize_events.py)
- logit>0 share: over all frames r..r+7 inside the video
- other: any frame in r..r+7 whose prediction has IoU >= 0.5 with another GT object
- class from the baseline logits: persist (n_noobj15 == 15) / last_only (logit(r-1) <= 0) / tracked (logit(r-1) > 0),
  tracked split by any gap frame with other-object IoU >= 0.5
- differences vs B: event-level mean of (cond - B); 95% interval by a video-level cluster bootstrap (10,000, seed 123)
- read-out fixed by the user before the results: among events not recovered under B, share recovered under the
  condition (threshold 10%)

usage: summarize_oracle.py events.json oracle.jsonl baseline_main_fp32.jsonl out_prefix
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

events_path, oracle_path, main_path, out_prefix = sys.argv[1:5]
CONDS = ["O1", "O2", "O3"]
NAMES = {"persist": "いない判定が続いた", "last_only": "直前だけいない",
         "tracked_other": "何かを追い続けた（他の GT 物体に乗った）",
         "tracked_none": "何かを追い続けた（他の GT 物体には乗っていない）"}

ev_all = json.loads(Path(events_path).read_text())["events"]
objs = [json.loads(l) for l in open(oracle_path)]
main = {}
for l in open(main_path):
    r = json.loads(l)
    main[(r["video"], r["object_id"])] = r

md = []
# ---------- 1. replication against the baseline measurement (main_fp32.jsonl) ----------
rep = {"objects": len(objs), "compared": 0, "frames": 0, "max_logit_diff": 0.0, "max_J_diff": 0.0,
       "objects_exact": 0, "not_yet_written": []}
for o in objs:
    m = main.get((o["video"], o["object_id"]))
    if m is None:
        rep["not_yet_written"].append(f"{o['video']}/{o['object_id']}")
        continue
    s = o["stop"]
    assert m["frame_ids"][:s] == o["frame_ids"] and m["prompt_seed"] == o["prompt_seed"]
    dl = np.abs(np.array(m["logit"][:s]) - np.array(o["base"]["logit"]))
    dj = np.abs(np.array(m["J"][:s]) - np.array(o["base"]["J"]))
    rep["compared"] += 1
    rep["frames"] += s
    rep["max_logit_diff"] = max(rep["max_logit_diff"], float(dl.max()))
    rep["max_J_diff"] = max(rep["max_J_diff"], float(dj.max()))
    rep["objects_exact"] += int(dl.max() == 0 and dj.max() == 0)
md += ["### 基準の計測（main_fp32.jsonl）との一致", "",
       f"物体 {rep['objects']} 本のうち、基準の計測に行があった {rep['compared']} 本で、各物体の先頭から r+7 まで"
       f"（計 {rep['frames']} フレーム）の logit と J を比べた。logit の差の最大 {rep['max_logit_diff']:.3g}、"
       f"J の差の最大 {rep['max_J_diff']:.3g}、完全一致の物体 {rep['objects_exact']} 本。"
       f"基準の計測に行がまだなかった物体 {len(rep['not_yet_written'])} 本。", ""]


def window_metrics(rows):
    logit, J, ga, oth = (np.array(rows[k], dtype=float) for k in ["logit", "J", "gt_area", "other_max_iou"])
    vis = ga > 0
    mj = float(J[vis].mean())
    return {"J_r": float(J[0]), "meanJ": mj, "recovered": mj >= 0.5, "pos_frac": float((logit > 0).mean()),
            "other05": bool((oth >= 0.5).any()), "n_win": len(J), "n_vis": int(vis.sum())}


rows, no_pstar, checks = [], [], defaultdict(list)
for o in objs:
    b = o["base"]
    for e in o["events"]:
        r, g0 = e["r"], e["g0"]
        logit = np.array(b["logit"])
        n15 = int((logit[r - 15:r] <= 0).sum())
        gap_other = bool((np.array(b["other_max_iou"][g0:r]) >= 0.5).any())
        cls = ("persist" if n15 == 15 else "last_only" if logit[r - 1] <= 0 else
               ("tracked_other" if gap_other else "tracked_none"))
        base_info = {k: e[k] for k in ["video", "object_id", "L", "reappear_pos", "gap_start_pos", "first_visible_pos"]}
        if e["t_star"] is None:
            no_pstar.append({**base_info, "class": cls})
            continue
        x = {**base_info, "r": r, "class": cls, "n_noobj15": n15, "t_star": e["t_star"],
             "p_star_source": e["p_star_source"], "t_star_is_cond_frame": e["t_star_is_cond_frame"],
             "B": window_metrics(e["B_rows"])}
        bc = e["branches"].get("Bc")
        if bc is not None:
            checks["Bc_logit_diff"].append(float(np.abs(np.array(bc["rows"]["logit"]) - np.array(e["B_rows"]["logit"])).max()))
            checks["Bc_J_diff"].append(float(np.abs(np.array(bc["rows"]["J"]) - np.array(e["B_rows"]["J"])).max()))
        for c in CONDS:
            if c not in e["branches"]:
                continue
            br = e["branches"][c]
            x[c] = window_metrics(br["rows"])
            inf = br["info"]
            if c == "O1":
                checks["O1_slot_r1_is_pstar"].append(inf["slot_r1_is_pstar"])
                checks["O1_r1_was_no_obj_ptr"].append(inf["r1_ptr_was_no_obj_ptr"])
                checks["O1_r1_was_no_obj_ptr_consistent"].append(inf["r1_ptr_was_no_obj_ptr"] == (inf["r1_logit"] <= 0))
            if c == "O2":
                checks["O2_replaced_slots_are_pstar"].append(inf["replaced_slots_are_pstar"])
                checks["O2_logit_vs_ptr_mismatch"].append(inf["logit_vs_ptr_mismatch"])
                checks["O2_missing_slots"].append(len(inf["missing_slots"]))
                checks["O2_n_replaced"].append(inf["n_replaced"])
                x["O2_n_replaced"] = inf["n_replaced"]
            if c == "O3":
                checks["O3_last_tokens_are_pstar"].append(inf["last_tokens_are_pstar"])
                checks["O3_num_obj_ptr_tokens"].append(inf["num_obj_ptr_tokens_at_r"])
            if c in ("O1", "O2", "O3") and "Bc" in e["branches"]:
                checks["Bc_num_obj_ptr_tokens"].append(e["branches"]["Bc"]["info"]["num_obj_ptr_tokens_at_r"])
        rows.append(x)

conds = [c for c in CONDS if any(c in x for x in rows)]
nevents = sum(len(o["events"]) for o in objs)
src = defaultdict(int)
for x in rows:
    src[x["p_star_source"]] += 1
md += ["### p* の取り方", "",
       f"イベント {nevents} 件のうち p* なし {len(no_pstar)} 件（除外）。p* あり {len(rows)} 件の内訳："
       f"隠れる直前のフレーム（gap_start−1）{src['g0-1']} 件、それより前のフレーム {src['earlier']} 件"
       f"（うち p* が最初のプロンプトのフレーム {sum(x['t_star_is_cond_frame'] for x in rows)} 件）。"
       f"r から p* のフレームまでの距離（r − t*）の中央値 {np.median([x['r'] - x['t_star'] for x in rows]) if rows else float('nan'):.0f}。", ""]
if no_pstar:
    md += ["p* なしのイベント：" + "、".join(f"{x['video']}/{x['object_id']}（L={x['L']}、{NAMES[x['class']]}）" for x in no_pstar), ""]


def summ(v):
    if not v:
        return "-"
    if isinstance(v[0], bool):
        return f"{sum(v)}/{len(v)} が True"
    return f"最小 {min(v)}、最大 {max(v)}"


md += ["### 介入が効いていることの確認（r のステップで memory attention が実際に読んだ pointer トークン）", "",
       "| 確認 | 結果 |", "|---|---|"]
for k, v in checks.items():
    md.append(f"| {k} | {summ(v)} |")
md.append("")

# ---------- bootstrap ----------
def video_boot(sub, num_fn, den_fn):
    by = defaultdict(lambda: [0.0, 0.0])
    for x in sub:
        by[x["video"]][0] += num_fn(x)
        by[x["video"]][1] += den_fn(x)
    vids = sorted(by)
    num = np.array([by[v][0] for v in vids]); den = np.array([by[v][1] for v in vids])
    est = num.sum() / den.sum() if den.sum() > 0 else float("nan")
    if len(vids) == 0 or den.sum() == 0:
        return est, float("nan"), float("nan")
    rng = np.random.default_rng(123)
    idx = rng.integers(0, len(vids), size=(10000, len(vids)))
    d = den[idx].sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = num[idx].sum(1) / d
    boot = boot[d > 0]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return est, float(lo), float(hi)


def fmt(t, pct=False, sign=True):
    e, lo, hi = t
    f = (lambda v: f"{100 * v:+.1f}") if (pct and sign) else (lambda v: f"{100 * v:.1f}") if pct else \
        (lambda v: f"{v:+.3f}") if sign else (lambda v: f"{v:.3f}")
    return f"{f(e)} [{f(lo)}, {f(hi)}]"


def cond_table(sub, title):
    out = [f"### {title}", "", f"イベント {len(sub)} 件（動画 {len({x['video'] for x in sub})} 本）。"
           f"B で戻れなかった {sum(not x['B']['recovered'] for x in sub)} 件。", ""]
    if not sub:
        return out
    out += ["| 条件 | 戻れた（割合） | 平均 J（r〜r+7） | J(r) の平均 | logit>0 の割合の平均 | 他の GT 物体に乗ったフレームあり | "
            "平均 J の差（B比、95%区間） | 戻れた割合の差（pt、95%区間） | B で戻れない→戻れた | B で戻れた→戻れない |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for c in ["B"] + conds:
        s = [x for x in sub if c in x]
        k = sum(x[c]["recovered"] for x in s)
        line = (f"| {c} | {k}/{len(s)} ({100 * k / len(s):.1f}%) | {np.mean([x[c]['meanJ'] for x in s]):.3f} | "
                f"{np.mean([x[c]['J_r'] for x in s]):.3f} | {np.mean([x[c]['pos_frac'] for x in s]):.3f} | "
                f"{sum(x[c]['other05'] for x in s)} |")
        if c == "B":
            line += " - | - | - | - |"
        else:
            dj = video_boot(s, lambda x: x[c]["meanJ"] - x["B"]["meanJ"], lambda x: 1)
            dr = video_boot(s, lambda x: float(x[c]["recovered"]) - float(x["B"]["recovered"]), lambda x: 1)
            up = sum((not x["B"]["recovered"]) and x[c]["recovered"] for x in s)
            down = sum(x["B"]["recovered"] and not x[c]["recovered"] for x in s)
            line += f" {fmt(dj)} | {fmt(dr, pct=True)} | {up} | {down} |"
        out.append(line)
    return out + [""]


def readout(sub, title):
    out = [f"### {title}", "",
           "| 条件 | B で戻れなかったうち介入で戻れた（件/分母） | 割合（95%区間、動画単位 bootstrap） | 10% 以上か |",
           "|---|---|---|---|"]
    for c in conds:
        s = [x for x in sub if c in x]
        fail = [x for x in s if not x["B"]["recovered"]]
        k = sum(x[c]["recovered"] for x in fail)
        est = video_boot(s, lambda x: float((not x["B"]["recovered"]) and x[c]["recovered"]),
                         lambda x: float(not x["B"]["recovered"]))
        out.append(f"| {c} | {k}/{len(fail)} | {fmt(est, pct=True, sign=False)}% | "
                   f"{'10% 以上' if est[0] >= 0.1 else '10% 未満'} |")
    return out + [""]


md += readout(rows, "事前に決めた読み方の割合（全イベント）")
md += cond_table(rows, "条件ごと（全イベント）")


def lbin(L):
    return "16-31" if L < 32 else ("32-63" if L < 64 else ">=64")


for c in ["persist", "last_only", "tracked_other", "tracked_none"]:
    md += cond_table([x for x in rows if x["class"] == c], f"分類：{NAMES[c]}")
sub = [x for x in rows if x["class"].startswith("tracked")]
md += cond_table(sub, "分類：何かを追い続けた（計）")
for bname in ["16-31", "32-63", ">=64"]:
    md += cond_table([x for x in rows if lbin(x["L"]) == bname], f"L = {bname}")
# readout by class / L as well (counts only, same definition)
md += ["### 事前に決めた読み方の割合（分類別・L 別、参考）", "",
       "| 部分集合 | " + " | ".join(f"{c}（件/分母）" for c in conds) + " |", "|---|" + "---|" * len(conds)]
groups = [(NAMES[c], [x for x in rows if x["class"] == c]) for c in ["persist", "last_only", "tracked_other", "tracked_none"]]
groups += [(f"L = {b}", [x for x in rows if lbin(x["L"]) == b]) for b in ["16-31", "32-63", ">=64"]]
for name, s in groups:
    fail = [x for x in s if not x["B"]["recovered"]]
    cells = []
    for c in conds:
        k = sum(x[c]["recovered"] for x in fail if c in x)
        cells.append(f"{k}/{len(fail)}" + (f"（{100 * k / len(fail):.1f}%）" if fail else ""))
    md.append(f"| {name} | " + " | ".join(cells) + " |")
md.append("")
if "O2" in conds:
    nr = [x["O2_n_replaced"] for x in rows if "O2_n_replaced" in x]
    md += [f"O2 で置き換えた枠の数（イベントごと）：0 枠 {sum(v == 0 for v in nr)} 件、1〜14 枠 {sum(0 < v < 15 for v in nr)} 件、"
           f"15 枠 {sum(v == 15 for v in nr)} 件。", ""]

Path(out_prefix + ".md").write_text("\n".join(md))
Path(out_prefix + ".jsonl").write_text("\n".join(json.dumps(x) for x in rows) + ("\n" if rows else ""))
Path(out_prefix + ".replication.json").write_text(json.dumps({**rep, "checks": checks, "no_pstar": no_pstar}, indent=1))
print("\n".join(md))
