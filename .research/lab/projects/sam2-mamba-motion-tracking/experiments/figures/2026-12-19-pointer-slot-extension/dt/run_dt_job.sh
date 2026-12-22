#!/usr/bin/env bash
# One DanceTrack val sequence of the pointer-slot spec (2026-12-19) on 141, worktree _slot at b2c8afa.
# Usage: bash run_dt_job.sh <gpu (PCI order)> <exp row name> <seq> <N|-> <M|->
#   N: --max_obj_ptrs (- = omit), M: --obj_ptr_tpos_max_frames (- = omit). Row names: check_default, check_16-16,
#   pilot_N16 ..., pre_<row>, <row>. Output: $M/runs/pointer_slot_20261219/dancetrack/<row>/sam2_small/,
#   stats $R/stats/<row>_<seq>.json, log $R/logs/dt_<row>_<seq>.log, exit code $R/logs/rc_<row>_<seq>.
#   Prints one line "end <row> <seq> exit <rc> ... <check_job result>". An existing finished job is not re-run.
set -u
G=$1; ROW=$2; SEQ=$3; N=$4; MF=$5
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_slot
R=$M/runs/pointer_slot_20261219
D=$R/scripts/dt
PY=$M/.venv-sam2/bin/python
cd $W
[ "$(git rev-parse --short HEAD)" = b2c8afa ] || { echo "stop: _slot is not at b2c8afa"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "stop: _slot has tracked changes"; exit 1; }
GI=$(nvidia-smi -i $G --query-gpu=index,name,uuid --format=csv,noheader)
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
CINFO=$(PYTHONPATH=$W $PY -c "import hashlib, os, torch; from sam2 import _C; f=os.path.realpath(_C.__file__); print(f, hashlib.sha256(open(f,'rb').read()).hexdigest()[:16])") \
  || { echo "stop: sam2._C cannot be loaded"; exit 1; }
CK=$(md5sum $W/checkpoints/sam2.1_hiera_small.pt | cut -c1-32)
[ "$CK" = 51713b3d1994696d27f35f9c6de6f5ef ] || { echo "stop: checkpoint md5 $CK"; exit 1; }
OUT=$R/dancetrack/$ROW/sam2_small; ST=$R/stats/${ROW}_${SEQ}.json
JL=$R/logs/dt_${ROW}_${SEQ}.log; RCF=$R/logs/rc_${ROW}_${SEQ}
PTRS=${N/-/16}; TPOS=${MF/-/none}
if [ -f $RCF ] && $PY $D/check_job.py $SEQ $OUT $ST $JL $(cat $RCF) $PTRS $TPOS > /dev/null; then
  echo "skip $ROW $SEQ (already complete)"; exit 0; fi
EXTRA=""; [ "$N" != - ] && EXTRA="$EXTRA --max_obj_ptrs $N"; [ "$MF" != - ] && EXTRA="$EXTRA --obj_ptr_tpos_max_frames $MF"
echo "$(date +%m/%d\ %H:%M:%S) start $ROW $SEQ | host $(hostname) gpu [$GI] torch $NAME | thr 0 | bf16 | _C $CINFO | ckpt md5 $CK | args:$EXTRA"
mkdir -p $OUT $R/stats $R/logs
T0=$(date +%s)
PYTHONPATH=$W $PY $D/run_m1m2.py 0 $ST -- \
  scripts/main_inference_mot.py --video_folder $M/data/DanceTrack/val/val/ --sequence $SEQ --model_name small --mode sam2 \
  --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name pointer_slot_20261219/$ROW $EXTRA > $JL 2>&1
RC=$?
echo $RC > $RCF
RES=$($PY $D/check_job.py $SEQ $OUT $ST $JL $RC $PTRS $TPOS)
echo "$(date +%m/%d\ %H:%M:%S) end $ROW $SEQ exit $RC $(( $(date +%s) - T0 ))s host $(hostname) gpu$G $RES"
