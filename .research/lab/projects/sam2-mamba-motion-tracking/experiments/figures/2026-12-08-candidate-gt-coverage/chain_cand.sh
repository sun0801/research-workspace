#!/usr/bin/env bash
# Candidate-mask analysis (12/8): wait for the 5 lanes of run_lane_cand.sh, copy the 141 outputs to from141/,
# compare md5, run check_cand.py (txt byte-identical to the 12/2 threshold-0 outputs), then analyze_m2.py.
set -u
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_20261126
PY=$M/.venv-sam2/bin/python
log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
stop() { log "STOP: $*"; exit 1; }
lanes_done() {
  for l in 142 pro; do grep -q "^done lane" $R/lane_cand_$l.log 2>/dev/null || return 1; done
  for l in 141g0 141g1 141g2; do ssh 141 "grep -q '^done lane' $R/lane_cand_$l.log" || return 1; done
}
log "waiting for the lanes"
until lanes_done; do sleep 120; done
log "all lanes done"
grep -h "INCOMPLETE" $R/lane_cand_142.log $R/lane_cand_pro.log && stop "incomplete on 142"
ssh 141 "grep -h INCOMPLETE $R/lane_cand_141g*.log" && stop "incomplete on 141"
for C in T0_thr0_cand TBS_thr0_cand; do
  mkdir -p $R/from141/$C/sam2_tiny
  scp -q "141:$R/$C/sam2_tiny/*" $R/from141/$C/sam2_tiny/ || stop "scp $C failed"
  L=$(cd $R/from141/$C/sam2_tiny && md5sum * | sort -k2)
  Rm=$(ssh 141 "cd $R/$C/sam2_tiny && md5sum * | sort -k2")
  [ "$L" = "$Rm" ] || stop "md5 differ for $C"
  log "$C from 141: $(echo "$L" | wc -l) files, md5 match"
done
scp -q "141:$R/lane_cand_141g*.log" "141:$R/log_*_thr0_cand_*.txt" $R/from141/ || stop "scp logs failed"
$PY $R/check_cand.py > $R/check_cand.txt 2>&1; RC=$?
tail -3 $R/check_cand.txt
[ $RC = 0 ] || stop "check_cand.py failed"
cd $M/runs/2026-12-08-candidate-gt-coverage && $PY analyze_m2.py > /dev/null || stop "analyze_m2.py failed"
log "all done"
