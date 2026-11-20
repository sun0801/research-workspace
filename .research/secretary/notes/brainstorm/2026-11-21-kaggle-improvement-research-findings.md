---
date: 2026-11-21
project: kaggle-name-that-llm
type: research-findings
brief: 2026-11-21-kaggle-improvement-research-brief.md
status: proposal（採否・spec化はユーザーとKaggle担当が決める）
---

# Name That LLM — 性能を伸ばす方針の調査結果（2026-11-21）

調査は読み取りのみ（Kaggle CLI・公式MCPの読み取りツール・研究記録・ローカルのOOF成果物）。job・提出・push・specには触れていない。数字の出典は次の3種類に分けて書く。

- **公式**: Kaggle公式ページ・Leaderboard・Host（STAFF）の発言
- **提出記録確認済み**: 当方のsubmission ref付き記録（研究ログ）、または当方がローカルで再計算した値
- **作者記載**: Notebook・Discussion・writeupの作者が書いた値（独立に確かめていない）。推論は「推定」と明記する

## 1. 要約

- **首位との差の主因（推定）**: 首位帯は、18クラスのうち公開重みがある候補モデル（GLM-5.3・GLM-5.3-Flash・Kimi-K3・Qwen3.8系）の**尤度をテスト全行で取る「本物のモデルに聞く」信号**を持っていると考えるのが最も整合する。首位（`.776`）はQwen3.8-2.4T FP8の全量mirrorを11/13に公開し、5位・11位・56位もGLM-5.3/Kimi-K3のGGUFを公開している。公開`.70x`系統はGLM尤度を**約15%の行だけ**に使ってそれでも`+.012`（作者記載）を得ている。加えて、Hostが「約$5kまでの自前生成データは可・公開不要」と回答しており、非公開データも差の一部と見られる。
- **strict系で最も見込みのある道**: 実行中の自前Q14・自前nativeで`.704`構成を作り直し、**誤って外していた`deb`（DeBERTa、CC BY-SA）を戻し、GLM尤度段（MITの重み）を残す**。部品ごとの寄与（作者記載のremove-one）から、strict `.704`再構成は`.673`〜`.70`の見込み。`.70`を超えるには、GLM尤度を全行に広げる新しい信号（提案2）が次の候補になる。
- 評価面では、当方のCV→LBの乖離（`+.078`→`+.019`）は「18回答そろったprompt上で、prompt-group系の補正を評価した」ことでほぼ説明できる。k=1〜3に間引いたOOFで判定すれば、提出枠を節約できる。

## 2. 問いへの回答

### 問い1: 首位帯（`.75`以上）は何で稼いでいるか

#### 公式の事実（Leaderboard、2026-11-21 08:16 JST取得のCSV、6,570チーム）

| 閾値 | チーム数 | 備考 |
|---|---:|---|
| `.776`（首位） | 2 | Meni David Gottesman（120提出）、NguyenThanhNhan（16提出） |
| `≥.75` | 23 | 金圏の試算境界（10＋0.2%×N＝23位）は`.751` |
| `≥.72` | 76 | |
| `≥.705` | 366 | 銀圏の試算境界（上位5%＝328位）は`.706` |
| `≥.700` | 1,262 | 銅圏の試算境界（上位10%＝657位）は`.702` |
| 当方 `.682`（permissive） | 1,766位相当 | |
| 当方 `.626`（strict） | 3,203位相当 | |

メダル境界はKaggleの通常規定（1,000チーム以上：銅10%・銀5%・金10+0.2%）による試算で、Public LBの値。Featured・賞金$50,000（1〜10位に各$5,000）。公開Notebookの最高は`.709`（`sanpier/0-709-320-token-glm-likelihood-qwen-ensemble`、作者記載）で、首位帯との差は`.07`前後ある。

#### `.70`→`.77`の差を生んでいる要素（重要度順の推定と根拠）

