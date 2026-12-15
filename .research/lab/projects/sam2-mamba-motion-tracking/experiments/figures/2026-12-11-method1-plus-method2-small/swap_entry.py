"""別の人に乗った枠（swap）が、どこから入ったかで分ける（P-KF・P-M1・P-KFM2・P-M12）。読み取りだけ。
入り方：直前のフレームが ok（自分）／x（出力なし・誰にも重ならない）／別の人（乗り移り先と違う人）／同じ人（続き）
連続した swap の区間ごとに、入った時の状態で区間の長さを合計する（長さの上限なし）。自分の GT が見える枠だけ数える。
  python swap_entry.py > swap_entry.txt
"""
import collections, csv, os
import importlib.util
spec = importlib.util.spec_from_file_location("h", os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze_hops.py"))
R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m1m2_small_20261211"
GT = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/data/DanceTrack/val/val"
MODE = {"P-KF": "samurai", "P-M1": "samurai_mamba_stateful", "P-KFM2": "samurai", "P-M12": "samurai_mamba_stateful"}
def iou(a, b):
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1])); i = iw * ih
    u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i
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
print(f"{'row':8s}{'swap枠':>8s} | 入り方ごとの区間数／枠数: ok から | x から | 別の人から | 系列の最初から")
for r, m in MODE.items():
    seg = collections.Counter(); fr_ = collections.Counter(); tot = 0
    for s in seqs:
        g = load(f"{GT}/{s}/gt/gt.txt"); p = load(f"{R}/{r}/{m}_small/{s}.txt"); nf = max(g)
        first = {}
        for f in sorted(g):
            for k in g[f]: first.setdefault(k, f)
        for k, f0 in first.items():
            prev = "start"; cur = None
            for f in range(f0, nf + 1):
                gk = g.get(f, {}).get(k)
                w = on(p.get(f, {}).get(k), g.get(f, {}))
                if gk is not None and w is not None and w != k:
                    tot += 1
                    if cur is None or cur[1] != w:
                        typ = "start" if prev == "start" else ("ok" if prev == k else ("x" if prev is None else "other"))
                        cur = (typ, w); seg[typ] += 1
                    fr_[cur[0]] += 1
                else:
                    cur = None
                prev = w
    print(f"{r:8s}{tot:>8d} | " + " | ".join(f"{seg[t]:>5d}／{fr_[t]:>6d}" for t in ["ok", "x", "other", "start"]))
