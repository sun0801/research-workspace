#!/usr/bin/env bash
# Block until nvidia-smi GPU $1 (all A4000 on 141, so PCI order = nvidia-smi order) has no compute process and
# uses < 500 MiB for 3 checks in a row (60 s apart). Prints the time it became free.
G="$1"; n=0
while [ $n -lt 3 ]; do
  uuid=$(nvidia-smi -i "$G" --query-gpu=uuid --format=csv,noheader)
  procs=$(nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader | grep -c "$uuid")
  mem=$(nvidia-smi -i "$G" --query-gpu=memory.used --format=csv,noheader,nounits)
  if [ "$procs" = "0" ] && [ "$mem" -lt 500 ]; then n=$((n+1)); else n=0; fi
  sleep 60
done
echo "$(date '+%F %T') GPU $G free"
