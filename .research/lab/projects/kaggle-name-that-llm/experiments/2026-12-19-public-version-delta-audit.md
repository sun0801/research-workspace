# 2026-12-19 公開版差分・runtime監査

## 調査結果

2026-12-19 JSTにKaggle search / notebook metadata / 固定versionのCLI pull / 公開session outputを突合した。候補タイトルのscoreは、該当Notebook versionと採点結果が直接結びつかない限り未検証として扱う。

| 候補 | 実差分・score帰属 | offline / 実行条件 | 判定 |
|---|---|---|---|
| kozykappa `lb-0-754-ntl-qwen3-8-27b-nf4-weight-2-20` v1 | 初回監査の「差分なし」は誤り。後続の固定version pullでPaysis v11との唯一のcode差分を確認: cell 20 のQwen 27B NF4 reader weight `2.0→2.2`。51 code cells中の他50 cellsと19 Dataset/20 Model/kernel refsは一致。score refは未提示。 | T4 x2 / Internet disabled。workerは1.15h capだが、公開sessionは3-row previewのみで全体runtimeは未測定。 | **(c) 保留**。vkmxoa ref`60095525`の採点待ち中。次候補として同一codeのBanany v20 portを準備。 |
| vkmxoa `ntl-0773-nosinkhorn` v1 | Paysis sourceに対するcode cell差分は1点、`--sinkhorn` `0.0→0.30`。タイトルの“nosinkhorn”と実コードの値は不一致。`.773`の採点ref/版への帰属は未確認。公式Public LBに`.773`のteam rowはあるが、team名GerwynでNotebook authorとの対応は未確認。最新sessionは`visible_preview=true`、3 rows、約27秒。 | 2xT4 / Internet disabled / 19 datasets・20 models。変更は後処理値のみで親の推論時間と同等見込み。親Paysis v1は作者が`.752`採点済みと記述するが、正確な全体runtimeと9h余裕は未測定。 | **(a) 試す**。`.773`は未検証の作者表示としてリスク記録し、1値の後処理差分をprivate full-scoreで独立確認する。 |
| Bigbag/Aikh `ntl-0744-w050` v1 | Aikh `.44`との差分はATLAS weight`.44→.50`のみ。 | T4 x2 / offline。より前のAikh`.44` private full-score ref`59955917`は9時間超過。`.50`の公開runは3-row preview。 | **(b) 試さない**。同じ全推論構成の`.44`がruntime超過し、`.50`に完走余裕の根拠がない。 |
| Dennis v42 postprocess using shared intermediate scores | Our private output manifest has code files plus `submission.parquet`; shared full-pipeline score artifact is not exposed. | Would require the expensive model stages again if no score artifact is supplied. | **(c) 保留**。intermediate score artifact is not currently available to apply a one-step postprocess. |

## 選定する候補

- **選定**: `vkmxoa/ntl-0773-nosinkhorn/1` をprivate forkし、preview確認後、同一コードのfull hidden runを1回だけ採点する。比較元は当方Dennis v42 ref`59940647` Public`.744`、親Public候補はPaysis v1 author-reported`.752`。Notebook title`.773`は検証済みscoreとして扱わない。
- **理由・期待効果**: base stackを維持してsinkhorn設定だけ`.0→.30`に変える。source titleの`.773`が当該versionの正しいscoreならref`.744`比`+.029`だが、score-to-version mappingは未検証であり、改善幅の見込みは作者表示に依存する。
- **時間見積もり**: 2xT4/offline。親Paysis v1は`.752`採点済みとのsource記述があり、同じ推論コードのためfull runが9h capを通る根拠はある。正確な全体runtime/slackは未測定。変更は後処理値だけなので推論時間は親と同じ見込み。Kaggle 9hをhard stopとして結果を判定する。
- **Rules・risk**: 2026-12-19 13:57 JSTに公式Rulesを確認。Rules 6(a)のpublic/free-or-reasonableness条件を満たす公開Kaggle inputsとして扱い、license/provenance metadataの不明確な一部assetsの残余riskを記録する。Rules上の明示的禁止、有料API、private dataは見つけていない/使わない。
- **提出前比較**: Public LB `.773` entry is not attributed to the author by available metadata; candidate score remains unknown until our hidden run completes. No nearby variants will be queued.

## 追加監査・次候補（2026-12-19 15:50 JST）

- `banany338/name-that-llm-0-754-explained-readers-glm-kimi` v20を固定version pull。Notebook冒頭は「V20 scored .754」と記載し、Paysis`.752`からの1行差分をQwen 27B NF4 weight `2.0→2.2`と説明。cell sourceを実比較すると、Banany v20はKozy v1と51/51 code cellsが一致し、inputsの19 Dataset・20 Model・1 Kernel refも集合として一致。Paysis v11とはcell 20のweightだけが異なる。Banany v24のKimi probe `0.10→0.07`はscore/ref未提示なので **(b) 試さない**。
- **次候補判定: (a) 試す**（現在のref`60095525`が終わった後）。Banany v20をpermissive private forkし、inference code/input refsは変えず、Notebook metadataだけprivate slug化・Internet無効化する。比較元はDennis ref`59940647` Public`.744`、公開上の親はPaysis v11`.752`、対象versionのscoreはauthor-reported`.754`でref未確認。狙いはweight差分単独のfull-score再確認であり、過去score claimを確定値としては扱わない。
- Runtime: T4 x2。ソースには27B reader 1.15h capとローカルmount/offline inference codeがあり、HTTP/download API呼び出しは見つからなかったためInternet無効化でpreviewする。V20 score claimは過去の正常採点を示唆するが、採点refと正確な全体runtime/slackは未確認。hidden submissionは`60095525`の結果後、rate/GPU quota・UTC日次件数・公式条件・preview schemaを再確認してから1回だけ行う。
- Risk: `nuridudak/ntl-q14-lora-v4`はDataset metadataが`Other (specified in description)`、説明欄空。ユーザー承認済みの12/15「委任の線引き」に従い、公式外部データ条件の公開・無償アクセスを確認したpermissive使用として残余リスクを記録する。有料/非公開資材は使わない。公式Competition overviewは「Freely & publicly available external data」とInternet無効・9時間上限を記載（https://www.kaggle.com/competitions/name-that-llm/overview/description）。
- Draft `suntree0801/ntl-private-kozy-0754-v20-20261219`をローカル準備。Notebook 55 cells / 51 code cellsはBanany v20と同一。metadataはprivate、Internet off、T4、親の全input refs、`id_no`なし。現ref pending中のためpush/preview/score runは行わない。


- 2026-12-19 14:05 JST execution update: selected vkmxoa candidate is prepared locally; Kaggle `kernels push` returned 403 twice, including after title/slug alignment. Account membership is confirmed; no private kernel, preview, GPU job, or scoring submission was created. Selection remains a planned trial pending Kaggle SaveKernel write access; the goal remains active.
