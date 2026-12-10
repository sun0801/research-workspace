#!/usr/bin/env bash
# 12/09 evening: wait for the 5 lanes of run_lane_fill.sh with conds TAb TBdec TCdec (logs lane_fill2_<lane>.log),
# check no lane skipped the post-processing, copy the 141 outputs to from141/ (md5), then TrackEval all five
# threshold-0 + fill runs (T0 / TBS from the afternoon, TAb / TBdec / TCdec now; 25 seqs each, 0041/0094 from the
# PRO 4500) into trackeval_all/.
set -u
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_20261209_fill
TE=/mnt/HDD10TB-2/aburatani/TrackEval
log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
stop() { log "STOP: $*"; echo STOP > $R/chain_fill2.status; exit 1; }
echo running > $R/chain_fill2.status
NEW="TAb_fill TBdec_fill TCdec_fill"
lanes_done() {
  for l in 142 pro; do grep -q "^done lane" $R/lane_fill2_$l.log 2>/dev/null || return 1; done
  for l in 141g0 141g1 141g2; do ssh 141 "grep -q '^done lane' $R/lane_fill2_$l.log" || return 1; done
}
log "waiting for the lanes"
until lanes_done; do sleep 120; done
log "all lanes done"
grep -h "INCOMPLETE\|stop" $R/lane_fill2_142.log $R/lane_fill2_pro.log && stop "incomplete on 142"
ssh 141 "grep -h 'INCOMPLETE\|stop' $R/lane_fill2_141g*.log" && stop "incomplete on 141"
grep -l "Skipping the post-processing" $R/log_*.txt && stop "post-processing skipped on 142"
ssh 141 "grep -l 'Skipping the post-processing' $R/log_*.txt" && stop "post-processing skipped on 141"
log "no post-processing skip in any log"
for C in $NEW; do
  mkdir -p $R/from141/$C/sam2_tiny
  scp -q "141:$R/$C/sam2_tiny/*" $R/from141/$C/sam2_tiny/ || stop "scp $C failed"
  L=$(cd $R/from141/$C/sam2_tiny && md5sum * | sort -k2)
  Rm=$(ssh 141 "cd $R/$C/sam2_tiny && md5sum * | sort -k2")
  [ "$L" = "$Rm" ] || stop "md5 differ for $C"
  log "$C from 141: $(echo "$L" | wc -l) files, md5 match"
done
scp -q "141:$R/lane_fill2_141g*.log" $R/from141/ || stop "scp lane logs failed"
for C in TAb TBdec TCdec; do scp -q "141:$R/log_${C}_fill_*.txt" $R/from141/ || stop "scp logs $C failed"; done
T=$R/trackeval_all; mkdir -p $T
pick() {  # <cond-dir-without-suffix> <seq>
  local suf=""; case "$2" in dancetrack0041|dancetrack0094) suf="_pro4500";; esac
  for b in $R $R/from141; do [ -f $b/$1$suf/sam2_tiny/$2.txt ] && { echo $b/$1$suf/sam2_tiny/$2.txt; return; }; done
  return 1
}
for C in T0_fill TBS_fill $NEW; do
  mkdir -p $T/$C/data
  for S in $(tr -d '\r' < $M/data/DanceTrack/testing_set.txt); do
    N=$(pick $C $S) || stop "missing $C $S"; ln -sf $N $T/$C/data/$S.txt
  done
done
cd $TE && .trackeval_env/bin/python scripts/run_mot_challenge.py --GT_FOLDER data/gt/dancetrack/val --TRACKERS_FOLDER $T \
  --TRACKERS_TO_EVAL T0_fill TAb_fill TBS_fill TBdec_fill TCdec_fill --BENCHMARK dancetrack --SPLIT_TO_EVAL val \
  --DO_PREPROC False --SKIP_SPLIT_FOL True --METRICS HOTA CLEAR Identity --USE_PARALLEL False > $T/trackeval.log 2>&1 || stop "TrackEval failed"
grep -E "^(HOTA|CLEAR|Identity): |^COMBINED" $T/trackeval.log
log "all done"; echo done > $R/chain_fill2.status
