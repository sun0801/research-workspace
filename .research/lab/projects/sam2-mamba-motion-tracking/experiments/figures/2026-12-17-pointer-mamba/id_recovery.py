"""ID recovery after >= 16 frames without a GT box (pointer-mamba spec 4th ed., 9.; fixed before the results).

Events: ../2026-12-17-pointer-mamba-counts/dancetrack_events.jsonl (226 events, 21 sequences, 112 IDs): GT ID A has
no box for >= 16 frames and appears again at r. Window r..min(r+7, last frame); frames of the window where A's GT box
is missing again are left out of the judgement.

Matching, per frame: pairs with IoU < 0.5 removed first, then a one-to-one assignment of predicted to GT boxes
maximizing the IoU sum (Hungarian; unassigned boxes allowed; ties go to the smaller ID: a tie-break of 1e-9 per
rank). The evaluator initializes the tracks with the GT IDs, so the predicted ID A is A's own track.

Per event (counted separately, they can co-occur):
- recovered      : some window frame with A's GT box has the predicted A assigned to it (denominator: all events);
  also the window frames with A's GT box and, among them, the frames with the predicted A assigned;
- pred_A_on_other_gap / pred_A_on_other_win : the predicted A is assigned to another GT box during the gap
  (gap_start..r-1) / in the window;
- other_pred_on_A_win : another predicted ID is assigned to A's GT box in the window.

Usage:
  python id_recovery.py --rows ROW=RESULT_DIR ... --out OUT_JSON [--boot A-B ...]
  python id_recovery.py --selftest
RESULT_DIR holds <seq>.txt (MOT rows). Prints a table per row and, for --boot pairs, the sequence-level paired
bootstrap (10,000 draws, seed 123, the same draws as boot_ptr.py) of the rate differences (sums of numerators /
denominators re-added per draw; draws with a zero denominator are counted).
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).resolve().parent
EVENTS = HERE.parent / "2026-12-17-pointer-mamba-counts" / "dancetrack_events.jsonl"
DT_VAL = Path("/mnt/HDD10TB-2/aburatani/dataset/DanceTrack/val/val")
KEYS = ("recovered", "pred_A_on_other_gap", "pred_A_on_other_win", "other_pred_on_A_win")


def read_boxes(path):
    """frame -> {id: (x, y, w, h)} from MOT rows (frame, id, x, y, w, h, ...)."""
    out = defaultdict(dict)
    for line in open(path):
        v = line.strip().split(",")
        if len(v) < 6:
            continue
        out[int(float(v[0]))][int(float(v[1]))] = tuple(float(x) for x in v[2:6])
    return out


def iou(a, b):
    ax2, ay2, bx2, by2 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw = max(0.0, min(ax2, bx2) - max(a[0], b[0]))
    ih = max(0.0, min(ay2, by2) - max(a[1], b[1]))
    inter = iw * ih
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


def match(gt, pred):
    """{gt_id: pred_id} of one frame."""
    g_ids, p_ids = sorted(gt), sorted(pred)
    if not g_ids or not p_ids:
        return {}
    m = np.array([[iou(gt[g], pred[p]) for p in p_ids] for g in g_ids])
    valid = m >= 0.5
    if not valid.any():
        return {}
    score = np.where(valid, m, 0.0)
    # tie-break toward smaller IDs (ranks), far below any IoU difference that matters
    score = score - 1e-9 * (np.arange(len(g_ids))[:, None] + np.arange(len(p_ids))[None, :])
    r, c = linear_sum_assignment(-score)
    return {g_ids[i]: p_ids[j] for i, j in zip(r, c) if valid[i, j]}


def judge(events, gt_boxes, pred_boxes, n_frames):
    rows = []
    cache = {}

    def m(f):
        if f not in cache:
            cache[f] = match(gt_boxes.get(f, {}), pred_boxes.get(f, {}))
        return cache[f]

    for e in events:
        A, gs, r = e["id"], e["gap_start"], e["r"]
        win = [f for f in range(r, min(r + 7, n_frames) + 1) if A in gt_boxes.get(f, {})]
        win_all = list(range(r, min(r + 7, n_frames) + 1))
        hit = [f for f in win if m(f).get(A) == A]
        other_on_A = any(m(f).get(A) not in (None, A) for f in win)

        def a_on_other(frames):
            return any(any(p == A and g != A for g, p in m(f).items()) for f in frames)

        rows.append({**e, "win_visible": len(win), "win_assigned_A": len(hit), "recovered": int(bool(hit)),
                     "pred_A_on_other_gap": int(a_on_other(range(gs, r))),
                     "pred_A_on_other_win": int(a_on_other(win_all)),
                     "other_pred_on_A_win": int(other_on_A)})
    return rows


def run_row(result_dir: Path, events_by_seq):
    out = []
    for seq, evs in sorted(events_by_seq.items()):
        n = int(next(l.split("=")[1] for l in open(DT_VAL / seq / "seqinfo.ini") if l.startswith("seqLength")))
        gt = read_boxes(DT_VAL / seq / "gt" / "gt.txt")
        pred = read_boxes(result_dir / f"{seq}.txt")
        out += judge(evs, gt, pred, n)
    return out


def summarize(rows):
    n = len(rows)
    s = {k: sum(r[k] for r in rows) for k in KEYS}
    s.update(events=n, win_visible=sum(r["win_visible"] for r in rows),
             win_assigned_A=sum(r["win_assigned_A"] for r in rows))
    return s


def selftest():
    # GT A=1 visible at frames 1..2 and 20..27; B=2 elsewhere. Predicted A disappears, predicted B sits on GT A.
    gt = {f: {1: (0, 0, 10, 10)} for f in (1, 2, *range(20, 28))}
    for f in range(1, 28):
        gt.setdefault(f, {})[2] = (100, 100, 10, 10)
    pred_ok = {f: dict(gt[f]) for f in gt}
    pred_bad = {f: ({2: (0, 0, 10, 10)} if 1 in gt[f] and f >= 20 else dict(gt[f])) for f in gt}
    ev = [{"seq": "x", "id": 1, "gap_start": 3, "r": 20, "L": 17, "win_frames": 8, "visible_in_win": 8}]
    a, b = judge(ev, gt, pred_ok, 30)[0], judge(ev, gt, pred_bad, 30)[0]
    assert (a["recovered"], a["other_pred_on_A_win"], a["pred_A_on_other_win"]) == (1, 0, 0), a
    assert (b["recovered"], b["other_pred_on_A_win"], b["pred_A_on_other_win"], b["pred_A_on_other_gap"]) == \
        (0, 1, 0, 0), b
    # ties: two predictions with the same IoU on one GT box -> the smaller predicted ID
    t = match({5: (0, 0, 10, 10)}, {7: (0, 0, 10, 10), 3: (0, 0, 10, 10)})
    assert t == {5: 3}, t
    print("selftest ok: only 'other_pred_on_A_win' rises when the predicted B alone covers GT A; ties -> smaller ID")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", nargs="*", default=[])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--boot", nargs="*", default=[], help="pairs ROW1-ROW2 (difference ROW1 - ROW2)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    events = [json.loads(l) for l in open(EVENTS)]
    by_seq = defaultdict(list)
    for e in events:
        by_seq[e["seq"]].append(e)
    assert len(events) == 226 and len(by_seq) == 21, (len(events), len(by_seq))
    res = {}
    for spec in args.rows:
        name, d = spec.split("=", 1)
        res[name] = run_row(Path(d), by_seq)
    print(f"{'row':14} {'events':>6} {'recovered':>16} {'A on other (gap)':>17} {'A on other (win)':>17} "
          f"{'other on A (win)':>17} {'win frames A assigned':>22}")
    summ = {}
    for name, rows in res.items():
        s = summarize(rows)
        summ[name] = s
        n = s["events"]
        print(f"{name:14} {n:6d} " + " ".join(f"{s[k]:6d} ({100 * s[k] / n:5.1f}%)".rjust(17) for k in KEYS)
              + f" {s['win_assigned_A']:7d}/{s['win_visible']:<7d}({100 * s['win_assigned_A'] / s['win_visible']:5.1f}%)")
    # sequence-level paired bootstrap over the 25 sequences (sequences without events add 0 / 0)
    seqs = sorted(p.name for p in DT_VAL.iterdir() if p.name.startswith("dancetrack"))
    assert len(seqs) == 25
    rng = random.Random(123)
    idx = np.array([[rng.randrange(len(seqs)) for _ in seqs] for _ in range(10000)])
    boot = {}
    for pair in args.boot:
        r1, r2 = pair.split("-", 1) if pair.count("-") == 1 else pair.split("--")
        print(f"\n== {r1} - {r2}: rate difference in points (sequence-level paired bootstrap, 10,000, seed 123)")
        boot[pair] = {}
        for k in KEYS + ("win_assigned_A",):
            den_key = "win_visible" if k == "win_assigned_A" else None
            num = {r: np.array([sum(x[k] for x in res[r] if x["seq"] == q) for q in seqs]) for r in (r1, r2)}
            den = np.array([sum((x[den_key] if den_key else 1) for x in res[r1] if x["seq"] == q) for q in seqs])
            d_obs = 100 * (num[r1].sum() - num[r2].sum()) / den.sum()
            dn = den[idx].sum(axis=1)
            zero = int((dn == 0).sum())
            ok = dn > 0
            diff = 100 * (num[r1][idx].sum(axis=1) - num[r2][idx].sum(axis=1))[ok] / dn[ok]
            lo, hi = np.percentile(diff, [2.5, 97.5])
            boot[pair][k] = {"diff": d_obs, "lo": lo, "hi": hi, "zero_denominator_draws": zero}
            print(f"  {k:22}: {d_obs:+6.2f} [{lo:+6.2f}, {hi:+6.2f}]  (zero-denominator draws {zero})")
    if args.out:
        args.out.write_text(json.dumps({"summary": summ, "bootstrap": boot,
                                        "events": {n: r for n, r in res.items()}}, indent=1))


if __name__ == "__main__":
    main()
