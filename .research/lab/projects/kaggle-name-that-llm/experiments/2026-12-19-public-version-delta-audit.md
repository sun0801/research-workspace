# 2026-12-19 公開版差分・runtime監査

## 調査結果

2026-12-19 JSTにKaggle search / notebook metadata / 固定versionのCLI pull / 公開session outputを突合した。候補タイトルのscoreは、該当Notebook versionと採点結果が直接結びつかない限り未検証として扱う。

| 候補 | 実差分・score帰属 | offline / 実行条件 | 判定 |
|---|---|---|---|
| kozykappa `lb-0-754-ntl-qwen3-8-27b-nf4-weight-2-20` v1 | 初回監査の「差分なし」は誤り。後続の固定version pullでPaysis v11との唯一のcode差分を確認: cell 20 のQwen 27B NF4 reader weight `2.0→2.2`。51 code cells中の他50 cellsと19 Dataset/20 Model/kernel refsは一致。score refは未提示。 | T4 x2 / Internet disabled。workerは1.15h capだが、公開sessionは3-row previewのみで全体runtimeは未測定。 | **(c) 保留**。vkmxoa ref`60095525`の採点待ち中。次候補として同一codeのBanany v20 portを準備。 |
| vkmxoa `ntl-0773-nosinkhorn` v1 | Paysis v11に対するcode cell差分は1点、`--sinkhorn` `0.30→0.0`。タイトル“nosinkhorn”と実コードは一致。`.773`の採点ref/版への帰属は未確認。公式Public LBに`.773`のteam rowはあるが、team名GerwynでNotebook authorとの対応は未確認。最新sessionは`visible_preview=true`、3 rows、約27秒。 | 2xT4 / Internet disabled / 19 datasets・20 models。変更は後処理値のみで親の推論時間と同等見込み。親Paysis v1は作者が`.752`採点済みと記述するが、正確な全体runtimeと9h余裕は未測定。 | **(a) 試す**。`.773`は未検証の作者表示としてリスク記録し、sinkhornを切る差分をprivate full-scoreで独立確認する。 |
| Bigbag/Aikh `ntl-0744-w050` v1 | Aikh `.44`との差分はATLAS weight`.44→.50`のみ。 | T4 x2 / offline。より前のAikh`.44` private full-score ref`59955917`は9時間超過。`.50`の公開runは3-row preview。 | **(b) 試さない**。同じ全推論構成の`.44`がruntime超過し、`.50`に完走余裕の根拠がない。 |
| Dennis v42 postprocess using shared intermediate scores | Our private output manifest has code files plus `submission.parquet`; shared full-pipeline score artifact is not exposed. | Would require the expensive model stages again if no score artifact is supplied. | **(c) 保留**。intermediate score artifact is not currently available to apply a one-step postprocess. |

## 選定する候補

- **選定**: `vkmxoa/ntl-0773-nosinkhorn/1` をprivate forkし、preview確認後、同一コードのfull hidden runを1回だけ採点する。比較元は当方Dennis v42 ref`59940647` Public`.744`、親Public候補はPaysis v1 author-reported`.752`。Notebook title`.773`は検証済みscoreとして扱わない。
- **理由・期待効果**: base stackを維持してsinkhorn設定だけ`.0→.30`に変える。source titleの`.773`が当該versionの正しいscoreならref`.744`比`+.029`だが、score-to-version mappingは未検証であり、改善幅の見込みは作者表示に依存する。
- **時間見積もり**: 2xT4/offline。親Paysis v1は`.752`採点済みとのsource記述があり、同じ推論コードのためfull runが9h capを通る根拠はある。正確な全体runtime/slackは未測定。変更は後処理値だけなので推論時間は親と同じ見込み。Kaggle 9hをhard stopとして結果を判定する。
- **Rules・risk**: 2026-12-19 13:57 JSTに公式Rulesを確認。Rules 6(a)のpublic/free-or-reasonableness条件を満たす公開Kaggle inputsとして扱い、license/provenance metadataの不明確な一部assetsの残余riskを記録する。Rules上の明示的禁止、有料API、private dataは見つけていない/使わない。
- **提出前比較**: Public LB `.773` entry is not attributed to the author by available metadata; candidate score remains unknown until our hidden run completes. At this stage no nearby variants were queued.

