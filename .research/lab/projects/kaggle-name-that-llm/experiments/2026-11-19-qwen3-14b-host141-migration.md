# Qwen3-14B Host141 migration and full fit (2026-11-19)

## User-approved operating revision

Followed the 2026-11-19 revision in [the approved Qwen spec](../specs/2026-11-18-qwen3-14b-own-adapter-spec.md): move fold0 to Host141 with `--resume`, start full-data training on a distinct A4000 before fold0 completes, stop the full fit at a checkpoint if fold0 BA is below `.58`, and keep Host142 GPUs unused.

## Fold0 checkpoint and resume gate

- Host142 PID `1578367` received SIGTERM after the next optimizer boundary. The runner saved and exited at `step-008179`; Host142 GPU1 was released.
- Transferred model cache, checkpoint, config, runner, data, folds and run metadata to Host141. The transfer manifest verified 35/35 entries; the model-cache manifest verified 16/16. No full hashes are reproduced here.
- On Host141, `--resume` was attempted with the registered Host141 GPU0 UUID. The runner rejected it because `CUDA_VISIBLE_DEVICES` must equal the checkpoint's registered Host142 UUID (`GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`). It exited before starting training; checkpoint remained unchanged. No UUID or checkpoint check was bypassed. Host141 fold0 is therefore not running, and its BA is not yet available.

## Host141 pilot and full-data run

- Full-fit config is pinned to Host141 GPU1 UUID `GPU-51b57ca0-53ca-3266-7105-efc692a6c834`; the training recipe matches fold0, with only host/GPU/lock metadata differing. Host141 GPU0 and GPU2 were idle. `MemAvailable` was about 116 GiB before launch, above the 16 GiB combined floor.
- Host141 pilot passed the resource gate: one 447-token microbatch took 5.912 s; peak reserved VRAM was 10,700 MiB, with 5,041 MiB free afterward and 4,096 MiB reserved. The pilot manifest check returned **一致** with `sha256sum -c artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15-fullfit-host141-gpu1/pilot-SHA256SUMS`; config prefix `ec5e9bb1`, runner prefix `cf9a8fd9`.
- Started full-data training in tmux `qwen14b-fullfit-gpu1` on 2026-11-19 21:59:52 JST (PID `162831`). The full-fit BA guard is in tmux `qwen14b-fold0-ba-guard` and will send SIGTERM only to this PID if a fold0 summary below `.58` appears. If the summary is at least `.58`, the run continues.
- At startup, GPU1 used about 10.6 GiB and Host141 `MemAvailable` was about 110 GiB; both remain within the approved gate. The first optimizer checkpoint is recorded below.
- Pilot timing is one microbatch, not one accumulated optimizer update. The pilot-only projection was 23,926 updates and 2,928,266 s including 15% overhead (about 813.4 h / 33.9 days); this is superseded as the primary forecast by the first full-fit progress window below.
- 2026-11-19 22:09 JST: PID `162831` remained active. The first checkpoint logged step 25 at 22:07:52 with mean loss `3.095503`; free VRAM was 5,007 MiB and `MemAvailable` 110.57 GiB. From `final_fit_data` at 22:00:29 to this event was 443 s including model initialization and checkpoint save, so the first-window average is at most 17.72 s/update. If sustained, that gives a rough upper-bound projection of about 135.4 h with 15% overhead. Exact steady-state rate awaits the interval between later checkpoints. Fold0 summary is still absent.

- 2026-11-19 22:38 JST: Host141 poll confirmed PID `162831` still active on GPU1 UUID `GPU-51b57ca0-53ca-3266-7105-efc692a6c834`; GPU0 and GPU2 were idle. `MemAvailable` was 115,960,392 kB (about 110.6 GiB). Full-fit optimizer checkpoints advanced every 25 updates: step 50 at 22:14:26, step 75 at 22:20:56, step 100 at 22:27:29, step 125 at 22:33:59. The latest 100→125 window was 390.4 s, or 15.62 s/optimizer update. Pilot peak reserved VRAM 10,700 MiB + 4,096 MiB reserve = 14,796 MiB, below the 16,376 MiB GPU capacity; the running process had about 5,004 MiB free at the poll. The approved schedule has 23,926 total updates (stage1 23,626; stage2 300); from step 125, the remaining 23,801 updates project to about 103.2 h at the observed rate, or about 118.7 h with the 15% planning margin (rough completion 2026-11-24 21:25 JST from the 22:38 poll). This remains a projection, not a measured total runtime.
- Fold0 remains at transferred checkpoint step 8179. The Host141 `--resume` rejection is unchanged: runner requires the checkpoint's registered Host142 UUID. No restart was attempted on another UUID and no check was bypassed; therefore there is still no Host141 fold0 step rate or BA. The `.58` full-fit guard is active, but has no fold0 summary to evaluate. Host142 remains unused.

## Current status

Full fit is running on Host141 GPU1 and has reached step 125; the latest measured interval is 15.62 s/optimizer update and the buffered remaining estimate is about 118.7 h. Fold0 is safely checkpointed and transferred but cannot resume under the current UUID check; no fold0 BA or Host141 fold0 step rate is available. Host142 GPUs remain unused. The full-fit guard is waiting for the fold0 summary.
