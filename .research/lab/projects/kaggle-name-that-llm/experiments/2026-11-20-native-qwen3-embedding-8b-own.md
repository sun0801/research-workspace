---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [experiment, gpu, qwen3-embedding-8b, lora, license-clean, native]
spec: specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md
---

# native Qwen3-Embedding-8B expertの自前学習（実験ログ）

[承認spec](../specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md)に従う。

## ライセンスの根拠

- Qwen3-Embedding-8B: Apache 2.0（Kaggle Model `qwen-lm/qwen-3-embedding/Transformers/8b` v1、local cache `artifacts/model-cache/candidate08-qwen3-embedding-8b-kaggle-v1`、READMEのlicense表記 apache-2.0）
- Open Pool v15: CC-BY-SA-4.0／competition data: CC BY-SA 4.0／runner・configは自前コード
- 元のnative重み・token列・OOF参照・外部データは読まない（runnerは設定値の記録だけを使う）。

## runner実装（2026-11-21 00:00–00:10 JST）

- 新規 `src/gpu_native_q8_openpool_lora.py`、config `configs/gpu20-native-qwen3-embedding-8b-openpool-v15.json`、互換検査 `scripts/check_native_q8_export.py`（Kaggle repo commitは下記）。既存runnerは変更なし。
- モード: `--pilot`（GPUごと）、`--stage1`（共有warmup。torchrunでdata parallel可、勾配はrank間でall-reduce）、`--stage2 --fold K`（stage1 exportから開始し、held-out foldをloaderと同じwindow・calibration式で評価してexport）。checkpointは25 updateごと、SIGTERMで安全停止、`--resume`。
- 特徴・LoRA・保存名は`native_q8.py`の`NativeQ8`に合わせた（depth (3,…,36)の最終token、36層目はL2正規化、depthごとfp32 LayerNorm、plain/centered head、LoRA A/B fp32、キー`encoder.backbone.base_model.model.<module>.lora_{A,B}.default.weight`）。
- specからの追加の実装上の違い（記録）:
  - Stage 2のcentered CEは、group内の他の行の特徴をno-gradで先に計算し、自行だけ勾配を通したgroup平均で中心化する（行ごとにbackwardするmicro batch 1の制約のため）。group sizeが2〜18のときだけ適用（loaderの`eligible`と同じ範囲）。
  - 学習の入力はloaderの最初のwindow（instruction＋本文を511 tokenで切って`<|endoftext|>`）。長文の2番目以降のwindowは推論・評価でのみ使う。
  - schedulerはlinear warmup 10%（元の種類は記録なし）。
- tokenizer: local cache（Kaggle版）は`add_special_tokens=True`で`<|endoftext|>`を付けない。loaderの`assert tokenizer('')==[151643]`は、推論用に同梱する`base/`のtokenizer設定に依存する。学習側は`add_special_tokens=False`＋手動付与でloaderの`windows()`と同じtoken列になるため影響なし。Kaggle資産化の際に、EOS post-processor付きのtokenizer設定（公式Apache 2.0版）を同梱する必要がある（未対応・要確認）。

## pilot（2026-11-21 00:06–00:25 JST）

- Host142 GPU0（A4000）: 1回目はrunner内のtokenizer検査（上記）で開始前に停止→検査を`<|endoftext|>`のID一致に変更。2回目は資源gate通過だが計時が初回呼び出しのみで過大（`pilot-135ac6e4-superseded-cold-timing.json`として保全）。実データ16行のwarm計時を追加して3回目: finite logits/loss/gradients、peak 8,160 MiB＋reserve 4,096 / 16,376 MiB、warm 0.914 s/row（平均164 token）。
- loader互換: pilot後の自前trainablesを`scripts/check_native_q8_export.py`で検査し、524キーの名前・形・fp32・有限性がすべて一致（`match: true`）。
- Host141 GPU1・GPU2（A4000）: model cacheを転送（sha256全ファイル一致）、runner/configもsha256一致。両GPUでpilot pass（peak 8,160 MiB）、warm 1.22 / 1.18 s/row（Host141はHost142より遅い）。
- 見積もり（15%余裕込み、Open Pool 212,623行×2 epoch）: Stage 1はHost142 GPU0単独で約124 h、Host141 GPU1＋GPU2のworld 2で約81 h。Stage 2は1 foldあたり約1.6 h。
- **world 2でも72 hを超えるため、specに従い本学習（Stage 1）の前にユーザーへ報告する。** Stage 1は未開始。

