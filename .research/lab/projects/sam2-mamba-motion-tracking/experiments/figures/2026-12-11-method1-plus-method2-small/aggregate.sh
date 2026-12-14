#!/usr/bin/env bash
# After both lanes of run_lane.sh are done: re-check all 150 jobs (6 rows x 25 sequences) with check_job.py, write the
# GPU allocation table, run TrackEval (HOTA CLEAR Identity, as m2_small_20261210_fill/chain_fill.sh) on the 6 rows and
# the paired bootstrap (boot_m1m2.py) and the object-score bins. Outputs next to this script and in $R/trackeval25/.
set -u
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=$M/results/m1m2_small_20261211
TE=/mnt/HDD10TB-2/aburatani/TrackEval
PY=$M/.venv-sam2/bin/python
stop() { echo "STOP: $*"; exit 1; }
SEQS=$(tr -d '\r' < $M/data/DanceTrack/testing_set.txt)
n=0; bad=0
: > $D/allocation.txt
for S in $SEQS; do
  echo "$S $(cat $R/claims/$S/kind 2>/dev/null || echo NONE)" >> $D/allocation.txt
  for ROW in P-SAM2 P-KF P-M1 P-M2 P-KFM2 P-M12; do
    case "$ROW" in P-SAM2|P-M2) MODE=sam2;; P-KF|P-KFM2) MODE=samurai;; *) MODE=samurai_mamba_stateful;; esac
    OUT=$R/$ROW/${MODE}_small
    st=$($PY $D/check_job.py $ROW $S $OUT $R/logs/log_${ROW}_$S.txt "$(cat $R/logs/rc_${ROW}_$S 2>/dev/null || echo none)")
    n=$((n+1)); [ "$st" = complete ] || { bad=$((bad+1)); echo "$ROW $S $st"; }
  done
done
echo "checked $n jobs, not complete $bad"; [ $n = 150 ] && [ $bad = 0 ] || stop "not 150 complete jobs"
grep -c . $D/allocation.txt; grep -q NONE $D/allocation.txt && stop "sequence without GPU allocation"
T=$R/trackeval25; mkdir -p $T
for ROW in P-SAM2 P-KF P-M1 P-M2 P-KFM2 P-M12; do
  case "$ROW" in P-SAM2|P-M2) MODE=sam2;; P-KF|P-KFM2) MODE=samurai;; *) MODE=samurai_mamba_stateful;; esac
  mkdir -p $T/$ROW/data
  for S in $SEQS; do ln -sf $R/$ROW/${MODE}_small/$S.txt $T/$ROW/data/$S.txt; done
done
cd $TE && .trackeval_env/bin/python scripts/run_mot_challenge.py --GT_FOLDER data/gt/dancetrack/val --TRACKERS_FOLDER $T \
  --TRACKERS_TO_EVAL P-SAM2 P-KF P-M1 P-M2 P-KFM2 P-M12 --BENCHMARK dancetrack --SPLIT_TO_EVAL val \
  --DO_PREPROC False --SKIP_SPLIT_FOL True --METRICS HOTA CLEAR Identity --USE_PARALLEL False > $T/trackeval.log 2>&1 || stop "TrackEval failed"
grep -E "^COMBINED" $T/trackeval.log | head -20
$PY $D/boot_m1m2.py $T > $D/paired_boot.txt || stop "bootstrap failed"
cat $D/paired_boot.txt
echo "aggregate done $(date)"