1. **公開重みのある候補モデル自身の尤度（全行への適用）** — 最有力の推定
   - 候補18モデルのうち公開重みがあるのは`glm-5.3`、`glm-5.3-flash`、`kimi-k3`、`qwen3.8-max`（Qwen3.8-2.4T-A95Bがその公開版と推定）の4クラス。
   - 上位チームのメンバーが、これらの巨大モデルのmirrorをKaggleに公開している（**公式**のModel/Datasetメタデータで確認、作成者とLB順位を照合）:
     - 1位 `menidavidgottesman/qwen3-8-2-4t-a95b-fp8`：Qwen3.8-2.4T-A95B-FP8の全213 shard、2.50 TB、更新11/13。License欄は`Other`、説明に「Qwen3.8-Max License」。首位スコア`.776`の最終提出は11/17（LB上のLastSubmissionDate）。11/12時点の首位は`.768`、11/15は`.771`だった（研究記録）。
     - 5位 Le Viet（`sleepyssr`）：GLM-5.3 GGUF UD-IQ2_M shard 6/6。
     - 11位 James Liebel：GLM-5.3／GLM-5.3-Flash IQ3_XXS layer segments（11/03）。この人は11/09〜10頃に首位だった（研究記録）。公開`.689`〜`.709`系統のGLM尤度段は、このmirrorを使う。
     - 56位 neilus：Kimi-K3 UD-IQ2_XXS（711 GB、11/19）、GLM-5.3／Flash UD-IQ3_XXS（11/19）。87位・132位もGLM-5.3の別量子化を公開。
     - Discussion 757199で、GLMのGGUFについて質問した参加者に対し、AyoGG（15位チームのメンバー`ggayoayogg`と同一人物とみられる）が「上位グループが公開しているモデルを見るとよい」と答えている（**作者記載**）。
   - 公開系統での効果（**作者記載**、sanpier `.709` Notebookの段階表）: 基礎stack `.684` → GLM尤度（最もGLMらしい約15%の行、160 token、90k token上限）`.696`（`+.012`） → sibling residual・typography `.702` → 256 token `.706` → 320 token `.709`。Alex Chiltonの117提出の記録でも、`.684`→`.694`（`+.010`）はGLM尤度段の追加だった（**作者記載**、自アカウントのsubmission ref付き）。
   - 当方のOOFでの上限の目安（**ローカル再計算**、Mistral追加OOF・後処理前、BA `.586`）: クラス別recallは`glm-5.3` `.193`、`glm-5.3-flash` `.300`、`kimi-k3` `.493`、`qwen3.8-max` `.780`、`claude-fable-5` `.289`。GLM 2クラスが誤ってClaudeと予測された行は137件、Claude行がGLMと予測された行は84件。公開重みのある4クラスのrecallが`.9`になれば、他クラスが変わらなくてもBAは`+.10`上がる計算になる（上限の試算で、予測ではない）。
   - 公開系統との違いは「15%の行だけ・GLMだけ」に対して、首位帯は全行・複数の候補モデルに広げていると推定する。実行面では、`/kaggle/input`からの読み出しは約377 MB/s（estopadillaの公開ログ）で、GLM-5.3 IQ3_XXS（282 GB）なら約12分、2.5 TBでも約2時間で読める。1層ずつ全passageを通す層ストリーミングなら、重みの読み出しは1回で済む（Discussion 757199の回答、**作者記載**）。
2. **非公開の生成データ**
   - Host（STAFF、10/28・10/29、Discussion 752084）: 「賞金（$5k）を超えるtoken費用でデータを買うのは不合理」「自前生成データは合理的な費用内なら公開不要」「Kaggleで全参加者が使える公開重み（LoRA adapterなど）は使ってよい」（**公式**）。つまり約$5kまでの非公開データは許されている。
   - 公開系統で最も効いた変更は「学習poolの拡大・clean化（35k→84kで`+.028`）」、外部データ全体で`+.11`〜`.12`（いずれも**作者記載**、Discussion 752357・749447）。14位チームには公開生成データの作者（seyitkaangunes）がいる。
   - 反例として、22位のKeanan（`.751`）は11/12に「有料生成なしでtop 10」と書いている（**作者記載**）。データだけでは説明しきれず、要素1と組み合わさっていると見るのが自然。
3. **モデル規模・自前学習の単体性能**: Qwen3-14B単体で`.65`〜`.68`の報告が複数（Discussion 754860、**作者記載**）。12位チームのメンバー（Horikita Saku）は11/04時点でQwen3-14B単体`.670`と記載。公開`.70x`の主力member（q14v5など）と同じ規模で、ここだけで`.07`の差は生まれにくい。
4. **後処理・テスト構造の利用**: 公開系統はすでに多用している（問い3）。どの報告でも効果は`±.01`以内で、首位帯との差を説明する大きさではない。