## 追加監査・次候補（2026-12-19 15:50 JST）

- `banany338/name-that-llm-0-754-explained-readers-glm-kimi` v20を固定version pull。Notebook冒頭は「V20 scored .754」と記載し、Paysis`.752`からの1行差分をQwen 27B NF4 weight `2.0→2.2`と説明。cell sourceを実比較すると、Banany v20はKozy v1と51/51 code cellsが一致し、inputsの19 Dataset・20 Model・1 Kernel refも集合として一致。Paysis v11とはcell 20のweightだけが異なる。Banany v24のKimi probe `0.10→0.07`はscore/ref未提示なので **(b) 試さない**。
- **次候補判定: (a) 試す**（現在のref`60095525`が終わった後）。Banany v20をpermissive private forkし、inference code/input refsは変えず、Notebook metadataだけprivate slug化・Internet無効化する。比較元はDennis ref`59940647` Public`.744`、公開上の親はPaysis v11`.752`、対象versionのscoreはauthor-reported`.754`でref未確認。狙いはweight差分単独のfull-score再確認であり、過去score claimを確定値としては扱わない。
- Runtime: T4 x2。ソースには27B reader 1.15h capとローカルmount/offline inference codeがあり、HTTP/download API呼び出しは見つからなかったためInternet無効化でpreviewする。V20 score claimは過去の正常採点を示唆するが、採点refと正確な全体runtime/slackは未確認。hidden submissionは`60095525`の結果後、rate/GPU quota・UTC日次件数・公式条件・preview schemaを再確認してから1回だけ行う。
- Risk: `nuridudak/ntl-q14-lora-v4`はDataset metadataが`Other (specified in description)`、説明欄空。ユーザー承認済みの12/15「委任の線引き」に従い、公式外部データ条件の公開・無償アクセスを確認したpermissive使用として残余リスクを記録する。有料/非公開資材は使わない。公式Competition overviewは「Freely & publicly available external data」とInternet無効・9時間上限を記載（https://www.kaggle.com/competitions/name-that-llm/overview/description）。
- Draft `suntree0801/ntl-private-kozy-0754-v20-20261219`をローカル準備。Notebook 55 cells / 51 code cellsはBanany v20と同一。metadataはprivate、Internet off、T4、親の全input refs、`id_no`なし。現ref pending中のためpush/preview/score runは行わない。


- 2026-12-19 14:05 JST execution update (superseded by the 14:15 and 14:50 updates in the vkmxoa trial log): the first push attempts returned 403; subsequent `id_no` removal/new-slug pushes succeeded and the preview completed. The original 403 cause is not established.

## 12/19追加公開版の候補監査（17:26 JST）

Kaggleの公開Notebook検索で vkmxoa `ntl-0789-cluster-assign-on`、`ntl-0786-bias-w06`、`ntl-0785-r27det1024-divfix`、`ntl-0783-r27full-adaptbs`と、csvyydsの`.755`派生Notebook群を見つけた。vkmxoa各候補はcurrent version 1。Notebook metadataでは19 Dataset・20 Model・1 Kernel、T4 GPU、Internet offを確認した。検索結果のtitle scoreだけで採点結果とはみなさず、各versionに対応するrefは取得できていない。

