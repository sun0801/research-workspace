#!/usr/bin/env bash
# Spec 2026-11-17 (12/09) 4.3 / 8: evaluate a run trained on 141 (align worktree) once it has finished normally.
# Usage (141, align worktree root): eval_chain_141run.sh RUN COND CARRY_GPU RESET_GPU
#   after_run.sh (check_run_done) -> sha256 of checkpoint_10.pt / manifest / config into the log ->
#   COND carry (--save-predictions) on CARRY_GPU and COND-reset1 on RESET_GPU (queue_eval.sh: lock per GPU, after
#   the GPU is free; the two run in parallel when the GPUs differ, one after the other when they are the same)
set -u
RUN="$1"; COND="$2"; GC="$3"; GR="$4"
D="$(cd "$(dirname "$0")" && pwd)"; L="$PWD/runs/short_clip/align_logs"
log() { echo "$(date '+%F %T') $*" | tee -a "$L/chain_eval_$COND.log"; }
bash experiments/short_clip/after_run.sh "$RUN" true 2>&1 | tee -a "$L/chain_eval_$COND.log"
[ "${PIPESTATUS[0]}" = "0" ] || { log "STOP: $RUN did not finish normally"; exit 1; }
log "sha256: $(cd "$RUN" && sha256sum checkpoints/checkpoint_10.pt manifest.json config_resolved.yaml | awk '{print substr($1,1,12), $2}' | tr '\n' ' ')"
if [ "$GC" = "$GR" ]; then
  bash "$D/queue_eval.sh" "$PWD" "$GC" "$L/eval_141g${GC}_$COND.log" "${COND}|$RUN/checkpoints/checkpoint_10.pt|--save-predictions" \
       "${COND}-reset1|$RUN/checkpoints/checkpoint_10.pt|--reset-every-frame"
else
  bash "$D/queue_eval.sh" "$PWD" "$GR" "$L/eval_141g${GR}_${COND}r.log" "${COND}-reset1|$RUN/checkpoints/checkpoint_10.pt|--reset-every-frame" &
  bash "$D/queue_eval.sh" "$PWD" "$GC" "$L/eval_141g${GC}_$COND.log" "${COND}|$RUN/checkpoints/checkpoint_10.pt|--save-predictions"
  wait
fi
log "evaluations of $COND done"
