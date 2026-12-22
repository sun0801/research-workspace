"""12/21 追加：手法1（MambaStateful epoch100）に GT の box を入力したとき、次の枠の予測は「動きゼロ」に勝つか。

12/19 の (2) では、SAM の候補の外接矩形を入力にした推論で、予測 IoU（0.801）が動きゼロ（0.836）より低かった。
ここでは学習と同じ GT の box 列を入力にして同じ比較をする。読み取りだけ（外部リポジトリは import するだけで編集しない）。

- 包み：推論と同じ MambaStatefulMotionFilter（_dt worktree 9419a8f）。設定は sam2/configs/samurai_mamba_stateful/
  sam2.1_hiera_s.yaml の motion_* をそのまま読む。動き予測は 12/11 の run_m1m2.py の「2.」と同じく autocast を外して FP32。
- 座標：推論（sam2_base.py の mamba_stateful 分岐）は 1024×1024 にリサイズした座標の候補 box を img_h=img_w=1024 で
  正規化する（= 元画像の座標を元画像の幅・高さで割るのと同じ）。学習（tools/gen_traj_data.py）は GT の中心 xywh を
  seqinfo.ini の imWidth・imHeight で割る。ここでは GT（元画像の画素、xyxy）を img_w=imWidth・img_h=imHeight で渡すので、
  Mamba に入る token は学習と同じ正規化になる（予測の差分も同じ W・H で画素に戻す）。
- 物体ごとに GT が続く区間で、最初の枠は reset_with_observation、以降は observe。枠 t を observe した後の
  predict_bbox_xyxy（t+1 の予測）と GT_{t+1} の IoU を測る。GT が途切れたら次の区間で作り直す。
- 比較：動きゼロ IoU(GT_t, GT_{t+1})、等速 GT_t + (GT_t − GT_{t-1})（参考）、
  窓の作り直し（参考）：学習と同じく、直近 min(n, 11) 個の GT token を 0 状態から並列 forward した最後の出力
  （学習は窓 12 = 入力 11 token、損失は 5 token 目から。推論の包みは状態を区間の最初から持ち越す）。差分の clip と画素への
  戻しは包みと同じ。
- 集計：(a) 全枠、(b) Mamba の差分が予測に入っている枠（pending_delta あり = 区間の最初から 5 token 以上）。
  (b) は token 数（5–11 / 12–100 / 101 以上）と、動きゼロの IoU（<0.8 / ≥0.8）でも分ける。
- 系列ごとの差は paired bootstrap（10,000回、seed 123、系列を引き直す。12/19 の analyze_input_shift.py と同じ関数）。

使い方（GPU 1 = RTX PRO 4500、PCI 順）:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTHONPATH=$W $PY gt_input_check.py check
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTHONPATH=$W $PY gt_input_check.py run val [train]
  （W = _dt worktree、PY = 本体の .venv-sam2。12/21 は check と run val train の出力を gt_input_check.txt にまとめた）
"""
import collections
import configparser
import csv
import importlib.util
import math
import os
import random
import sys
import time

sys.dont_write_bytecode = True  # 外部リポジトリに __pycache__ を書かない

import numpy as np  # noqa: E402
import torch  # noqa: E402
import yaml  # noqa: E402

W_REPO = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt"
MT = "/mnt/HDD10TB-2/aburatani/2025_09_aburatani_Mamba_Trackers/ssm_tracker"
DATA = f"{W_REPO}/data/DanceTrack"
SPLIT_DIRS = {"val": [f"{DATA}/val/val"], "train": [f"{DATA}/train1/train1", f"{DATA}/train2/train2"]}
CFG = f"{W_REPO}/sam2/configs/samurai_mamba_stateful/sam2.1_hiera_s.yaml"
TRAIN_WIN = 11  # 学習の入力 token 数（window_size 12 − 1）
TAU = 0.5

from sam2.utils import mamba_stateful_motion_filter as msmf  # noqa: E402

