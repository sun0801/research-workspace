"""pointer案 spec（第2版）の「件数の集計」（実施手順2）。CPU だけ、データは読むだけ。

1. MOSE fit（1,121動画）：学習サンプルの種類ごとの件数と区間の長さ（spec 3. の定義）
2. MOSE tuning（125動画）：16フレーム以上の消失 → 再出現の区間の数
3. DanceTrack val（25系列）：ID の回復の対象区間の数（spec 9. の定義、GT だけ）

実行（SAM2 repo の venv、make_splits を使うため）:
  cd /mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
  .venv-sam2/bin/python <this file> --out <dir>
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np
from PIL import Image

SAM2_REPO = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2"
MOSE_ANN = "/mnt/HDD10TB-2/aburatani/dataset/MOSE-v1-data/MOSE_release/train/Annotations"
FIT_LIST = f"{SAM2_REPO}/training/assets/MOSE_short_clip_train_list.txt"
DT_VAL = "/mnt/HDD10TB-2/aburatani/dataset/DanceTrack/val/val"
GAP = 16          # 長い消失の長さ（spec）
SEG_BEFORE = 4    # 後半は a−4 から
SEG_AFTER = 7     # a+7 まで
MIN_LEN = 16      # 区間全体の最小の長さ


def presence(video):
    """物体ごとに、見えるフレームの真偽の列を返す（`._` で始まるファイルは除く）。"""
    d = os.path.join(MOSE_ANN, video)
    fs = sorted(f for f in os.listdir(d) if f.endswith(".png") and not f.startswith("."))
    vis = defaultdict(lambda: np.zeros(len(fs), bool))
    for i, f in enumerate(fs):
        a = np.array(Image.open(os.path.join(d, f)))
        for o in np.unique(a):
            if o != 0:
                vis[int(o)][i] = True
    return video, len(fs), {o: v for o, v in vis.items()}


def runs_of_false(v, start):
    """start 以降の、見えない連続区間 (開始, 長さ, 動画の最後まで続くか)。"""
    out, i, n = [], start, len(v)
    while i < n:
        if not v[i]:
            j = i
            while j < n and not v[j]:
                j += 1
            out.append((i, j - i, j == n))
            i = j
        else:
            i += 1
    return out


def mose_samples(video, n, vis):
    """spec 3. の4種類のサンプル候補を列挙する。"""
    rows = []
    for o, v in vis.items():
        f0 = int(np.argmax(v))
        for gs, L, to_end in runs_of_false(v, f0):
            if to_end:
                if L >= GAP:
                    a = gs + GAP
                    if a <= n - 1:
                        rows.append(("disappear", video, o, n, f0, a, L, gs))
                    else:
                        rows.append(("disappear_out", video, o, n, f0, a, L, gs))
                continue
            r = gs + L
            kind = "reappear" if L >= GAP else "short_occ"
            rows.append((kind, video, o, n, f0, r, L, gs))
        # 普通：a ≥ f0+16、後半（a−4〜min(a+7,n−1)）がすべて見える位置の数
        normal_pos = 0
        for a in range(f0 + 16, n):
            s, e = max(a - SEG_BEFORE, f0 + 1), min(a + SEG_AFTER, n - 1)
            if v[s:e + 1].all():
                normal_pos += 1
        rows.append(("normal_obj", video, o, n, f0, normal_pos, 0, -1))
    return rows


def summarize_lengths(xs):
    xs = np.asarray(xs)
    if len(xs) == 0:
        return {}
    return {"n": int(len(xs)), "median": float(np.median(xs)), "p90": float(np.percentile(xs, 90)),
            "max": int(xs.max()), "ge64": int((xs >= 64).sum()), "ge128": int((xs >= 128).sum())}


def gap_bins(Ls):
    Ls = np.asarray(Ls)
    return {"16-31": int(((Ls >= 16) & (Ls < 32)).sum()), "32-63": int(((Ls >= 32) & (Ls < 64)).sum()),
            "64+": int((Ls >= 64).sum())}


def mose_part(videos, pool):
    res = pool.map(presence, videos)
    rows = [r for video, n, vis in res for r in mose_samples(video, n, vis)]
    n_obj = sum(len(vis) for _, _, vis in res)
    out = {"videos": len(videos), "objects": n_obj}
    for kind in ["reappear", "short_occ", "disappear"]:
        ev = [r for r in rows if r[0] == kind]
        lens = [min(a + SEG_AFTER, n - 1) - f0 + 1 for _, _, _, n, f0, a, _, _ in ev]
        keep = [r for r, ln in zip(ev, lens) if ln >= MIN_LEN]
        seg_start_clipped = sum(1 for _, _, _, n, f0, a, _, _ in keep if a - SEG_BEFORE < f0 + 1)
        tail_clipped = sum(1 for _, _, _, n, f0, a, _, _ in keep if a + SEG_AFTER > n - 1)
        per_video = Counter(r[1] for r in keep)
        out[kind] = {
            "events": len(ev), "kept(len>=16)": len(keep), "excluded(len<16)": len(ev) - len(keep),
            "videos": len(per_video), "objects": len({(r[1], r[2]) for r in keep}),
            "max_events_in_one_video": max(per_video.values()) if per_video else 0,
            "top5_video_share": round(sum(c for _, c in per_video.most_common(5)) / max(len(keep), 1), 3),
            "seg_start_clipped_to_f0+1": seg_start_clipped, "tail_clipped_at_video_end": tail_clipped,
            "sample_len": summarize_lengths([min(a + SEG_AFTER, n - 1) - f0 + 1 for _, _, _, n, f0, a, _, _ in keep]),
            "prefix_len(a-f0)": summarize_lengths([a - f0 for _, _, _, n, f0, a, _, _ in keep]),
            "gap_len": summarize_lengths([L for *_, L, _ in keep]),
            "gap_bins": gap_bins([L for *_, L, _ in keep]) if kind != "short_occ" else None,
        }
    out["disappear_out_of_video"] = sum(1 for r in rows if r[0] == "disappear_out")
    norm = [r for r in rows if r[0] == "normal_obj"]
    out["normal"] = {"objects_with_position": sum(1 for r in norm if r[5] > 0),
                     "videos_with_position": len({r[1] for r in norm if r[5] > 0}),
                     "positions_total": int(sum(r[5] for r in norm))}
    return out, rows


def dancetrack_part():
    seqs = sorted(s for s in os.listdir(DT_VAL) if s.startswith("dancetrack"))
    events, ids_total, per_seq = [], 0, {}
    for s in seqs:
        n = None
        for line in open(os.path.join(DT_VAL, s, "seqinfo.ini")):
            if line.startswith("seqLength"):
                n = int(line.split("=")[1])
        frames = defaultdict(set)
        for line in open(os.path.join(DT_VAL, s, "gt", "gt.txt")):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            frames[int(p[1])].add(int(p[0]))
        ids_total += len(frames)
        k = 0
        for tid, fs in frames.items():
            fs = sorted(fs)
            for prev, nxt in zip(fs, fs[1:]):
                L = nxt - prev - 1
                if L >= GAP:
                    win = [f for f in range(nxt, min(nxt + SEG_AFTER, n) + 1)]
                    visible_in_win = sum(1 for f in win if f in fs)
                    events.append({"seq": s, "id": tid, "gap_start": prev + 1, "r": nxt, "L": L,
                                   "win_frames": len(win), "visible_in_win": visible_in_win})
                    k += 1
        per_seq[s] = k
    Ls = [e["L"] for e in events]
    return {
        "sequences": len(seqs), "ids": ids_total, "events": len(events),
        "sequences_with_event": sum(1 for v in per_seq.values() if v > 0),
        "ids_with_event": len({(e["seq"], e["id"]) for e in events}),
        "events_per_seq": per_seq, "gap_len": summarize_lengths(Ls), "gap_bins": gap_bins(Ls),
        "win_shorter_than_8": sum(1 for e in events if e["win_frames"] < 8),
        "gt_disappears_again_in_win": sum(1 for e in events if e["visible_in_win"] < e["win_frames"]),
    }, events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    sys.path.insert(0, SAM2_REPO)
    from training.mose_fulltrack import make_splits
    fit, tuning, _ = make_splits(123)
    fit_list = [x.strip() for x in open(FIT_LIST) if x.strip()]
    assert sorted(fit) == sorted(fit_list), "fit split != MOSE_short_clip_train_list.txt"
    with Pool(16) as pool:
        fit_sum, fit_rows = mose_part(fit_list, pool)
        tun_sum, tun_rows = mose_part(tuning, pool)
    dt_sum, dt_events = dancetrack_part()
    result = {"mose_fit": fit_sum, "mose_tuning": tun_sum, "dancetrack_val": dt_sum}
    json.dump(result, open(os.path.join(args.out, "counts.json"), "w"), indent=1, ensure_ascii=False)
    keys = ("kind", "video", "obj", "n_frames", "f0", "a", "L", "gap_start")
    with open(os.path.join(args.out, "mose_rows.jsonl"), "w") as f:
        for split, rows in (("fit", fit_rows), ("tuning", tun_rows)):
            for r in rows:
                f.write(json.dumps({"split": split, **dict(zip(keys, r))}) + "\n")
    with open(os.path.join(args.out, "dancetrack_events.jsonl"), "w") as f:
        for e in dt_events:
            f.write(json.dumps(e) + "\n")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
