#!/usr/bin/env bash
# Main training of the pointer-mamba spec (4th ed.): config ptr_<mode>.yaml (10 epochs x 774 = 7,740 updates, val-25
# at start and every 2 epochs, misfire monitor every 500 updates), the real command (experiments/short_clip/train.sh),
# _ptr worktree code with the main repo's venv (PYTHONPATH = the worktree), output in the main repo's runs/.
# Usage: bash train_lane.sh <gpu (PCI order)> <mode: token|resid_all>
set -u
G=$1; MODE=$2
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
CODE=$( (git diff; git ls-files --others --exclude-standard | grep -v "^results$" | sort | xargs cat) | sha256sum | cut -c1-16)
echo "host $(hostname) gpu $G (PCI order): $NAME | mode $MODE | HEAD 7c18048 | code $CODE | $(date)"
RUN=$M/runs/pointer_mamba_20261217/$MODE/$(date +%Y%m%dT%H%M%S%z)_7c18048
echo "$(date +%H:%M:%S) run directory $RUN"
bash experiments/short_clip/train.sh ptr_$MODE $RUN
RC=$?
echo "$(date +%H:%M:%S) train exit $RC $RUN"
