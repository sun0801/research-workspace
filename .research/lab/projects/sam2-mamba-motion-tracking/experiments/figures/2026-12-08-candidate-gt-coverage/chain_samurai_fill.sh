#!/usr/bin/env bash
# SAMURAI re-run with the fill-hole post-processing (12/9): wait for the 4 lanes, copy the 141 outputs into samurai_tiny/ (md5 checked), check that all
# 25 sequences are complete, run TrackEval (same settings as before) on the new run next to the two 5/20 SAMURAI
# outputs, then the candidate table (analyze_samurai_rerun.py). Writes chain_samurai.status.
set -u
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/samurai_fill_20261209
PY=$M/.venv-sam2/bin/python
TE=/mnt/HDD10TB-2/aburatani/TrackEval
log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
stop() { log "STOP: $*"; echo "STOP: $*" > $R/chain_samurai.status; exit 1; }
echo running > $R/chain_samurai.status
lanes_done() {
  grep -q "^done lane" $R/lane_142.log 2>/dev/null || return 1
  for l in 141g0 141g1 141g2; do ssh 141 "grep -q '^done lane' $R/lane_$l.log" || return 1; done
}
log "waiting for the lanes"
until lanes_done; do sleep 120; done
log "all lanes done"
grep -h "INCOMPLETE\|stop" $R/lane_142.log && stop "incomplete on 142"
grep -l "Skipping the post-processing" $R/log_*.txt && stop "post-processing skipped on 142"
ssh 141 "grep -l 'Skipping the post-processing' $R/log_*.txt" && stop "post-processing skipped on 141"
ssh 141 "grep -h 'INCOMPLETE\|stop' $R/lane_141g*.log" && stop "incomplete on 141"
mkdir -p $R/from141
scp -q "141:$R/samurai_tiny/*" $R/from141/ || stop "scp outputs failed"
L=$(cd $R/from141 && md5sum * | sort -k2); Rm=$(ssh 141 "cd $R/samurai_tiny && md5sum * | sort -k2")
[ "$L" = "$Rm" ] || stop "md5 differ"
for f in $R/from141/*; do [ -e $R/samurai_tiny/$(basename $f) ] && stop "name clash $(basename $f)"; cp $f $R/samurai_tiny/; done
scp -q "141:$R/lane_141g*.log" "141:$R/log_dancetrack*.txt" $R/from141/ || stop "scp logs failed"
n=0; for S in $(tr -d '\r' < $M/data/DanceTrack/testing_set.txt); do
  [ -s $R/samurai_tiny/$S.txt ] && [ $(wc -l < $R/samurai_tiny/${S}_candidate_debug.csv) -gt 1 ] || stop "$S missing"
  L1=$R/log_$S.txt; [ -f $L1 ] || L1=$R/from141/log_$S.txt
  grep -q "finished iterator normally" $L1 || stop "$S did not finish"; n=$((n+1)); done
log "$n sequences complete"
T=$R/trackeval; mkdir -p $T/samurai_fill/data $T/samurai_rerun_nofill/data $T/samurai_poster/data
for S in $(tr -d '\r' < $M/data/DanceTrack/testing_set.txt); do
  ln -sf $R/samurai_tiny/$S.txt $T/samurai_fill/data/$S.txt
  ln -sf $M/results/samurai_rerun_20261208/samurai_tiny/$S.txt $T/samurai_rerun_nofill/data/$S.txt
  ln -sf $TE/data/trackers/dancetrack/val/my_samurai_model/data/$S.txt $T/samurai_poster/data/$S.txt
done
cd $TE && .trackeval_env/bin/python scripts/run_mot_challenge.py --GT_FOLDER data/gt/dancetrack/val --TRACKERS_FOLDER $T \
  --TRACKERS_TO_EVAL samurai_fill samurai_rerun_nofill samurai_poster --BENCHMARK dancetrack --SPLIT_TO_EVAL val --DO_PREPROC False \
  --SKIP_SPLIT_FOL True --METRICS HOTA CLEAR Identity --USE_PARALLEL False > $T/trackeval.log 2>&1 || stop "TrackEval failed"
grep -E "^(HOTA|CLEAR|Identity): |^COMBINED" $T/trackeval.log
for S in $(tr -d '\r' < $M/data/DanceTrack/testing_set.txt); do
  echo "$S $(diff $M/results/samurai_rerun_20261208/samurai_tiny/$S.txt $R/samurai_tiny/$S.txt | grep -c '^>')/$(wc -l < $R/samurai_tiny/$S.txt)"
done > $R/diff_vs_nofill.txt
awk '{split($2,a,"/"); c+=a[1]; n+=a[2]} END{print "changed lines vs 12/08 (no fill):", c "/" n}' $R/diff_vs_nofill.txt
cd $M/runs/2026-12-08-candidate-gt-coverage && $PY analyze_samurai_fill.py > /dev/null || stop "analyze failed"
log "all done"; echo done > $R/chain_samurai.status
