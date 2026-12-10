#!/usr/bin/env bash
# Usage: queue_eval.sh REPO GPU LOG JOB [JOB ...]  — one evaluation lane per GPU at a time (flock on
# /tmp/align_gpu<GPU>.lock), started only when the GPU is free (wait_gpu_free.sh), then eval_lane.sh.
D="$(cd "$(dirname "$0")" && pwd)"
REPO="$1"; GPU="$2"; LOG="$3"; shift 3
exec flock "/tmp/align_gpu$GPU.lock" bash -c 'D="$1"; GPU="$2"; shift 2; bash "$D/wait_gpu_free.sh" "$GPU"; bash "$D/eval_lane.sh" "$@"' _ "$D" "$GPU" "$REPO" "$GPU" "$LOG" "$@"