Alex Chiltonは117提出の記録の結論として「rank 20との差`.05`は、自分たちが測った最大のknobの10倍。新しい信号（より強い尤度モデルか、新しいラベル付きテキスト）が要る」と書いている（**作者記載**）。上の1・2はこの見立てと一致する。

**限界**: 首位帯のwriteup・コードは公開されていない。上の1は、mirrorの公開とLB上の時系列からの推定で、手法を確認したものではない。

### 問い2: strict系で`.70`台に届く道

`.704`（Alex Chilton `name-that-llm-0-704-what-moved-the-board` v1＝bill123987 `ntl706w`のコード、ref `58585786`、作者記載）の予測経路を、現行Notebook（v2＝Omer `.706`のコード、2026-11-21 08:20 JSTにpull）のcell 26で確認した。

| 部品 | 重み | 外部資産 | strict判定 | 対応 | 追加GPU時間 | 寄与の目安（作者記載） |
|---|---|---|---|---|---|---|
| q14v5／q8v5／ll8v5 | 3.0／2.0／1.0 | `dhruvtibarewal/nlm-l24-adapters-v5`（MIT）、Qwen base（Apache）、Llama-3.1-8B（Llama 3.1 Community License明記。Kaggle担当の11/20確認どおり） | 可 | そのまま | 0 | — |
| n14b_clean：OQ4 | 2.5×0.72 | `nuridudak/ntl-q14-lora-v4`（`Other`・説明空） | 不可 | 自前Q14に置換（実行中） | A4000で約16 s/update×23,926 ≈ 106 h（実行中） | OQ4を外すと`.684`→`.671`（`−.013`、mizuno0522 writeup） |
| n14b_clean：N14B | 2.5×0.28 | `nishantdahal/ntl-two-stage-lora`（CC BY-SA） | 可 | そのまま | 0 | — |
| q25_14 | 1.0 | Nishant系 Qwen2.5-14B（CC BY-SA） | 可 | そのまま | 0 | — |
| **deb** | 1.0 | `ntl-handwriting-blend/deberta_v3_large`（CC BY-SA、base MIT） | **可** | **戻す（strict forkで誤って除外）** | 0 | DeBERTa除去で`−.005`（`.638`基準、HALX2158） |
| native Q8 | share 0.40 | `ntl-olmo2-native24-final-inference-assets`内のCHEN Han重み（権利不明） | 不可 | 自前nativeに置換（Stage 1実行中） | 2×A4000で約40〜49 s/update×6,642 ≈ 74〜90 h＋Stage 2 1.6 h×5 | 除去で`−.015`（`.683` V24、mizuno0522）。追加で`.673`→`.680`（Alex run 80） |
| GSQ（Qwen3.8-27B tail） | share 0.03 | 同bundle内（task重みの権利不明） | 不可 | 外す（作り直さない） | — | 除去で`−.003`（V24、mizuno0522） |
| prefit core（ntl666） | `tfidf_w`・`distort_w`・`svc_w`がすべて0 | 同bundle | 不可 | 外す | — | 実質0（native spec 11/20の記載と一致） |
| prompt grouping | — | Qwen3-Embedding-8B base（Apache） | 可 | baseだけ読む形に変更済み | 0 | — |
| GLM尤度段 | 約15%の行 | GLM-5.3／Flash IQ3_XXS segment mirror（Z.AI MIT系と記載）、`ntl-bin`（llama.cpp MIT＋patch、公開Notebook出力）、`ll_model.json`（公開Notebookのcellが書く係数） | 可の見込み | 残す。binaryとheadの出所は提出前に1行で記録 | 0 | `+.010`〜`.012`（上記） |
| 後処理（sibling residual・typography・Fable routing） | — | コードのみ（Rules 3.6.b） | 可 | そのまま | 0 | residual除去`−.003`、typography除去`−.006`（V24） |