## Stage 1開始（2026-11-21 00:18 JST）

- ユーザーが約81 hの見積もりを承認（00:17 JST頃）。Host141 tmux `native-q8-stage1-141`、`torchrun --standalone --nproc_per_node 2`、`CUDA_VISIBLE_DEVICES=GPU-51b57ca0…,GPU-48a73ba5…`、`--stage1 --long-fit-reported`。log `artifacts/gpu20-native-qwen3-embedding-8b-openpool-v15/stage1.log`。
- Stage 1 pool: 212,506行（全official promptの近似一致の和集合11 group・117行を除外）、3,321 update/epoch × 2 epoch（実効batch 64、rankごと32行）。開始時の使用VRAMは各GPU約7.9 GB。
- DDPの勾配集約は新規実装のため、最初のcheckpoint（25 update）で速度・lossの有限性・両rankの稼働を確認する。
- 00:42 JST: 初回checkpoint step 25/6,642（15:37:16Z）、mean loss 2.982（有限、ln 18≈2.89にlabel smoothing込みで開始直後相当）、両rank稼働（GPU1/2各8.4 GB、空き7.6 GB）、`stop_requested=false`。stage1_planから約16.6分/25 update＝約39.7 s/update（初回load込み）。この速度なら残り約73 h（11/24 01時台）。定常速度は次のcheckpointで確認する。
- 01:13 JST: step 75（16:10:13Z）、loss 2.982→2.882→2.788と低下。定常速度は25 updateあたり986–994 s＝**約39.5 s/update**（rankあたり32行で1.23 s/行、pilot計時と整合）。残り6,567 updateで約72 h、完了見込み11/24 01時台（Stage 2はその後）。VRAM空き7.6 GBで安定。
- 03:49 JST: step 275（18:44:08Z）。step 175以降の25 update間隔は1,230–1,240 sで安定し、**約49.3 s/update**（step 75までの約39.5 sより25%遅い）。両rank・GPU0のQwen14 fold0とも稼働中で、Host141のload averageは3.0、他のcompute processはない。原因は未特定（行の長さの偏り、またはGPU0との同居による帯域の競合が候補）。この速度が続くと残り6,367 updateで約87 h、完了見込みは11/24 18時台（承認時の81 h見込みより約6 h遅い）。

- 2026-11-21 14:05 JST: Scheduled Host141 poll confirms `native-q8-stage1-141` and both torchrun ranks remain active on the configured GPU1+GPU2 UUIDs. Stage1 reached step 1,100/6,642, mean loss `1.8007262`, `stop_requested=false`. The last three 25-step intervals averaged 44.21 s/update (latest interval 49.6 s); with 5,542 Stage1 updates remaining, the provisional estimate is about 78.3 h including 15% margin, before the unmeasured Stage2. GPU1/GPU2 use 8,393/8,391 MiB; Host141 `MemAvailable` is 99,360,092 kB, safely above 16 GiB. No process or GPU allocation was changed.
- 2026-11-21 14:41 JST: Scheduled Host141 poll: Stage1 is at step 1,125/6,642, mean loss `1.7930592`, `stop_requested=false`, with both DDP ranks active on their pinned UUIDs. The latest 25-step interval took about 49.7 s/update; 5,517 Stage1 updates remain, projecting ~87.6 h including 15% margin, before unmeasured Stage2. GPU1/GPU2 use 8,393/8,391 MiB; Host141 `MemAvailable` is 99,378,780 kB. No job or GPU allocation changed.


## Stage2 fold0開始（2026-11-24）