| 候補 | 実差分・実行条件 | 判定 |
|---|---|---|
| vkmxoa `ntl-0789-cluster-assign-on` v1 (`.789` title claim) | 既存stackに`--sinkhorn 0.0→0.30`を戻し、guard付きTF-IDF word+char cluster assignmentを追加。既定35%変更上限、失敗時base保持、preview (`FAST_COMMIT`)では追加処理をしない。19/20/1 mounts、2xT4/offline。全件runtime・score/ref mappingは未確認。 | **(a) 試す**（現 ref完了後）。prompt-grouped proxy screenと追加処理のCPU実測を通過。`.789`は確認済みPublic scoreとしては数えない。 |
| vkmxoa `ntl-0786-bias-w06` v1 (`.786` title claim) | `B_RAW_MAP`の固定class biasをlogitsに`W=.6`で加える後処理を追加。独立prompt-grouped評価や版対応score refは未確認。 | **(b) 試さない**。固定biasの独立根拠がなく、まず差分の異なるcluster案を監査する。 |
| vkmxoa `ntl-0785-r27det1024-divfix` v1 (`.785` title claim) | Qwen 27B runnerに`max_rows=1024`と1.5h capを指定。full test全行を処理した証拠・score/ref対応・9h内の余裕は未確認。 | **(b) 試さない**。全件予測の根拠とruntime余裕がない。 |
| vkmxoa `ntl-0783-r27full-adaptbs` v1 (`.783` title claim) | Qwen27Bを全行対象（`max_rows=0`）、token budget 2048・max batch 16、stage cap 4.5h。版対応score refと他stage込みの9h完走根拠なし。 | **(b) 試さない**。4.5h capを含むpipeline runtimeの余裕が確認できない。 |
| csvyyds vkmxoa-derived `.755` typography / bias / nosinkhorn / R27 forks | 複数の似た派生を検索で確認。個々のscore ref・offline/runtime根拠は未監査で、title claimは現best ref`.744`比の採用根拠にならない。 | **(b) 試さない**。本巡では内容を掘らず、近い設定の連投を避ける。 |

判断・次の行動: vkmxoa `.789`はスコア主張とruntimeが未検証なので、Public `.746`超候補としてはまだ数えない。一方、既存stack後段への独立追加であり、候補として完全に捨てず保留する。active ref `60095525`の結果後、次のhidden runを選ぶ前にscore/ref対応とTF-IDF後段の代表件runtimeを調べ、Kozy v20との優先度を記録する。候補順位が決まるまでKozy draftもpushしない。理由・リスク: title claimからの性能推定に依存せず、同一baseへの重複提出と未計測runtimeの9h超過を避ける。

## `.789` cluster candidate のprompt-grouped screenと選定（17:44 JST）

- exact-source comparison: Public `ntl-0789-cluster-assign-on` v1と、現在のactive `.773` private Notebookは既存51 code cellsのうち推論cell20で`--sinkhorn 0.0→0.30`、さらにguard付きcluster cellを1つ追加した差分。他のcode cellsは一致。従って`.789`はcluster追加だけでなくSinkhorn復帰も含む。Paysis v11→vkmxoa `.773` の実差分は逆向きの`0.30→0.0`。
- Local screen: 5-reader stackerを各foldのtraining prompts内だけでfitし、Sinkhorn 0.30 / target-mix .35もfold training labelsだけでcalibrate。public cluster cellへ渡したのはheld-out prompt rowsとOOF scoresのみ、labelsはcell終了後の採点にのみ使用。Held-out rowsを各fold内だけでclusterし、prompt mixing/cross-fold assignmentを防いだ。
- primary pooled BA: meta-stack `.689098` → Sinkhorn `.690950` → cluster `.802438`; independent confirmation: `.689843` → `.692066` → `.807626`. 702/701 rows changed; all 10 fold runs recovered prompt groups exactly (ARI `1.0`) with zero mixed-prompt clusters. This remains a five-reader proxy screen, not the full vkmxoa stack or a Public LB prediction.
- Runtime: exact cluster cell took 7.75s for 2,699 official train texts on Host142 CPU, peak process RSS 433 MiB; the 10 per-fold validation runs totaled 4.46s per split. A quadratic 3,997-row projection is about 17s. Local Host142 timing is a stage-only estimate, not a Kaggle T4 measurement or full pipeline 9h proof. Local `test.csv` was only the 3-row preview.
- Private draft prepared at `notebooks/ntl-private-vkmxoa-0789-cluster-20261219/`: title/slug changed, private true, Internet off, T4 enabled; 19 Dataset / 20 Model / 1 Kernel sources preserved; `id_no` absent. Notebook source copy verified with `sha256sum -c /tmp/ntl-vkmxoa-0789-draft.sha256` (“一致”). It has not been pushed or submitted.
- Decision: **(a) 試す** after ref `60095525` terminates and its actual score/runtime are recorded. Before push/hidden scoring, re-run rate guard, quota/daily count/active-ref gates and official pre-submit check; private preview is schema/mount-only because `FAST_COMMIT` disables this cell. Full run is one candidate only. `.789` title score remains unverified. The `.754` Kozy v20 draft is **(c) 保留** behind this stronger, independently screened candidate.
- Reason/risk: held-out group recovery and proxy BA are strong and the measured add-on is small; however the base is not the exact vkmxoa logits, source title has no score-ref mapping, and local CPU timing does not prove Kaggle runtime.

