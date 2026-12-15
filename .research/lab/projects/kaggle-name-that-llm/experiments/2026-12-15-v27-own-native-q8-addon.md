---
date: 2026-12-15
project: kaggle-name-that-llm
tags: [permissive, v27, native-q8, dataset, add-on]
---

# V27 + 自前 Native Q8 add-on

## 判断とリスク

- **判断/理由/リスク:** 主spec「委任の線引き」に従い、Rules 6(a)の無料・公開・全参加者アクセス条件を満たす公開資産を使う。V27内のQ14重みは`Other`で説明欄が空のため、権利と出所の不確実性は残り、候補をpermissiveとして扱う。
- 自前adapterはofficial trainとCC BY-SA 4.0 Open Pool v15で学習済み。public Datasetにはモデル資産・設定・説明・attributionだけを含め、学習データのraw rowsは含めない。重みが学習例を記憶・再現しない保証はなく、残余リスクを許容して進める。

## 公開Datasetの準備

- Rules 6(a)の確認結果：利用する外部データは、全参加者が無料で取得できる公開資産であることが条件。private Datasetは条件を満たさないため、private版は変更せずmodel-onlyの公開copyを作成した。
- `suntree0801/ntl-native-qwen3-embedding-8b-own-stage2-public` v1 はKaggle上で`Ready`・public、license `CC BY-SA 4.0`。file listingで21ファイル（5 foldのtrainables、5 calibration、manifest、base config/tokenizer等）を確認。
- ローカル資材の`sha256sum -c CHECKSUMS.sha256`は**一致**（`native-assets.tar`先頭8桁 `20e8de23`）。archiveは25 memberで、`train.csv`・Open Pool/raw dataらしいファイル名は0件。`base/vocab.json`と`base/tokenizer.json`内vocabは151,643件で一致した。
- private/public stagingの両方で`sha256sum -c CHECKSUMS.sha256`が**一致**し、`cmp -s <private>/native-assets.tar <public>/native-assets.tar`も一致。資材内容は以前のprivate native-Q8 preview用bundleとbyte-identical。
- 既存preview証拠（別Notebook、2026-11-25 v5）：同じprivate bundleのNative Q8をT4で実行し、5 fold全ての推論が完了、preview 3行にnon-finiteは0。これは資産/loader互換の先行証拠であり、V27 add-on自身のpreview gateの代替ではない。
- V27の保存済みprivate kernel output log（2026-12-15）を読むと`Exact public format preview: True`、`Public example only. Three placeholders check the file format.`だった。cell 2の`FAST_COMMIT` branchは3行固定placeholderを書き、cell 13/15内の`if not FAST_COMMIT`本体（入力検証・Native推論）と`infer.py`をskipする。従ってV27の3-row preview時間はfull runtimeでも、新Dataset mount確認でもない。
- **gate修正/判断とリスク:** previewをpackaging・output schema gateとして扱い、実runtime計測とは呼ばない。mountはKaggleの`native-assets/manifest.json` listingとrecursive globの静的照合、weights/loaderは既存v5実測と同一archiveで裏付ける。hidden runtimeはV27 source budget 8.8hを予算根拠とし、実際の9h内完了はref `59904027`の採点と候補hidden submissionの完了結果で判断する。残余リスクは候補full inference/runtime未測定。
- 追加判断：Dataset作成の初回はtitleの長さ制限でCLIに拒否されたため、titleを短縮して再実行し、public v1の作成・readbackを確認した。初回失敗でDatasetや提出枠は消費していない。

## 候補のローカル準備

- 候補ディレクトリ：`/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/notebooks/ntl-private-kirill737-v27-native-own/`。
- parent V27 mirror forkを複製し、Notebookのcell 15だけで`NATIVE` manifestの検索先を新しいpublic Datasetへ変更。metadataには`suntree0801/ntl-native-qwen3-embedding-8b-own-stage2-public`を1件追加し、他の参照は保持。diff確認でNotebookの変更cellは`[15]`のみ。
- native share `.40`、group embedding設定、推論・スコア・後処理はそのまま。candidateはprivateのローカル状態で、まだpush・preview・提出していない。
- 親のV27 mirror submission ref `59904027` は2026-12-15 15:23 JSTの確認で`PENDING`、Public scoreなし。add-on specどおり、採点完了までこの候補のKaggle実行はしない。
- GPU jobは起動していない。

## 次

1. ref `59904027` の状態を30分以上の間隔で軽く確認する。
2. `COMPLETE`後にRules・quota・提出制限を公式確認し、候補をprivate T4/offline previewする。
3. output schema・runtime gateを確認し、preview完了後にref `59904027`との比較用提出を判断する。

## 2026-12-15 baseline result and private preview v1

