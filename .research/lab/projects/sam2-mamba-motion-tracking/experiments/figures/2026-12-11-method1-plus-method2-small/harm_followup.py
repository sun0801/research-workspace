"""harm（動き予測が正しい第1候補を覆した枠）の後 30 フレーム以内に、トラックが別の人に乗る区間（10 フレーム以上）が
始まったか。入り方（直前が自分／出力なし・誰にも重ならない／別の人）を問わない。対照は、同じ行で、第1候補が正しく
覆さなかった枠（ok の枠からランダムに harm の 20 倍を seed 123 で抽出）。読み取りだけ。
  python harm_followup.py > harm_followup.txt
"""
import collections, csv, json, os, random
R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
GT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/data/DanceTrack/val/val"
MODE = {"P-KF": "samurai", "P-M1": "samurai_mamba_stateful", "P-KFM2": "samurai", "P-M12": "samurai_mamba_stateful"}
W, L = 30, 10
def iou(a, b):
    if a is None or b is None: return 0.0
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1])); i = iw * ih
    u = max(0.0, a[2]-a[0])*max(0.0, a[3]-a[1]) + max(0.0, b[2]-b[0])*max(0.0, b[3]-b[1]) - i
    return i / u if u > 0 else 0.0
def load(path):
    d = collections.defaultdict(dict)
    for row in csv.reader(open(path)):
        if row:
            x, y, w, h = map(float, row[2:6]); d[int(float(row[0]))][int(float(row[1]))] = [x, y, x+w, y+h]
    return d
def on(box, gf):
    if box is None: return None
    best, bj = 0.5, None
    for j, b in gf.items():
        v = iou(box, b)
        if v >= best: best, bj = v, j
    return bj
seqs = sorted(f[:-4] for f in os.listdir(f"{R}/P-SAM2/sam2_small") if f.endswith(".txt") and f.startswith("dancetrack"))
def swap_start_within(w, k, f):
    """f..f+W に、別の人 j に L フレーム以上続けて乗る区間が始まるか（f の時点で既に j に乗っている続きは除く）"""
    for t in range(f, f + W + 1):
        j = w.get(t)
        if j is None or j == k or w.get(t - 1) == j:
            continue
        if all(w.get(u) == j for u in range(t, t + L)):
            return True
    return False
print(f"{'row':8s}{'harm':>6s}{'→30f以内に別人区間':>18s}{'割合':>8s} | {'対照':>6s}{'割合':>8s}")
for r, m in MODE.items():
    rng = random.Random(123)
    nh = hs = nc = cs = 0
    for s in seqs:
        g = load(f"{GT}/{s}/gt/gt.txt"); p = load(f"{R}/{r}/{m}_small/{s}.txt"); nf = max(g)
        who = {}
        harms, ctrl = [], []
        for d in csv.DictReader(open(f"{R}/{r}/{m}_small/{s}_candidate_debug.csv")):
            fr, k = int(d["frame"]), int(d["obj_id"])
            gk = g.get(fr, {}).get(k)
            cands, ious = json.loads(d["sam_candidate_bboxes"]), json.loads(d["sam_candidate_ious"])
            if gk is None or len(cands) != 3: continue
            mx = max(ious)
            if sum(1 for v in ious if v == mx) != 1: continue
            top, sel = ious.index(mx), int(d["selected_idx"])
            if iou(cands[top], gk) < 0.5: continue
            if sel != top and iou(cands[sel], gk) < 0.5: harms.append((k, fr))
            elif sel == top: ctrl.append((k, fr))
        ctrl = rng.sample(ctrl, min(len(ctrl), 20 * len(harms)))
        for k in {k for k, _ in harms + ctrl}:
            who[k] = {f: on(p.get(f, {}).get(k), g.get(f, {})) for f in range(1, nf + 1)}
        for k, f in harms:
            nh += 1; hs += swap_start_within(who[k], k, f)
        for k, f in ctrl:
            nc += 1; cs += swap_start_within(who[k], k, f)
    print(f"{r:8s}{nh:>6d}{hs:>18d}{hs/nh*100:>7.1f}% | {nc:>6d}{cs/nc*100:>7.1f}%")
