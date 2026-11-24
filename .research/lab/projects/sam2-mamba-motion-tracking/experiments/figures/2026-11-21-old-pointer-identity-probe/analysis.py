"""Steps 4-5: events, histories, scores, bootstrap. Usage: analysis.py events <cand> | check | report <cand>
`cand` in A, C, AC (DanceTrack) ; MOT17 uses VIS."""
import json, os, pickle, sys
import numpy as np
import common as c, defs

RUNS = c.RUNS
METHODS = ["first", "first+pre", "first+mid", "first+old", "first+spread5"]
SEQS = [(d, s, i, g) for d, s, i, g in c.list_sequences()]


def unit(p):
    return p / (np.linalg.norm(p, axis=-1, keepdims=True) + 1e-12)


def spread5(times):
    n = len(times)
    if n <= 5:
        return list(times)
    used, out = set(), []
    for k in range(5):
        tgt = k / 4 * (n - 1)
        best = min((i for i in range(n) if i not in used), key=lambda i: (abs(i - tgt), i))
        used.add(best); out.append(best)
    return [times[i] for i in sorted(out)]


def seq_events(ds, seq, name):
    fl = defs.build_flags(ds, seq)
    d = fl["d"]; ptr = unit(d["ptr"]); logit = d["logit"]; box = d["box"]
    tl, dropped = defs.timeline(fl, name)
    vis_at = {}
    for pid, t in tl.items():
        for f, v in t["vis"].items():
            if v:
                vis_at.setdefault(f, []).append(pid)
    rows = []
    cnt = dict(raw_events=0, short=0, only_self=0, first_invalid=0, first_hidden_gt=0, b_not_before=0)
    # ids whose first GT frame is hidden
    cnt["first_gt_frame_hidden_ids"] = sum(1 for t in tl.values() if not t["vis"][t["first"]])
    for e in defs.events(tl):
        L = e["t"] - e["s"]
        cnt["raw_events"] += 1
        if L < 7:
            cnt["short"] += 1; continue
        pid, s, t, b = e["id"], e["s"], e["t"], e["b"]
        T = tl[pid]
        cands = sorted(vis_at.get(t, []))
        if len(cands) <= 1:
            cnt["only_self"] += 1; continue
        def valid(f, i):
            return logit[tl[i]["row"][f]] > 0
        vis_times = [f for f in range(b, s) if T["vis"][f]]
        pre_raw = [f for f in range(s - 1, b, -1) if T["vis"][f]][:5][::-1]
        old_raw = [f for f in range(b + 5, t - 15, 5) if T["vis"].get(f, False) and f not in pre_raw]
        if not valid(b, pid):
            cnt["first_invalid"] += 1; continue
        pre = [f for f in pre_raw if valid(f, pid)]; old = [f for f in old_raw if valid(f, pid)]
        sp = spread5(old)
        H = {"first": [b], "first+pre": [b] + pre, "first+mid": [b] + pre + old, "first+old": [b] + old, "first+spread5": [b] + sp}
        for h in H.values():
            assert all(f < t for f in h) and len(set(h)) == len(h)
        P = lambda f: ptr[T["row"][f]]
        C = np.stack([ptr[tl[i]["row"][t]] for i in cands]); ci = cands.index(pid)
        cl = np.array([logit[tl[i]["row"][t]] for i in cands])
        res = dict(ds=ds, seq=seq, id=pid, s=s, t=t, b=b, L=L, n_cands=len(cands), self_valid=bool(cl[ci] > 0),
                   others_invalid=int((np.delete(cl, ci) <= 0).sum()), all_valid=bool((cl > 0).all()),
                   n_pre_dropped=len(pre_raw) - len(pre), n_old_dropped=len(old_raw) - len(old),
                   n_old=len(old), n_pre=len(pre), n_sp=len(sp), cand_logit=cl.tolist(), self_idx=ci, cands=cands,
                   hist_logit=float(np.mean([logit[T["row"][f]] for f in H["first+mid"]])))
        for name_, h in H.items():
            Hm = np.stack([P(f) for f in h])
            cs = C @ Hm.T
            mean = cs.mean(1); mx = cs.max(1)
            for tag, sc in (("mean", mean), ("max", mx)):
                top = sc.max(); win = np.where(sc == top)[0]
                res[f"{tag}:{name_}:ok"] = bool(len(win) == 1 and win[0] == ci)
                res[f"{tag}:{name_}:pred"] = int(win[0]) if len(win) == 1 else -1
                res[f"{tag}:{name_}:margin"] = float(sc[ci] - np.delete(sc, ci).max())
                res[f"{tag}:{name_}:selfscore"] = float(sc[ci])
                res[f"{tag}:{name_}:scores"] = sc.tolist()
        # neighbour: largest summed cover of self box by another person's box over [s,t)
        cover = {}
        for f in range(s, t):
            if f in T["row"]:
                bs = box[T["row"][f]]
                for j, tj in tl.items():
                    if j != pid and f in tj["row"]:
                        bj = box[tj["row"][f]]
                        iw = min(bs[0] + bs[2], bj[0] + bj[2]) - max(bs[0], bj[0]); ih = min(bs[1] + bs[3], bj[1] + bj[3]) - max(bs[1], bj[1])
                        if iw > 0 and ih > 0:
                            cover[j] = cover.get(j, 0.0) + iw * ih / (bs[2] * bs[3])
        nb = None
        if cover:
            mxv = max(cover.values()); nb = min(j for j, v in cover.items() if v == mxv)
        res["neighbor"] = nb
        res["neighbor_in_cands"] = nb in cands if nb is not None else False
        if res["neighbor_in_cands"]:
            ni = cands.index(nb)
            for name_ in METHODS:
                sc = np.array(res[f"mean:{name_}:scores"])
                res[f"nbwin:{name_}"] = bool(sc[ci] > sc[ni])
        # position baseline (constant velocity), last <=5 visible frames before s
        last5 = [f for f in range(s - 1, T["first"] - 1, -1) if T["vis"][f]][:5][::-1]
        if len(last5) < 2:
            res["pos_ok"] = None
        else:
            cx = np.array([box[T["row"][f]][0] + box[T["row"][f]][2] / 2 for f in last5]); cy = np.array([box[T["row"][f]][1] + box[T["row"][f]][3] / 2 for f in last5])
            fs = np.array(last5, float)
            px, py = np.polyfit(fs, cx, 1), np.polyfit(fs, cy, 1)
            ex, ey = np.polyval(px, t), np.polyval(py, t)
            dist = [np.hypot(box[tl[i]["row"][t]][0] + box[tl[i]["row"][t]][2] / 2 - ex, box[tl[i]["row"][t]][1] + box[tl[i]["row"][t]][3] / 2 - ey) for i in cands]
            best = np.where(np.array(dist) == min(dist))[0]
            res["pos_ok"] = bool(len(best) == 1 and best[0] == ci)
        rows.append(res)
    cnt["kept"] = len(rows); cnt["undet_ids"] = len(fl.get("undet_ids", [])); cnt["dropped_ids"] = len(dropped)
    return rows, cnt