- 13:27 JST: Stage1 final exportの互換性・GPU1 UUID・pilot VRAM/reserve gate・Host141 RAM/disk gateを確認後、tmux `native-q8-stage2-fold0-141-gpu1`で`--stage2 --fold 0`を開始。Host142はKaggleに使わず、GPU0予約を維持。
- 13:30–13:42 JST polls: process/tmuxはactive。model shard load完了、competition data 2,699行・Open Pool 212,623行・fold0 train 2,159 / validation 540・120 groups / 30 updates per epochの`stage2_plan`を記録。GPU1使用8,415 MiB（pilot peak 8,160 MiB + reserve 4,096 MiBは16,376 MiB以下）、Host141 `MemAvailable` 121,015,272 kB。training step/logit/BAはまだ未出力。fold0 BA<.60ならfold継続せず報告。
- 再開時は同一tmuxと`stage2-fold0.log`、`fold0/latest.json`を確認し、二重起動しない。

- 2026-11-24 14:11 JST diagnostic: existing Stage2 PID `1062745`/tmux remains active on pinned GPU1; process elapsed about 41 min, CPU ~99%, GPU1 8,415 MiB at 28% utilization. `stage2-fold0.log` still ends at `stage2_plan`, and no fold0 checkpoint is present. Runner saves every 25 optimizer updates (30 updates/epoch); a group update performs detached and gradient forwards over its rows, so this can still be before the first checkpoint. Do not restart or stop; recheck on the next 30-minute poll.

- 2026-11-24 14:45 JST: Stage2 fold0 checkpoint `step-000030`, epoch 1/2, `mean_loss=2.07649796`; optimizer step 25 was loss `2.13653803`. Both finite. First 25 updates took ~41m45s (100.2 s/update); last 5 took 8m22s (100.4 s/update). `latest.json` points to step 30; process PID `1062745` remains running on GPU1. Live GPU1 use 8,417 MiB, pilot peak 8,160 MiB + 4,096 reserve = 12,256/16,376 MiB; Host141 `MemAvailable` 120,891,640 kB. With 30 updates remaining and validation still pending, provisional fold0 result ETA is ~15:55 JST including 15% margin. Do not start folds 1–4 before fold0 BA; gate is `.60`.

- 2026-11-24 15:02 JST: fold0 reached optimizer step 50/60, epoch 2, mean loss `1.73199177` (step 25→50 averaged ~100.3 s/update). Existing PID `1062745` is still active on the pinned GPU1 UUID. GPU1 use 8,417 MiB; Host141 `MemAvailable` ~115.3 GiB; no resource-gate violation. Validation/BA has not run yet. Continue the existing job; do not start folds 1–4 until BA is at least `.60`.