# ---- 動き予測を FP32 で（run_m1m2.py の 2. と同じ） ----
_orig_forward = msmf.MambaStateful.forward
MOTION_CALLS = collections.Counter()


def fp32_forward(self, x, inference_params=None):
    with torch.autocast(device_type=x.device.type, enabled=False):
        out = _orig_forward(self, x, inference_params=inference_params)
    MOTION_CALLS[str(out.dtype)] += 1
    return out


msmf.MambaStateful.forward = fp32_forward


def load_motion_cfg():
    with open(CFG) as f:
        cfg = yaml.safe_load(f)

    def find(d):
        if isinstance(d, dict):
            if "motion_model_type" in d:
                return d
            for v in d.values():
                r = find(v)
                if r is not None:
                    return r
        return None

    m = find(cfg)
    assert m["motion_model_type"] == "mamba_stateful"
    return m


def build_filter():
    m = load_motion_cfg()
    kw = dict(
        ckpt_path=m["motion_model_ckpt"], enable_time_thresh=m["motion_enable_time_thresh"],
        max_window=m["motion_max_window"], scale_factor=m["motion_scale_factor"], d_model=m["motion_d_model"],
        d_state=m["motion_d_state"], num_layers=m["motion_num_layers"], d_conv=m["motion_d_conv"],
        expand=m["motion_expand"], max_inference_seqlen=m["motion_max_inference_seqlen"],
        delta_clip=m["motion_delta_clip"],
    )
    print("motion cfg:", kw)
    return msmf.MambaStatefulMotionFilter(device="cuda", **kw), kw


def iou(a, b):
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = iw * ih
    u = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1]) + max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def seq_dirs(split):
    out = []
    for d in SPLIT_DIRS[split]:
        for s in sorted(os.listdir(d)):
            if os.path.isfile(f"{d}/{s}/gt/gt.txt"):
                out.append((s, f"{d}/{s}"))
    return out


def load_seq(sd):
    c = configparser.ConfigParser()
    c.read(f"{sd}/seqinfo.ini")
    Wd, Hd = float(c["Sequence"]["imWidth"]), float(c["Sequence"]["imHeight"])
    tr = collections.defaultdict(dict)
    with open(f"{sd}/gt/gt.txt") as f:
        for row in csv.reader(f):
            if row:
                x, y, w, h = map(float, row[2:6])
                tr[int(float(row[1]))][int(float(row[0]))] = [x, y, x + w, y + h]
    segs = []  # (obj, [boxes]) GT が続く区間
    for k in sorted(tr):
        frs = sorted(tr[k])
        cur = [tr[k][frs[0]]]
        for p, q in zip(frs, frs[1:]):
            if q == p + 1:
                cur.append(tr[k][q])
            else:
                segs.append((k, cur))
                cur = [tr[k][q]]
        segs.append((k, cur))
    return Wd, Hd, segs


def token(f, box, Wd, Hd):
    return f._scaled_token(f.xyxy_to_xywh(box), img_h=Hd, img_w=Wd)


def delta_to_xyxy(f, last_box, delta, Wd, Hd):
    xywh = f._clamp_xywh(f.xyxy_to_xywh(last_box) + f._delta_to_bbox(delta, img_h=Hd, img_w=Wd))
    return f.xywh_to_xyxy(xywh)


