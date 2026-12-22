"""案0c：今の選択の式で，正解の候補を選べるか（動き予測が完璧だったら選べたか）を数える。

読み取りだけ。推論はやり直さない。12/11 の small・閾値0・後処理ありの candidate_debug.csv を使う。

選択の式（sam2_base.py の mamba_stateful の分岐）:
    score_i = w * IoU(予測 box, 候補 i の box) + (1 - w) * 予測 IoU_i,  選ぶのは argmax
w は CSV の weighted_scores から逆算して確かめる。

oracle（1フレームだけの反実仮想．その後の追跡の変化は扱わない）:
- 予測＝GT: 予測 box を GT の box に置き換えたら，正解の候補を選べたか
- 予測＝正解候補: 予測 box を正解の候補 j の box に置き換えたら j を選べたか．
  1 − IoU は三角不等式を満たすので，j の点数を他より上げる予測 box としてはこれが最善（どの予測 box でも勝てないなら，これでも勝てない）
"""
import json
import os.path as osp
import sys
from collections import defaultdict

import numpy as np

HERE = osp.dirname(osp.abspath(__file__))
sys.path.insert(0, osp.join(HERE, "..", "2026-12-08-candidate-gt-coverage"))
import analyze  # noqa: E402  iou, load_gt, load_rows, ROOT を使う

ROOT = analyze.ROOT
B = "results/m1m2_small_20261211"
RUNS = {
    "手法1（P-M1）": f"{B}/P-M1/samurai_mamba_stateful_small",
    "手法1＋手法2（P-M12）": f"{B}/P-M12/samurai_mamba_stateful_small",
}
TAU = 0.5
WS = [0.0, 0.15, 0.25, 0.4, 0.5, 0.75, 1.0]
iou = analyze.iou


def pick(cands, sam, pred, w):
    s = [w * iou(pred, c) + (1 - w) * p for c, p in zip(cands, sam)]
    return int(np.argmax(s))


def load(run_dir, seqs):
    recs, w_est, rep_ok, rep_n, kf_err = [], [], 0, 0, []
    for seq in seqs:
        gt = analyze.load_gt(seq)
        rows, _ = analyze.load_rows(osp.join(ROOT, run_dir, f"{seq}_candidate_debug.csv"))
        for (fr, oid), r in rows.items():
            cands = json.loads(r["sam_candidate_bboxes"])
            ws = json.loads(r["weighted_scores"]) if r["weighted_scores"] else []
            if len(cands) != 3 or len(ws) != 3:
                continue  # 選択の式を使ったフレームだけ
            sam = json.loads(r["sam_candidate_ious"])
            kf = json.loads(r["kf_candidate_ious"])
            pred = json.loads(r["kf_pred_bbox"])
            sel = int(r["selected_idx"])
            # w の逆算と，CSV の値から選択を再現できるか
            for k in range(3):
                if abs(kf[k] - sam[k]) > 0.05:
                    w_est.append((ws[k] - sam[k]) / (kf[k] - sam[k]))
            rep_n += 1
            rep_ok += int(int(np.argmax(ws)) == sel)
            kf_err.extend(abs(iou(pred, c) - k) for c, k in zip(cands, kf) if k == k)  # nan（ごく少数）は除く
            g = gt.get(fr, {}).get(oid)
            if g is None:
                continue
            c_iou = [iou(c, g) for c in cands]
            recs.append(dict(seq=seq, frame=fr, oid=oid, cands=cands, sam=sam, pred=pred, g=g,
                             c_iou=c_iou, sel=sel, pred_iou=iou(pred, g)))
    return recs, w_est, rep_ok, rep_n, kf_err


def ok(r, idx):
    return r["c_iou"][idx] >= TAU


def winnable(r, w):
    """正解の候補 j（IoU≥TAU）のどれかを，予測 box＝候補 j の box にすれば選べるか。"""
    for j in range(3):
        if ok(r, j) and pick(r["cands"], r["sam"], r["cands"][j], w) == j:
            return True
    return False