def all_events(name, groups):
    out, cnts = [], {}
    for ds, seq, _, _ in SEQS:
        if ds not in groups:
            continue
        r, cn = seq_events(ds, seq, name)
        out += r; cnts[(ds, seq)] = cn
    return out, cnts


def boot(ev, a, b, n=5000, seed=123):
    """paired difference of top-1 (a - b); cluster bootstrap over sequences with >=1 event."""
    seqs = sorted({e["seq"] for e in ev})
    per = {s: [0, 0, 0, 0] for s in seqs}  # sum diff, n, up(0->1), down(1->0)
    for e in ev:
        x, y = e[f"mean:{a}:ok"], e[f"mean:{b}:ok"]
        p = per[e["seq"]]; p[0] += int(x) - int(y); p[1] += 1; p[2] += int(x and not y); p[3] += int((not x) and y)
    arr = np.array([per[s] for s in seqs], float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(seqs), size=(n, len(seqs)))
    est = arr[idx, 0].sum(1) / arr[idx, 1].sum(1)
    lo, hi = np.percentile(est, [2.5, 97.5])
    tot = arr.sum(0)
    sdiff = arr[:, 0] / arr[:, 1]
    return dict(diff=tot[0] / tot[1], lo=lo, hi=hi, n_events=int(tot[1]), n_series=len(seqs), up=int(tot[2]), down=int(tot[3]),
                series_improved=int((sdiff > 0).sum()), series_worse=int((sdiff < 0).sum()), series_zero=int((sdiff == 0).sum()))


def reading(r):
    return "改善" if r["lo"] > 0 else ("悪化" if r["hi"] < 0 else "未決")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "events":
        name = sys.argv[2]
        groups = ["mot17"] if name == "VIS" else ["dancetrack-train", "dancetrack-val"]
        ev, cnts = all_events(name, groups)
        pickle.dump((ev, cnts), open(f"{RUNS}/events_{name}.pkl", "wb"))
        print(name, len(ev))
    elif cmd == "check":
        # cache completeness against GT: every GT row (frame,id) is in the cache
        bad = 0
        for ds, seq, img, gt in SEQS:
            d = defs.load(ds, seq)
            rows = c.read_gt_rows(gt, ds == "mot17")
            a = set(zip(rows[:, 0].astype(int).tolist(), rows[:, 1].astype(int).tolist()))
            bb = set(zip(d["frame"].tolist(), d["id"].tolist()))
            if a != bb or len(d["frame"]) != len(rows):
                bad += 1; print("MISMATCH", ds, seq, len(a), len(bb))
        print("cache check sequences with mismatch:", bad, "of", len(SEQS))