- Baseline ref`59904027` reached `COMPLETE` at 22:19 JST with Public`.726`; compare Native Q8 against this score, not the source author's`.737` claim.
- Pre-push check at 22:56 JST: rate guard 5h `98%`, weekly `90%`; Kaggle quota GPU `29.99h/30h`. Official Rules 2(b), 5(a), 6(a) were rechecked; no relevant prohibition found. Dataset reads: all 12 candidate refs `Ready`, including own Native public Dataset v1 (`CC BY-SA 4.0`); all 12 pinned Model variation versions matched metadata. Shared `Other`/`Unknown` licenses remain a recorded permissive risk under the 2026-12-15 delegation policy.
- Static candidate diff against the local V27 mirror parent: exactly Notebook cell 15 changed (Native manifest lookup); only the own Native public Dataset was added to metadata, no Dataset refs removed, Model refs unchanged. Metadata is private, GPU enabled, internet disabled; code outputs are absent. Kernel ID was aligned to the title-derived canonical slug before push.
- `kaggle kernels push` created private version 1. Kaggle warned that tags `text classification` and `multiclass classification` are invalid and omitted them; push succeeded. Canonical slug `suntree0801/ntl-kirill-v27-native-own-q8` returned `QUEUED`. No output collected and no competition submission made.
- Risk/interpretation: the preview checks packaging/output schema only; FAST_COMMIT skips inference and does not prove Native Dataset mount or runtime. No new model training was performed. Keep the 8.8h source budget as an estimate, not a runtime measurement.

Next: wait for `COMPLETE`, retrieve output and verify schema, then perform the static Native asset/path checks from the approved spec before considering one hidden runtime submission.

## 2026-12-15 private preview and hidden-runtime submission

- Private preview v1 `suntree0801/ntl-kirill-v27-native-own-q8` reached `COMPLETE` at 23:27 JST. Its 3-row output schema passed: IDs match the first official test rows, unique/non-null, and placeholder labels are valid training labels. Preview is schema-only; FAST_COMMIT skips inference.
- Static asset-path check for the Native reader found all 21 expected payload paths in Kaggle's Dataset listing, including `native-assets/manifest.json`, base config/tokenizer and fold/calibration assets.
- Pre-submit gates at 23:35 JST: Rules 2(b), 5(a), 6(a) checked; rate guard 5h 95%, weekly 90%; Kaggle GPU quota 29.98h/30h; 3/5 daily submissions remained before this submission. Private kernel, GPU enabled, internet disabled, 12 Datasets Ready and 12 Model version pins matched. No path/diff mismatch.
- Submitted comparison against baseline ref `59904027` Public`.726`; V27 mirror2 plus own Native Q8, fixed share `.40`. Submission ref `59923658` was accepted at 23:36 JST and immediate CLI status was `PENDING`; this used the day's third slot, leaving 2/5. Await score before updating candidate value.
- Risk/interpretation: the 3-row preview confirms output shape only; full runtime and hidden score remain unverified. Shared `Other`/`Unknown` external assets are included under the 2026-12-15 permissive delegation policy and remain provenance/license risk; own Native Dataset is CC BY-SA 4.0.

## 2026-12-16 hidden-runtime result

- 04:15 JST authenticated CLI poll: ref `59923658` changed from `PENDING` to `SubmissionStatus.COMPLETE`, but both public/private score fields are blank. The raw Kaggle API `ApiSubmission.error_description` reports: “Your notebook hit an unhandled error while rerunning your code. Note that the hidden dataset can be larger/smaller/different than the public dataset”. Treat this as a failed hidden rerun, not a score.
- Diagnosis retrieval: `kaggle kernels logs suntree0801/ntl-kirill-v27-native-own-q8` and the Kaggle kernel session/output endpoints expose only the short v1 3-row public-format preview (23-second session), including `Public example only. Three placeholders check the file format.` No hidden-rerun traceback or specific exception was available through these interfaces. The underlying failing cell/cause remains unknown; the API wording only says the hidden-data rerun raised an unhandled error.
- Static-code assessment (inference, not a recovered exception): competition rerun sets `KAGGLE_IS_COMPETITION_RERUN`, forcing `FAST_COMMIT=False`. That enters code the preview bypasses: competition-root discovery, 17-input mount checks (including PB115 and GLM shard counts), then all full inference. A hidden-only mount/path/asset check is the first plausible failure point; later runtime/data-dependent code is also possible. No evidence identifies a particular missing input or failing cell.
- Interpretation/risk: v1 FAST_COMMIT preview did not exercise the inference path, so it could not catch this failure. No source/config change or retry was made. Do not assign a Public score; diagnose the full-run path before deciding on any corrected candidate or resubmission.