def main():
    seqs = [s.strip() for s in open(osp.join(ROOT, "data/DanceTrack/testing_set.txt")) if s.strip()]
    out = ["# 案0c：今の選択の式で正解の候補を選べるか（DanceTrack val 25 系列，SAM2.1 small，12/11 の run）", "",
           f"- 正解：GT の box と IoU≥{TAU} の候補．選択の式を使った3候補のフレームで，GT があるものだけを数える",
           "- oracle は1フレームだけの反実仮想で，選択を変えたあとの追跡の変化は入らない", ""]
    P = lambda a, n: f"{100.0 * a / n:.1f}%" if n else "n/a"
    for name, run in RUNS.items():
        recs, w_est, rep_ok, rep_n, kf_err = load(run, seqs)
        w = float(np.median(w_est))
        out.append(f"## {name}")
        out.append(f"- w の逆算：中央値 {w:.4f}（{len(w_est)} 点，5〜95% {np.percentile(w_est, 5):.4f}〜{np.percentile(w_est, 95):.4f}）")
        out.append(f"- CSV の weighted_scores の argmax ＝ selected_idx：{rep_ok}/{rep_n}（{P(rep_ok, rep_n)}）")
        out.append(f"- CSV の box から計算した IoU と kf_candidate_ious の差：平均 {np.mean(kf_err):.2e}，最大 {np.max(kf_err):.2e}（nan を除く）")
        re_ok = sum(pick(r["cands"], r["sam"], r["pred"], w) == r["sel"] for r in recs)
        out.append(f"- CSV の box と w から選択を再計算して selected_idx と一致：{re_ok}/{len(recs)}（{P(re_ok, len(recs))}）")
        mis = [r for r in recs if pick(r["cands"], r["sam"], r["pred"], w) != r["sel"]]
        mis_diff = sum(ok(r, pick(r["cands"], r["sam"], r["pred"], w)) != ok(r, r["sel"]) for r in mis)
        out.append(f"    - 一致しない {len(mis)} のうち，正解かどうかまで変わるもの：{mis_diff}"
                   "（P-M12 で確かめると，一致しないものの 99.6% は2候補の点数の差が 0.005 未満．推論は低い精度で計算しているので，ほぼ同点の割り方が変わったと考えられる）")

        A = [r for r in recs if ok(r, r["sel"])]
        Bm = [r for r in recs if not ok(r, r["sel"]) and max(r["c_iou"]) >= TAU]
        C = [r for r in recs if max(r["c_iou"]) < TAU]
        out.append(f"\n### フレーム全体（{len(recs)}）")
        out.append(f"- A 正解を選んだ {len(A)}（{P(len(A), len(recs))}） / B 選び損ね {len(Bm)}（{P(len(Bm), len(recs))}） / C 候補に正解なし {len(C)}（{P(len(C), len(recs))}）")

        # 崩れた瞬間
        by = defaultdict(dict)
        for r in recs:
            by[(r["seq"], r["oid"])][r["frame"]] = r
        ev = []
        for fm in by.values():
            for fr, r in fm.items():
                p = fm.get(fr - 1)
                if p is not None and ok(p, p["sel"]) and not ok(r, r["sel"]) and max(r["c_iou"]) >= TAU:
                    ev.append(r)

        for label, S in (("選び損ねた全フレーム（B）", Bm), ("崩れた瞬間の選び損ね（直前は正解）", ev)):
            n = len(S)
            hit = [r for r in S if r["pred_iou"] >= TAU]
            gt_fix = sum(ok(r, pick(r["cands"], r["sam"], r["g"], w)) for r in S)
            win = sum(winnable(r, w) for r in S)
            hit_win = sum(winnable(r, w) for r in hit)
            out.append(f"\n### {label}：{n}")
            out.append(f"- 実際の予測 box が GT に当たっていた（IoU≥{TAU}）：{len(hit)}（{P(len(hit), n)}）")
            out.append(f"- 予測＝GT にすれば正解を選べる：{gt_fix}（{P(gt_fix, n)}）")
            out.append(f"- 予測をどこに置いても今の式では選べない：{n - win}（{P(n - win, n)}）")
            out.append(f"    - 予測が当たっていた {len(hit)} のうち，どこに置いても選べない：{len(hit) - hit_win}（{P(len(hit) - hit_win, len(hit))}）")
            # 選べない理由：SAM2 の予測 IoU の差
            gaps = []
            for r in S:
                if winnable(r, w):
                    continue
                j = max((k for k in range(3) if ok(r, k)), key=lambda k: r["sam"][k])
                gaps.append(r["sam"][r["sel"]] - r["sam"][j])
            if gaps:
                g = np.array(gaps)
                out.append(f"    - 選べないフレームで，選んだ候補と正解の候補の予測 IoU の差：中央値 {np.median(g):.3f}，"
                           f"25〜75% {np.percentile(g, 25):.3f}〜{np.percentile(g, 75):.3f}")

        # w を変えたとき（1フレームの反実仮想）
        out.append("\n### w を変えたときに正解を選ぶフレーム（全 {} フレーム．1フレームの反実仮想）".format(len(recs)))
        out.append("")
        out.append("| w | 実際の予測で正解 | 救う（今は外れ） | 壊す（今は正解） | 予測＝GT で正解 |")
        out.append("|---:|---:|---:|---:|---:|")
        for ww in WS:
            a = [ok(r, pick(r["cands"], r["sam"], r["pred"], ww)) for r in recs]
            now = [ok(r, r["sel"]) for r in recs]
            fix = sum(x and not y for x, y in zip(a, now))
            brk = sum(y and not x for x, y in zip(a, now))
            o = sum(ok(r, pick(r["cands"], r["sam"], r["g"], ww)) for r in recs)
            out.append(f"| {ww:.2f} | {sum(a)}（{P(sum(a), len(recs))}） | {fix} | {brk} | {o}（{P(o, len(recs))}） |")
        best = sum(max(r["c_iou"]) >= TAU for r in recs)
        out.append(f"\n- 上限（3候補に正解があるフレーム）：{best}（{P(best, len(recs))}）")
        out.append("")

    path = osp.join(HERE, "selection_oracle.md")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