**`deb`について**: 11/20 21:14の監査行は「activeなDeBERTaは`nlm-enc-v5`（`Other`）」として外したが、`.704`系のcell 26は`{"name": "deb", "type": "enc", "ckpt": DEB, "w": 1.0}`で、`DEB = first('/kaggle/input/**/deberta_v3_large/meta.json')`は`ntl-handwriting-blend`を指す。native spec（11/20）の「関連して見つかったこと」と、Kaggle担当の11/21 strict `.626` rerankログのライセンス表（handwriting-blendにDeBERTa-v3-large、CC-BY-SA-4.0）も同じ結論。`nlm-enc-v5`はmount一覧にあるだけで、activeなmemberには使われていない。

**見込み（推定）**:

- 置換がまったく効かず、`deb`を戻した場合: `.704 − (.013＋.015＋.003) ≈ .673`。
- 自前Q14・自前nativeが元の寄与を取り戻せば`.70`前後まで戻る。
- 寄与の足し算は厳密には成り立たず、どの値も1回の提出の作者記載なので、`±.01`の幅で見る。

**置換が元の寄与に届かない要因**: 自前Q14はOpen Pool v15（21.2万行）で学習する。OQ4は独自pool（19.3万行、うち10/24〜25の公開生成9.9万行）で学習されている（Q14 spec）。自前nativeは元の外部データ（196,190行、出所不明）の代わりにOpen Pool v15を使い、calibrationも固定値にしている（native spec）。どちらも劣化はありうる。採否はLB A/Bで決めるのがよい。

**OQ4・native以外で置き換えが要る部品**: GSQ（`−.003`）とprefit（実質0）は作り直す価値が低い。ほかに予測経路で`Other`・説明空のものは見つからなかった。ただし、`ntl-bin`とGLM head（`ll_model.json`）の出所記録はまだない。

### 問い3: テスト構造を使う後処理

#### テスト構造について分かっていること

| 事実 | 出典 |
|---|---|
| hidden testは約4,000行、trainにないpromptへの回答 | **公式**（Data Description） |
| モデルごとの件数は不均等で、public・privateで構成が違う | **公式**（Evaluation） |
| test内の関係（クラスタリングなど）は使ってよい | **公式**（STAFF、Discussion 752084、11/03） |
| Public LBはtestの約40% | **作者記載**（Discussion 750213）。公式ページでは確認できず |
| 1 promptあたり約2回答（k≈2） | **作者記載・推定**（yukikanek0、Discussion 751871・750706など）。Hostは未回答 |
| 公開test 3行 | 固定のfixture。構造の推定には使えない |

#### LBでの実績（全て1提出、作者記載。当方分は提出記録確認済み）

- 完全Hungarian（1 promptに各モデル1回）: `.353`→`.344`（750390）、`.345`→`.343`（750706）、`.427`→`.425`（751871）、`.541`系→`.524`（Alex #1）、CV `+.10`でLB `+.002`（757855）。**効かない、または悪化**。
- centering: 軽い（w 0.25）は`+.008`、重い（0.5）は悪化（752708）。full-groupのCVで選ぶと重すぎる設定を選んでしまう（753053）。
- twin head（centred）: 2本で`+.017`、1本ずつ外すと`−.003`程度（753053）。
- Sinkhorn: 完全balanceは`+.002`（`.638`基準）。偏ったmixでは数ポイント失う恐れがあり、1〜3反復や混合（s≈0.3）がhedgeになる（752365）。
- 当方: matched-prompt reranker（kozykappa v3）を`.676`に足して`.682`（`+.006`、ref `58565764`、**提出記録確認済み**）。

**公開`.70x`系統ですでに使われているもの**: Qwen3-Embedding類似度0.70によるprompt group、centred twin head（twin 0.35）、Gaussian prompt head、adaptive centering（`adapt_w` 1.0）、Sinkhorn 0.30（target mix 0.35）、sibling residual（pngy）、GLM／Fable routing。

#### まだ使われていない余地

- matched-prompt reranker: `.70x`系統には入っていない。作者は`.704`相当のCPU controlで30 prompt holdout `+.0148`と記載（**作者記載**）。当方はKaggle担当がstrict `.626`への追加を準備中（11/21ログ）。
- TF-IDF pair partial assignment: k=2 OOFで`+.003`（yukikanek0、**作者記載**）。
- cavity centering（自分以外のgroup平均を引く）: GoPainのsimulationで、true group上では一度も負けなかった（**作者記載**、simulation）。
- 推論Notebook内でtrainのOOFをtest batchに混ぜ、一緒にクラスタリングしてcentering重みを選ぶ方法: simulationで最悪regretが`.037`→`.014`（GoPain、未実装、**作者記載**）。
- 期待値はどれも`+.000`〜`.006`で、ノイズ幅（`.005`）と同程度。最後の仕上げとして、1提出1変更で確かめる位置づけ。

