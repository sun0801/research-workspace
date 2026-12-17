#!/usr/bin/env bash
# Continue a main training from a resume directory (train/make_resume_dir.py) with the misfire stop criterion off
# (config ptr_<mode>_noabort.yaml; 12/17 user decision). Same checks as train_lane.sh; the code hash is logged.
# Usage: bash resume_lane.sh <gpu (PCI order)> <mode: resid_all|last1> <resume run dir>
set -u
G=$1; MODE=$2; RUN=$3
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr
export PYTHON_BIN=$M/.venv-sam2/bin/python PYTHONPATH=$W
cd $W
NAME=$($PYTHON_BIN -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
SM=$($PYTHON_BIN -c "import sam2, os; print(os.path.dirname(sam2.__file__))")
[ "$SM" = "$W/sam2" ] || { echo "stop: sam2 imported from $SM"; exit 1; }
[ "$(git rev-parse --short HEAD)" = 7c18048 ] || { echo "stop: HEAD is not 7c18048"; exit 1; }
[ -f $RUN/resume_from.json ] && [ -f $RUN/checkpoints/checkpoint.pt ] || { echo "stop: not a resume directory"; exit 1; }
CODE=$( (git diff; git ls-files --others --exclude-standard | grep -v "^results$" | sort | xargs cat) | sha256sum | cut -c1-16)
echo "host $(hostname) gpu $G (PCI order): $NAME | mode $MODE (resume, misfire abort off) | HEAD 7c18048 | code $CODE | $(date)"
echo "$(date +%H:%M:%S) run directory $RUN | $(cat $RUN/resume_from.json | tr -d '\n ')"
bash experiments/short_clip/train.sh ptr_${MODE}_noabort $RUN
RC=$?
echo "$(date +%H:%M:%S) train exit $RC $RUN"
