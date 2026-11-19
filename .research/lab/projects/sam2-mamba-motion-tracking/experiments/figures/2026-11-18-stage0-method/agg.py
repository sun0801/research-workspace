"""Aggregation and intervals of the 2026-11-17 spec ("集計と区間の規則"), shared by every part of stage 0-method.

Rows are (object, frame pair). Value of a video = mean over its objects of (mean over the object's rows).
Overall = mean over videos. 95% interval: bootstrap over videos (10,000 resamples, seed 123).
Paired comparison X - Y: the difference is taken per row (rows where both are defined), then aggregated the same
way. "X below Y" = upper bound < 0; "X not worse than Y by m" = the interval does not pass m on the bad side.
"""
from collections import defaultdict

import numpy as np

N_BOOT, SEED = 10000, 123


def per_video(rows, value, video="video", obj="object"):
    """value(row) -> float or None. Returns {video: value} (videos with no defined row are left out)."""
    objs = defaultdict(list)
    for r in rows:
        v = value(r)
        if v is not None and np.isfinite(v):
            objs[(r[video], r[obj])].append(float(v))
    vids = defaultdict(list)
    for (vid, _), vs in objs.items():
        vids[vid].append(np.mean(vs))
    return {vid: float(np.mean(vs)) for vid, vs in vids.items()}


def boot(pv, n=N_BOOT, seed=SEED):
    """{video: value} -> (mean, lo, hi, n_videos)."""
    keys = sorted(pv)
    x = np.array([pv[k] for k in keys])
    if len(x) == 0:
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    lo, hi = np.percentile(b, [2.5, 97.5])
    return float(x.mean()), float(lo), float(hi), len(x)


def summary(rows, value, **kw):
    return boot(per_video(rows, value, **kw))


def paired(rows, va, vb, **kw):
    """Interval of X - Y with per-row differences."""
    def d(r):
        a, b = va(r), vb(r)
        return None if a is None or b is None else a - b
    return boot(per_video(rows, d, **kw))


def fmt(t, sign=False, nd=3):
    m, lo, hi, n = t
    f = f"{{:+.{nd}f}}" if sign else f"{{:.{nd}f}}"
    return f"{f.format(m)} [{f.format(lo)}, {f.format(hi)}]"
