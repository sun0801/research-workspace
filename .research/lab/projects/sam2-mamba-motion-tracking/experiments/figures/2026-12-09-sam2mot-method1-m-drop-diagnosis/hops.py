#!/usr/bin/env python3
"""出力トラックの「乗り移り」（同じ出力 ID が GT a から GT b に移る）を K・M で並べる（読み取りだけ）。

毎フレームの対応は CLEAR 型（per_gt.clear_match、IoU≥0.5、直前と同じ組を優先）。
出力 ID p が GT a に最後にマッチしたフレーム f_prev の後、初めて GT b（≠a）にマッチしたフレーム f を乗り移りとする。
各乗り移りについて、既存の出力と GT だけから見られる状況を出す:
  age       : f での p の年齢（p の最初の出力フレームからのフレーム数）
  gap       : f − f_prev（間に未マッチのフレームがあったか）
  stay      : 乗り移った後、p が b にマッチし続けたフレーム数（次の乗り移りか p の終わりまで）
  gt_iou    : f−10〜f の GT a と GT b の box の IoU の最大（交差・遮蔽の目安）
  speed_a   : f−5〜f の GT a の中心の移動量の平均（px/フレーム）を GT a の box の高さで割った値
  jump      : p の box の f−1 → f の IoU（同じ p の連続した2フレーム。低いほど急な飛び）
  other     : もう一方の run（K なら M）で、f±15 フレームに a→b か b→a の乗り移りがあるか
  diverge   : その乗り移りより前で、両方の run の「GT a にマッチした出力 box」どうしの IoU が 0.9 未満になった最初のフレーム
              （片方だけ a にマッチしていたフレームも分かれたとみなす。f−200 まで遡る）
"""
import argparse
import json
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from per_gt import load_mot, clear_match, iou_matrix  # noqa: E402


def box_iou(a, b):
    return float(iou_matrix([a], [b])[0, 0])


def run_hops(gt, tr):
    frames = sorted(set(gt) | set(tr))
    cm = clear_match(gt, tr, frames)
    p2g = defaultdict(dict)
    for g, d in cm.items():
        for f, p in d.items():
            p2g[p][f] = g
    tbox = {(f, p): b for f in tr for p, b in tr[f]}
    gbox = {(f, g): b for f in gt for g, b in gt[f]}
    p_first = {}
    p_last = {}
    for f in sorted(tr):
        for p, _ in tr[f]:
            p_first.setdefault(p, f)
            p_last[p] = f
    hops = []
    for p, d in p2g.items():
        seq = sorted(d.items())
        for k, ((fp, a), (f, b)) in enumerate(zip(seq, seq[1:])):
            if a == b:
                continue
            stay = 0
            for f2, g2 in seq[k + 1:]:
                if g2 != b:
                    break
                stay += 1
            gi = [box_iou(gbox[(x, a)], gbox[(x, b)]) for x in range(f - 10, f + 1)
                  if (x, a) in gbox and (x, b) in gbox]
            cs = [(gbox[(x, a)][0] + gbox[(x, a)][2] / 2, gbox[(x, a)][1] + gbox[(x, a)][3] / 2, gbox[(x, a)][3])
                  for x in range(f - 5, f + 1) if (x, a) in gbox]
            sp = (np.mean([np.hypot(c2[0] - c1[0], c2[1] - c1[1]) / c2[2] for c1, c2 in zip(cs, cs[1:])])
                  if len(cs) > 1 else float("nan"))
            jump = box_iou(tbox[(f - 1, p)], tbox[(f, p)]) if (f - 1, p) in tbox and (f, p) in tbox else float("nan")
            hops.append({"p": p, "a": a, "b": b, "f_prev": fp, "f": f, "gap": f - fp, "age": f - p_first[p],
                         "stay": stay, "gt_iou": max(gi) if gi else 0.0, "speed_a": float(sp), "jump": jump,
                         "p_first": p_first[p], "p_last": p_last[p]})
    return hops, cm, tbox


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--K", required=True)
    ap.add_argument("--M", required=True)
    ap.add_argument("--sequences", required=True)
    ap.add_argument("--min-stay", type=int, default=20)
    ap.add_argument("--out-json", required=True)
    a = ap.parse_args()
    out = {}
    for s in a.sequences.split(","):
        gt = load_mot(os.path.join(a.data_root, s, "gt", "gt.txt"), True)
        res = {}
        for name, d in (("K", a.K), ("M", a.M)):
            tr = load_mot(os.path.join(d, f"{s}.txt"), False)
            res[name] = run_hops(gt, tr)
        for name, other in (("K", "M"), ("M", "K")):
            oh = res[other][0]
            for h in res[name][0]:
                h["other"] = any(abs(o["f"] - h["f"]) <= 15 and {o["a"], o["b"]} == {h["a"], h["b"]} for o in oh)
                # 分かれ目: GT a にマッチした出力 box を両 run で比べる
                cmA, tbA = res[name][1], res[name][2]
                cmB, tbB = res[other][1], res[other][2]
                div = None
                for x in range(max(1, h["f"] - 200), h["f"] + 1):
                    pa, pb = cmA[h["a"]].get(x), cmB[h["a"]].get(x)
                    if pa is None and pb is None:
                        continue
                    if pa is None or pb is None or box_iou(tbA[(x, pa)], tbB[(x, pb)]) < 0.9:
                        div = x
                        break
                h["diverge"] = div
        out[s] = {n: res[n][0] for n in res}
        for name in ("K", "M"):
            hs = [h for h in out[s][name] if h["stay"] >= a.min_stay]
            print(f"\n## {s} {name}: 乗り移り {len(out[s][name])} 件（そのうち stay≥{a.min_stay}: {len(hs)} 件、"
                  f"もう一方の run に対応なし: {sum(not h['other'] for h in hs)} 件）")
            print("| p | a→b | f | gap | age | stay | gt_iou | speed_a | jump | other | diverge |")
            print("|---|---|---|---|---|---|---|---|---|---|---|")
            for h in sorted(hs, key=lambda h: h["f"]):
                print(f"| {h['p']} | {h['a']}→{h['b']} | {h['f']} | {h['gap']} | {h['age']} | {h['stay']} | "
                      f"{h['gt_iou']:.2f} | {h['speed_a']:.3f} | {h['jump']:.2f} | {'有' if h['other'] else '無'} | {h['diverge']} |")
    json.dump(out, open(a.out_json, "w"), indent=1)


if __name__ == "__main__":
    main()
