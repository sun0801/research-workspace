"""Aggregate T1 / T3 (t1.py rows) with agg.py: k selection on S1, gates (b)-(e) on S2. Writes data/t1_summary.md.

  python t1_summary.py   (from this folder; needs data/t1_S1/rows.jsonl and data/t1_S2/rows.jsonl)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agg  # noqa: E402
from t1 import KS, METHODS  # noqa: E402

LAYERS = ("L0", "L1", "L2", "L3")
KEYS = ("epe", "edge_gt1", "fold", "iou_all", "iou_valid", "iou_disagree", "dup", "sim_gap")


def load(split):
    return [json.loads(x) for x in (HERE / f"data/t1_{split}/rows.jsonl").read_text().splitlines()]


def v(m, key):
    return lambda r: r[m][key]


def counts(rows):
    vids = {r["video"] for r in rows}
    objs = {(r["video"], r["object"]) for r in rows}
    lay = [sum(r["layer"] == i for r in rows) for i in range(4)]
    typ = [sum(r["types"][i] for r in rows) for i in range(5)]
    return (f"{len(rows)} 行・{len(objs)} 物体・{len(vids)} 動画。層別の行数 L0〜L3：{lay}。"
            f"物体のマスの運動の種類（不明・平行移動・アフィン・残り・未分類）：{typ}")


def method_table(rows, methods, title):
    lines = [f"#### {title}", "", "| 方式 | " + " | ".join(KEYS) + " |", "|---|" + "---|" * len(KEYS)]
    for m in methods:
        lines.append(f"| {m} | " + " | ".join(agg.fmt(agg.summary(rows, v(m, k))) for k in KEYS) + " |")
    return lines + [""]


def layer_table(rows, methods, key, title):
    lines = [f"#### {title}", "", "| 方式 | 全層 | " + " | ".join(LAYERS) + " |", "|---|---|" + "---|" * 4]
    for m in methods:
        cells = [agg.fmt(agg.summary(rows, v(m, key)))]
        cells += [agg.fmt(agg.summary([r for r in rows if r["layer"] == i], v(m, key))) for i in range(4)]
        lines.append(f"| {m} | " + " | ".join(cells) + " |")
    return lines + [""]


def strat_table(rows, methods):
    keys = ("epe_bnd", "epe_int", "epe_trans", "epe_affine", "epe_rest", "epe_unknown")
    lines = ["#### RAFT との差：境界・運動の種類別（マス）", "",
             "| 方式 | 境界から1マス以内 | 内側 | 平行移動 | アフィン | 残り | 分からない |", "|---|" + "---|" * 6]
    for m in methods:
        lines.append(f"| {m} | " + " | ".join(agg.fmt(agg.summary(rows, v(m, k))) for k in keys) + " |")
    return lines + [""]


def rank_table(rows):
    lines = ["#### T3：RAFT の移動先の順位（225 候補中、物体のマス）", "",
             "| k | 平均順位 | 1位の割合 | 5位以内 | L0 1位 | L1 1位 | L2 1位 | L3 1位 |", "|---|" + "---|" * 7]
    for k in KS:
        def g(key, k=k):
            return lambda r: None if r[f"rank{k}"] is None else r[f"rank{k}"][key]
        cells = [agg.fmt(agg.summary(rows, g("mean")), nd=1), agg.fmt(agg.summary(rows, g("top1"))),
                 agg.fmt(agg.summary(rows, g("top5")))]
        cells += [agg.fmt(agg.summary([r for r in rows if r["layer"] == i], g("top1"))) for i in range(4)]
        lines.append(f"| {k}{'（1マスの類似度）' if k == 1 else ''} | " + " | ".join(cells) + " |")
    return lines + [""]


def select_k(rows):
    bil = [f"base{k}_bilinear" for k in KS]
    means = {m: agg.summary(rows, v(m, "epe"))[0] for m in bil}
    kmin = min(bil, key=means.get)
    lines = ["#### 選択（S1）：基準案（双線形補間）の RAFT との差（全層）と、k_min との対の差", "",
             "| k | RAFT との差 | k − k_min | 0 をまたぐ |", "|---|---|---|---|"]
    chosen = None
    for k, m in zip(KS, bil):
        d = agg.paired(rows, v(m, "epe"), v(kmin, "epe"))
        cross = m == kmin or (d[1] <= 0 <= d[2])
        if cross and chosen is None:
            chosen = k
        lines.append(f"| {k} | {agg.fmt(agg.summary(rows, v(m, 'epe')))} | "
                     f"{'—（k_min）' if m == kmin else agg.fmt(d, sign=True)} | {'yes' if cross else 'no'} |")
    lines += ["", f"k_min = {kmin.split('_')[0][4:]}。選んだ k = **{chosen}**（k_min との差の区間が 0 をまたぐ k のうち最小）。", ""]
    lines += ["整数マス（参考）：" + "、".join(f"k={k} {agg.fmt(agg.summary(rows, v(f'base{k}_nearest', 'epe')))}" for k in KS), ""]
    return chosen, lines


def gates(rows, k):
    b = f"base{k}_bilinear"
    out, lines = {}, [f"#### 関門（S2、k={k}・双線形補間）", "", "| 関門 | 比較 | 対の差 [95% 区間] | 条件 | 判定 |", "|---|---|---|---|---|"]

    def add(gate, label, d, ok, cond):
        out.setdefault(gate, []).append(ok)
        lines.append(f"| {gate} | {label} | {agg.fmt(d, sign=True)} | {cond} | {'○' if ok else '×'} |")

    for i in range(4):
        sub = [r for r in rows if r["layer"] == i]
        for ref in ("softmax", "identity"):
            d = agg.paired(sub, v(b, "epe"), v(ref, "epe"))
            add("(b)", f"RAFT との差 L{i}：基準案 − {ref}", d, d[2] < 0, "上限 < 0")
    for key in ("edge_gt1", "fold"):
        d = agg.paired(rows, v(b, key), v("softmax", key))
        add("(c)", f"{key}：基準案 − softmax", d, d[2] < 0, "上限 < 0")
    d = agg.paired(rows, v(b, "iou_valid"), v("identity", "iou_valid"))
    add("(d)", "IoU（一致するマス）：基準案 − identity", d, d[1] > 0, "下限 > 0")
    d = agg.paired(rows, v(b, "iou_all"), v("softmax", "iou_all"))
    add("(e)", "IoU（全マス）：基準案 − softmax", d, d[1] > -0.05, "下限 > −0.05")
    lines += ["", "| 関門 | 判定 |", "|---|---|"] + [f"| {g} | {'通過' if all(x) else '不通過'} |" for g, x in out.items()]
    return out, lines + [""]


def all_k_gate_values(rows):
    lines = ["#### 関門の値（S2、全 k・双線形補間。参考）", "",
             "| k | (b) 最悪層の上限（vs softmax / identity） | (c) 辺 − softmax | (c) 折り返し − softmax | (d) IoU一致 − identity | (e) IoU全 − softmax |",
             "|---|---|---|---|---|---|"]
    for k in KS:
        b = f"base{k}_bilinear"
        worst = []
        for ref in ("softmax", "identity"):
            worst.append(max(agg.paired([r for r in rows if r["layer"] == i], v(b, "epe"), v(ref, "epe"))[2] for i in range(4)))
        c1 = agg.paired(rows, v(b, "edge_gt1"), v("softmax", "edge_gt1"))
        c2 = agg.paired(rows, v(b, "fold"), v("softmax", "fold"))
        dd = agg.paired(rows, v(b, "iou_valid"), v("identity", "iou_valid"))
        ee = agg.paired(rows, v(b, "iou_all"), v("softmax", "iou_all"))
        lines.append(f"| {k} | {worst[0]:+.3f} / {worst[1]:+.3f} | {agg.fmt(c1, True)} | {agg.fmt(c2, True)} | "
                     f"{agg.fmt(dd, True)} | {agg.fmt(ee, True)} |")
    return lines + [""]


def main():
    s1, s2 = load("S1"), load("S2")
    main_m = ["identity", "softmax", "argmax", "raft", "dis"]
    lines = ["# T1・T3 の集計（段階0-方式）", "",
             "集計：行（物体×組）→ 物体の平均 → 動画の平均 → 動画の平均。[ ] は動画単位の bootstrap 95% 区間（10,000回、seed 123）。"
             "対の差は行ごとの差を同じ規則で集計。", "",
             f"- S1：{counts(s1)}", f"- S2：{counts(s2)}", ""]
    chosen, sel = select_k(s1)
    lines += ["## S1（設定の選択）", ""] + sel
    lines += method_table(s1, main_m + [f"base{k}_bilinear" for k in KS] + [f"base{k}_nearest" for k in KS], "S1：全指標（全層）")
    lines += layer_table(s1, main_m + [f"base{k}_bilinear" for k in KS], "epe", "S1：RAFT との差（層別、マス）")
    out, gl = gates(s2, chosen)
    lines += ["## S2（関門）", ""] + gl + all_k_gate_values(s2)
    sel_m = ["identity", "softmax", f"base{chosen}_bilinear", f"base{chosen}_nearest", "raft", "dis"]
    lines += method_table(s2, main_m + [f"base{k}_bilinear" for k in KS], "S2：全指標（全層）")
    lines += layer_table(s2, main_m + [f"base{k}_bilinear" for k in KS], "epe", "S2：RAFT との差（層別、マス）")
    lines += layer_table(s2, sel_m, "iou_all", "S2：運んだマスクの IoU（全マス、層別）")
    lines += layer_table(s2, sel_m, "iou_valid", "S2：運んだマスクの IoU（一致するマスだけ、層別）")
    lines += strat_table(s2, sel_m)
    lines += ["## T3", "", "S1："] + rank_table(s1) + ["S2："] + rank_table(s2)
    (HERE / "data/t1_tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(json.dumps({"chosen_k": chosen, "gates": {g: all(x) for g, x in out.items()}}))


if __name__ == "__main__":
    main()