**public・privateの構成差によるリスク**: クラスの比率に依存する補正（完全Sinkhorn、test分布の推定prior）は、publicで効いてもprivateで逆に働きうる。group系の補正は、クラスタの純度（batchの混み具合）に効果が左右される。CVの1 fold（540行・30 prompt）は4,000行のtestより疎で、group系の効果を過大に見せる。

### 問い4: LBと相関するvalidation

#### 当方のCV→LB乖離の原因の仮説（有力順）

1. **full-groupでの評価**: v12→v13の主変更はSpectral cluster mean-field（test-time group補正）。これを18回答そろったpromptのOOFで評価した。ローカルの確認OOFでも、後処理前`.586`→Spectral後`.677`と`+.09`動く。GoPainのsimulationでは、Hungarian／centeringはm=18で`+.08`〜`.12`、m=2では`±.00`〜`−.06`（**作者記載**）。testが疎なら、LB `+.019`はちょうどこの縮み方に合う。
2. **public LBのノイズと選択バイアス**: 同一コードで最大`.009`の差（複数の**作者記載**、一方でAlexは`±.001`と記載）。近い候補を多数出すと、bestは真の値より`.005`〜`.01`高く出る（Discussion 755215の式）。
3. **OOFのprompt間分散**: 1 foldは30 promptで、fold BAが`.589`〜`.654`とばらつく（GoPain、**作者記載**）。
4. **外部poolとtrain promptの近さ（仮説）**: trainの150 promptを復元したdataset（Discussion 749455）が公開されている。それをもとに生成されたpool行が残っていると、OOFが楽観的になる。当方の除外は回答文の近似一致ベースなので、prompt単位の重なりは残りうる。未検証。
5. 公開stackの資産は全trainで学習済みで、提出物そのもののOOFが作れない。CVでは提出物を評価できない。

#### 改善案

- **cut-k OOF**: 各validation promptを1・2・3回答に間引いて（100〜300 draw）BAを出す。全cutで改善した場合だけ採用する（GoPainのルール）。yukikanek0は15提出でk=2 OOFとLBの相関`.91`（通常CVは`.13`）と記載している。ただしGoPainの同種の検証では、選んだ次の5提出でSpearman `.05`に落ちた（**作者記載**）。このため、明らかに悪い候補を落とすfilterとして使い、近い候補の順位づけには使わない。
- **test batch型の検証**: group系の後処理を判定するときは、train OOF（＋Open Poolのholdout行）を4,000行規模の疑似batchに混ぜ、一緒にクラスタリングして、validation行だけで採点する。
- **sealed holdout**: 30 promptを選定に使わずに残し、最終確認だけに使う。
- **提出枠の節約**: OOFがある部品（自前Q14・自前native・GLM尤度特徴・後処理）は、cut-k OOFで足切りしてからLBへ出す。OOFがない公開資産の入れ替えだけはLBで決めるしかない。`+.005`未満はノイズとして扱う現行ルールは維持する。

### 問い5: 残り約7週間の計画（2026-11-21〜2027-01-13 UTC、53日）

#### 前提

- 自分たちの記録では、hidden採点runはKaggleの週次GPU枠を消費していない。11/19 23:45の残り27.11 hが、`.682`のhidden採点（11/20 08:28完了）の後の11/20 10:15も27.11 hのままだった。HALX2158も同じことを書いている（Discussion 754426、**作者記載**）。つまり週30 hは、private previewとrehearsalにだけ使う。
- full rehearsal（train 2,699行）は約6 h 15 mかかった（W125 v2）。週に2本までが目安。
- 9時間上限: `.709`は採点run約8.8 h（作者記載）で余裕がない。strict `.704` forkのhidden runtimeは未測定。CLIからhidden runtimeは取れない。

#### strict系

