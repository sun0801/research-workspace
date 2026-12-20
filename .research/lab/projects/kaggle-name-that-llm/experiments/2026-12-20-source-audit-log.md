---
date: 2026-12-20
project: kaggle-name-that-llm
type: source-audit
tags: [public-notebook, candidate-screen, runtime]
---

# 2026-12-20 public Notebook audit

Kaggle公式Notebook検索を2026-12-20に一度行い、候補の最新sourceと実行出力を`kaggle kernels pull` / `kaggle kernels output`で確認した。提出候補のpreview・runtime・score claimを区別する。

## 判断

- **(b) 試さない** — [Knight Fork `.748 Reproduction + What Worked`](https://www.kaggle.com/code/knightfork/name-that-llm-0-748-reproduction-what-worked)。9 cellsの検証レポートで、推論Notebook本体ではない。本文はKozy `.754` pipelineと出力一致後にref`60090920` Public`.748`になったと報告し、w=3.0 siblingはno-score・timeout-boundaryと推測する。いずれも本文上の本人報告で、コードの独立runtime測定ではない。追加提出対象にはせず、`.754`系列のscore/runtime再現リスクとして参照する。
- **(c) 保留** — [eewnah1 `Name That LLM: TF-IDF + Prompt-Constraint Baseline`](https://www.kaggle.com/code/eewnah1/name-that-llm-tfidf-prompt-constraint)。3 cellsの軽量CPU基準手法（word/char TF-IDF、GroupKFold、test passage cluster、one-label-per-prompt割当）。Notebook metadataにinput attachment・GPUがなく、埋め込み出力・数値CV・Public LBも提示されていない。Stage 2を開始するときに既存cluster処理との相補性を必要ならCPUでscreenする。今は別候補として提出しない。
- **(b) 別候補として試さない** — Huanansu `.789`、GLM60 `.754`の照合結果は[採点中vkmxoa候補ログ](2026-12-19-vkmxoa-0789-cluster-trial.md)に記録。前者はactive private draftとcode/inputが同一、後者は説明文のGLM alpha変更が実コードに反映されず、どちらも最新sessionは3-row previewのみだった。
- **(a) 試す（提出済み）** — Gatewood `.754`報告版にcluster cellを足したprivate draftをref`60117685`で提出済み。別版の提出はせず、同refの結果でこの系統を評価する。
- **(b) 試さない（前の試用判断を更新）** — [Bigbag `ntl-0744-w050`](https://www.kaggle.com/code/bigbag1983/ntl-0744-w050), private v1。previewは完了済みだが、Aikh `.44` private replay ref`59955917`と同じ15 Dataset/20 Model構成で、コード差はATLAS weight`.44→.50`のみ。`.44`本提出は9時間上限を超過しており、weight変更は重い推論を除かないため、`.50`も時間内完走の根拠がなく追加full scoringは見送る（runtime同等との見立ては推定）。9時間以内の実測または重い段を除く実質的なコード差が出た場合だけ再検討する。

## 12/20 06:55 JST — 公式順位と直近public forkの確認

- 公式Public leaderboard（overridePublic）をページ送りで1,200件確認。首位は`.844`、銅境界1,031位`.750`、銀境界515位`.754`、自チーム`sun`は`.747`・1,180位。READMEの現状を更新。
- **(c) 保留** — [Zehao Zhao `NTL v53 cluster752`](https://www.kaggle.com/code/zehaozhao/ntl-v53-cluster752)。version 1のsessionはCOMPLETE、L4/GPU・internet off。code diffではNF4係数を2.0→2.2、Sinkhornを`.30`、target mixを`.35`に設定し、guarded cluster-assignment cellを追加している。本文は`.752`を親Paysis版のスコアと明記し、このforkのscore attributionは未確認。metadataには19 datasets/20 modelsがあり、`nuridudak/ntl-q14-lora-v4`もattached sourceに含む。Rules 6(a)と当該外部weightの関係は未監査。Notebook metadataにruntime durationはなく、9h内根拠もない。版固有のscore/runtime根拠を取得するまで提出しない。
- **(c) 保留** — [csvyyds `NTL 755 kozy sinkhorn 040 fork`](https://www.kaggle.com/code/csvyyds/ntl-755-kozy-sinkhorn-040-fork)。version 1のsessionはCOMPLETE、T4/GPU・internet off。code diffでは親系統にあるcluster-assignment cellを外し、Sinkhorn係数を`.30→.40`（target mixは`.35`）へ変更。タイトルは`.755`だが、本文の明示的LB値は親Paysis版`.752`で、forkのscore attributionはない。metadataは19 datasets/20 models、runtime durationはnot exposedで9h内根拠も未取得。candidate score/refと完走時間を確認するまで提出しない。
- 現在のprivate candidate `vkmxoa/ntl-0789-cluster-assign-on` はNotebook session COMPLETEだが、提出ref`60117685`はKaggle CLIでPENDING。候補名`.789`をPublic scoreとして扱わず、30分間隔で同refを追跡する。
- 候補調査のリスク: 公開タイトル・親NotebookのPublic score・Notebook run完了を、候補版の採点成功や9h runtime証拠に読み替えない。

## 12/20 07:14 JST — CC0 strong-stack OOFの利用範囲

- **(a) 試す（補助CPU screen）** — [Gatewood `NTL Strong OOF Blend Judging Public Lab`](https://www.kaggle.com/code/gatewood/ntl-strong-oof-blend-judging-public-lab)と、添付の[tbn12321 `ntl-stack-oof`](https://www.kaggle.com/datasets/tbn12321/ntl-stack-oof) v2を確認。Dataset metadata/READMEはCC0-1.0、v2（12/14）・同じstackのPublic`.758`・5-fold prompt-grouped OOF BA`.797`と説明する。CPU診断NotebookはSinkhorn`.15`とClaude class-LM weight`.2`などの結果を示すが、候補別OOFは公開されておらず独立再計測はできない。
- ファイルを取得し、train.csvとの照合で2,699 IDsの順序、18ラベル、150 prompt groups、5 folds、各promptが単一foldに属すること、確率行の正規化を確認。float16 artifact上のBAは`.796925`。`README.md`・`stack_oof.npz`をCC0 source noteとともにignored artifact `artifacts/public-stack-local-validation-v1/inputs/strong-stack-oof-v2/`へ保存。
- 位置づけ: README自身が「combinerだけOOF」「Public LBより約`.04` optimistic」と警告するため、候補同士の順位付けに限り、LB予測・単独提出根拠にしない。公式Notebook検索で`.758`を達成した正確なscored refは未特定。これは12/16以降の新しい採点済みNotebookとしては数えない。

## 12/20 07:21 JST — ref 60117685採点完了後の順位

- 公式Public leaderboardを再確認。ref`60117685` `.754`に対応し、自チーム`sun`は636位。銀境界515位`.754`、銅境界1,031位`.750`、首位`.844`。ref/score・境界・自順位をREADMEと[候補ログ](2026-12-19-vkmxoa-0789-cluster-trial.md)へ反映。

## 12/20 07:46 JST — `.754`近傍の公開version監査

- **(b) 試さない** — [Areeb `0.754 | Every Model Leaves a Fingerprint`](https://www.kaggle.com/code/areebbb/0-754-every-model-leaves-a-fingerprint) version 67はoffline/T4で、source本文のV67 scoreは`.733`。`.754`は親Kozy V1の参照値として明記され、最新versionの採点済みrefではない。多くの公開weights/dataに依存するが、このscore attributionと比較元では現在の`.754`基準を超える候補にならない。
- **(b) 試さない** — [Ghazaros `NTL queue ramp`](https://www.kaggle.com/code/ghazarosbarseghyan91/ntl-queue-ramp) version 40はoffline/T4。本文は自身のfloor V31`.741`を示し、queue-ramp等の後段をprompt-grouped OOFで検証する研究版。検索語`.755`はNotebook本文内の他者scoreへの言及で、当該versionの採点値ではない。9h実測および`.754`基準を超える自版scoreは確認できず、現在の提出候補にしない。
- **調査メモ** — 12/19以降の検索結果に現れた同系統の説明・reproduction Notebookは、metadata上の最終実行が12/16で、上流の`.754`と自versionのscore attributionが混在していた。タイトル・検索順位ではなくversion本文とsource metadataで判定した。12/23移行条件の「新しいPublic版」は確認できていない。

## 共通risk

- `.748`・`.754`・`.789`の各claimは、対応するNotebook/version/refと提出履歴の直接照合が取れない限り投稿者表示として扱う。previewの`COMPLETE`や3-row outputをhidden full scoring・9h内runtimeの証拠にしない。
- Rules 6(a)上の公開data/weightsの残余riskは既存候補ログに記録。有料API・有料/非公開データは使用しない。

## 12/20 09:04 JST — mzishran V31の採点・runtime根拠

- **(c) 保留** — [mzishran `Name That LLM | Across Model Families`](https://www.kaggle.com/code/mzishran/name-that-llm-across-model-families) version 31。Notebook metadataのcurrent versionは31/last runは12/17、埋め込みPapermill時刻は12/18 02:24 UTC、検索indexは12/19を返し、versionと実行日の対応は未確定。本文の採点表はV13 `.754`、V14 unavailable、V15 `.756` target / `.757`・`.761` stretchで、V15自身のPublic scoreはPending Kaggle。V31 sessionはCOMPLETEだが、保存実行時間は約17秒で、コードは3-row exact-format previewを識別するため、hidden full runtimeの根拠にはならない。NF4に1.15時間のbudget注記はあるが、全stackの9時間完走実測は未提示。
- V15の変更は、同じ文章の2つのATLAS likelihoodを使ってclose cross-family callを追加判定する後処理。本文にはprompt-grouped replayのコードがある一方、V15の採点refと全stack runtime根拠がなく、現在の`.754`基準を超えたscored versionとは確認できないため、preview/fork/提出は保留する。metadataには複数の外部weight/dataset（OQ4を含む）が列挙されるので、採用時は実際に読み込む入力とRules 6(a)を再照合し、残余riskを記録する。

## 12/20 09:20 JST — 新着検索aliasのscore/runtime attribution

- **(c) 保留** — Kaggle検索indexが12/20実行として並べた`lbjyang/ntl-752-w27w3`、`zehaozhao/ntl-v54-r27full`、`flexonafft/ntl-when-the-ensemble-disagrees`を直接確認。Notebook metadataではそれぞれversion 1 / 1 / 75、last runはいずれも12/17。session statusはCOMPLETEだがcell execution/Papermill outputはなく、全実行時間は取得できない。検索indexの日付とversion metadataに差がある。
- lbjyangの`.752`はslugだけでは採点根拠にならず、本文は親Kozy V51の`.741`、lightningv08 V59の`.737`等を記載し、このversionのPublic score/refは出していない。Zehao V54も同じV51/V59系統で自versionの採点refなし。Flexonafft V75はATLAS weight変更と8h52 runtime budgetを説明するが、budgetは実測でなく、自versionのPublic score/refも未提示。各versionのfull runtime・採点根拠が揃うまでpreview/fork/提出を保留し、12/23判断の新しい`.746`超え公開版として数えない。
- 09:27 JSTにlbjyang V1の公開session outputをKaggle CLIで一時取得して照合。`variant-proof.json`は`visible_preview=true`, `rows=3`、`submission.parquet`も3行、kernel logは`Exact public format preview: True` / `Public example only`。一方proofのvariantは`exp4`、取得した現行source cellは`V15`と不一致で、出力bundleとsourceの対応も確定できない。このoutputをfull hidden scoringやruntimeの証拠に使わない。
- Zehao V54のpublic outputも同じmarker・preview flag・3-row schema。lbjyangとZehaoの`variant-proof.json`と`submission.parquet`はbyte-for-byte一致し、同じ可視preview artifactと確認した。別の採点済みversionとは扱わない。出力ファイルは/tmpから削除し、内容は実験ログに残す。
- 09:32 JSTにFlexonafft V75のpublic outputもKaggle CLIで取得。`variant-proof.json`は`visible_preview=true`, `rows=3`、`submission.parquet`も3行、logは`Exact public format preview: True` / `Public example only`。同versionのsession outputもhidden full scoringの根拠ではない。
- 全cell source比較ではlbjyang V1とZehao V54の差は2 code cellsのみ。V54は2 GPUへpinする3行を加え、27B readerの`time_limit_h`を1.15から4.5へ変更。それ以外の予測・後処理cell差は見つからず、source versionとoutput bundleの対応もない。これはruntime設定差の根拠にはなるが、実測時間・採点ref・新しいscoreの根拠にはならない。

## 12/20 09:44 JST — `.754` public reprintsとprompt-OOF diagnostic

- **(c) 保留** — `cosmorin/0-754-ntl-dual-svc-public-exact-lab-x-astra` version 1は`.754`を掲げるが、本文はkozykappa V1 (`scriptVersionId=384386284`) の`.754`を再現・引用し、upstream score attributionと明記。このversionの採点refなし、metadata last run 12/17、Papermill runtimeなし。`banany338/name-that-llm-0-754-explained-readers-glm-kimi` version 27も親V20の`.754`を「exact copy」とし、他の設定変更は`.751`〜`.754`の投稿値。V27自身の採点ref/runtimeはなく、internet-enabled metadataのまま。いずれも新しい`.754`超え版ではない。
- **(c) Stage2候補として保留** — `sameershaikh27/name-that-llm-attribution-lab` version 9は、本文がupstream`.754`を自版のscoreと主張しないtrain diagnostic。public `validation_predictions.csv`は2,699行・150 prompts・18 labels、`GroupKFold(5)`でprompt単位の分割。Notebook sourceは各fold内でvectorizerとstyle scalerをfitし、prompt overlapをassert、whole-prompt bootstrap 1,000 drawsを使う。取得表から再計算したBAはcharacter-only`.316701`→character+style`.333743`（Δ`+.017042`）、corrected 171 / introduced 125。報告bootstrap 95% intervalは`[+.004449, +.029654]`。これは単純TF-IDF基準のOOF改善で、V42 ensembleへの相補性やPublic scoreを示さない。Stage1が整ってからV42 OOFに対するfold-safe比較候補として検討し、現時点で採用・提出はしない。session outputの3-row previewとは別にこのtrain diagnostic表があり、両者を混同しない。
- 追加確認: bootstrap intervalはpromptを再標本化した際のrowwise net correctness差で、balanced-accuracy差の信頼区間ではない。BA改善の不確実性評価として引用しない。
- 09:47 JSTにCosmorin V1とBanany338 V27のsession outputをKaggle CLIで取得。両方`visible_preview=true`, 3 rows、logに`Exact public format preview: True` / `Public example only`。`python3 -c`のbytes comparisonで両`submission.parquet`と`variant-proof.json`が一致。同じ可視previewで、親版`.754`の採点再現証拠ではない。取得物はtmpから削除した。

## 12/20 10:15 JST — recent-index preset variants

- **(c) 保留** — Kaggle検索indexが12/20実行として返した`lbjyang/ntl-752-w27w15`と`lbjyang/ntl-752-w27w26`をversion 1 source/metadataで確認。両方ともNotebook metadataのlast runは12/17で、w3からのcode差はR27 weight `3.0→1.5` / `3.0→2.6` の各1箇所。各sessionはCOMPLETEで`submission.parquet`と`variant-proof.json`を含むが、当該versionのPublic score/ref・full-runtime根拠は確認できない。検索indexの日付だけでは新しい採点済み版と扱わず、Public`.746`超候補として数えない。
- **(c) 保留** — `changhaofan/ntl-ember-atlas-r27` version 4は検索indexのlast-run表示が12/20でも、Notebook metadataは12/17。本文は`.734` parent stackの5 preset sweepを説明し、sourceに実行結果cellはない。version固有の採点ref/scoreとfull runtimeは未確認。Metadataには`nuridudak/ntl-q14-lora-v4`がattached inputとしてあるため、もし採用検討へ進む場合は実際の読み込み箇所とRules 6(a)を先に確認する。現時点で新しい`.746`超版とは扱わない。

## 12/20 10:27 JST — `.754` alias batch, score attribution unresolved

- **(c) 保留** — Kaggle search page 2 returned a batch of 20 `cosmorin` titles all presenting `.754`. Representative [`how-to-hit-0-754-full-public-exact-lab-x-astra`](https://www.kaggle.com/code/cosmorin/how-to-hit-0-754-full-public-exact-lab-x-astra) is version 4, metadata last-run 12/17; session status is `COMPLETE`, but the output listing is empty. Its table labels `.754` as a “verified submission” for “kozykappa V1 / This Kernel” with NF4 weight `2.0→2.2`, while its source/credit text says the score belongs to the source version. No submission ref or version-specific scoring artifact resolves that attribution, and the stated 2×T4 full-run path has no measured runtime. Do not count this alias batch as a new scored `.746+` version; reconsider only with an attributable scoring ref and full-run runtime evidence.
- 10:29 JSTに参照元`kozykappa/lb-0-754-ntl-qwen3-8-27b-nf4-weight-2-20` V1のpublic outputをCLIで取得して確認。`variant-proof.json`は`visible_preview=true`, `rows=3`、kernel logも`Public example only`と`Verified rows 3`を記録。これはformat smokeであり、hidden scoring・V1の`.754`採点ref・full runtimeの証拠ではない。proof内hashは転記していない。取得物は確認後にtmpから削除した。

## 12/20 10:38 JST — duplicate `.754` alias pages

- **(b) 別名を個別に試さない** — Search page 3 returned another 20 `cosmorin` `.754` titles. Compared code cells from representative `rank-fusion` v10, `ATLAS` v14, `sibling` v6, `W3 recipe` v9, `slot2 hedge` v8 and `what failed` v7 against page-2 `how-to-hit-0-754-full-public-exact-lab-x-astra` v4: all six have identical 52 code cells. Metadata last runs are 12/17. `rank-fusion` v10 is `COMPLETE` but its output list is empty. These are not independent scoring candidates; the representative remains **(c) 保留** pending attributable score ref and full-runtime evidence.

## 12/20 10:45 JST — `.756` title variants and class-bias lead

- **(c) Stage2 screen leadとして保留** — [`lbjyang/ntl-756-w24-bias`](https://www.kaggle.com/code/lbjyang/ntl-756-w24-bias) version 1 has a code-only class-bias postprocess (`W=0.6`, per-class `B_RAW_MAP`) applied to the reader logits; it protects prior decisions and typo-prone rows. Metadata last-run is 12/17, with 19 datasets / 20 models on T4. The notebook body has no attributable `.756` score/ref or fold-safe evaluation of this new map. Kaggle CLI output proof says `visible_preview=true`, rows 3; log says `Public example only`. Treat the bias map as a hypothesis to screen on exact/fold-safe local outputs only after Stage1, not as a scored `.756` candidate. Provenance of the hand-tuned class offsets and overfit risk remain unknown.
- **(c) Stage2後処理screenまで保留** — Other 12/19 index titles from this stack (`kagglebbgg/ntl-0756-bias`, `lbjyang/ntl-754-w22-bias`, `bigbag1983/ntl-0754-bias`, `bigbag1983/ntl-0754-sink15`, `kagglebbgg/ntl-0754-clm50`, `kagglebbgg/ntl-0755-w24`) have COMPLETE sessions and `submission.parquet` / `variant-proof.json` output names, but no version-specific scoring ref in their source. `kagglebbgg/ntl-0756-bias` has the same 52 code cells as `lbjyang/ntl-756-w24-bias`; the inspected alternatives change R27 reader weight, Sinkhorn coefficient (`0.30→0.15`), or class-LM weight (`0.60→0.50`). Do not count title numbers as Public scores or launch full-runtime submissions without attribution and runtime evidence.

## 12/20 11:52 JST — latest DateRun page-1 candidates

- **(c) 保留** — [`huanansu/ntl-sk040-c8`](https://www.kaggle.com/code/huanansu/ntl-sk040-c8) v1 is indexed with a 12/20 run, while Notebook metadata says 12/17. The source explicitly attributes `.752` to Paysis’s parent and says that score belongs to the source version; this fork has no version-specific score/ref. Its 19 datasets / 20 models include OQ4, and the source describes a 3-row public example; end-to-end runtime is not measured. Do not count it as a new scored `.746+` version.
- **(b) 個別には試さない** — [`bigheadjr/ntl-v23-b754-verbatim`](https://www.kaggle.com/code/bigheadjr/ntl-v23-b754-verbatim) v1 cites Kozy V20 `.754` as the exact-copy parent, while its V23 experiment changes `CLM_W` from `.60` to `.50`. The executable code matches the already-audited `kagglebbgg/ntl-0754-clm50` code in all 51 cells apart from a comment in cell 0; neither has a V23-specific scoring ref. This is the same held CLM50 hypothesis, not independent evidence.
- **(c) 保留** — [`piloli/ntl-mz-v13-anytime-v9`](https://www.kaggle.com/code/piloli/ntl-mz-v13-anytime-v9) v9 has a source table claiming V12 `.752` and V13 `.754` from a 12/19 submission screenshot, but no version-linked scoring ref; V14 `.756` is explicitly “Pending Kaggle.” Session status is `COMPLETE` with `submission.parquet` and `variant-proof.json`, but the source’s three-row preview and 2×T4 plan do not establish full-run runtime. Keep pending a scoring ref and measured full-path runtime; do not count V14 as scored.
- **(b) 試さない** — [`akibshaikh07/name-that-llm-v10`](https://www.kaggle.com/code/akibshaikh07/name-that-llm-v10) describes the `.737` result as an earlier saved Version 4 and labels the current visible run a sparse three-row preview. It supplies no new `.746+` score/ref or full-runtime evidence.
- Page 2 of the same DateRun search is the already-audited `cosmorin` `.754` alias batch; no distinct score attribution or source change appeared.

## 12/20 12:24 JST — new Huanansu DateRun entries

- **(b) 個別には試さない** — [`huanansu/ntl-bh754-c8`](https://www.kaggle.com/code/huanansu/ntl-bh754-c8) v1 is executable-code identical to the already audited [`bigheadjr/ntl-v23-b754-verbatim`](https://www.kaggle.com/code/bigheadjr/ntl-v23-b754-verbatim): both have 51 identical code cells, with the V23 `CLM_W 0.60→0.50` experiment. The `.754` belongs to parent V20; neither alias has a V23-specific scoring ref. This adds no independent evidence.
- **(b) 個別には試さない** — [`huanansu/ntl-lbw27-c8`](https://www.kaggle.com/code/huanansu/ntl-lbw27-c8) v1 is byte-for-byte code-cell identical to previously held [`lbjyang/ntl-752-w27w15`](https://www.kaggle.com/code/lbjyang/ntl-752-w27w15): R27 weight `2.2→1.5`, with the same 20 models / 19 datasets. The `.752` slug title is not a version-specific score/ref; see the 10:15 entry.
- **(c) 保留** — [`huanansu/ntl-ember27-c8`](https://www.kaggle.com/code/huanansu/ntl-ember27-c8) v1 changes the `.734` parent preset to GLM share `0.55→0.65` and class-LM weight `0.6`. Notebook metadata last-run is 12/17 despite the 12/20 DateRun index; the session is `COMPLETE`, but no score/ref is attributed to this preset and full-path runtime is unmeasured. Do not count it as a new `.746+` version; revisit only with attributable scoring/runtime evidence or a specific Stage2 result.

## 12/20 12:47 JST — new DateRun `.754` and Dennis pair-decision entries

- **(c) 保留** — [`bigbag1983/ntl-0754-w042`](https://www.kaggle.com/code/bigbag1983/ntl-0754-w042) v1 is a public offline two-T4 notebook, but its opening attribution says the `.752` score belongs to Paysis’s parent. This version changes the reader mix (e162 NF4 weight 2.2, GSQ3 0, native Q8 0.40, ATLAS 0.44); its own score/ref is not given. Its completed session log explicitly says `Public example only`, verifies only 3 rows, and has no full-path runtime. DateRun indexing says 12/20 while notebook metadata says last run 12/17; treat that timestamp conflict as unresolved. No new `.746+` scored version established.
- **(c) 保留** — [`dennis6886/name-that-llm-atlas-pair-decisions`](https://www.kaggle.com/code/dennis6886/name-that-llm-atlas-pair-decisions) v1 describes `.744` as belonging to linked Dennis V43 and tests the 0.48 pair weight in its decision table. Its completed session output runs the public three-row format path and writes a proof artifact; there is no version-specific scoring ref or measured full competition runtime. Keep as an implementation/threshold diagnostic, not a new scored candidate.
- The two `COMPLETE` session statuses therefore show successful preview execution only. This audit does not infer full hidden-test execution or score from them.

## 12/20 13:09 JST — additional `.754`/`.755` DateRun forks

- **(c) 保留** — [`ievafil/ntl-v754-27b-nf4`](https://www.kaggle.com/code/ievafil/ntl-v754-27b-nf4) v1 is code-cell identical to the `.754`/`.755` family except `atlas_rules.WEIGHT` changes from `0.42` to `0.44`. **(c) 保留** — [`huanansu/ntl-vk755t-q4`](https://www.kaggle.com/code/huanansu/ntl-vk755t-q4) makes the same weight change plus one additional cell edit. **(c) 保留** — [`hhhhhhyc/ntl-0754-glm60-v1`](https://www.kaggle.com/code/hhhhhhyc/ntl-0754-glm60-v1) likewise changes the ATLAS weight `0.42→0.44`. Their visible session outputs all say `Public example only` and verify 3 rows; none supplies a version-specific scored ref or full-path runtime. They are not established `.754+` scoring improvements. Search DateRun says 12/19 but each notebook metadata reports 12/17; retain that timestamp discrepancy as unresolved.
- The three sessions are `COMPLETE`, but their logs are preview-only. Do not infer a hidden-scoring run or runtime from that status.

## 12/20 13:12 JST — more DateRun variants

- **(c) 保留** — [`huanansu/ntl-vk755b-c7`](https://www.kaggle.com/code/huanansu/ntl-vk755b-c7), [`huanansu/ntl-bb754d-q4`](https://www.kaggle.com/code/huanansu/ntl-bb754d-q4), and [`junction985985/ntl-v44-minusr27b-pub752-tar27`](https://www.kaggle.com/code/junction985985/ntl-v44-minusr27b-pub752-tar27) each alter the shared `.752`/`.754` stack: the first gives no version-specific score, the second describes per-row averaging over active readers, and the third adds a separate tarunnn R27B input. Their completed sessions all log `Public example only` and 3 verified rows; no version-specific score ref or full-path runtime was found. Do not promote the title score to evidence.
- **(b) 試さない** — [`star231/ntl-source-probe`](https://www.kaggle.com/code/star231/ntl-source-probe) v8 ends in `ERROR`: its input resolver raises `FileNotFoundError` for incomplete `ntl-prefixb-full-115` mounts. It has no usable output or score evidence.
- **(c) 保留** — Kaggle search lists [`huanansu/ntl-v789-c7`](https://www.kaggle.com/code/huanansu/ntl-v789-c7), but both `kernels.get` and file-list MCP calls were denied. A read-only pull with the locally configured Kaggle CLI returned HTTP 403 `You don't have access to this resource`; no private content was modified or exposed. The `.789` title alone is not score evidence; revisit if an authorized public source becomes available.
- **(b) 試さない** — [`gatewood/how-to-hit-0-754-ntl-one-weight-exact-lab`](https://www.kaggle.com/code/gatewood/how-to-hit-0-754-ntl-one-weight-exact-lab) documents ref `60086321` at `.754`, but its stated recipe is the already measured one-weight `.754` stack. It adds provenance/runtime notes, not a distinct inference candidate to resubmit.

## 12/20 18:35 JST — new DateRun `.756` titles and `.754` refinements

- **(b) 試さない** — [`hhhhhhyc/ntl-0756-pf-v1`](https://www.kaggle.com/code/hhhhhhhyc/ntl-0756-pf-v1), [`hhhhhhyc/ntl-0756-b40-v1`](https://www.kaggle.com/code/hhhhhhhyc/ntl-0756-b40-v1), and [`hhhhhhyc/ntl-0756-b80-v1`](https://www.kaggle.com/code/hhhhhhhyc/ntl-0756-b80-v1) are each version 1; notebook metadata says last run 12/17 although DateRun search surfaced them on 12/20. Their own source attributes `.752` to the Paysis parent, and each public session's `variant-proof.json` plus `submission.parquet` is a `visible_preview` of 3 rows. No version-specific `.756` score/ref or full-path runtime is provided; title is not score evidence.
- **(b) 試さない** — [`caseyjpn20261126/name-that-llm-0-754-verified-reproduction`](https://www.kaggle.com/code/caseyjpn20261126/name-that-llm-0-754-verified-reproduction) identifies the `.754` as the original prvsiyan Notebook's result and says this reproduction was not resubmitted; its public preview only checks output generation. It is not a distinct scored candidate.
- **(c) 保留** — [`flexonafft/ntl-when-the-ensemble-disagrees`](https://www.kaggle.com/code/flexonafft/ntl-when-the-ensemble-disagrees) v77 reports `adaptive_reader_overdrive` with reader weight 2.4 and ATLAS 0.44, but the session proof is a 3-row preview. Its 69-minute allowance applies only to the 27B reader; full-path runtime and a version-specific score/ref are absent. Hold for attributable full-run evidence.
- **(b) 試さない** — [`kozykappa/lb-0-754-ntl-adaptive-ensemble-refinement`](https://www.kaggle.com/code/kozykappa/lb-0-754-ntl-adaptive-ensemble-refinement) v43 says it preserves the prior `.754` scoring configuration. Its `locked-Coverage` output is a 3-row preview, with no distinct scoring ref or measured full runtime; it adds no measured score over the current ref `60117685` `.754`.
- **(c) 保留** — [`maratsaratov/0-754-line-qwen3-8-27b-nf4-reader-at-weight-2-2`](https://www.kaggle.com/code/maratsaratov/0-754-line-qwen3-8-27b-nf4-reader-at-weight-2-2) v9 claims `.754` and says its modelling code copies a scored V1 (`scriptVersionId 384386284`) with reader weight 2.2 versus the `.752` parent at 2.0. The current V9 session output is still a 3-row preview, and no separate attributable scoring ref or full runtime is exposed. Hold pending verification; it does not currently exceed our `.754` best.
- The DateRun index/Notebook metadata timestamp mismatch remains unresolved for several entries. No newly inspected notebook establishes a score above the existing `.754` best, so none is promoted for submission; no submission was made in this audit.

## 12/20 13:24 JST — `.789` title and soft-fork checks

- **(c) 保留** — [`pedrowesterhout/ntl-0789-cluster`](https://www.kaggle.com/code/pedrowesterhout/ntl-0789-cluster) v1 attributes `.752` to Paysis’s parent; its own `.789` title has no score ref in the notebook. Its `COMPLETE` output says `Public example only` and verifies 3 rows. This accessible notebook does not validate Huanansu’s separately inaccessible `.789` slug.
- **(b) 試さない** — [`pedrowesterhout/ntl-0754-dualsvc`](https://www.kaggle.com/code/pedrowesterhout/ntl-0754-dualsvc) calls itself a `.754` reproduction of Kozy V1; its session is preview-only with 3 rows, not a distinct scored candidate.
- **(c) 保留** — [`csvyyds/ntl-755-vk-typography-soft-fork`](https://www.kaggle.com/code/csvyyds/ntl-755-vk-typography-soft-fork) has the same shared stack with ATLAS weight `0.42→0.44` and an added saved pre-typo prediction variable. The `.755` title is not tied to a scoring ref; the completed session is again a 3-row preview. No full runtime evidence is reported.
- These outputs confirm that a `COMPLETE` kernel session can be only the visible preview path; do not use it as evidence of `.789`/`.755` full competition scores.

## 12/20 20:58 JST — new `.755` Cross-Family ATLAS version

- **(c) 保留** — [`wellkilo/lb-0-755-name-that-llm-cross-family-atlas`](https://www.kaggle.com/code/wellkilo/lb-0-755-name-that-llm-cross-family-atlas) is now v4; its source attributes `.755` to v3 (`scriptVersionId 385281963`). The exact v3 session is `COMPLETE`, but its public `run-check.json` says `preview=true`, `rows=3`, elapsed 17.31 seconds, and its `submission.parquet` has only 3 rows. This proves format-preview execution, not the claimed score or full hidden-path runtime; no attributable submission ref was found. Read-only v3 code review shows a potentially distinct cross-family ATLAS recheck for unchanged close calls (GPT/Kimi/Qwen and GLM/Claude), capped at 64k token positions and at most 1% of test predictions; comparison selection uses `tbn12321/ntl-stack-oof` v2, a different base stack. It has not been measured on our prompt-grouped folds. Hold until an attributable score/runtime and local OOF effect are established. The public metadata lists the OQ4/Qwen14 adapter among its inputs; if reconsidered, check Rules 6(a) for that external weight and record the provenance risk.
- **(c) 保留** — [`lucifer19/name-that-llm-the-apex-trial`](https://www.kaggle.com/code/lucifer19/name-that-llm-the-apex-trial) v7 reports `.754` at submission ref `60129019`, but this remains author-attributed in the Notebook source; another paragraph says v6 holds the scored run. The Notebook gives a 6.74-hour practice stage time and allocates up to 8h51 for the hidden run, not an actual full-path runtime; it also says there are no held-out predictions for the full stack. Since the claimed score ties current best ref `60117685`, do not submit a near-duplicate now. Keep it as a possible Jan 10 alternate because it carries a different reader/asset chain; verify attribution and error complementarity before selection.
- **(b) 試さない** — [`cosmorin/0-754-ice-gate-b-public-verified-lab-x-glm-5-4`](https://www.kaggle.com/code/cosmorin/0-754-ice-gate-b-public-verified-lab-x-glm-5-4) v9, [`cosmorin/0-754-help-public-verified-lab-x-astra`](https://www.kaggle.com/code/cosmorin/0-754-help-public-verified-lab-x-astra) v13, and [`maverickss26/kaggle-name-the-llm-v5`](https://www.kaggle.com/code/maverickss26/kaggle-name-the-llm-v5) v10 designate the existing unchanged V65 + 0.44 ATLAS `.754` build as the scored path; their experimental switches are off by default. They do not identify a distinct measured improvement over ref `60117685`, so do not spend a submission on this same-score build.

## 12/20 21:16 JST — late DateRun source batch

- **(b) 個別には試さない** — [`bigbag1983/ntl-0755-fork`](https://www.kaggle.com/code/bigbag1983/ntl-0755-fork) v1 identifies itself as the same Cross-Family ATLAS inference code as Wellkilo v3, whose `.755` remains unverified: the fork session is `COMPLETE` but its output is only the exact 3-row public preview (`preview=true`, 18.4s), with no separate score ref or full runtime.
- **(b) 試さない** — [`mohitsagar99/ntl-own-lora-svm-infer`](https://www.kaggle.com/code/mohitsagar99/ntl-own-lora-svm-infer) v6 reports prompt-grouped OOF `.5595` for its Qwen3 LoRA + SVM blend; the notebook provides no attributable Public score or evidence that it complements the current `.754` pipeline. Its Open Pool and model components would need provenance review before adoption.
- **(b) 試さない** — [`ghazarosbarseghyan91/ntl-queue-ramp`](https://www.kaggle.com/code/ghazarosbarseghyan91/ntl-queue-ramp) v44 is a measured study of the existing `.754` floor and sibling postprocessing, not a distinct scored build; no new component is established for the current pipeline.
- **(b) 試さない** — [`sameershaikh27/name-that-llm-how-much-does-extra-data-buy`](https://www.kaggle.com/code/sameershaikh27/name-that-llm-how-much-does-extra-data-buy) v6 reports a character-only Open Pool scaling study (BA `.3289→.4404`), which does not establish a candidate near the current `.754` stack.
- **(b) 試さない** — [`evgendvorkin/name-that-llm-one-prompt-18-worlds`](https://www.kaggle.com/code/evgendvorkin/name-that-llm-one-prompt-18-worlds) v29 is a research/EDA notebook with no distinct scoring ref or inference candidate identified in the inspected opening sections.
- **(b) 試さない** — [`parikharyan/notebook0766f4ce2d`](https://www.kaggle.com/code/parikharyan/notebook0766f4ce2d) v14 is labeled an interactive GPU measurement notebook, not a competition submission; its opening reports local results below the current pipeline and supplies no attributable Public score.