- 2026-11-24 15:12 JST: fold0 finished all 60 updates and validation. `summary.json` reports BA `.66481481`, plain-only `.63518519`, 540 rows/540 windows, gate `pass` (`.60` threshold). Step 50→60 took 1,012 s (~101.2 s/update); mean loss ended at `1.65084542`. PID `1062745` exited; all Host141 GPUs were idle and `MemAvailable` was 123,012,744 kB. This clears the spec gate for folds 1–4.
- 2026-11-24 15:14–15:18 JST: first fold1 launch failed before GPU allocation (missing required `--model-path`); a corrected attempt on Host141 GPU0 was rejected by the runner's approved-UUID allowlist (`GPU1/GPU2` only). Both short launch-error logs are preserved as `stage2-fold1-launch-fail-missing-model-path.log` and `stage2-fold1-launch-fail-unregistered-gpu0.log`; no runner/config gate was changed. Fold1 then started on approved Host141 GPU1 UUID `GPU-51b57ca0-53ca-3266-7105-efc692a6c834` (PID `1077745`), and fold2 on approved GPU2 UUID `GPU-48a73ba5-62ab-e9ff-b15b-e4eceae66c58` (PID `1078185`). Each run uses the fixed config/model path and its own fold log. After both starts, GPU1/GPU2 use was 7,703/183 MiB (GPU2 was in shard-loading), GPU0 remained idle at 171 MiB, and Host141 `MemAvailable` was 120,152,672 kB (~114.5 GiB). Pilot peak + 4,096 MiB reserve is 12,256/16,376 MiB per A4000. Fold3/4 remain unstarted until one approved GPU is free.
- 2026-11-24 15:19 JST: confirmed both folds 1/2 have completed model loading and reached their own `stage2_plan` (120 groups, 30 updates/epoch, 540 validation rows); PIDs remain `1077745`/`1078185`. GPU1/GPU2 use 7,995/7,993 MiB with 64%/35% utilization; Host141 `MemAvailable` 118,976,304 kB (~113.5 GiB). Both remain within the pilot+reserve and host RAM gates; no other approved GPU is free for folds 3/4 yet.
- 2026-11-24 15:20 JST: fold0 `oof.npz` contains `ids (540,)`, `plain/centered/logp (540,18)`, `bias (18,)`, and `labels (18,)`; all numeric arrays are finite. Ran `scripts/check_native_q8_export.py` on fold0 `step-000060/trainables.safetensors` against the cached Qwen3-Embedding-8B config: 524 expected/found keys, no missing/extra/bad shape/dtype/non-finite entries, `match: true`. The checker uses the meta device; it did not use the two GPUs training folds 1/2.
- 2026-11-24 16:31 JST scheduled poll: PIDs `1077745`/`1078185` remain active on the pinned GPU1/GPU2 UUIDs. Both folds reached optimizer step 30/60 (epoch 1 complete); `latest.json` points to `step-000030`. Fold1 mean loss is `2.07855409`, fold2 `2.11487076`; peak reserved VRAM is 8,186/8,184 MiB. Live use is 8,421/8,419 MiB and Host141 `MemAvailable` is 118,717,712 kB (~113.2 GiB), within both resource gates. Continue these jobs unchanged; folds3/4 await an approved GPU becoming free.
- 2026-11-24 17:00 JST scheduled poll: both processes remain active on the same pinned GPUs and reached step 50/60 (epoch 2); `latest.json` points to `step-000050`. Fold1 mean loss is `1.73325081`, fold2 `1.78621530`; `stop_requested=false`. GPU1/GPU2 use is 8,421/8,419 MiB, Host141 `MemAvailable` 118,820,492 kB (~113.3 GiB). Both remain within resource gates; validation and BA have not yet run. No approved GPU is free for folds3/4.
- 2026-11-24 17:31 JST: folds1/2 exited normally after Stage2 validation. Fold1 BA `.674074` (plain-only `.662963`), fold2 BA `.711111` (plain-only `.681481`); each has 540 validation rows and `gate=pass`. Both GPU1/GPU2 were idle at 15 MiB, Host141 `MemAvailable` 123,024,128 kB (~117.3 GiB), artifacts filesystem had 6.2 TiB free. Strict submission `58814764` remained `PENDING`; rate guard passed (5h 82%, weekly 52%).
- 2026-11-24 17:32 JST: after a fresh Host141 UUID/free-memory/RAM/disk/process/lock check, started Stage2 fold3 on GPU1 UUID `GPU-51b57ca0-53ca-3266-7105-efc692a6c834` (PID `1095387`, tmux `native-q8-stage2-fold3-141-gpu1`) and fold4 on GPU2 UUID `GPU-48a73ba5-62ab-e9ff-b15b-e4eceae66c58` (PID `1095392`, tmux `native-q8-stage2-fold4-141-gpu2`), using the unchanged approved config/model path. At 17:33 both remained active; GPU1/GPU2 used 7,703/7,703 MiB and Host141 `MemAvailable` was 118,931,440 kB (~113.5 GiB). This is within the measured peak plus 4,096 MiB reserve and host RAM gate. Logs show model/data initialization with no error; training plan is not yet emitted. Host142 remains unused for Kaggle.
- 2026-11-24 17:37 JST independent CPU OOF check: joined saved predictions by ID to `data/train.csv` and the registered `GroupKFold` `folds.parquet` (GPU jobs untouched). Folds0/1/2 each have 540 unique IDs exactly matching the held-out fold, label order matches all 18 classes, and logits are finite. Recomputed macro recall matches `summary.json` for both combined and plain-only predictions: fold0 `.664814815`/`.635185185`, fold1 `.674074074`/`.662962963`, fold2 `.711111111`/`.681481481`.
- 2026-11-24 18:01 JST scheduled poll: fold3/4 PIDs `1095387`/`1095392` remain active and reached `stage2_plan`; folds have 2,159/2,160 train rows, 120 groups, 30 updates/epoch, and 540/539 validation rows. First checkpoint has not been written yet. GPU1/GPU2 use 8,413/8,419 MiB and Host141 `MemAvailable` is 118,835,368 kB (~113.4 GiB), within the pilot-plus-reserve and RAM gates. Strict ref `58814764` remains `PENDING`; rate guard passes (5h 81%, weekly 52%).
- 2026-11-24 18:31 JST scheduled poll: folds3/4 remain active at optimizer step 30/60 (epoch 1); `latest.json` points to `step-000030`. Mean loss is `2.08223117`/`2.09095861`; peak reserved VRAM is 8,178/8,184 MiB. Current use is 8,413/8,419 MiB and Host141 `MemAvailable` 118,753,512 kB (~113.3 GiB), within both resource gates; `stop_requested=false`. Strict ref `58814764` is still `PENDING`; rate guard passes (5h 97%, weekly 51%).
- 2026-11-24 19:04 JST scheduled poll: folds3/4 remain active at step 50/60 (epoch 2), with `latest.json` at `step-000050`. Mean loss is `1.73798430`/`1.74599908`; peak reserved VRAM remains 8,178/8,184 MiB. Current GPU use is 8,413/8,419 MiB, Host141 `MemAvailable` 118,701,184 kB (~113.3 GiB), and both `stop_requested=false`. Submission `58814764` remains `PENDING`; rate guard passes (5h 96%, weekly 51%).
- 2026-11-24 19:33 JST: folds3/4 completed Stage2 successfully; BA `.681481481`/`.691890166`, plain-only `.637037037`/`.645210728`, 540/539 rows, both `gate=pass`. Host141 GPUs1/2 are idle at 15 MiB and `MemAvailable` is 123,003,568 kB (~117.3 GiB).
- 2026-11-24 19:36 JST independent CPU validation of all five folds: each OOF has unique IDs exactly matching the registered held-out fold, correct 18-class order, and finite `plain`/`logp`; each fold’s saved BA and plain-only BA exactly match independent macro-recall recomputation. Concatenated OOF covers all 2,699 official train IDs exactly once: combined BA `.684643301`, plain-only BA `.652403679`. This passes the spec’s CV non-degeneration screen; the next authorized step is packaging the native weights as a private Dataset and checking the `.704` self-Q14 + native-share-0.40 Notebook preview/runtime.
- 2026-11-24 19:40 JST: CPU/meta-device `scripts/check_native_q8_export.py <fold trainables.safetensors> <Qwen3-Embedding config.json>` was run for folds0–4; each returned `match: true` with 524/524 keys, no missing/extra/bad-shape/dtype/non-finite entries. Loader audit found that `.704`'s `native_q8.py` expects calibration under `models.qwen8`, while the trainer exports the same fixed values at top level; the private Dataset builder will wrap these unchanged values under the expected key. The loader also requires small Qwen base files under `base/`; package these from the Apache-licensed base. Kaggle CLI skips directories by default, so package the hierarchy into one tar file and extract it in the private Notebook's working directory.

