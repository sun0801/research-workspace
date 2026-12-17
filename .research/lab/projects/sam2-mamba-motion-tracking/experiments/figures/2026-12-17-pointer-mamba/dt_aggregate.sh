#!/usr/bin/env bash
# DanceTrack aggregation of the pointer-mamba rows (spec 4th ed., 9.), on 142 after every lane is done:
# 1. copy the rows' outputs of 141 (and 143 if used) to 142 (rsync, then md5 of every .txt compared);
# 2. re-check every job (check_job.py, and check_ptr_run.py for the pointer rows), write the allocation table
#    (sequence -> host / GPU per row, from claims/<seq>/where);
# 3. TrackEval (HOTA CLEAR Identity, as 12/11's aggregate.sh) on the given rows; paired bootstrap (boot_ptr.py);
#    ID recovery (id_recovery.py).
# Usage: bash dt_aggregate.sh ROW [ROW ...]   (P0 = the A4000 re-run; others as run_ptr_lane.sh)
set -u
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=$M/results/pointer_mamba_20261217
TE=/mnt/HDD10TB-2/aburatani/TrackEval
PY=$M/.venv-sam2/bin/python
stop() { echo "STOP: $*"; exit 1; }
ROWS="$*"
SEQS=$(tr -d '\r' < $M/data/DanceTrack/testing_set.txt)
for H in 141 143; do
  for ROW in $ROWS; do
    ssh $H "test -d $R/$ROW" 2>/dev/null || continue
    rsync -a --ignore-existing $H:$R/$ROW/ $R/$ROW/ || stop "rsync $H $ROW"
    ssh $H "cd $R/$ROW && find . -name '*.txt' -o -name '*.json' -o -name '*.csv' | sort | xargs md5sum" > /tmp/ptr_agg_$H.md5
    (cd $R/$ROW && md5sum -c --quiet /tmp/ptr_agg_$H.md5) || stop "md5 differs after copying $ROW from $H"
  done
done
n=0; bad=0
: > $D/allocation.txt
for S in $SEQS; do
  line="$S"
  for ROW in $ROWS; do
    OUT=$R/$ROW/sam2_small
    if [ "$ROW" = P0 ]; then RJ=P-SAM2; LOG=$R/P0/logs/log_P-SAM2_$S.txt; RC=$(cat $R/P0/logs/rc_P-SAM2_$S 2>/dev/null || echo none)
    else RJ=$ROW; LOG=$R/$ROW/logs/log_${ROW}_$S.txt; RC=$(cat $R/$ROW/logs/rc_${ROW}_$S 2>/dev/null || echo none); fi
    st=$($PY $D/dt_ptr/check_job.py $RJ $S $OUT $LOG $RC)
    if [ "$ROW" != P0 ]; then
      W=$ROW; [ "$ROW" = P0off ] && W=none
      pt=$($PY $D/dt_ptr/check_ptr_run.py $OUT/${S}_run.json $S $W); case "$pt" in ptr-ok*) ;; *) st="$st $pt";; esac
    fi
    n=$((n+1)); [ "$st" = complete ] || { bad=$((bad+1)); echo "$ROW $S $st"; }
    line="$line | $ROW $(cat $R/$ROW/claims/$S/where 2>/dev/null || echo NONE)"
  done
  echo "$line" >> $D/allocation.txt
done
echo "checked $n jobs, not complete $bad"; [ $bad = 0 ] || stop "incomplete jobs"
grep -q NONE $D/allocation.txt && stop "sequence without GPU allocation"
awk -F'|' '{for(i=2;i<=NF;i++) if($i !~ /A4000/) bad=1} END{exit bad}' $D/allocation.txt || stop "a job not on an RTX A4000"
T=$R/trackeval25; mkdir -p $T
for ROW in $ROWS; do
  rm -rf $T/$ROW; mkdir -p $T/$ROW/data
  for S in $SEQS; do ln -sf $R/$ROW/sam2_small/$S.txt $T/$ROW/data/$S.txt; done
done
cd $TE && .trackeval_env/bin/python scripts/run_mot_challenge.py --GT_FOLDER data/gt/dancetrack/val --TRACKERS_FOLDER $T \
  --TRACKERS_TO_EVAL $ROWS --BENCHMARK dancetrack --SPLIT_TO_EVAL val \
  --DO_PREPROC False --SKIP_SPLIT_FOL True --METRICS HOTA CLEAR Identity --USE_PARALLEL False > $T/trackeval.log 2>&1 || stop "TrackEval failed"
grep -E "^COMBINED" $T/trackeval.log | head -20
$PY $D/boot_ptr.py $T $ROWS > $D/paired_boot.txt || stop "bootstrap failed"
cat $D/paired_boot.txt
ARGS=""; for ROW in $ROWS; do ARGS="$ARGS $ROW=$R/$ROW/sam2_small"; done
BOOT=""; for P in token-P0 token-token_hist15 token-lastvis resid_all-P0 last1-P0; do
  a=${P%%-*}; b=${P#*-}; case " $ROWS " in *" $a "*) case " $ROWS " in *" $b "*) BOOT="$BOOT $P";; esac;; esac; done
$PY $D/id_recovery.py --rows $ARGS --out $D/id_recovery.json --boot $BOOT > $D/id_recovery.txt || stop "id_recovery failed"
cat $D/id_recovery.txt
echo "aggregate done $(date)"
