#!/usr/bin/env bash
# 12/10: wait for both lanes of run_lane_fill.sh (lane_a4000.log, lane_pro.log), check every job is complete with no
# post-processing skip, then TrackEval S-F0 / S-Ab (threshold 0 + fill; 0041/0094 from the PRO 4500) into trackeval25/,
# the paired bootstrap (paired_boot3.py, as 11/26) and the object-score bins. Also TrackEval the 11/25 runs again into
# the same folder (m2_F0_nofill / m2_Ab_nofill: threshold -1, no fill) to check they reproduce 57.51 / 59.81.
set -u
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=$M/results/m2_small_20261210_fill
O=$M/results/m2_dancetrack_20261125
TE=/mnt/HDD10TB-2/aburatani/TrackEval
PY=$M/.venv-sam2/bin/python
log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
stop() { log "STOP: $*"; echo STOP > $R/chain_fill.status; exit 1; }
echo running > $R/chain_fill.status
log "waiting for the lanes"
until grep -q "^done lane" $R/lane_a4000.log 2>/dev/null && grep -q "^done lane" $R/lane_pro.log 2>/dev/null; do
  for l in a4000 pro; do grep -q "stop" $R/lane_$l.log 2>/dev/null && stop "lane $l stopped"; done
  sleep 120
done
log "both lanes done"
grep -h "INCOMPLETE\|stop" $R/lane_a4000.log $R/lane_pro.log && stop "incomplete job"
grep -l "Skipping the post-processing" $R/log_*.txt && stop "post-processing skipped"
[ $(grep -c " complete$" $R/lane_a4000.log) = 46 ] && [ $(grep -c " complete$" $R/lane_pro.log) = 4 ] || stop "not 50 complete jobs"
log "50 jobs complete, no post-processing skip"
T=$R/trackeval25; mkdir -p $T
for C in SF0 SAb; do
  mkdir -p $T/${C}_fill/data
  for S in $(tr -d '\r' < $M/data/DanceTrack/testing_set.txt); do
    suf=""; case "$S" in dancetrack0041|dancetrack0094) suf="_pro4500";; esac
    F=$R/${C}_fill$suf/sam2_small/$S.txt; [ -f $F ] || stop "missing $C $S"; ln -sf $F $T/${C}_fill/data/$S.txt
  done
done
for C in F0 Ab; do mkdir -p $T/m2_${C}_nofill/data; for f in $O/trackeval25/m2_$C/data/*.txt; do ln -sf $(readlink -f $f) $T/m2_${C}_nofill/data/; done; done
cd $TE && .trackeval_env/bin/python scripts/run_mot_challenge.py --GT_FOLDER data/gt/dancetrack/val --TRACKERS_FOLDER $T \
  --TRACKERS_TO_EVAL SF0_fill SAb_fill m2_F0_nofill m2_Ab_nofill --BENCHMARK dancetrack --SPLIT_TO_EVAL val \
  --DO_PREPROC False --SKIP_SPLIT_FOL True --METRICS HOTA CLEAR Identity --USE_PARALLEL False > $T/trackeval.log 2>&1 || stop "TrackEval failed"
grep -E "^(HOTA|CLEAR|Identity): |^COMBINED" $T/trackeval.log
cd $T && $PY $R/paired_boot3.py SF0_fill SAb_fill m2_F0_nofill SF0_fill m2_Ab_nofill SAb_fill > $T/paired_boot_fill.txt || stop "bootstrap failed"
cat $T/paired_boot_fill.txt
cd $R && $PY objscore_bins_fill.py > objscore_bins_fill.txt || stop "objscore bins failed"
cat objscore_bins_fill.txt
log "all done"; echo done > $R/chain_fill.status