- 2026-11-24 20:03 JST: Private Dataset v1 readback is `Ready`/private, CC BY-SA 4.0, and the Kaggle file listing confirms the unpacked `native-assets/` hierarchy including all five fold artifacts and base assets. Prepared `notebooks/ntl-alex704-q14-own-native-q8/` from the strict GLM-free self-Q14 baseline: only the self-trained native Q8 component is added at fixed share `.40`; the source's other blend settings remain. Builder checks private/offline metadata, Dataset attachment, mount assertions, and cleared outputs. Python compilation and structural inspection passed. No push or submission: the permissive `.721` preview is still RUNNING, and this candidate awaits its own preview/runtime gate. The 3-row readback failure for `vocab.json` remains an API readback issue; Kaggle's file listing confirms the file exists in the Dataset.

- 2026-11-24 20:10 JST: refreshed Kaggle competition state immediately before push: Public leader `.813`, 6,933 teams; Notebook-only/offline, 9-hour CPU/GPU cap, 5 submissions/day and 2 final selections remain. GPU quota is 4.68/30 h used, 25.32 h remaining. Pushed private T4/offline candidate version 1 (`suntree0801/ntl-alex704-q14-own-native-q8`) with the own native Dataset attached. Kaggle generated URL slug `suntree0801/strict-alex704-qwen14-own-native-q8` from the title and warned it differs from metadata ID; status by the returned URL is `QUEUED`. Existing permissive `.721` session was not changed. No competition submission yet.