## 新着versionの短期監査（2026-12-19 18:17 JST）

Kaggle notebook searchで当日更新扱いの候補を取得し、固定version `v1` の本文・metadata・公開session outputを照合した。

| 候補 | 確認できた差分・証拠 | 判定 |
|---|---|---|
| `bigbag1983/ntl-0754-divsink` v1 | per-row active-member divisor修正とSinkhorn`.30→.15`の2変更を同時に含む。`.754`はNotebook title、本文が保証するのは親Paysis`.752`などの出典score。対象versionの採点ref、OOF効果、全体runtimeは未確認。 | **(b) 試さない**。変更が分離されず、現在選定済みのcluster候補より対象versionの結果根拠が弱い。 |
| `bigbag1983/ntl-0754-kpw07` v1 | Kimi `PROBE_WEIGHT .10→.07`の単一変更。`.754` title claimのみで、対象versionのref・独立OOF効果・全体runtimeは未確認。 | **(b) 試さない**。Kimi weight変更の独立根拠がなく、同じbase近傍を続けて提出しない。 |
| `jeamsblue/ntl-rsi-750-balance-015` v1 | 本文はSinkhorn`.30→.15`、OOF`.79767`対`.79655`（base argmax`.79693`）、Public`.750`・ref`60067031`（12/19）と記載。これは作者の明示的主張だが、Kaggleの公開`V1` sessionは`COMPLETE`でも`Exact public format preview: True`・`Verified rows 3`だけで、採点refとの版対応やfull runtimeを独立には証明しない。T4 x2 / Internet off。 | **(c) 保留**。`60067031`とv1の対応・正常full runtimeを公開記録で確かめるか、先行する`.789` private trialの結果を見て優先度を再判定する。 |

判断・リスク: 今回の新着だけで提出待ちqueueは変更しない。`60095525`完了後、既に選定したvkmxoa`.789`の試行を先に評価し、その実score/runtimeと併せて`.750`報告の採用価値を比較する。公開Notebook内のref記述は作者報告として扱い、独立確認済みLB値とは区別する。

### `.750` balance variant: OOF provenanceの補足（18:21 JST）

- `tbn12321/ntl-stack-oof` v2 READMEを取得。CC0、2,699行の5-fold prompt-grouped OOFで、各promptは一foldだけに入り、stack combinerは残り4foldでfit。ただし収録はfinal-stack出力のみ（member別OOFなし）。作者自身がOOF BA`.797`に対して同一stackのPublic LB`.758`、約`.04`の楽観差を明記している。
- `.750` Notebookには`.15`/`.30`比較と`.79767`/`.79655`の数値が説明文にのみあり、当該OOF DatasetはNotebook metadataのinputに含まれず、比較を実行するコードも見つからない。本文の`.750` ref`60067031`主張も現在の公開session（3行preview）からは独立照合できない。
- したがって前表の(c)保留を維持する。`60067031`の正確なNotebook-version対応を確認できない限り、`.750`を採点成功済み候補や`.789`より優先する根拠にしない。OOF差は楽観差のある別stack上の作者報告として扱う。

