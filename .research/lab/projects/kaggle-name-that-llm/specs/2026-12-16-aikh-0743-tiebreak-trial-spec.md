---
date: 2026-12-16
project: kaggle-name-that-llm
source: autonomous candidate selection under the main spec's 2026-12-15 delegation rule
status: approved
tags: [spec, kaggle, permissive, notebook-replay]
---

# Aikh v38 tie-break candidate trial

## Decision and reason

**(a) Try.** Use Aikhmelnytskyy's public Notebook v38 (`aikhmelnytskyy/0-743-qwen27b-kimi-paired-atlas-tiebreak-lora24-cl`) as a private, unchanged-inference candidate. Its stated parent is public Lightning Notebook v65 (`lightningv08/0-743-qwen3-8-27b-kimi-paired-atlas`), whose title reports `.743`; that score belongs to the parent, not v38. The available v65 session is a three-row public-format preview, not a full-scoring run. The new part adds LoRA24 and class-tagged readers only for difficult sibling decisions. The source reports prompt-grouped OOF balanced accuracy of `.6042`, `.6042`, and `.5934` for its three LoRA24 members and `.6386` for its four-model CL5 group; these are component metrics, not a measured full-candidate gain. This is sufficiently distinct from the live V51 and V27+Native candidates to justify one independent LB/runtime check.

Risk: no Public score is mapped to v38, and some attached public assets have incomplete license/provenance detail. The main spec's Rules 6(a) policy allows trying free, publicly accessible assets with this residual risk recorded. No paid API, private data, or forum post is involved.

## Scope

- Pull exactly Notebook v38 and preserve all inference and score-calculation cells.
- Create one private fork named `suntree0801/ntl-private-aikh-0743-tiebreak` (or a collision-safe private slug if unavailable).
- Change only the private kernel slug/title and metadata required to attach the same public, version-pinned inputs; leave Internet disabled and T4 GPU enabled as in the source.
- Do not add, remove, or replace models, datasets, post-processing, inference weights, or blend coefficients.
- Run the private preview, verify output schema and input mounts, then make at most one Notebook-based full scoring submission if the pre-submit gates pass.

## Resource and submission gates

- Before push and again before submission, run the rate guard and check the official submission count, Rules, and Kaggle GPU quota. Stay under the daily 5-submission cap; the two already pending refs remain counted.
- Use the source's two-T4, offline layout. The full v38 source does not expose an explicit 8.8-hour hard deadline for the inherited base; the parent `.743` public score is author-reported evidence of a completed run, not a measured runtime. The optional tie-break jobs start after the base and are capped at `min(30 minutes, remaining time before 9 hours minus a 15-minute reserve)`; if fewer than 10 minutes remain, they do not start. They fall back to the validated base output if they fail. Preserve these limits. Residual risk: the inherited base may still exceed the 9-hour limit on a different scoring run.
- The Notebook must complete with valid `id, model` output, unique expected IDs, and only the 18 allowed labels. A full scoring run that fails or exceeds the 9-hour competition limit is not a successful trial.
- If a Notebook-based submission action is unavailable through authorized Kaggle tools, stop after the private preview and report the exact missing action; do not substitute a local-file competition upload.

## Adoption decision

- Compare the completed Public score to the current `.726` Public best and the `.733` estimated bronze boundary; label the `.743` parent score as author-reported, not v38's score.
- Keep v38 as an independent candidate only if its full scoring run completes within the limit and its own Public result supports the medal-zone target. Otherwise record the failed/weak outcome and do not repeat this exact version.
- Record the parent Notebook/version, parent-reported score, private fork ref/version, input refs, output gate, elapsed runtime if exposed, and submission ref/score in the existing Aikh candidate experiment log or the current daily log. No public fork or Discussion post.
