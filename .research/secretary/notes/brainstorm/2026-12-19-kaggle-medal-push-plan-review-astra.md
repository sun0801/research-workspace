---
date: 2026-12-19
project: kaggle-name-that-llm
type: plan-review
target: 2026-12-19-kaggle-medal-push-plan.md
reviewer: Codex gpt-6.2-astra（reasoning effort high、読み取り専用）
tags: [brainstorm, kaggle, review]
---

# 締切までの方針案の独立レビュー（astra、2026-12-19）

- 対象：[方針案](2026-12-19-kaggle-medal-push-plan.md)の初版（13:40 JST）。下はレビューの本文をそのまま載せたもの（末尾の引き継ぎ文案は、出力で段落が重複していたため重複分を除いた）。
- Claude の照合：自チーム 1,086 位は CSV の 1,087 行目で確認済み。Error 原文（3件の runtime 超過、59923658 の unhandled error）は Claude が 13:3x JST に `kaggle competitions submission <ref>` で取得済み。

---

**銅を優先し、銀は期限付きで狙う方針を支持します。** 12/19 の Public LB で自チーム `sun / suntree0801` は **1,086位・`.744`**。銅の試算境界は1,031位で、現在は55位届いていません。  
**`.746` は「銅の確定」ではなく、Public 銅圏に余裕を作る当面の目安**です。銀境界の `.752` も322〜592位にまたがるため、同じスコアを出しても銀圏に入るとは限りません。  
最初の一手は、**採点済み提出の照合、12/16以降の有力な公開版の差分確認、実行時間の見積もり**です。保存済みの Dennis・Aikh 出力は3行の preview で、そこから hidden の段別時間は復元できません。  
**12/26 は Native Q8 の継続判断日**とするのが妥当です。原因特定に加えて、現 best への上積みと9時間内完走の見込みを条件にします。現時点で銀を主目標に切り替える根拠はありません。

### 指摘

下表の `CSV` は[12/19 13:26 JST の順位表](/tmp/claude-1123/s/631337276408/scratchpad/astra_kaggle/name-that-llm-publicleaderboard-2026-12-19T04:26:36.csv)、`方針案` は[レビュー対象](/mnt/HDD10TB-2/aburatani/research-workspace/.research/secretary/notes/brainstorm/2026-12-19-kaggle-medal-push-plan.md)、`主spec` は[承認済みの運用spec](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/kaggle-name-that-llm/specs/2026-11-06-gpu-autonomous-first-place-spec.md)を指します。

