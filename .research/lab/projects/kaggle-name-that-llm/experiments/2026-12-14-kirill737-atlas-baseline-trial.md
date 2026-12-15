---
date: 2026-12-14
project: kaggle-name-that-llm
tags: [permissive-candidate, public-notebook, atlas, medal-baseline]
---

# Kirill V27 `.737` permissive baseline

## Decision and selection

Following the user-approved **目標の改訂（2026-12-14）**, the objective is the Public medal zone (copper estimate `.733`, silver `.735`), not first place. Select one permissive `.737` lineage as insurance before any strict candidate.

Selected parent: [Kirill Tymchishin, “LoRA + GLM | Exact Prompt Matching in 2^18 Sets”](https://www.kaggle.com/code/kirilltym/lora-glm-exact-prompt-matching-in-2-18-sets?scriptVersionId=381952214), **V27**, scriptVersionId/ref `381952214`. Kaggle MCP reports the source version's session `COMPLETE`; the source metadata lists T4, GPU enabled, internet disabled. The source code gives V1 a hard wall-time deadline of 8.8 hours, 12 minutes below the official 9-hour cap. This is a source-configured budget, not an independently measured end-to-end runtime.

Score evidence: Public BA **`.737`**, reported by the notebook author. In the author's follow-up [“Which vote changed the score?”](https://www.kaggle.com/code/kirilltym/glm-kimi-atlas-which-vote-changed-the-score), the exact V27 link is listed as the `.737` run; the narrative states adding the ATLAS pair vote moved Public BA from `.733` to `.737`. This is stronger provenance than Kozykappa V42, which describes itself as a separate experiment based on a `.737` baseline and says its own score must be measured separately. The `.737` figure remains author-reported, not our reproduction.

## Rules and dependencies

The 12/14 Rules page was re-read before the fork. Section 6(a) allows External Data that is publicly available, equally accessible to all participants and free; 6(b) permits external data/models unless prohibited by the Host, subject to reasonable access. Source inputs are attached Kaggle public datasets/models and one public Notebook source, with internet disabled at runtime. The 12/14 policy revision allows public competition Notebook assets with `Other` or blank license fields when they meet the public/free-access rule; therefore this is **permissive**, not strict. No paid API is called.

V27 source metadata lists these 11 Dataset sources:

- `teddybrown414/glm53-user-prefix-likelihood-ntl-train`
- `lightningv08/ntl-olmo2-native24-final-inference-assets`
- `siddhantrajhans/name-that-llm-pipeline-code`
- `sanpier/ntl-classlm-gpt4`
- `nuridudak/ntl-q14-lora-v4`
- `lumibee/ntl-prefixb-full-115`
- `nishantdahal/ntl-handwriting-blend`
- `dhruvtibarewal/nlm-l24-adapters-v5`
- `jinghengwu/ntl-flash-iq3xxs-segs`
- `jinghengwu/ntl-glm53-iq3xxs-segs-a`
- `jinghengwu/ntl-glm53-iq3xxs-segs-b`

It lists 12 model variations: `alexchilton/llama-3-1-8b-base/Transformers/default/1`; six `rameshln/ntl-glm53-int4-store/PyTorch/int4-g64-p{1,2,3,4,5,6}/1`; `qwen-lm/qwen-3/Transformers/{4b-base,8b-base,14b-base}/1`; `qwen-lm/qwen-3-embedding/Transformers/8b/1`; and `qwen-lm/qwen2.5/Transformers/14b/1`. The single Notebook source is `estopadilla/ntl-glm-prefix-ab`; competition source is `name-that-llm`. The parent source does not use the network during inference.

Dataset metadata was readable for the two relevant policy examples: `nuridudak/ntl-q14-lora-v4` reports license `Other` with an empty description; `lightningv08/ntl-olmo2-native24-final-inference-assets` describes its relevant artifacts as Apache 2.0. Other dataset metadata calls exposed the attached Kaggle dataset records. Under the approved 12/14 policy, the `Other`/blank field alone is not a reason to exclude a publicly accessible competition asset.

## Private fork and state

- Pulled the exact parent with `kaggle kernels pull .../27 --metadata`; metadata identifies V27. The notebook source was not edited. Only local `kernel-metadata.json` changed identity/title/privacy, plus a local README was added.
- Source integrity check: **一致** — `sha256sum -c` (first 8 digits `3394f032`). The check covered `lora-glm-exact-prompt-matching-in-2-18-sets.ipynb` after preparing the fork.
- Pulled private V1 back from Kaggle and compared its code-cell sources with the local V27 pull: all 53 cells were identical. Kaggle renamed the remote `.ipynb` filename to the private kernel slug; only the filename/metadata differ.
- Kaggle accepted private kernel version 1: `suntree0801/ntl-private-kirill-737-v27`. Remote metadata confirms private, GPU/T4, internet disabled, competition attached, and the same dataset/model/kernel sources. A submit request was rejected before a submission ref was created; see the API attempt below. The kernel remained queued on the latest authoritative status check.
- Current quota before the submit attempt: GPU 0/30h used; one submission today (`59850510`), four daily submissions left. Public leaderboard at the pre-submit check: `.842` top. This candidate is intended for a **permissive** submission after its private output is ready and immediate Rules/quota/submission gates pass.

### Submission API attempt

The same V1 was submitted once with `kaggle competitions submit name-that-llm --file submission.parquet --kernel suntree0801/ntl-private-kirill-737-v27 --version 1` and a permissive message. The API returned HTTP 400 from `CreateCodeSubmission` without a response body or reference. Authenticated recheck showed no new submission ref; the private kernel remained `KernelWorkerStatus.QUEUED`. The cause is unconfirmed; unavailable output while queued is a plausible explanation. Do not alter code or retry until the kernel has a terminal state and its output is available. Afterward, recheck the immediate submission gates and retry this same V1.

## Alternative not selected

`kozykappa/ntl-lb-0-737-atlas-family-weights` V42 is not the first insurance candidate: its source says it is a separate experiment on a `.737` baseline and requests its own competition run; its public preview is a three-row placeholder, so the variant's own `.737` is unverified. Its already-pushed private preview `suntree0801/name-that-llm-private-kozy737-atlas` V1 was last observed `QUEUED` at 15:51 JST and has not been submitted. Keep it separate; do not treat the parent baseline score as this variant's score.

## Reassessment after the 2026-12-14 policy change

At 16:49 JST, the dependency audit found that V27's three `jinghengwu` segment datasets have Kaggle license `Unknown` and blank provenance/description. Notebook code cell 13 lists them as dataset inputs, and cell 53 describes the paired GLM-5.3 / GLM-5.3-Flash IQ3 readers; the notebook therefore uses these assets for inference. They fail the explicit 12/14 Unknown-provenance exclusion even though public competition assets with `Other`/blank license fields are otherwise allowed. This supersedes the earlier permissive approval and selected-candidate status above.

The V27 remote private fork `suntree0801/ntl-private-kirill-737-v27` was deleted after the failed submission attempt; the submit call returned HTTP 400, no submission ref was created, and no output became available. No retry or score change was made. The local source copy is retained. Result: **(b) do not use / no `.737` insurance submission** from this candidate.

Exact-version checks of other high-score descendants found the same dependency: `kalidenaiarys/adaptive-prompts-v1-0-737-kimi-atlas` current V3, `kalidenaiarys/gpt-consensus-v4-0-737-glm-pair` current V6, and `vkmxoa/ntl-0737-repro-v122` V3 all attach the three Unknown datasets; source cells list those datasets, and the scoring pipeline describes/uses the IQ3 segment readers. Their `.737` claims are notebook titles/author claims, not our reproductions. These are also **(b) do not use** under the current line.

No eligible `.737` candidate has been identified among the audited high-provenance lineage. Do not strip the readers or replace dependencies under the “unmodified fork” authorization; that would create a different candidate and needs a new approved plan. Next action requires identifying another `.737` source with fully explained inputs, or user direction to relax the Unknown exclusion.

## Licensed mirror route found (pending authorization)

Read-only follow-up found three public substitutes: `tbn12321/glm53-iq3xxs-segs-a-mirror2`, `tbn12321/glm53-iq3xxs-segs-b-mirror2`, and `tbn12321/glm53-flash-iq3xxs-segs-mirror2`. Their dataset descriptions identify an unmodified copy chain back to the original `jinghengwu` uploads and Z.AI model; each contains a `LICENSE` file. Listed GGUF segment filenames and byte sizes match the original source datasets; the mirror adds the license file. Only the small LICENSE files were downloaded, so segment-level content hashes remain unverified. The A/B license files use Z.AI's GLM-5.3 custom terms (not the “MIT-style” wording in their descriptions); Flash's LICENSE is MIT.

The exact V27 source's `KaggleInputs.SOURCES` in cell 13 hard-codes the three original `jinghengwu` refs and checks them before inference; replacing only Kaggle metadata would fail that check. A mirror-based fork would require changing that source-validation cell and the attached dataset refs, while leaving scoring/model code unchanged. This is not the authorized unmodified fork, so **hold pending user authorization**. No mirror weights were downloaded and no notebook/kernel was created.

An additional competition-filtered `.737` search pass found public derivatives `proamari/ntl-the-line-up-who-is-mistaken-for-whom` V5, `leoprovorov/he-who-must-not-be-named` V46, `leoprovorov/the-usual-suspects` V8, and `dennis6886/name-that-llm-glm-review-and-sibling-odds` V28. Each current version attaches the same three original `jinghengwu` segment datasets, and none lists the documented TBN mirrors. The `dennis6886` page mentions `.737` without pinning that score to a specific version. No new eligible unmodified `.737` source was found.

## 2026-12-15 superseding user decision and V27 mirror submission

The user-approved main-spec section **「委任の線引き（2026-12-15）」** supersedes the 12/14 Unknown/provenance exclusion above: for a public Kaggle dataset, verify Rules 6(a), log the residual rights/provenance risk, and proceed. The Q14 Dataset `nuridudak/ntl-q14-lora-v4` is publicly `Ready`, has 2,403 downloads, and exposes four files through Kaggle's dataset API; its `Other` license and empty description remain a rights/provenance risk. The three TBN mirror2 sources were attached in place of the original `jinghengwu` refs; only Notebook cell 13 and metadata dataset refs changed. Segment names/sizes match; segment content hashes were not available.

Private kernel `suntree0801/ntl-private-kirill-737-v27` v1 was pushed, reached `COMPLETE`, and its output `submission.parquet` was checked (3-row preview, `id/model`, unique IDs, no nulls, valid labels). The three preview IDs match the official public `test.csv` exactly and in order. The code competition submission was accepted as ref `59904027`; the latest CLI check returned `PENDING` with no score. This supersedes the earlier no-fork/no-submit state. Risk is retained as permissive, not strict.

## 2026-12-15 mirror payload hash verification

- User-approved follow-up: compare the three original GLM segment datasets against their TBN mirror2 copies before any further use. The original V27 ref `59904027` had already been submitted based on the copy-chain plus matching payload filenames/sizes; content hashes were still unverified. This follow-up cannot change that submission. If a mismatch is found, do not retry or submit a replacement; report the result.
- Private checker v1 (`suntree0801/ntl-v27-mirror2-hash-check`) was pushed at 18:49 JST with incorrect original slugs, so Kaggle excluded the three original sources. It ended `ERROR`; `kaggle kernels output` showed `FileNotFoundError` for the missing `jinghengwu/glm53-iq3xxs-segs-a` mount. No hashes were computed in v1.
- Kaggle catalog/file-list checks established the exact original refs as `jinghengwu/ntl-glm53-iq3xxs-segs-a`, `jinghengwu/ntl-glm53-iq3xxs-segs-b`, and `jinghengwu/ntl-flash-iq3xxs-segs`. For all three pairs, listed GGUF filenames and byte sizes match; each mirror adds its license file. The segment contents are not yet verified.
- Corrected private checker v2 attaches the three originals and three mirrors, with GPU disabled and internet disabled. `kaggle kernels push` version 2 succeeded without source warnings; status was `RUNNING` at 18:53 JST. It uses `sha256sum -c`, keeps full digests only in a temporary manifest, and writes only match status plus first eight digits to its output. No segment hash result is available yet.
- Gate: wait for v2 terminal status and inspect output. The current V27 submission remains PENDING (last checked 18:49 JST); this auxiliary kernel does not create a submission.
- 2026-12-15 19:28 JST checksum metadata audit: installed Kaggle SDK exposes Dataset file fields `name`, `total_bytes`, and `creationDate` only; the file-list API provides no checksum. Therefore no server-side digest can replace the running payload comparison. No running kernel was changed.
- 2026-12-15 20:23 JST: private CPU-only hash-check kernel v2 reached `COMPLETE`. For the three original/mirror2 pairs, `sha256sum -c` reported `一致` for all 25 GGUF segment files (10+9+6); recorded digest prefixes only: GLM53-A `e1963507`, GLM53-B `5a1a51da`, Flash `62ffb966`. The mirror pairs are content-identical; the already submitted V27 baseline ref`59904027` remained `PENDING` at 20:19 JST. Reason/risk: this completes the approved mirror-content gate without changing inference; no replacement submission is needed for this check.
- 2026-12-15 22:19 JST: code competition submission ref`59904027` reached `COMPLETE`, Public`.726`. The public source claims`.737`; our score does not reproduce that claim. With the approved mirror content confirmed identical by `sha256sum -c`, no mismatch was found. Result is now the permissive Public best; no inference/code change was made after submission.
