#!/usr/bin/env bash
# Pilot of the pointer-mamba spec (4th ed., 8.): the real training command with stop_after_steps 20
# (configs pilot_ptr_<mode>.yaml), optionally preceded by the worst-case measurement (check_pointer_mamba.py worst).
# Runs in the _ptr worktree with the main repo's venv (PYTHONPATH = the worktree), output in the main repo's runs/.
# Usage: bash pilot_lane.sh <gpu (PCI order)> <mode: token|resid_all|last1> [worst]
set -u
G=$1; MODE=$2; WORST=${3:-}
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G
M=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2
W=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_ptr
export PYTHON_BIN=$M/.venv-sam2/bin/python PYTHONPATH=$W
cd $W
NAME=$($PYTHON_BIN -c "import torch; print(torch.cuda.get_device_name(0))" 2>/dev/null)
case "$NAME" in *A4000*) ;; *) echo "stop: not an RTX A4000 ($NAME)"; exit 1;; esac
SM=$($PYTHON_BIN -c "import sam2, os; print(os.path.dirname(sam2.__file__))")
[ "$SM" = "$W/sam2" ] || { echo "stop: sam2 imported from $SM"; exit 1; }
CODE=$( (git diff; git ls-files --others --exclude-standard | grep -v "^results$" | sort | xargs cat) | sha256sum | cut -c1-16)
echo "host $(hostname) gpu $G (PCI order): $NAME | mode $MODE | HEAD $(git rev-parse --short HEAD) | code $CODE | $(date)"
OUT=$M/runs/pointer_mamba_20261217
if [ "$WORST" = worst ]; then
  echo "$(date +%H:%M:%S) worst-case measurement"
  $PYTHON_BIN training/check_pointer_mamba.py --out $OUT/checks/worst_$(hostname)_g$G --checks worst --modes token,resid_all 2>&1 \
    | grep -v "Warning\|pynvml"
  echo "$(date +%H:%M:%S) worst-case exit ${PIPESTATUS[0]}"
fi
RUN=$OUT/pilot_$MODE/$(date +%Y%m%dT%H%M%S%z)_$(git rev-parse --short HEAD)
echo "$(date +%H:%M:%S) pilot run directory $RUN"
bash experiments/short_clip/train.sh pilot_ptr_$MODE $RUN
echo "$(date +%H:%M:%S) pilot exit $? $RUN"