| 時期 | 作業 | GPU | 提出 |
|---|---|---|---|
| 11/21〜23 | `deb`を戻したstrict `.704` fork（自前Q14枠）を静的検査まで。GLM段の`ntl-bin`・headの出所を記録。cut-k OOF評価器（CPU）を作る | なし（実行中jobは継続） | strict `.626`＋rerank（Kaggle担当が準備中） |
| 11/23夜〜25 | Q14 full-fit完了 → private Dataset化 → **strict A**（自前Q14＋deb＋GLM、native 0）を提出 | Kaggle：light commitのみ | 1 |
| 11/24〜26 | native Stage 1完了 → Stage 2の5 foldを3〜4枚で並行（約4 h） → **strict B**（A＋自前native 0.40）を提出。Q14 fold0 OOFで、cut-k評価のQ14単体値を記録 | Host141 GPU0〜2 | 1 |
| 11/25〜12/04 | 提案2の段階(a)：GLM-5.3／Flashのtrain尤度を全2,699行で計算し、全行適用と15%適用の差をcut-k OOFで比べる | Host142 GPU1（32 GB）またはHost141の2枚で約6〜12 h | 0 |
| 12/01〜12/04 | strictの最良に、matched-prompt rerank（＋pair partial）を1変更ずつ追加 | なし | 1〜2 |
| 12/05〜12/18 | 提案2の段階(b)・(c)：Kaggle上で全行GLM（まずFlash）のruntime試作 → strictの最良に統合 → LB | Kaggle枠 10〜15 h | 2〜4 |
| 12/19〜01/01 | 提案2が効いた場合だけ、Kimi-K3尤度の可否を確認（ライセンス→runtime） | Kaggle枠・ローカル | 数件 |
| 01/02〜01/09 | 凍結。runtimeの余裕・fallbackを確認し、最終候補を再提出せずに整理 | なし | 予備 |
| 〜01/10 | 最終2件の選定案をユーザーへ提示（spec：締切3日前） | — | — |

**permissive系**: `.704`無改変fork（ref `58638747`）の結果を待つ。`≥.70`なら`.706`（Omer）または`.709`（sanpier）の無改変forkを1本ずつ出し、良い方を保険にする。採点runが時間切れでも失うのは提出枠1つだけ。W125（`.682`＋GLM）は止める（4章）。

**GPU**: 11/25以降は5枚がほぼ空く。新しい長時間学習（第2 seed、pool拡大の再学習）より、提案2の尤度計算と検証に回す方が、首位帯との差の主因に直接効くと見る。

## 3. 提案（優先順、5件）

### 提案1【strict】`.704`のstrict再構成を仕上げる（自前Q14＋`deb`復帰＋GLM段 → ＋自前native）

- **期待改善幅**: strict best `.626`から、A（native 0）で`.675`〜`.69`、B（＋自前native 0.40）で`.685`〜`.70`。根拠はremove-oneの作者記載（OQ4 `−.013`、native `−.015`、GSQ `−.003`、DeBERTa `−.005`）と、`.704`の作者記載。
- **GPU時間**: 追加なし（Q14約106 h、native Stage 1 約74〜90 h＋Stage 2 約8 hは実行中・承認済み）。Kaggle枠はlight commitのみで1 h未満。提出2本。
- **リスク**: 自前の置換が元の寄与に届かない（学習poolの差）。strict forkのhidden runtimeは未測定。hidden runの失敗は見えない（無得点で返る）。
- **必要なspecの要点**: Q14 spec（評価4(a)）とnative spec（評価4(a)(b)）の範囲内。`deb`の復帰は11/16節の「既存部品を足したLB確認」に当たるか、Kaggle担当が判断する。当たらなければ1行の追記。重みは`.704`のまま固定し、LBで調整しない。
- **前提条件**: Q14 full-fit完了（11/23夜見込み）、native Stage 2完了（11/25〜26見込み）。`deb`の復帰と出所記録は今すぐできる。

### 提案2【strict／permissive共通】GLM尤度を全行に広げる（段階的に）