| 区分 | 指摘 | 理由 | 根拠のパス・行または照会 |
|---|---|---|---|
| 要修正 | 「`.744` の塊のどこにいるか分からない」を訂正 | **確認済み。** CSVに `Rank=1086, TeamId=17273493, TeamName=sun, TeamMemberUserNames=suntree0801` とある。`.744` 表示は925〜1,552位の628チーム。銅圏に入るのはそのうち先頭107チームで、自チームは162番目。 | [CSV:1087](/tmp/claude-1123/s/631337276408/scratchpad/astra_kaggle/name-that-llm-publicleaderboard-2026-12-19T04:26:36.csv:1087)、方針案:36 |
| 要修正 | 同点規則とCSVの表示精度を区別 | **確認済み。** 当該コンペの基礎規則7(b)は、勝者決定で同点なら先に提出された方を優先する。CSVの `Score` は小数3桁表示で、`LastSubmissionDate` は最良スコアの初回達成日時を示す列ではない。表示が同じ628件すべてが内部精度でも同点か、時刻だけでこの順になったかは**未確認**。現在順位には `Rank` を使う。 | [保存済み公式Rules・§7:21](/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/.cache/kaggle/2026-11-02T165411-087539+0900/pages.json:21)、CSV:1、515–517 |
| 要修正 | 銅・銀ともに日付付きの順位目標にする | **境界計算は正しい。** Kaggleは割合を切り捨てる。金30位 `.793`、銀515位 `.752`、銅1,031位 `.744`。CSVは10,319データ行で、末尾に `Rank=0` が1行あり、正順位は1〜10,318位。どちらを分母にしても境界順位は同じ。`.745` は891〜924位、`.746` は829〜890位、`.747` は774〜828位。銀は `.752` の271チーム中194チームが圏内で、`.753` はこの時点で306〜321位。 | CSV:31、307、323、516、593、775、830、892、926、1032、1553、10320。[Kaggle公式のメダル計算](https://www.kaggle.com/progression/competitions) |
| 要修正 | timeout 3件から Dennis の余裕時間を断定しない | **保存記録で確認済み。** `59945668`・`59951567`・`59955917` はすべて `COMPLETE`・空スコア。9時間超過は方針案が個別CLI照会で記録した理由で、今回そのエラー原文は再取得できていない。Alaricer V65、Kaliden V27系、Aikh LoRA24 は別構成。Dennis は09:02提出、16:54には `.744` 採点済みで、待ち・観測間隔込みでも7時間52分以内。各段の時間と、次回も同じ余裕があるかは不明。 | 方針案:19–26、[watchdog状態:23](/home/aburatani/.local/state/kaggle-watchdog/state.json:23)、`2026-12-16-dennis-glm-sibling-odds-trial.md:29`、`2026-12-16-atlas-050-knob-test.md:36`、`2026-12-16-source-audit-log.md:62` |
| 要修正 | 「保存済みlogから各段の時間を読む」を必須手順にしない | **確認済み。** Dennis と Aikh の保存済み proof はともに `visible_preview=true, rows=3`。Aikh の11.3分は preview、7時間39分は提出から完了確認まで。コードに計時処理があっても、hidden の計測値が取得できたことにはならない。段別値がなければ、train の代表文章・長文を含む計測から約4,000行に外挿する手順が主specにある。 | [Dennisのproof:1](/tmp/ntl-dennis-v42-preview-output/variant-proof.json:1)、[Aikhのproof:1](/tmp/aikh0743-private-v1-output/variant-proof.json:1)、`2026-12-16-aikh-0743-tiebreak-trial.md:29`、主spec:67–69 |
| 要修正 | `59923658` の原因究明を銀への必須経路から外す | **確認済み。** 個別照会の結果は `COMPLETE`・両score空欄・generic unhandled error。tracebackもruntimeもない。手元の `torch` 不在はモデル読込前のローカル障害。worker失敗時にartifactを消して例外を再送出する経路は候補の一つで、初発原因は不明。比較元は Dennis `.744` ではなく **V27 `.726`**。その構成が `.752` に届くには `+.026` が必要で、Native単体OOF `.68464` はその上積みを示していない。旧診断specの一回は消化済み。 | [診断記録:15](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/kaggle-name-that-llm/experiments/2026-12-16-v27-native-q8-loader-diagnostic.md:15)、同:21–30、`2026-12-15-v27-own-native-q8-addon.md:41,54`、`2026-11-20-native-qwen3-embedding-8b-own.md:75` |
| 検討を推奨 | 新しい公開版の確認をQ8より先に置く | **判断。** `.752` 表示に271チームいるので、再現可能な新しい公開版を短時間探す価値がある。この人数だけでは共通forkの存在は証明できない。12/16には `.748` が4クラスOOF、`.744` が目標値、`COMPLETE` が3行previewだった実例がある。**該当versionの採点ref・既存版との差分・依存資産・オフライン完走根拠**を照合する。12/19時点の新しい有力版は今回確認できていない。 | CSV:323–593、`2026-12-16-source-audit-log.md:57,60,66–67,93–96`、主spec:135–141 |
| 検討を推奨 | 低コスト候補を具体名で引き継ぐ | **確認済み。** Aikh ATLAS `.50` はprivate preview・34 mounts・形式検査済み。Kozy GLM offset `.50` の `.741→.730` とは別パラメータ。一方、Aikh `.44` がtimeoutしたため、`.50` の準備完了だけで提出を決める根拠にはならない。DennisではKimiが既に対象行を絞り、検証後だけ基準出力を置換する。時間を削るなら、まずこの任意段の対象件数・所要時間・変更行を調べれば、失う予測と節約時間を比較できる。 | `2026-12-16-atlas-050-knob-test.md:33–36`、`2026-12-16-atlas-050-knob-test-spec.md:24`、[DennisのKimi実装:65](/tmp/dennis-v42-replay/kimi_apply.py:65)、同:113–133、[Kozy結果:73](/home/aburatani/.local/state/kaggle-watchdog/notifications.log:73) |
| 検討を推奨 | 「既存提出を組み合わせる」の実行条件とPrivate対策を明記 | **確認済み。** 保存済みの2本のpreviewは3行で、出力ハッシュも同じ。hidden全件の予測を混ぜたり、両モデルの多様性を測ったりする材料にはならない。**提案。** 同一Notebook内で重いreaderを一度だけ実行し、共有できる中間スコアに異なる後処理を適用する。比較可能なOOFがあれば同一ID・prompt単位で予測不一致と18クラスのrecallを確認する。公式説明ではPublicとPrivateのモデル構成比も異なる。主specは `+.005` 未満をノイズ扱いとし、CI通過を提出の必須条件にはしていない。 | 両proof:1、[公式Evaluation保存版:29](/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/.cache/kaggle/2026-11-02T165411-087539+0900/pages.json:29)、主spec:138–145 |
| 要修正 | 再開文に委任範囲・停止条件・最終選定を入れる | **確認済み。** README先頭はbest `.743`、一部PENDINGのまま。主specでは、境界を提出前後に更新し、新しいGPU比較は短いspecと理由・リスクを残して担当者判断で進める。通常判断でgoalをblockedにしない。1/10は担当者が最終2件を選び、理由・リスクを通知し、ユーザーが変えなければ確定する。 | [README:4](/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/kaggle-name-that-llm/README.md:4)、主spec:191、203–204、219–227、方針案:63–67 |
| 軽微 | 件数とノイズ幅の出典を直す | 表は「最後の5件」ではなく8件の抜粋。`±.002` はDennis自身の反復実測ではなく、コピー側Notebookの注記として記録されている。`.744→.746` はPublic順位改善として記録できるが、Privateでも改善したという証拠にはしない。 | 方針案:15–26、43–44、`2026-12-16-dennis-glm-sibling-odds-trial.md:7`、主spec:141 |

今回のレビューではファイル編集・提出・ジョブ実行は行っていません。個別提出の再照会はローカルCLIのサンドボックス起動エラー、Kaggle MCPのRules・新着Notebook照会は読み取り呼び出しに必要な承認を現在の環境で取得できず、ライブ確認に制約がありました。上表では、手元の公式Rules保存版・順位表・watchdogで突合できた事実と、方針案が報告する個別エラー理由を区別しました。

### 方針案の修正案

1. **主目標はPrivate銅以上。** 当面は既採点の Dennis `59940647` を保険に、Publicで銅境界を余裕を持って上回る候補を作る。12/19 の作業目安は `.746`。銀は当日の上位5%を基準にし、同日なら `.752` 到達後も実順位を確認する。残り約26日はあるが、最終2件を選ぶ1/10までは約22日。日次5件は上限であり、同系統の重み探索で埋めない。
2. **開始時は公開版の差分確認とruntime調査を並行する。** 有力な新公開版に採点根拠があれば再現を優先する。手元では Dennis・Aikh の観測済み経過時間、未取得の段別時間、推定値を分ける。銅向けの最初の比較は「重い推論を共用する後処理1変更」または「既準備のAikh ATLAS `.50`」から、9時間内の根拠が強い方を一つ選ぶ。時間を削る変更では、前処理・重みロード・最終出力まで予算に含める。
3. **12/26 JSTでQ8への追加投資を判断する。** 継続条件は、①現在の構成で実推論が通る、②使うベースを明示し、既存予測と異なる誤りを補う根拠がある、③追加分を含めて9時間に余裕がある、の3点。揃わなければQ8を打ち切る。原因名が判明しても②③が欠ければ打ち切り、反対に旧hidden例外の初発箇所が不明でも、新構成で3条件を実証できれば継続できる。別の公開版に銀圏の実績が見つかれば、Q8の期限とは独立に評価する。
4. **1/10に採点成功済みの2本を選ぶ。** 1本はその時点のPublic best。もう1本は性能が近く、比較可能なOOFで誤り方が違う候補を優先する。OOFがない場合はreader・学習資産・後処理の違いを根拠にし、多様性は推定と明記する。Rules原文と両候補の公開資産・再現条件を確認し、ref・選定理由・残余リスクを通知する。

### Codex goalへの引き継ぎ文案

> 承認済みの `specs/2026-11-06-gpu-autonomous-first-place-spec.md` の「方針の改訂（2026-12-19）」と「委任の線引き」を読み、既存goalを再開してください。主目標はPrivate銅以上です。12/19 13:26 JST時点で `sun / suntree0801` は1,086位、bestは Dennis v42 `59940647` の `.744`。Public銅境界は1,031位 `.744`、銀境界は515位 `.752`。当面の `.746` は銅圏に余裕を作る目安です。各提出の前後で境界と自順位を更新してください。
>
> 最初に提出履歴を突合し、READMEの古いbest・PENDINGと対応する実験ログを更新してください。`59943942` は `.730`。`59945668 / 59951567 / 59955917` は9時間超過との記録、`59923658` は初発原因不明のhidden errorです。個別のError欄とscoreを確認し、同一版の再提出は避けてください。
>
> 次に、12/16以降の公開版を一度調べ、versionに対応する採点ref、既存版との差分、オフライン依存、9時間内完走の根拠があるものを優先してください。並行して Dennis・Aikh の時間資料を確認してください。3行previewしかない段は「未測定」と記録し、必要な段だけ代表文章で計測して約4,000行に外挿します。候補は、根拠のある新公開版、Dennisの共有中間スコアを使う後処理1変更、preview済みのAikh ATLAS `.50` から一つ選んでください。変更理由、比較元ref、見込む効果、時間の余裕を先に記録します。Public `+.005` 未満だけを根拠に近接設定を連投しないでください。
>
> Native Q8の旧一回診断は終了済みです。進める場合は新しい短いspecに対象ベース、実推論を確認する環境、比較方法、時間予算を明記してください。**12/26 23:59 JSTまでに実推論・相補性・9時間内完走見込みの3点が揃わなければQ8を終了**し、銅候補または根拠のある公開版に戻ってください。
>
> 利用枠guard、週次GPU残量、実行中のref、UTC日次5件、offline・9時間、Rules 6(a)を従来どおり確認し、一候補ずつ検証・提出・記録してください。通常の技術判断は理由とリスクを1行残して進めます。費用・forum投稿・Rulesの明示的禁止事項は「委任の線引き」に従って上げてください。**1/10に採点成功済みのPublic bestと、性能を保ち誤り方が異なる1本を選び、Rules原文を確認してref・理由・リスクを通知してください。** ユーザーが変更しなければその2件で確定します。