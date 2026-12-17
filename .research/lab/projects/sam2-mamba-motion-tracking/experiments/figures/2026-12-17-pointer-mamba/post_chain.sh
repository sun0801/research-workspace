#!/usr/bin/env bash
# After the main training (pointer-mamba spec 4th ed., 9.): one GPU worker that waits for the trainings it needs,
# checks them (train/check_train_done.py; an incomplete run stops the worker, nothing of it is evaluated), and then
# runs its jobs in order. Jobs are claimed (DanceTrack: per sequence by run_ptr_lane.sh; MOSE / branch diagnosis:
# per job with mkdir), so several workers on one host share them. Every job on an RTX A4000 (the lanes check it).
#
# Usage: bash post_chain.sh <gpu (PCI order)> <job> [<job> ...]
#   job: dt:<row> | mose:<row> | bdiag:<tuning|fit>
#   row: token | token_hist15 (checkpoint of token) | resid_all | last1
# The training runs are the ones of this host's runs/pointer_mamba_20261217/<mode>/ (one run per mode).
set -u
G=$1; shift
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr
PY=$M/.venv-sam2/bin/python
RUNS=$M/runs/pointer_mamba_20261217
RES=$M/results/pointer_mamba_20261217
CL=$RUNS/post_claims; mkdir -p $CL
log() { echo "$(date +%m/%d\ %H:%M:%S) [$(hostname) gpu$G] $*"; }

ckpt_of() {  # row -> training mode, waits for that run and checks it; prints the checkpoint path
  local mode=$1; [ "$mode" = token_hist15 ] && mode=token
  # a run continued with the misfire stop criterion off (12/17, user decision) replaces the original run
  local run tl
  run=$(ls -d $RUNS/${mode}_resume/2026* 2>/dev/null | head -1)
  if [ -n "$run" ]; then tl=$(ls $RUNS/logs/resume_*_$mode.log | head -1)
  else run=$(ls -d $RUNS/$mode/2026* 2>/dev/null | head -1); tl=$(ls $RUNS/logs/train_*_$mode.log 2>/dev/null | head -1); fi
  [ -n "$run" ] && [ -n "$tl" ] || { log "STOP: no run of $mode on this host" >&2; return 1; }
  until grep -q "train exit" $tl; do sleep 300; done
  local st; st=$($PY $D/train/check_train_done.py $run $tl)
  if [ ! -f $CL/checked_$mode ]; then log "check $mode $run: $st" >&2; echo "$st" > $CL/checked_$mode; fi
  case "$st" in train-complete*) echo $run/checkpoints/checkpoint.pt;; *) log "STOP: $mode not complete" >&2; return 1;; esac
}

log "worker start: jobs $* | $(nvidia-smi -i $G --query-gpu=name --format=csv,noheader 2>/dev/null)"
for J in "$@"; do
  kind=${J%%:*}; arg=${J#*:}
  case $kind in
    dt)
      CK=$(ckpt_of $arg) || continue
      log "dt $arg start (ckpt $CK md5 $(md5sum $CK | cut -c1-32))"
      bash $D/dt_ptr/run_ptr_lane.sh $G $D/dt_ptr/queue_all.txt $arg $CK
      log "dt $arg lane done";;
    mose)
      CK=$(ckpt_of $arg) || continue
      mkdir $CL/mose_$arg 2>/dev/null || { log "mose $arg claimed by another worker"; continue; }
      log "mose $arg start (ckpt $CK md5 $(md5sum $CK | cut -c1-32))"
      bash $D/mose/run_mose_row.sh $G $arg $CK
      log "mose $arg done";;
    bdiag)
      CK=$(ckpt_of token) || continue
      mkdir $CL/bdiag_$arg 2>/dev/null || { log "bdiag $arg claimed by another worker"; continue; }
      log "bdiag $arg start (ckpt $CK md5 $(md5sum $CK | cut -c1-32))"
      (cd $W && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G PYTHONPATH=$W \
        $PY $D/branch_diag.py --trainer-checkpoint $CK --split $arg --out $RES/branch_diag/$arg.jsonl)
      log "bdiag $arg exit $?";;
    *) log "unknown job $J";;
  esac
done
log "worker done"
