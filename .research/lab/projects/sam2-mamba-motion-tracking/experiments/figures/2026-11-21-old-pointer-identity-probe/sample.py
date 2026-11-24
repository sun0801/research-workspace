"""Step 3a: three 'hidden' candidates on train: events, population (L>=16), 100-sample draws, miss-check draws,
images + mapping (outside the judge dirs). Usage: sample.py"""
import json, os, random
import numpy as np
from PIL import Image
import common as c, defs, render

RUNS = c.RUNS
SEQS = {(d, s): (img, gt) for d, s, img, gt in c.list_sequences()}
train = [(d, s) for (d, s) in SEQS if d == "dancetrack-train"]
CANDS = ["A", "C", "AC"]
os.makedirs(f"{RUNS}/judge/img", exist_ok=True)
pop = {k: [] for k in CANDS}; misspop = {k: [] for k in CANDS}
stats = {k: dict(dropped_ids=0, events=0) for k in CANDS}
for ds, seq in train:
    fl = defs.build_flags(ds, seq)
    d = fl["d"]
    for k in CANDS:
        tl, dropped = defs.timeline(fl, k)
        stats[k]["dropped_ids"] += len(dropped)
        for e in defs.events(tl):
            if e["t"] - e["s"] >= 16:
                pop[k].append((seq, e["id"], e["s"], e["t"]))
        for pid, t in tl.items():
            for f, r in t["row"].items():
                if t["vis"][f] and fl["OV"][r] >= 0.10:
                    misspop[k].append((seq, pid, f))
    print(ds, seq, {k: len(pop[k]) for k in CANDS}, flush=True)
draws = {}; mdraws = {}
for k in CANDS:
    rng = np.random.default_rng(123)
    idx = rng.choice(len(pop[k]), size=min(100, len(pop[k])), replace=False)
    draws[k] = [pop[k][i] for i in sorted(idx)]
    rng = np.random.default_rng(123)
    idx = rng.choice(len(misspop[k]), size=min(50, len(misspop[k])), replace=False)
    mdraws[k] = [misspop[k][i] for i in sorted(idx)]
json.dump(dict(pop_sizes={k: len(pop[k]) for k in CANDS}, stats=stats, draws=draws, mdraws=mdraws),
          open(f"{RUNS}/judge/draws.json", "w"))
# unique items
items = {}
for k in CANDS:
    for x in draws[k]:
        items.setdefault(("int",) + tuple(x), []).append(k)
    for x in mdraws[k]:
        items.setdefault(("frm",) + tuple(x), []).append(k)
print("unique intervals", sum(1 for i in items if i[0] == "int"), "unique frames", sum(1 for i in items if i[0] == "frm"))


def box_at(tl_row, d, pid, first, last, f):
    rows = tl_row
    if f in rows:
        return d["box"][rows[f]], False
    fs = sorted(rows)
    lo = max([x for x in fs if x < f], default=None); hi = min([x for x in fs if x > f], default=None)
    if lo is None or hi is None:
        return None, True
    a = (f - lo) / (hi - lo)
    return d["box"][rows[lo]] * (1 - a) + d["box"][rows[hi]] * a, True


order = list(items); random.Random(123).shuffle(order)
mapping = {}; skipped_coarse = {}
for n, it in enumerate(order):
    kind, seq = it[0], it[1]
    ds = "dancetrack-train"; imgdir = SEQS[(ds, seq)][0]
    cache = globals().setdefault("_flcache", {})
    if seq not in cache:
        cache[seq] = defs.load(ds, seq)
    d = cache[seq]
    pid = it[2]
    rows = {int(f): int(r) for r, f in zip(np.where(d["id"] == pid)[0], d["frame"][d["id"] == pid])}
    first, last = min(rows), max(rows)
    names = {int(os.path.splitext(f)[0]): f for f in os.listdir(imgdir)}
    nm = f"{n:04d}.png"
    if kind == "int":
        s, t = it[3], it[4]
        mid = list(range(s, t, 4))
        coarse = False
        if len(mid) > 16:
            mid = sorted({int(round(v)) for v in np.linspace(s, t - 1, 16)}); coarse = True
        fr = [(s - 1, "-1", True)] + [(f, str(f - s), False) for f in mid] + [(t, "t", True)]
        cells = []
        for f, lab, end in fr:
            bx, dot = box_at(rows, d, pid, first, last, f)
            img = Image.open(f"{imgdir}/{names[f]}").convert("RGB")
            cells.append(render.crop_cell(img, bx, (255, 140, 0) if end else (0, 255, 0), lab, dot))
        render.grid(cells).save(f"{RUNS}/judge/img/{nm}")
        mapping[nm] = dict(kind="int", cands=items[it], seq=seq, id=pid, s=s, t=t, coarse=coarse)
    else:
        f = it[3]
        bx, dot = box_at(rows, d, pid, first, last, f)
        img = Image.open(f"{imgdir}/{names[f]}").convert("RGB")
        render.crop_cell(img, bx, (0, 255, 0), None, dot).save(f"{RUNS}/judge/img/{nm}")
        mapping[nm] = dict(kind="frm", cands=items[it], seq=seq, id=pid, frame=f)
json.dump(mapping, open(f"{RUNS}/judge/mapping.json", "w"), indent=1)
print("images", len(mapping), "coarse", sum(1 for v in mapping.values() if v.get("coarse")))
