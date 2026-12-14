"""V2 / V3 checks on dancetrack0043 beyond check_job.py (spec 2026-12-11-method1-plus-method2-small-eval-spec.md, 1.).

V2: P-M1 / P-M12 candidate CSV: on rows after >= 5 accepted observations since the last reset (and not a reset row),
used_true_state_carry is true, kf_candidate_ious / weighted_scores are non-empty and selected_idx == argmax(weighted);
adapter updates per ID of the method-2 rows equal the earlier S-Ab 0043 run; observation: is P-M12 different from
both P-M1 and P-M2?
V3: zero-alpha P-M12 / P-KFM2 / P-M2 MOT .txt byte-identical to P-M1 / P-KF / P-SAM2; if not, the first (frame, id)
that differs.
Usage: python v2_v3_check.py [v3]
"""
import csv
import filecmp
import json
import sys

R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
OLD = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_small_20261210_fill/SAb_fill/sam2_small/dancetrack0043_run.json"
S = "dancetrack0043"
DIR = {"P-SAM2": "sam2", "P-KF": "samurai", "P-M1": "samurai_mamba_stateful", "P-M2": "sam2", "P-KFM2": "samurai",
       "P-M12": "samurai_mamba_stateful"}


def p(row, ext, v3=False):
    return f"{R}/{'v3/' if v3 else ''}{row}/{DIR[row]}_small/{S}{ext}"


def warmup_check(row):
    rows = list(csv.DictReader(open(p(row, "_candidate_debug.csv"))))
    by = {}
    for r in rows:
        by.setdefault(int(r["obj_id"]), []).append(r)
    n_checked, bad = 0, []
    for oid, rs in by.items():
        rs.sort(key=lambda r: int(r["frame"]))
        acc = 0
        for r in rs:
            ws = json.loads(r["weighted_scores"] or "[]")
            reset = r["kf_pred_bbox"] in ("", "null", "None")
            if reset:
                acc = 1
                continue
            if acc >= 5:
                n_checked += 1
                ok = (r["used_true_state_carry"] == "True" and json.loads(r["kf_candidate_ious"] or "[]") and ws
                      and int(r["selected_idx"]) == max(range(len(ws)), key=lambda i: ws[i]))
                if not ok:
                    bad.append((int(r["frame"]), oid))
            if int(r["stable"]) > 0:
                acc += 1
    return {"rows": len(rows), "checked_after_warmup": n_checked, "failures": len(bad), "first_failures": bad[:5]}


def first_diff(a, b):
    ra = {tuple(l.split(",")[:2]): l for l in open(a).read().splitlines()}
    rb = {tuple(l.split(",")[:2]): l for l in open(b).read().splitlines()}
    keys = sorted(set(ra) | set(rb), key=lambda k: (int(k[0]), int(k[1])))
    diff = [k for k in keys if ra.get(k) != rb.get(k)]
    return {"rows_a": len(ra), "rows_b": len(rb), "n_diff": len(diff), "first": diff[:3]}


out = {}
if "v3" not in sys.argv[1:]:
    for row in ("P-M1", "P-M12"):
        out[f"warmup_{row}"] = warmup_check(row)
    old = {int(k): v for k, v in json.load(open(OLD))["adapter_updates_per_obj"].items()}
    for row in ("P-M2", "P-KFM2", "P-M12"):
        new = {int(k): v for k, v in json.load(open(p(row, "_run.json")))["adapter_updates_per_obj"].items()}
        out[f"updates_{row}_equal_S-Ab"] = new == old
    out["observe_P-M12_vs_P-M1_identical"] = filecmp.cmp(p("P-M12", ".txt"), p("P-M1", ".txt"), shallow=False)
    out["observe_P-M12_vs_P-M2_identical"] = filecmp.cmp(p("P-M12", ".txt"), p("P-M2", ".txt"), shallow=False)
else:
    for z, ref in (("P-M12", "P-M1"), ("P-KFM2", "P-KF"), ("P-M2", "P-SAM2")):
        same = filecmp.cmp(p(z, ".txt", v3=True), p(ref, ".txt"), shallow=False)
        out[f"v3_{z}_alpha0_vs_{ref}_bytes_identical"] = same
        if not same:
            out[f"v3_{z}_first_diff"] = first_diff(p(z, ".txt", v3=True), p(ref, ".txt"))
print(json.dumps(out, indent=1))
