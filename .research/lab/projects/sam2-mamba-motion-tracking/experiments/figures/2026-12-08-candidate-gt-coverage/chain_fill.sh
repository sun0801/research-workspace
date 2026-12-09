#!/usr/bin/env bash
# 12/09: wait for the 5 lanes of run_lane_fill.sh, check no lane skipped the post-processing, copy the 141 outputs to
# from141/ (md5), compare with the 12/2 threshold-0 outputs (how many lines changed), TrackEval the new and old runs
# (25 seqs each; 0041/0094 from the PRO 4500), then the candidate table (analyze_m2.py -> summary_m2_fill.md).
set -u
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
R=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt/results/m2_tiny_20261209_fill
O=$M/results/m2_tiny_20261126
TE=/mnt/HDD10TB-2/aburatani/TrackEval
PY=$M/.venv-sam2/bin/python
log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
stop() { log "STOP: $*"; echo STOP > $R/chain_fill.status; exit 1; }
echo running > $R/chain_fill.status
lanes_done() {
  for l in 142 pro; do grep -q "^done lane" $R/lane_fill_$l.log 2>/dev/null || return 1; done
  for l in 141g0 141g1 141g2; do ssh 141 "grep -q '^done lane' $R/lane_fill_$l.log" || return 1; done
}
log "waiting for the lanes"
until lanes_done; do sleep 120; done
log "all lanes done"
grep -h "INCOMPLETE\|stop" $R/lane_fill_142.log $R/lane_fill_pro.log && stop "incomplete on 142"
ssh 141 "grep -h 'INCOMPLETE\|stop' $R/lane_fill_141g*.log" && stop "incomplete on 141"
grep -l "Skipping the post-processing" $R/log_*.txt && stop "post-processing skipped on 142"
ssh 141 "grep -l 'Skipping the post-processing' $R/log_*.txt" && stop "post-processing skipped on 141"
log "no post-processing skip in any log"
for C in T0_fill TBS_fill; do
  mkdir -p $R/from141/$C/sam2_tiny
  scp -q "141:$R/$C/sam2_tiny/*" $R/from141/$C/sam2_tiny/ || stop "scp $C failed"
  L=$(cd $R/from141/$C/sam2_tiny && md5sum * | sort -k2)
  Rm=$(ssh 141 "cd $R/$C/sam2_tiny && md5sum * | sort -k2")
  [ "$L" = "$Rm" ] || stop "md5 differ for $C"
  log "$C from 141: $(echo "$L" | wc -l) files, md5 match"
done
scp -q "141:$R/lane_fill_141g*.log" "141:$R/log_*_fill_*.txt" $R/from141/ || stop "scp logs failed"
# 25 seqs per run into a TrackEval folder
T=$R/trackeval; mkdir -p $T
pick() {  # <root> <cond-dir-without-suffix> <seq> -> path of <seq>.txt
  local suf=""; case "$3" in dancetrack0041|dancetrack0094) suf="_pro4500";; esac
  for b in $1 $1/from141; do [ -f $b/$2$suf/sam2_tiny/$3.txt ] && { echo $b/$2$suf/sam2_tiny/$3.txt; return; }; done
  return 1
}
echo "seq cond changed_lines/lines" > $R/diff_vs_thr0.txt
for S in $(tr -d '\r' < $M/data/DanceTrack/testing_set.txt); do
  for C in T0 TBS; do
    mkdir -p $T/${C}_fill/data $T/${C}_thr0/data
    N=$(pick $R ${C}_fill $S) || stop "missing ${C}_fill $S"
    P=$(pick $O ${C}_thr0 $S) || stop "missing ${C}_thr0 $S"
    ln -sf $N $T/${C}_fill/data/$S.txt; ln -sf $P $T/${C}_thr0/data/$S.txt
    echo "$S $C $(diff $P $N | grep -c '^>')/$(wc -l < $N)" >> $R/diff_vs_thr0.txt
  done
done
awk 'NR>1{split($3,a,"/"); c[$2]+=a[1]; n[$2]+=a[2]} END{for(k in c) print "changed lines vs 12/2", k, c[k] "/" n[k]}' $R/diff_vs_thr0.txt
cd $TE && .trackeval_env/bin/python scripts/run_mot_challenge.py --GT_FOLDER data/gt/dancetrack/val --TRACKERS_FOLDER $T \
  --TRACKERS_TO_EVAL T0_fill TBS_fill T0_thr0 TBS_thr0 --BENCHMARK dancetrack --SPLIT_TO_EVAL val --DO_PREPROC False \
  --SKIP_SPLIT_FOL True --METRICS HOTA CLEAR Identity --USE_PARALLEL False > $T/trackeval.log 2>&1 || stop "TrackEval failed"
grep -E "^(HOTA|CLEAR|Identity): |^COMBINED" $T/trackeval.log
cd $M/runs/2026-12-08-candidate-gt-coverage && M2_R=$M/results/m2_tiny_20261209_fill M2_TAG=_fill M2_OUT=summary_m2_fill.md \
  M2_NOTE="、穴埋めの後処理あり（12/09 回し直し）" $PY analyze_m2.py > /dev/null || stop "analyze_m2.py failed"
log "all done"; echo done > $R/chain_fill.status
