#!/usr/bin/env bash
# 12/17: P0 (row P-SAM2 of 12/11) re-run on RTX A4000 only, DanceTrack val 25 sequences (pointer-mamba spec, 4th ed.;
# change from the spec agreed 12/17: P0 is re-run on A4000 instead of reusing the 12/11 rows). Same code path as 12/11:
# _dt worktree at 9419a8f, run_m1m2.py (threshold 0) and check_job.py copied unchanged from
# figures/2026-12-11-method1-plus-method2-small/.
#
# Usage: bash run_p0_lane.sh <gpu (PCI order)> <queue file>
#   A lane takes whole sequences; it claims a sequence with mkdir $R/claims/<seq> (lanes on one host share it).
#   Output: $M/results/pointer_mamba_20261217/P0/sam2_small/, logs in $R/logs/. Finished jobs are skipped on a rerun.
set -u
G=$1; QUEUE=$2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
unset M2_ADAPTER_STATE_OFFLOAD
D=$(cd "$(dirname "$0")" && pwd)
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_dt
R=$M/results/pointer_mamba_20261217/P0
PY=$M/.venv-sam2/bin/python
THR=0
cd $W
[ "$(git rev-parse --short HEAD)" = 9419a8f ] || { echo "stop: _dt is not at 9419a8f"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "stop: _dt has tracked changes"; exit 1; }
NAME=$($PY -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
CINFO=$(PYTHONPATH=$W $PY -c "import hashlib, os, torch; from sam2 import _C; f=os.path.realpath(_C.__file__); print(f, hashlib.sha256(open(f,'rb').read()).hexdigest()[:16])") \
  || { echo "stop: sam2._C cannot be loaded"; exit 1; }
CK=$(md5sum $W/checkpoints/sam2.1_hiera_small.pt | cut -c1-32)
[ "$CK" = 51713b3d1994696d27f35f9c6de6f5ef ] || { echo "stop: checkpoint md5 $CK"; exit 1; }
echo "host $(hostname) gpu $G (PCI order): $NAME | thr $THR | autocast bfloat16 | _C $CINFO | ckpt md5 $CK | $(date)"
mkdir -p $R/claims $R/logs
OUT=$R/sam2_small
for SEQ in $(cat $QUEUE); do
  mkdir $R/claims/$SEQ 2>/dev/null || continue
  echo "$(hostname) gpu$G $NAME" > $R/claims/$SEQ/where
  JL=$R/logs/log_P-SAM2_${SEQ}.txt; RCF=$R/logs/rc_P-SAM2_${SEQ}
  mkdir -p $OUT
  echo "$(date +%H:%M:%S) start P-SAM2 $SEQ"
  PYTHONPATH=$W $PY $D/run_m1m2.py $THR $OUT/${SEQ}_objscore_bins.json -- \
    scripts/main_inference_mot.py --video_folder ./data/DanceTrack/val/val/ --sequence $SEQ --model_name small --mode sam2 \
    --autocast_dtype bfloat16 --no_video --save_candidate_debug --exp_name pointer_mamba_20261217/P0 > $JL 2>&1
  RC=$?
  echo $RC > $RCF
  ST=$($PY $D/check_job.py P-SAM2 $SEQ $OUT $JL $RC)
  echo "$(date +%H:%M:%S) end P-SAM2 $SEQ exit $RC host $(hostname) gpu$G $NAME $ST"
done
echo "done lane host $(hostname) gpu $G: $(date)"
