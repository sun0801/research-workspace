#!/usr/bin/env bash
# Spec 2026-11-17 (12/09) 4.3 / 8: evaluate a run trained on 142 once it has finished normally.
# Usage (142, SAM2 repo root): eval_chain_142run_v2.sh RUN COND LOGDIR [141 CHECKOUT]
#   1. after_run.sh: wait for the training of RUN to exit; continue only if check_run_done passes
#   2. copy checkpoints/checkpoint_10.pt, manifest.json, config_resolved.yaml to 141 (align worktree, same relative
#      path) and compare the three sha256
#   3. 141 GPU 2: COND-reset1 (queue_eval.sh: lock per GPU, after the GPU is free)
#   4. 142 GPU 0: COND carry with --save-predictions (queue_eval.sh)
set -u
RUN="$1"; COND="$2"; L="$3"
W=/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/sam2-mamba-motion-tracking/experiments/figures/2026-12-09-alignment-p0
A="${4:-/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_align}"  # 141 checkout for the reset1 evaluation
log() { echo "$(date '+%F %T') $*" | tee -a "$L/chain_eval_$COND.log"; }
bash experiments/short_clip/after_run.sh "$RUN" true 2>&1 | tee -a "$L/chain_eval_$COND.log"
[ "${PIPESTATUS[0]}" = "0" ] || { log "STOP: $RUN did not finish normally"; exit 1; }
ssh 141 "mkdir -p $A/$RUN/checkpoints"
scp -q "$RUN/manifest.json" "$RUN/config_resolved.yaml" "141:$A/$RUN/" && scp -q "$RUN/checkpoints/checkpoint_10.pt" "141:$A/$RUN/checkpoints/"
H142=$(cd "$RUN" && sha256sum checkpoints/checkpoint_10.pt manifest.json config_resolved.yaml)
H141=$(ssh 141 "cd $A/$RUN && sha256sum checkpoints/checkpoint_10.pt manifest.json config_resolved.yaml")
[ "$H142" = "$H141" ] || { log "STOP: sha256 differ on 141"; exit 1; }
log "copied to 141, sha256 equal: $(echo "$H142" | awk '{print substr($1,1,12), $2}' | tr '\n' ' ')"
JOB="${COND}-reset1|$RUN/checkpoints/checkpoint_10.pt|--reset-every-frame"
ssh 141 "cd $A && tmux new-session -d -s align_eval_${COND}_r1 $(printf '%q' "bash runs/short_clip/align_logs/scripts/queue_eval.sh $A 2 $A/runs/short_clip/align_logs/eval_141g2_${COND}.log $(printf '%q' "$JOB"); exec bash")"
log "141 GPU 2 lane for ${COND}-reset1 queued (tmux align_eval_${COND}_r1)"
bash $W/queue_eval.sh "$PWD" 0 "$L/eval_142g0_$COND.log" "${COND}|$RUN/checkpoints/checkpoint_10.pt|--save-predictions"
log "142 GPU 0 lane for $COND done"
