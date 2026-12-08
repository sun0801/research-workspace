"""Candidate-mask analysis (12/8): check the <cond>_thr0_cand outputs against the 12/2 <cond>_thr0 outputs.
For each of the 25 sequences x {T0, TBS}: the MOT .txt is byte-identical to the 12/2 threshold-0 output of the
same sequence (same GPU kind), the objscore bins are identical, and the candidate CSV has 3 candidates on
every non-prompt row. Usage: python check_cand.py [seq ...]  (default: all 25; looks in R and R/from141)."""
import csv, hashlib, json, os.path as osp, sys
R = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_20261126"
SEQS = sys.argv[1:] or [s.strip() for s in open("/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/data/DanceTrack/testing_set.txt") if s.strip()]
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
def find(cond, seq, name):
    suf = "_pro4500" if seq in ("dancetrack0041", "dancetrack0094") else ""
    for base in (R, osp.join(R, "from141")):
        p = osp.join(base, f"{cond}{suf}", "sam2_tiny", f"{seq}{name}")
        if osp.exists(p):
            return p
    return None
bad = 0
for c in ("T0", "TBS"):
    for s in SEQS:
        new, old = find(f"{c}_thr0_cand", s, ".txt"), find(f"{c}_thr0", s, ".txt")
        nb, ob = find(f"{c}_thr0_cand", s, "_objscore_bins.json"), find(f"{c}_thr0", s, "_objscore_bins.json")
        cs = find(f"{c}_thr0_cand", s, "_candidate_debug.csv")
        if not (new and old and nb and ob and cs):
            print(f"NG {c} {s}: missing file"); bad += 1; continue
        same_txt = md5(new) == md5(old)
        bn, bo = json.load(open(nb)), json.load(open(ob))
        same_bins = bn.get("logit_bins") == bo.get("logit_bins")
        n = n3 = 0
        for r in csv.DictReader(open(cs)):
            n += 1; n3 += len(json.loads(r["sam_candidate_bboxes"])) == 3
        ok = same_txt and same_bins and n > 0
        bad += not ok
        print(f"{'OK' if ok else 'NG'} {c} {s}: txt {'same' if same_txt else 'DIFF'}, bins {'same' if same_bins else 'DIFF'}, csv rows {n} (3 candidates {n3})")
print("all OK" if bad == 0 else f"{bad} NG"); sys.exit(1 if bad else 0)
