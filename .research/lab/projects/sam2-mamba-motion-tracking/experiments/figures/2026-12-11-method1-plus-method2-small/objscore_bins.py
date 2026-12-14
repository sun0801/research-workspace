"""Sum the object-score logit bins (run_m1m2.py stats) over the 25 sequences for each row; also the per-row GPU time
from the lane logs. Usage: python objscore_bins.py <results/m1m2_small_20261211>"""
import glob, json, sys
R = sys.argv[1]
DIR = {"P-SAM2": "sam2", "P-KF": "samurai", "P-M1": "samurai_mamba_stateful", "P-M2": "sam2", "P-KFM2": "samurai",
       "P-M12": "samurai_mamba_stateful"}
print(f"{'row':7} {'n':>3} {'<=-1':>8} {'(-1,0]':>8} {'(0,1]':>8} {'>1':>8} {'<=0 %':>6} {'motion fp32 calls':>18}")
for r, m in DIR.items():
    fs = sorted(glob.glob(f"{R}/{r}/{m}_small/*_objscore_bins.json"))
    tot = {k: 0 for k in ("le_-1", "-1_to_0", "0_to_1", "gt_1")}; mc = 0
    for f in fs:
        d = json.load(open(f))
        for k in tot: tot[k] += d["logit_bins"][k]
        mc += d["motion_fp32"].get("calls", 0)
    n = sum(tot.values())
    print(f"{r:7} {len(fs):3d} {tot['le_-1']:8d} {tot['-1_to_0']:8d} {tot['0_to_1']:8d} {tot['gt_1']:8d} "
          f"{100*(tot['le_-1']+tot['-1_to_0'])/n:6.2f} {mc:18d}")