- **内容**: (a) GLM-5.3・GLM-5.3-Flashのtrain尤度特徴（54特徴、256〜320 token）を全2,699行で計算する。cut-k OOFで「全行適用」と「15%routing」を比べ、効けば(b)へ進む。(b) Kaggle T4×2で、層ストリーミング＋大きいbatch、または時間で区切る全行coverageのruntimeを試作する（まずFlashを全行、GLM-5.3は時間の許す範囲）。(c) strictの最良に統合してLBを確かめる。
- **期待改善幅**: `+.005`〜`+.02`（不確か）。15%適用で`+.012`、token延長で`+.007`（作者記載）。OOF上の上限はGLM 2クラスで大きい（recall `.19`／`.30`）が、`.70x`は既に一部を取っている。
- **GPU時間**: (a) ローカル約6〜12 h（W125で測った7.7 s/行×2,699行、T4×2相当）。GGUF用のdisk約400 GB。(b) Kaggle枠10〜15 h（rehearsal 2〜3本）。
- **リスク**: 実装難度が高い。9 h上限との兼ね合い（`.709`で既に8.8 h）。GGUFのMoE passはbatchによって非決定的になる（同じ文でも数nat違う、Omer記載）。hidden runの時間は見えない。
- **必要なspecの要点**: 新規spec。(a)を独立したscreen（CPU＋ローカルGPU）として切り出し、go条件を全cutでのOOF改善と事前に決める。(b)はruntime gate（親込み8 h以内、時間切れ時は15%版にfallback）。重みはGLM（MIT系と記載）だけを使い、headは自前で学習する。
- **前提条件**: 提案1の(A)が出ていること（統合先）。ローカルGPUの空き（11/23夜以降）。

### 提案3【共通・CPUのみ】cut-k OOFとtest batch型の評価器を作る

- **期待改善幅**: スコアへの直接効果はない。外れ候補の提出を減らし、group系の後処理の誤採用（Spectralの`+.078`→`+.019`の再発）を防ぐ。
- **GPU時間**: 0。CPUで数時間。
- **リスク**: 公開stackにはOOFがないので適用範囲が限られる。k=2の仮定は推定。
- **必要なspecの要点**: 評価器の仕様（m=1・2・3、draw数、全cut改善を採用条件にする、sealed holdout 30 prompt、batch混在型の手順）。研究管理として扱えるなら軽い追記で済む。
- **前提条件**: なし。自前Q14 fold0 OOFとnative fold OOFが出たら、そのまま使う。

### 提案4【strict】後処理をstrictの最良に1変更ずつ足す（matched-prompt rerank → pair partial assignment）

- **期待改善幅**: `+.000`〜`.006`。`.676`→`.682`は**提出記録確認済み**。`.70x`はprompt group系の補正を既に含むので、上積みは小さい見込み。
- **GPU時間**: 0（CPU 73 s、4,000行の代理入力）。提出1〜2本。
- **リスク**: 親が7 h 45 mを超えるとguardが働き、何も起きない（効果なしと区別できない）。group補正の重複。
- **必要なspecの要点**: 11/16節の「既存部品の追加」の範囲内で、設定は固定する。
- **前提条件**: 提案1の結果。strict `.626`版の結果（Kaggle担当が準備中）は参考にとどめ、`.626`への効果を`.70`基準へそのまま外挿しない。

### 提案5【permissive】保険は公開最良の無改変forkだけにする

- **期待改善幅**: `.704`→`.706`〜`.709`（作者記載。差はノイズ幅内）。
- **GPU時間**: ローカル0。Kaggle枠はlight commitのみ。提出1〜2本。
- **リスク**: `.709`は採点run 8.8 hで、時間切れの可能性がある（失うのは提出枠だけ）。ライセンス面の失格リスクは残る。ただしHostは「Kaggleで全参加者が使える公開重みは使ってよい」と回答している（752084、**公式**）。最終選定の前に、この回答と優勝者ライセンス条項（OSI・CC BY 4.0）の関係をユーザーに報告する。
- **必要なspecの要点**: 11/21節の範囲内。
- **前提条件**: ref `58638747`の結果。

## 4. やらない方がよいこと