## 2026-11-25 fixed Mistral addition screen

- Compared the existing native Q8 Stage2 OOF (`softmax(logp)`) with the existing Mistral OOF (`softmax(logits)`) using the fixed `0.75 * P_native + 0.25 * P_Mistral` blend. The five fold files aligned exactly by ID and row order, class order matched all 18 sorted labels, and all 2,699 rows were covered once across the same registered prompt-grouped split.
- Native-only BA was `.684643`; fixed blend BA was `.680572` (delta `−.004072`). Fold deltas were mixed, with the blend lower on three folds. This is a CPU screen of the two components only, not an OOF estimate for the submitted `.667` Notebook, whose self-Q14 parent predictions are unavailable in this split. Do not prioritize a native-only Mistral combination; this result does not directly rule out a separate Public LB check on the full `.667` Notebook.
- Native OOF files were read from Host141 onto Host142 `/tmp` without GPU use. Transfer check: `sha256sum -c native-oof.sha256` — 一致; first-eight prefixes: fold0 `42718b40`, fold1 `dc900c07`, fold2 `fc5e7127`, fold3 `ffcab2e7`, fold4 `747550e4`.

## 2026-11-25 fixed OLMo addition transfer screen

- Compared the registered native Q8 Stage2 primary OOF with the existing five-fold OLMo primary OOF using a fixed `0.75 * P_native + 0.25 * P_OLMo` probability blend. All 2,699 IDs, prompt IDs, true labels, and fold assignments matched the official training data; logits were finite and probabilities normalized. No GPU was used.
- Native-only BA was `.684643`; OLMo-only BA `.582727`; fixed blend BA `.686503` (delta `+.001859`). Prompt-grouped paired bootstrap (2,000 replicates, seed 42) gives 95% CI `[−.007027, +.011124]`, so the primary screen is **uncertain**, not an adoption result.
- 2026-11-25 21:10 JST: repeated with the submitted candidate's exact operator, `argmax(native logp + 0.25 * OLMo log-softmax)`. BA was `.686508` (delta `+.001864`); prompt-paired 95% CI `[−.007407,+.011126]`, 2,000 replicates/seed 42. This is also uncertain and remains a transfer screen, not an OOF estimate for the `.667` parent.
- This is only a component-transfer screen: the current `.667` Notebook's self-Q14 parent predictions are unavailable in these OOFs, and this probability-space blend is not identical to its logit-space OLMo add-on. Do not tune the share from this screen. The actual `.667` + OLMo Notebook submission ref `58878374` remains the direct LB check and was last observed `PENDING` at 20:42 JST; continue the 30-minute status cadence.

## 2026-11-25 fixed Qwen reader transfer screens

- On the same 2,699-row, 150-prompt primary split, evaluated the existing Qwen3-8B and Qwen3-1.7B Open Pool v15 OOF logits with the fixed add-on `argmax(native logp + 0.25 * candidate log-softmax)`. All IDs, prompts, labels, and fold assignments matched official `train.csv`; values were finite. CPU only; no re-training or coefficient tuning.
- Qwen3-8B alone BA was `.566431`; native-only `.684643` became `.682789` with the fixed add-on (delta `−.001854`, 2,000 prompt-paired bootstrap 95% CI `[−.010753,+.006678]`, seed 42).
- Qwen3-1.7B alone BA was `.545662`; the same fixed add-on yielded `.679093` (delta `−.005551`, 95% CI `[−.015185,+.004074]`). Do not prioritize either addition to the native-only blend.
- These are component-transfer screens, not OOF estimates for the `.667` strict Notebook because its self-Q14 parent OOF is unavailable here. Keep the pending `.667` + OLMo/Mistral Public LB checks as direct evidence for those exact composites.