# ---------------------------------------------------------------- 照合
def check():
    f, kw = build_filter()
    # 包みを使わない forward：Mamba_Trackers 側の MambaStateful クラスに checkpoint を直接読む
    spec = importlib.util.spec_from_file_location("mt_mamba_stateful", f"{MT}/models/MambaStateful.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with open(f"{MT}/saved_ckpts/mamba_stateful_dancetrack/MambaStateful.yaml") as fh:
        tcfg = yaml.safe_load(fh)["train"]
    ref = mod.MambaStateful(tcfg).cuda().eval()
    ck = torch.load(kw["ckpt_path"], map_location="cpu", weights_only=True)
    missing, unexpected = ref.load_state_dict(ck["model"], strict=True), None
    print("direct model loaded strict:", missing)
    s, sd = seq_dirs("val")[0]
    Wd, Hd, segs = load_seq(sd)
    k, boxes = next((k, b) for k, b in segs if len(b) >= 60)
    boxes = boxes[:60]
    print(f"check seq {s} obj {k} frames {len(boxes)} W {Wd} H {Hd}")
    toks = np.asarray([token(f, b, Wd, Hd) for b in boxes], dtype=np.float32)
    # 学習と同じ正規化か（gen_traj_data.py：中心 xywh / imWidth・imHeight）
    b0 = boxes[0]
    gen = np.array([(b0[0] + b0[2]) / 2 / Wd, (b0[1] + b0[3]) / 2 / Hd, (b0[2] - b0[0]) / Wd, (b0[3] - b0[1]) / Hd])
    print("token[0] (wrapper)        :", toks[0].tolist())
    print("token[0] (gen_traj_data式):", gen.round(6).tolist())
    max_dd, max_db, n_cmp = 0.0, 0.0, 0
    max_dd_win = 0.0
    state = None
    for i, b in enumerate(boxes):
        state = f.reset_with_observation(b, img_h=Hd, img_w=Wd) if i == 0 else f.observe(state, b, img_h=Hd, img_w=Wd)
        pd = state["pending_delta"]
        n = i + 1
        if n < kw["enable_time_thresh"]:
            assert pd is None
            p = f.predict_bbox_xyxy(state, img_h=Hd, img_w=Wd)
            assert np.allclose(p, b, atol=1e-3), (p, b)  # 5 token 未満は動きゼロ
            continue
        x = torch.tensor(toks[:n], device="cuda").unsqueeze(0)
        with torch.inference_mode():
            d_ref = ref(x)[0, -1].float().cpu().numpy()  # 0 状態から全 token を並列 forward（学習と同じ経路）
        max_dd = max(max_dd, float(np.abs(d_ref - pd).max()))
        p_ref = delta_to_xyxy(f, b, d_ref, Wd, Hd)
        # 包みを使わずに手で画素へ戻す
        dn = np.clip(d_ref / 50.0, -0.1, 0.1) * np.array([Wd, Hd, Wd, Hd])
        cx, cy, w, h = (b[0] + b[2]) / 2 + dn[0], (b[1] + b[3]) / 2 + dn[1], max((b[2] - b[0]) + dn[2], 1), max((b[3] - b[1]) + dn[3], 1)
        p_hand = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
        p = f.predict_bbox_xyxy(state, img_h=Hd, img_w=Wd)
        max_db = max(max_db, float(np.abs(np.array(p) - np.array(p_hand)).max()), float(np.abs(np.array(p) - np.array(p_ref)).max()))
        n_cmp += 1
        if n == 30:
            xw = torch.tensor(toks[n - TRAIN_WIN:n], device="cuda").unsqueeze(0)
            with torch.inference_mode():
                dw = ref(xw)[0, -1].float().cpu().numpy()
            max_dd_win = float(np.abs(dw - pd).max())
            print(f"  n=30: 状態持ち越し delta {pd.round(4).tolist()} / 窓11の作り直し delta {dw.round(4).tolist()}")
    print(f"compared {n_cmp} steps: max |delta(包み, 状態持ち越し) - delta(直接, 全token並列)| = {max_dd:.3e} (×50 の尺度)")
    print(f"  max |予測box(包み) - 予測box(直接delta・手で戻す)| = {max_db:.3e} px")
    print(f"  参考 n=30: max |delta(状態持ち越し) - delta(直近11 token の作り直し)| = {max_dd_win:.3e}")
    print("motion forward dtypes:", dict(MOTION_CALLS))


# ---------------------------------------------------------------- 本体
def run_split(f, kw, split):
    thr = kw["enable_time_thresh"]
    recs = []  # (seq_idx, active, ntok, pred_iou, zero_iou, cv_iou, nan, clipped)
    win_jobs = collections.defaultdict(list)  # 窓の長さ -> [(rec_idx, tokens, last_box, target)]
    seqs = seq_dirs(split)
    t0 = time.time()
    for si, (s, sd) in enumerate(seqs):
        Wd, Hd, segs = load_seq(sd)
        for k, boxes in segs:
            toks = [token(f, b, Wd, Hd) for b in boxes]
            state = None
            for i in range(len(boxes) - 1):
                b, tgt = boxes[i], boxes[i + 1]
                state = f.reset_with_observation(b, img_h=Hd, img_w=Wd) if i == 0 else f.observe(state, b, img_h=Hd, img_w=Wd)
                n = i + 1
                pd = state["pending_delta"]
                active = pd is not None
                p = f.predict_bbox_xyxy(state, img_h=Hd, img_w=Wd)
                nan = any(math.isnan(v) for v in p)
                pi = 0.0 if nan else iou(p, tgt)
                zi = iou(b, tgt)
                if i >= 1:
                    pb = boxes[i - 1]
                    cv = [2 * b[j] - pb[j] for j in range(4)]
                else:
                    cv = b
                ci = iou(cv, tgt)
                clipped = bool(active and not nan and np.any(np.abs(pd / 50.0) > kw["delta_clip"]))
                recs.append((si, active, n, pi, zi, ci, nan, clipped, Wd, Hd))
                if active:
                    L = min(n, TRAIN_WIN)
                    win_jobs[L].append((len(recs) - 1, np.asarray(toks[n - L:n], dtype=np.float32), b, tgt, Wd, Hd))
        print(f"  {split} {si + 1}/{len(seqs)} {s}: segs {len(segs)} recs {len(recs)} {time.time() - t0:.0f}s", flush=True)
    # 窓の作り直し（0 状態から直近 L token を並列 forward）
    win_iou = np.full(len(recs), np.nan)
    for L, jobs in sorted(win_jobs.items()):
        for st in range(0, len(jobs), 4096):
            chunk = jobs[st:st + 4096]
            x = torch.tensor(np.stack([j[1] for j in chunk]), device="cuda")
            with torch.inference_mode():
                out = f.model(x)[:, -1].float().cpu().numpy()
            for (ri, _, b, tgt, Wd, Hd), d in zip(chunk, out):
                p = delta_to_xyxy(f, b, d, Wd, Hd)
                win_iou[ri] = 0.0 if any(math.isnan(v) for v in p) else iou(p, tgt)
    print(f"  {split} done {time.time() - t0:.0f}s", flush=True)
    return seqs, recs, win_iou


def boot(vals):
    vals = np.asarray(vals)
    rng = random.Random(123)
    ms = sorted(float(np.mean([vals[rng.randrange(len(vals))] for _ in vals])) for _ in range(10000))
    return vals.mean(), ms[249], ms[9749], int((vals > 0).sum())


def report(split, seqs, recs, win_iou):
    si = np.array([r[0] for r in recs])
    act = np.array([r[1] for r in recs])
    ntok = np.array([r[2] for r in recs])
    pi = np.array([r[3] for r in recs])
    zi = np.array([r[4] for r in recs])
    ci = np.array([r[5] for r in recs])
    nan = np.array([r[6] for r in recs])
    clip = np.array([r[7] for r in recs])
    wi = win_iou
    print(f"\n==== {split}: {len(seqs)} 系列, 予測した枠 {len(recs)}, NaN の枠 {int(nan.sum())}, "
          f"差分が clip（|δ/50|>0.1）された枠 {int(clip.sum())}")
    subsets = [
        ("(a) 全枠", np.ones(len(recs), bool)),
        ("(b) Mamba の差分あり（5 token 以上）", act),
        ("(b1) うち token 5–11（学習の窓の長さ以内）", act & (ntok <= TRAIN_WIN)),
        ("(b2) うち token 12–100", act & (ntok > TRAIN_WIN) & (ntok <= 100)),
        ("(b3) うち token 101 以上", act & (ntok > 100)),
        ("(b4) (b) のうち動きゼロ IoU < 0.8（動きが大きい）", act & (zi < 0.8)),
        ("(b5) (b) のうち動きゼロ IoU ≥ 0.8", act & (zi >= 0.8)),
    ]
    print(f"{'集計':44s}{'枠':>9s}{'予測IoU':>9s}{'≥0.5':>7s}{'ゼロIoU':>9s}{'≥0.5':>7s}{'等速IoU':>9s}{'窓IoU':>8s}{'予測>ゼロ':>9s}{'予測=ゼロ':>9s}")
    for name, m in subsets:
        n = int(m.sum())
        if n == 0:
            print(f"{name:44s}{0:>9d}")
            continue
        wm = wi[m]
        wtxt = f"{np.nanmean(wm):>8.4f}" if np.any(~np.isnan(wm)) else f"{'-':>8s}"
        print(f"{name:44s}{n:>9d}{pi[m].mean():>9.4f}{(pi[m] >= TAU).mean() * 100:>6.1f}%{zi[m].mean():>9.4f}"
              f"{(zi[m] >= TAU).mean() * 100:>6.1f}%{ci[m].mean():>9.4f}{wtxt}"
              f"{(pi[m] > zi[m]).mean() * 100:>8.1f}%{(pi[m] == zi[m]).mean() * 100:>8.1f}%")
    print(f"\n-- 系列ごとの差の平均（paired bootstrap 10,000回・seed 123、95%区間、0より大きい系列の数 / {len(seqs)}）")
    S = len(seqs)

    def per_seq(m, a, b):
        out = []
        for s in range(S):
            mm = m & (si == s)
            out.append(float(np.mean(a[mm] - b[mm])) if mm.any() else 0.0)
        return out

    items = [
        ("(a) 予測 − 動きゼロ", np.ones(len(recs), bool), pi, zi),
        ("(b) 予測 − 動きゼロ", act, pi, zi),
        ("(b) 等速 − 動きゼロ", act, ci, zi),
        ("(b) 窓の作り直し − 動きゼロ", act, wi, zi),
        ("(b) 予測（状態持ち越し）− 窓の作り直し", act, pi, wi),
        ("(b1) 予測 − 動きゼロ（token 5–11）", act & (ntok <= TRAIN_WIN), pi, zi),
        ("(b3) 予測 − 動きゼロ（token 101 以上）", act & (ntok > 100), pi, zi),
        ("(b4) 予測 − 動きゼロ（ゼロ IoU < 0.8）", act & (zi < 0.8), pi, zi),
    ]
    for name, m, a, b in items:
        mean, lo, hi, npos = boot(per_seq(m, a, b))
        print(f"- {name:40s}: {mean:+.4f} [{lo:+.4f}, {hi:+.4f}]（{npos}/{S} 系列で正）")


def main():
    assert os.environ.get("CUDA_DEVICE_ORDER") == "PCI_BUS_ID", "CUDA_DEVICE_ORDER=PCI_BUS_ID を付ける"
    name = torch.cuda.get_device_name(0)
    print(f"device: {name} (CUDA_VISIBLE_DEVICES={os.environ.get('CUDA_VISIBLE_DEVICES')}) host {os.uname().nodename}")
    assert "PRO 4500" in name, name
    if sys.argv[1] == "check":
        check()
        return
    f, kw = build_filter()
    for split in sys.argv[2:]:
        t0 = time.time()
        seqs, recs, wi = run_split(f, kw, split)
        report(split, seqs, recs, wi)
        print(f"[{split} {time.time() - t0:.0f}s] motion forward dtypes: {dict(MOTION_CALLS)}", flush=True)


if __name__ == "__main__":
    main()