1. **完全Hungarian・1 promptに各モデル1回の強制、完全Sinkhorn（多反復）**: LBで5件以上の負の報告がある。public・privateで構成が違うため、private側で逆に働く恐れがある。
2. **public LBを見ながらのknob調整**（GLM重み、typography penalty、blend重み）: Alexの117提出のうち、自前の変更は計`+.010`だけ。`±.005`のノイズと選択バイアスに埋もれる。
3. **W125（`.682`＋GLM）の続行**: permissive系は、GLM段を含む`.704`無改変forkに置き換わった。W125は4,000行で9 h 16 m の見込み（線形外挿）で、rehearsal 1本で約6 hのKaggle枠を使う。
4. **GSQ（Qwen3.8-27B）・prefit cacheの作り直し**: 寄与は`−.003`以下か実質0で、27Bの学習は重い。
5. **同じOpen Poolでの7〜14B memberの追加・Mistral／Qwen17／OLMo add-onの再試行**: 当方でも公開系統でも、`.6x`以上では効いていない（当方：`.682`＋Mistralが`.676`で`−.006`、`.626`＋Qwen17が`.624`。公開系統の記載では「新しい大型LLM member：`.61`超で効果なし」）。
6. **自前置換の採否をOOFだけで、OQ4作者のOOF（`.636`）と比べて決めること**: poolもfoldも違う。採否はLB A/B（重み固定）で決める。
7. **`.70x`公開forkのstrict向け再監査の繰り返し**: 確認した範囲では全てOQ4とnativeを使っている。OQ4・nativeを外したforkが出たときだけ見る。
8. **Kimi-K3・Qwen3.8-2.4Tの尤度に先に手を出すこと**: 0.7〜2.5 TBのI/OとT4でのMoE実行は、GLMの全行版で手順が固まってからにする。ライセンスも未確認（Kimi-K3は、mirrorによって`Apache 2.0`表示のものと`Other`のものがある。Qwen3.8は独自のQwen3.8-Max License）。
9. **3行previewをruntimeや効果の証拠として扱うこと**: 毎回3行のfixtureしか通らない。runtimeはtrain rehearsalで測る。

### 方針判断が要るもの（提案の外）

- **有料APIでのデータ生成**: 首位帯との差の一部である可能性が高く、Hostの基準（約$5kまで、公開不要）では許される。ただし現行spec（2026-11-06）は有料APIを対象外としている。使うなら、費用・提供元の利用規約・再学習のGPU時間（Q14級で約100 h／本）を含めてユーザーが判断する。

## 付録：調査範囲と未確認事項

- **研究記録**: README、spec（11/16・11/18・11/19・11/21節）、監査ログ（11/16〜11/21）、主な実験ログ（briefの一覧）、native spec・Q14 spec、Kaggle担当の11/21 strict `.626` rerankログ（未コミット、読むだけ）。
- **Leaderboard**: CLIで全件CSVを取得（2026-11-20T23:16 UTC版）。
- **Discussion**: MCPの`list_competition_topics`（Top・Recent・Hotを各3ページ、計98 topic）。本文とコメントを読んだtopic: 749447、750213、750706、750768、751802、751871、752084、752197、752357、752365、752418、752708、753053、753779、753974、754084、754426、754860、755215、755314、755371、755733、755995、756466、757199、757855、758021、758259、758260、758301、758516、758998、760276、760447、750924。
- **writeup**: mizuno0522「What the 0.684 public line costs when unlicensed inputs are removed」。
- **Notebook**（2026-11-21 08:20 JSTの最新版をpull、実行はしていない）: alexchilton `name-that-llm-0-704-what-moved-the-board`（v2相当）、sanpier `0-709-320-token-glm-likelihood-qwen-ensemble`、lightningv08 `0-706-256-token-glm-fable-qwen3-8-27b-lora`、asteriospanoras `0-709-which-llms-look-alike-error-map-and-ideas`、ozertuu `lora-qwen3-8-27b-starter-notebook`、yukikanek0 `name-that-llm-validation-design`。estopadilla `ntl-glm-likelihood-train`はsession logだけ見た。
- **Model・Dataset**: 上位ユーザーの公開Model・Datasetの一覧とメタデータ（読み取りのみ）。
- **ローカル再計算**: `artifacts/cpu-mistral-spectral-complementarity-confirmation-v1/confirmation-predictions.parquet`から、クラス別recallと上限の試算。
- **未確認**: 首位帯の実際の手法（推定のみ）。public LBの割合（40%は作者記載）。k≈2（推定）。strict `.704` forkのhidden runtime。自前Q14・nativeの実力。Kimi-K3とQwen3.8-Max Licenseの条件。`ntl-bin`・GLM headの出所記録。