### `.750`のSinkhorn設定を公開OOFでfold-localに再評価（18:25 JST）

- `tbn12321/ntl-stack-oof` v2の`stack_oof.npz`（CC0）をKaggle CLIで取得。2,699 IDs・18 class・5 foldを検査し、ローカル公式trainとID順・label対応が一致、150 promptがfoldを跨がないことを確認した。
- 既存評価器のSinkhorn式（target mix`.35`、100回の反復）を使い、各held-out prompt foldの確率周辺分布はvalidation rowsから、class priorは残り4 foldのlabelsだけから推定。GPUなしのCPU評価。pooled BAはbase/weight`.00` `.796925`、`.15` `.796182`、`.30` `.798407`。`.15`は`.30`より`.002225`低く、baseより`.000743`低い。これはNotebook説明文の`.15 > .30`というOOF差と逆向き。
- 制限: このDatasetはfinal-stack logitsだけで、README自身がOOFはPublic LBより約`.04`楽観的と警告し「stack combinerのみOOF」とする。したがってこれはDennis v42やRSI v1そのものの評価ではなく、引用された別stackに対するfold-localな移植screen。LB値へ外挿しない。
- 判定: `.750`候補は依然 **(c) 保留**。Notebook-versionとref`60067031`の対応が未確認で、本文だけのOOF効果はfold-local再計算で再現せず、より強い`.789`候補の採点後に改めて比較する。

## score-descending検索の追補（2026-12-19 18:38 JST）

Kaggleのscore-descending Notebook検索から上位3候補のversion source・親とのcode-cell差分を短く確認した。

| 候補 | version・実差分・結果根拠 | 判定 |
|---|---|---|
| `ozertuu/0-754-dual-svc-residual-refinement-apex` v47 | 本文は「Kozy V1のPublic`.754` reproduction」と明記。親`kozykappa/lb-0-754-ntl-qwen3-8-27b-nf4-weight-2-20` v1とcode cellは推論処理が一致し、追加1 cellは`FAST_COMMIT`時だけの可視preview診断。`.754+`は当versionの採点refに結び付いていない。 | **(b) 試さない**。推論コードが親と同じで新しい実験候補ではない。 |
| `areebbb/0-754-every-model-leaves-a-fingerprint` v67 | 本文の履歴ではV65がPaysis`.752`を再現、V66はreader weight変更後`.735/.733`、V67はclass-LM weight`.7`。Figureは最後の`.754`をKozyの参照scoreとして説明。title`.754`は現versionの採点値ではない。Kozy v1とのcode差分は2 cellsだがcurrent V67のscore refなし。 | **(b) 試さない**。既知の`.754`参照versionより実測根拠が弱く、V66のpublic結果も低い。 |
| `prvsiyan/beauty-in-residual-voices` v52 | offline / 2×T4 / 20 Dataset・20 Model。4,000行のtrain-based practiceはbase完了4.39h、最終段6.74h（共有deadlineまで121分）と報告するが、readerがtrainを見たためaccuracyはin-sample。Section A/Bは別stackのOOFを使用し、OOFの約`.04` optimismも明記。本文は同じprompt-group decoderがPublic`.735→.610`へ落ちた（12/16）と報告し、このvariant自体のpositive score/refはない。 | **(b) 試さない**。runtime rehearsalは参考になるが、同じdecoderのLB悪化と未採点versionを覆す根拠がない。 |

判断・リスク: 既選定のvkmxoa`.789` trialを維持する。`.754+`などの見出しは版固有のscore証拠と区別し、既知の親score・preview-only run・practice runtimeを当該versionのfull-score結果として数えない。

## 公開Notebook追跡の追補（2026-12-19 20:40 JST）

