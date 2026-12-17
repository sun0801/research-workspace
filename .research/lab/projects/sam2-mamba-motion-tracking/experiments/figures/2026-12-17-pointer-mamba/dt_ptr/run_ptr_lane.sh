#!/usr/bin/env bash
# 12/17 pointer-mamba spec (4th ed.) 9.: DanceTrack val rows on RTX A4000 through the pointer branch (_ptr worktree,
# feat/pointer-mamba from dev 7c18048 plus the uncommitted pointer-Mamba changes; the DanceTrack path of 12/11 is
# unchanged in dev). Same settings as the P0 re-run (dt_p0/run_p0_lane.sh): threshold 0 (run_m1m2.py), bf16
# autocast, fill-hole post-processing (_C), --mode sam2 (no SAMURAI selection).
#
# Usage: bash run_ptr_lane.sh <gpu (PCI order)> <queue file> <row> [checkpoint]
#   row: P0off (P0 through the new entry with the Mamba off, reproduction check) | lastvis ("no Mamba") |
#        token | token_hist15 | resid_all | last1 (the last four need the trainer checkpoint)
#   Lanes claim whole sequences with mkdir $R/claims/<seq>; output $M/results/pointer_mamba_20261217/<row>/.
set -u
G=$1; QUEUE=$2; ROW=$3; CKPT=${4:-}
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr
R=$M/results/pointer_mamba_20261217/$ROW
PY=$M/.venv-sam2/bin/python
THR=0
case "$ROW" in
  P0off) EXTRA="--ptr_mode off"; WANT=none;;
  lastvis) EXTRA="--ptr_mode lastvis"; WANT=lastvis;;
  token|resid_all|last1) EXTRA="--trainer_checkpoint $CKPT"; WANT=$ROW;;
  token_hist15) EXTRA="--trainer_checkpoint $CKPT --ptr_mode token_hist15"; WANT=token_hist15;;
  *) echo "stop: unknown row $ROW"; exit 1;;
esac
cd $W
[ "$(git rev-parse --short HEAD)" = 7c18048 ] || { echo "stop: _ptr HEAD is not 7c18048"; exit 1; }
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
CINFO=$(PYTHONPATH=$W $PY -c "import hashlib, os, torch; from sam2 import _C; f=os.path.realpath(_C.__file__); print(f, hashlib.sha256(open(f,'rb').read()).hexdigest()[:16])") \
  || { echo "stop: sam2._C cannot be loaded"; exit 1; }
CK=$(md5sum $W/checkpoints/sam2.1_hiera_small.pt | cut -c1-32)
[ "$CK" = 51713b3d1994696d27f35f9c6de6f5ef ] || { echo "stop: checkpoint md5 $CK"; exit 1; }
CODE=$( (git diff; for f in sam2/modeling/pointer_mamba.py scripts/main_inference_mot.py training/mose_adapter_eval.py; do cat $f; done) | sha256sum | cut -c1-16)
TCK=""; [ -n "$CKPT" ] && TCK="| trainer ckpt $CKPT md5 $(md5sum $CKPT | cut -c1-32)"
echo "host $(hostname) gpu $G (PCI order): $NAME | row $ROW | thr $THR | autocast bfloat16 | _C $CINFO | ckpt md5 $CK | code $CODE $TCK | $(date)"
mkdir -p $R/claims $R/logs
OUT=$R/sam2_small
for SEQ in $(cat $QUEUE); do
  mkdir $R/claims/$SEQ 2>/dev/null || continue
  echo "$(hostname) gpu$G $NAME" > $R/claims/$SEQ/where
  JL=$R/logs/log_${ROW}_${SEQ}.txt; RCF=$R/logs/rc_${ROW}_${SEQ}
  mkdir -p $OUT
  echo "$(date +%H:%M:%S) start $ROW $SEQ"
  PYTHONPATH=$W $PY $D/run_m1m2.py $THR $OUT/${SEQ}_objscore_bins.json -- \
    scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name small --mode sam2 \
    --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name pointer_mamba_20261217/$ROW $EXTRA > $JL 2>&1
  RC=$?
  echo $RC > $RCF
  ST=$($PY $D/check_job.py $ROW $SEQ $OUT $JL $RC)
  PT=$($PY $D/check_ptr_run.py $OUT/${SEQ}_run.json $SEQ $WANT 2>&1 | tail -1)
  echo "$(date +%H:%M:%S) end $ROW $SEQ exit $RC host $(hostname) gpu$G $NAME $ST $PT"
done
echo "done lane host $(hostname) gpu $G row $ROW: $(date)"
