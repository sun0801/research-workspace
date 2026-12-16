"""Aggregate per-frame tracking logs (track_events.py) over the fixed disappearance events (list_events.py).

Definitions fixed before looking at results (2026-12-16 brief):
- n_noobj15: frames r-15..r-1 with object-score logit <= 0 (their object pointer becomes no_obj_ptr).
- class: "persist" (n_noobj15 == 15) / "last_only" (logit(r-1) <= 0 and n_noobj15 < 15) /
  "tracked" (logit(r-1) > 0), the latter split by whether any gap frame's prediction had IoU >= 0.5 with
  another GT object ("tracked_other" / "tracked_none").
- recovered: mean J over GT-visible frames among r..r+7 (inside the video) >= 0.5.
- L bins: 16-31, 32-63, >= 64.
- share of "persist" among all events with a video-level bootstrap (10,000, seed 123), threshold 70%.
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

events_path, log_path, out_path = map(Path, sys.argv[1:4])
ev = json.loads(events_path.read_text())["events"]
logs = {}
for line in log_path.open():
    r = json.loads(line)
    logs[(r["video"], r["object_id"])] = r

CLASSES = ["persist", "last_only", "tracked_other", "tracked_none"]
NAMES = {"persist": "いない判定が続いた", "last_only": "直前だけいない",
         "tracked_other": "何かを追い続けた（他の GT 物体に乗った）",
         "tracked_none": "何かを追い続けた（他の GT 物体には乗っていない）"}

rows, missing = [], []
for e in ev:
    lg = logs.get((e["video"], e["object_id"]))
    if lg is None:
        missing.append(e)
        continue
    off = e["first_visible_pos"]  # trajectory index = video frame position - first visible position
    r = e["reappear_pos"] - off
    g0 = e["gap_start_pos"] - off
    logit = np.array(lg["logit"]); J = np.array(lg["J"]); parea = np.array(lg["pred_area"])
    garea = np.array(lg["gt_area"]); oth = np.array(lg["other_max_iou"])
    assert garea[g0:r].sum() == 0 and garea[r] > 0 and r - g0 == e["L"]
    assert lg["frame_ids"][r] == e["reappear_frame_id"]
    n15 = int((logit[r - 15:r] <= 0).sum())
    if n15 == 15:
        cls = "persist"
    elif logit[r - 1] <= 0:
        cls = "last_only"
    else:
        cls = "tracked_other" if (oth[g0:r] >= 0.5).any() else "tracked_none"
    win = [t for t in range(r, min(r + 8, len(J))) if garea[t] > 0]
    meanJ = float(J[win].mean())
    gap_other = bool((oth[g0:r] >= 0.5).any())
    rows.append({**e, "n_noobj15": n15, "class": cls, "J_r": float(J[r]), "meanJ_r_r7": meanJ,
                 "n_frames_r_r7_in_video": min(r + 8, len(J)) - r, "n_visible_r_r7": len(win),
                 "recovered": meanJ >= 0.5, "gap_nonempty_frac": float((parea[g0:r] > 0).mean()),
                 "gap_noobj_frac": float((logit[g0:r] <= 0).mean()),
                 "gap_other_iou05": gap_other, "logit_r_minus1": float(logit[r - 1]),
                 "logit_r": float(logit[r]), "gap_max_other_iou": float(oth[g0:r].max())})


def lbin(L):
    return "16-31" if L < 32 else ("32-63" if L < 64 else ">=64")


def table(sub, title):
    out = [f"### {title}", "",
           f"イベント {len(sub)} 件（動画 {len({x['video'] for x in sub})} 本）", "",
           "| 分類 | イベント数（割合） | 動画数 | 戻れた | 戻れない | 戻れた割合 |", "|---|---|---|---|---|---|"]
    n = len(sub)
    for c in CLASSES + ["tracked_all"]:
        s = [x for x in sub if (x["class"] == c if c != "tracked_all" else x["class"].startswith("tracked"))]
        name = NAMES.get(c, "何かを追い続けた（計）")
        k = sum(x["recovered"] for x in s)
        out.append(f"| {name} | {len(s)} ({100 * len(s) / n:.1f}%) | {len({x['video'] for x in s})} | {k} | "
                   f"{len(s) - k} | {'-' if not s else f'{100 * k / len(s):.1f}%'} |" if n else "| - |")
    k = sum(x["recovered"] for x in sub)
    out.append(f"| 全体 | {n} (100%) | {len({x['video'] for x in sub})} | {k} | {n - k} | "
               f"{100 * k / n:.1f}% |" if n else "")
    return out + [""]


md = []
n = len(rows)
md.append(f"events listed {len(ev)}, with logs {n}, missing {len(missing)}")
md.append("")
# 1. n_noobj15 distribution
cnt = Counter(x["n_noobj15"] for x in rows)
md += ["### n_noobj15 の分布（r−15〜r−1 のうち logit ≤ 0 のフレーム数）", "",
       "| n_noobj15 | " + " | ".join(str(i) for i in range(16)) + " |",
       "|---|" + "---|" * 16,
       "| イベント数 | " + " | ".join(str(cnt.get(i, 0)) for i in range(16)) + " |", ""]
md += table(rows, "分類 × 戻れたか（全イベント）")
for b in ["16-31", "32-63", ">=64"]:
    md += table([x for x in rows if lbin(x["L"]) == b], f"L = {b}")

# share of persist with video-level bootstrap
by_video = defaultdict(list)
for x in rows:
    by_video[x["video"]].append(x["class"] == "persist")
vids = sorted(by_video)
num = np.array([sum(by_video[v]) for v in vids]); den = np.array([len(by_video[v]) for v in vids])
share = num.sum() / den.sum()
rng = np.random.default_rng(123)
idx = rng.integers(0, len(vids), size=(10000, len(vids)))
boot = num[idx].sum(1) / den[idx].sum(1)
lo, hi = np.percentile(boot, [2.5, 97.5])
md += ["### 判断基準の割合", "",
       f"「いない判定が続いた」/ 全イベント = {num.sum()} / {den.sum()} = {100 * share:.1f}% "
       f"[95% 区間 {100 * lo:.1f}, {100 * hi:.1f}]（動画単位 bootstrap 10,000回、seed 123、動画 {len(vids)} 本）。"
       f"70% {'以上' if share >= 0.7 else '未満'}。区間の上端は {100 * hi:.1f}% で 70% {'以上' if hi >= 0.7 else '未満'}、"
       f"下端は {100 * lo:.1f}% で 70% {'以上' if lo >= 0.7 else '未満'}。", ""]

# J(r) and recovery details
md += ["### 再出現直後の J", "",
       "| 分類 | J(r) 中央値 | r〜r+7 平均 J の中央値 | r+7 が動画外に出たイベント |", "|---|---|---|---|"]
for c in CLASSES:
    s = [x for x in rows if x["class"] == c]
    if s:
        md.append(f"| {NAMES[c]} | {np.median([x['J_r'] for x in s]):.3f} | "
                  f"{np.median([x['meanJ_r_r7'] for x in s]):.3f} | {sum(x['n_frames_r_r7_in_video'] < 8 for x in s)} |")
md.append(f"| 全体 | {np.median([x['J_r'] for x in rows]):.3f} | {np.median([x['meanJ_r_r7'] for x in rows]):.3f} | "
          f"{sum(x['n_frames_r_r7_in_video'] < 8 for x in rows)} |")
md += ["", f"r〜r+7 に GT が見えないフレームを含むイベント: {sum(x['n_visible_r_r7'] < x['n_frames_r_r7_in_video'] for x in rows)}",
       ""]
# gap non-empty fraction distribution
q = np.array([x["gap_nonempty_frac"] for x in rows])
bins = [(0, 0), (0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0)]
md += ["### 消えていた区間中に予測が空でなかったフレームの割合（イベントごと）", "",
       "| 0% | 0%超〜25% | 25%超〜50% | 50%超〜75% | 75%超〜100% |", "|---|---|---|---|---|",
       f"| {(q == 0).sum()} | {((q > 0) & (q <= .25)).sum()} | {((q > .25) & (q <= .5)).sum()} | "
       f"{((q > .5) & (q <= .75)).sum()} | {(q > .75).sum()} |", "",
       f"平均 {100 * q.mean():.1f}%、中央値 {100 * np.median(q):.1f}%。"
       f"区間中に他の GT 物体と IoU ≥ 0.5 になったフレームがあるイベント: {sum(x['gap_other_iou05'] for x in rows)}"
       f"（うち分類が「何かを追い続けた」: {sum(x['gap_other_iou05'] and x['class'].startswith('tracked') for x in rows)}）", ""]

Path(out_path).with_suffix(".md").write_text("\n".join(md))
Path(out_path).with_suffix(".jsonl").write_text("\n".join(json.dumps(x) for x in rows) + "\n")
print("\n".join(md))