- **(c) 保留 — `huanansu/ntl-vk755b-c7` v1**。metadataはpublic・offline・GPU・19 Dataset/20 Model、sessionは`COMPLETE`で`submission.parquet`を含む出力を持つが、このversionに紐づく採点ref/Public scoreは確認できない。説明文はPaysis`.752`からNF4 reader係数`2.0→2.2`とする一方、実行cellではr27 weightが`2.4`。既選定Kozy V20は`.2.2`で、重なる27B reader系統の近接係数違いを先に重ねず、vkmxoa`.789`とKozy V20の結果後に再判断する。
- **(b) 試さない — `helen0/ntl-v56-nf4-220` v1**。51 code cellsをBanany V20と順序付きで比較し、全51が完全一致。NF4 r27 weight`.2.2`で、既選定Kozy/Banany V20と同じ実装候補の重複なので別Notebookを提出しない。
- **(b) 試さない — `chaitanyagullapalli/ntl-v2b-gated-marginal` v1**。offline GPU NotebookでV65`.743`系を基にclass-balanceとsibling-review capを変更。4,000行のpracticeはtrainから作るrun-time rehearsalで、独立prompt-grouped BAや当versionの採点refを示さない。既存のfold-safe cacheは当該baseと一致せず、同一OOF比較の足場がないため候補化しない。Rules 6(a)の公開入力条件を適用し、資産provenanceは残余riskとして扱う。有料API・非公開データを使う根拠はない。

## score/ref付きの再現報告（2026-12-19 21:38 JST）

- **(b) 別候補としては試さない — `knightfork/name-that-llm-0-748-reproduction-what-worked` v3**。NotebookはKozy V20相当を再現したと述べ、自身のsubmission ref`60090920`を`COMPLETE`・Public`.748`、提出物を原著者の出力とbyte-identicalと報告する。一方、唯一のcode cellは提出parquet比較関数とsynthetic self-testで、推論コードを含まない。scoreはauthor-reportedのまま扱い、別実装/別提出にはしない。weight`2.2`版は採点、`3.0` siblingはno-scoreとの説明もあるが、timeout原因は著者の推定として同系統の9h runtime riskに含める。

## NF4 weight 2.2 のscore/ref報告追補（2026-12-19 22:48 JST）

- **(c) 保留 — `gatewood/how-to-hit-0-754-ntl-one-weight-exact-lab` v3**。Notebook本文はPaysis`.752`/ref`60049191`から27B NF4 reader weightを`2.0→2.2`にした1点変更とし、自身のref`60086321` Public`.754`を報告。metadataは現version v3・offline・T4・19 Dataset/20 Model/1 Kernel。`kaggle kernels pull`で取得したsourceのcode 51 cellsは、現在のprivate`.789` draftに51/51含まれ、同draftの追加はguard付きcluster cell 1つ。sourceとvkmxoa`.773`のcodeは50/51一致し、唯一の推論設定差は`--sinkhorn 0.30→0.0`。session `COMPLETE`・38出力ファイル（`submission.parquet`を含む）は確認したが、公開セッションが全hidden入力を処理した証拠ではなく、ref`.754`と9h完走は本文の著者報告。検索結果last-runは12/19、Notebook metadataは12/16と不一致。
- **(b) 試さない — `huanansu/ntl-vk754r-z5` v1を別候補として**。同じ`2.2`変更を説明し、51 code cellsのうち48はGatewood v3と完全一致するが、当versionのscoring refは確認できない。`knightfork`の`.748`再現報告も推論コードを含まないため、これらを独立した追加score証拠とは扱わない。
- **(c) 次候補として保留**。現在preview中のvkmxoa`.789` draftは、Gatewood v3のコードをそのまま含むbaseにguard付きcluster後処理を1 cell追加した版。ref`60086321`の`.754`報告をbaseの根拠にするが、Kaggleでのref/scoreと全体runtimeの独立確認は未完了。まず現在候補のpreviewと採点結果を確定する。

## 近接clone・cluster・CPU baselineの追補（22:54 JST）

- **(b) 試さない — `hhhhhhyc/ntl-0754-{glm60,svc14,w20,w24}-v1`**。4版は同じ`.754` reproduction説明と親Kozy v1へのリンクを持つが、当該versionの採点refは示さない。共通で19 Dataset/20 Model/1 Kernel・offline/T4。`w20`/`w24`はreader係数`2.0`/`2.4`で、Gatewood v3の`2.2`採点ref報告を流用できない。code cellsもGatewoodと50–51/51一致で、別独立のLB証拠ではない。
- **(c) 保留 — `pedrowesterhout/ntl-0789-cluster` v1**。offline/T4・19 Dataset/20 Model/1 Kernel。本文の`.752`はPaysis親版のscoreと明記し、このversion自身の`.789` score/refはない。average-link threshold`.90`のprompt-cluster codeを含むため、現在のTF-IDF cluster候補の採点後に必要なら差分を比較する。
- **(b) 試さない — `eewnah1/name-that-llm-tfidf-prompt-constraint` v1と`name-that-llm-tf-idf-prompt-constraint` v1**。2件は3 cells全て完全一致。1 code cellにchar/word TF-IDF、prompt-grouped split、text clusterと1-label-per-prompt assignmentのコードはあるが、実行出力・BA値・Public score/refは付属しない。現在のcluster候補より優先する根拠がなく、独立提出しない。

## 追加cluster cloneとsource release（23:02 JST）

- **(c) 保留 — `huanansu/ntl-vk789-c7` v1 / `pedrowesterhout/ntl-0789-cluster` v1**。両者はoffline/T4・19 Dataset/20 Model/1 Kernelで、52 code cellsが順序込み完全一致。Notebook本文が明記する採点値はPaysis親の`.752`で、各v1自身の`.789` ref/Public scoreではない。独自要素はaverage-link clustering threshold`.90`のprompt-group処理。現在のword+char cluster候補のLB結果後、必要なら別postprocessとしてprompt-grouped screenと比較する。
- **(b) 試さない — `zhangpengjjj/name-that-llm-v4-source-release` v1**。公開metadataはCPU・Internet on・推論inputなし。1 code cellは既存v3 OOF scoreを使ってFable/GLM等のprompt別誤りを分析するsourceで、提出用推論やversion別Public score/refを示さない。候補Notebookとしては実行しない。

## score未対応の派生係数追補（23:03 JST）

- **(c) 保留 — `huanansu/ntl-bb754d-q4` v1**。offline/T4・19 Dataset/20 Model。Gatewood v3のcode cells 51中50が一致し、1 cellで27B readerの未採点行をゼロにしつつ、各rowで実際にscoreのあるreaderだけをdivisorに数える。これはscore claimではなく未採点行への集約修正で、同versionのPublic refはない。現在のcluster候補の採点後、prompt-grouped OOFが使えれば独立screenに進めるか判断する。
- **(b) 試さない — `huanansu/ntl-vk755t-q4` v1**。Gatewood v3と51 code cells中50が一致。唯一の推論差分はClaude系のspaced-form typography rollbackを、変更割合25%以下ならlog-prob bonus`.3`へ置き換えるheuristic。`.755`表記は親`.752`からの独立採点refやprompt-grouped根拠を示さず、近い追加heuristicを別提出しない。
- **(b) 試さない — `zehaozhao/ntl-v52-divfix` v1**。同じper-row active-reader divisor fixを含むが、Gatewoodからの差分にr27係数`2.2→3.0`と、4×L4環境用にGPUを2枚へpinするセルがある。v1自身のscore/refはなく、3.0係数は別の`.754` claimからも支持されない。per-row fixを後でscreenするなら、固定reader係数を保つ`huanansu/ntl-bb754d-q4`の方が解釈しやすい。
- **(b) 試さない — `kiranganaparapu/identifying-llm-authors-from-response-text` v2**。5-fold StratifiedGroupKFoldでtext-only TF-IDF + linear classifierを評価し、別held-out 539行でBA`.3243`（majority baseline`.0556`）と報告。これはPublic LB/refではなく小規模baseline評価で、現best`.747`のstackに加える根拠はない。
