---
date: 2026-11-21
project: kaggle-name-that-llm
type: experiment-log
status: analysis-only
tags: [runtime, glm, w125, permissive]
---

# W125（.682 + GLM尤度add-on）のhidden約4,000行 実行時間見積もり

## 結論

- **9時間以内に完走する可能性は高い（落ちにくい設計）**。ただし**「設計どおり（GLM 15%被覆 + reranker適用）」は維持されない見込み**。
  - parent段だけで中心値 約26,500 s（7.4 h、範囲 24,000-29,500 s）。2,699行実測の19,309 sから、固定費約3,500 sを除いて行数比例で伸ばした値。
  - V1（GLM）は deadline 8.7 h（31,320 s）で残り時間に合わせて対象行数を絞る。残りが約3,700 s未満なら丸ごとスキップ（`fallback_s10`）。
  - rerankerは「V1後の経過が7h45m（27,900 s）以上」ならスキップ（parent/GLM出力のまま）。parent中心値だと、ほぼ確実にスキップ側に倒れる。
  - 全体の終了は、どのシナリオでも約28,000-29,700 s（7.8-8.2 h）。9時間（32,400 s）までの余裕は約2,700-4,400 s。
- 判定: **完走は「likely within 9 h」／効果維持（GLM被覆15% + reranker）は「likely over（維持できない）」**。
- 2,699行rehearsalで観測した`.682`相当の挙動（V1 404行適用・reranker applied）を、hiddenでの提出物の性能とみなしてはいけない。

注意: 以下は train 2,699行のtiming rehearsalのログからの外挿で、hiddenの4,000行実測ではない。固定費と行あたり時間の分離は、ログに残った staging / load / fold時間による推定を含む。

## 入力データ

- 2,699行rehearsal（全train行をtest扱い）: 全体 22,510 s。parent段の最終stageは+19,309 s、V1 は Flash 1,186 s + GLM-5.3 1,930 s（合計3,117 s）、reranker 約69 s。
- 400行のW125 rehearsal（同一構成）: parent+reranker 7,625.6 s（`2026-11-20-publicbest-glm-likelihood-addon.md` 19:12の記録）。
- `formatted_token_lengths`（native stage、2,699行）: 平均166.7 token、中央値150、最大400、99%点337。WeMM stageのtoken長分位は [49, 135, 264, 320, 383]。hiddenの長さ分布はログから分からない。

## parent段: stageごとの固定費と行あたり時間

固定費 = 重み staging（ファイルコピー）+ model load + ログに現れない立ち上げ・後始末（stage壁時間 - 計測済み区間）。行あたり時間 = 残りを2,699行で割ったもの（2 GPU並列のstageは壁時間ベース）。

| stage | 2,699行実測（壁時間 s） | 固定 s | 行あたり s | 4,000行見込み s | 分離の根拠 |
|---|---:|---:|---:|---:|---|
| core-q14v5（S10立ち上げ込み） | 3,555 | 約614 | 1.090 | 約4,973 | staging 223+9、load 82、未計測300（立ち上げと推定） |
| core-q8v5 | 1,923 | 約175 | 0.648 | 約2,766 | staging 112+3、load 42、COMBINED 1,790 |
| core-ll8v5 | 1,969 | 約122 | 0.684 | 約2,859 | staging 61+8、load 38、COMBINED 1,885 |
| core-n14b | 820 | 約305 | 0.191 | 約1,068 | staging 211+1、load 77、COMBINED 592 |
| core-q25_14 | 830 | 約323 | 0.188 | 約1,074 | staging 229+1、load 76、COMBINED 583 |
| core-deb | 130 | 約20 | 0.041 | 約183 | load 0、COMBINED 110 |
| core-readouts-cpu | 1 | 1 | 0 | 1 | キャッシュ読み出しのみ |
| complementary | 3,562 | 約1,000（推定） | 0.949 | 約4,797 | base staging計約440 + load約210 + LoRA系の再staging。個別内訳が不完全 |
| atlas | 433 | 433 | 0 | 433 | `ATLAS_COMPLETE rows=90`（行数に依存しない固定90クエリと解釈。要確認） |
| gsq-two-t4（2 GPU並列） | 1,597 | 約170（推定） | 0.529 | 約2,285 | base staging 63のみ計測。load時間はログに無く約100 sと仮定。1,350+1,349行に分割 |
| native-q8-fivefold | 3,000 | 約308 | 0.997 | 約4,298 | 全体2,985、5 fold×約538 s=2,692。残り約293が staging+load |
| wemm4（2 GPU並列、壁時間はgpu0） | 1,489 | 約72 | 0.525 | 約2,172 | gpu0: load 55 + 3 fold（481/459/477）。gpu1は2 foldで1,053 s、gpu0の影に隠れる |
| 立ち上げ・後処理（Sibling Style等） | 約40 | 約17 | 0.009 | 約51 | +19,309から19,332まで23 s、先頭約17 s |
| **parent合計** | **約19,350** | **約3,560** | **約5.84** | **約26,960** | |

注意点:
- 固定費の約1,000 s（complementary）と約170 s（gsq）は推定で、誤差が大きい。ここを0〜+500 s動かしても、中心値は±数百 s。
- atlasを固定扱いにした根拠は`rows=90, total=90`のみ。もし行数比例なら、4,000行で+210 s程度で、結論は変わらない。
- core stageのCOMBINEDは「model-load, adapter/head-load, merge/unmerge, forward, conditional-train-features」を分離していない。conditional-train-featuresが固定費なら行あたり時間は過大評価になり、4,000行見込みは下振れする。
- 重みのstagingが固定費の大半（core 5本で約580 s、complementaryで約440 s）。Kaggle側のディスク速度が同じなら変わらない。

### 400行rehearsalによる独立チェック

parent+rerankerの2点（400行 7,625.6 s、2,699行 22,510−3,117=19,393 s）から線形に引くと、傾き約5.12 s/行、切片約5,577 s。4,000行では約26,057 s。

- 積み上げ（固定3,560 + 5.84×4,000 = 26,960 s）とほぼ一致する（差約900 s）。ただし切片は積み上げ（約3,560 s）のほうが約2,000 s小さい。つまり**ログに現れない固定費がさらに最大約2,000 sある**可能性がある。
- 200行rehearsal（v4、parent+reranker約4,412 s）は、400行との傾きが約16 s/行になり、上の線形に乗らない。構成が違う（v4はresidual導入前後・設定が異なる）ため、この見積もりには使わない。

## V1（GLM）の見込み

2,699行の実測: 404行（被覆15.0%）、53,657 token行。Flash 1,186 s、GLM-5.3 1,930 s。

- ログ上の固定費: Flashは最初のsegment前に約180 s、GLMは約16 s。smokeはsegment 1本で load 27.2 s・compute 3.4 s。
- 400行rehearsal（60行、Flash 782.6 s、GLM 1,053.3 s）と2,699行の2点から、行あたり時間を概算（60行の行数を404行の平均132.8行/行と仮定）。Flash 約0.0088 s/行・切片約700 s、GLM 約0.0192 s/行・切片約900 s。ソースの`V1_COST`（Flash 0.0113、GLM 0.0199、固定 1,350 + 1,820）は保守的で、実測は推定の約60-67%。

| 項目 | 2,699行実測 | 4,000行・被覆15%（600行、約79,500 token行）の見込み |
|---|---:|---:|
| Flash | 1,186 s | 約1,400-1,760 s |
| GLM-5.3 | 1,930 s | 約2,430-2,860 s |
| V1合計 | 3,117 s | 約3,850-4,620 s |

ただし、これは「残り時間が十分ある」場合の値。hiddenでは次のとおり絞られる。

## deadline gatingの挙動

V1（`v1_stage.py`）:
- `left = (開始から8.7 h) - 現在経過 - 180 s`。
- 対象行数 `n_sel` は、`1.1 × (固定 1,350+1,820 + 0.0312 × 累積token行) ≤ left` を満たす最大の上位行数。さらに被覆15%（4,000行なら600行）と90,000 token行の上限。
- `n_sel < 50` なら `fallback_s10`（GLMを使わずparent出力）。Flash後も、GLMが入る行数が50未満なら同様。
- Flash/GLMの各passは`--budget-s`を持ち、超過で exit code 3 → `fallback_s10`。**時間切れで落ちる作りではなく、縮小またはスキップ**。
- `V1_PARALLEL_CORE = True`（q8v5とll8v5を1 GPUずつ）と書かれているが、2,699行のログではq8v5（+5,478）とll8v5（+7,447）は直列の終了時刻。実際には並列化されていない可能性が高い（未検証）。

reranker:
- V1後に `elapsed ≥ 7.75 h`（27,900 s）なら`skipped_parent_runtime_budget`でスキップ（出力はそのまま）。reranker計算後の経過が8 h以上でも`skipped_runtime_budget_after_compute`で適用しない。
- reranker自体は約69 s。2,699行ではV1後が22,451 sで、ゲートに余裕があった。

WeMM（parent内）:
- `deadline_seconds = 30,240`（8.4 h）。超えそうなfoldは`stopped_before_fold`で飛ばし、スコア済みfoldの平均で代用（停止ではなく劣化）。parent中心値では発動しない。

## 4,000行のシナリオ

parent終了時刻 P をパラメータにして、gatingをソースの式で計算（V1の実所要は上の実測ベースの概算）。

| シナリオ | P（parent終了、s） | V1の左時間 left（s） | V1の対象行数 | V1実所要（概算 s） | reranker | 全体終了（概算 s） |
|---|---:|---:|---|---:|---|---:|
| 楽観（長さ-10%、固定費小） | 24,000 | 7,140 | 600（被覆15%の上限） | 3,850-4,600 | V1後が27,850-28,600で、ほぼスキップ | 約27,900-28,700（7.8-8.0 h） |
| 中心（積み上げ/線形の平均） | 26,500 | 4,640 | 約250 | 約2,500 | スキップ | 約29,000（8.1 h） |
| やや悪い | 27,400 | 3,740 | 約50（下限付近） | 約2,000 | スキップ | 約29,500（8.2 h） |
| 悪い（長さ+10%、固定費大） | 29,500 | 1,640 | 0（`fallback_s10`） | 約0 | スキップ | 約29,600（8.2 h） |
| 破綻ライン | 約32,000以上 | - | 0 | 0 | スキップ | 9 h（32,400 s）超 |

- 中心値でも、GLMの対象は約250行（6%程度）に縮み、rerankerは走らない。rehearsalの「GLM 404行 + reranker適用（20行変更）」とは別の出力になる。
- 完走できなくなる条件は、parent段が約32,000 s以上になること（中心値から約+21%）。WeMMのdeadline（30,240 s）が先に効くので、parentが約+14%を超えた分は、実際にはWeMMの2 fold程度が飛んで短くなる。そのため、全体が9時間を超える可能性は低い。
- 提出物の中身は確定しない: 同じ候補でも、hiddenの結果が `parent only`、`parent + 縮小GLM`、`parent + GLM + reranker` のどれになるかが、parent段の実所要で決まる。

## 不確かさ

- hiddenのテキスト長: trainの平均166.7 tokenと同分布と仮定。±10%でparentの変動部分が約±2,300 s動く。
- 固定費の分離: complementary・gsqの推定、core COMBINEDの内訳不明、400行チェックが示す「未計測の固定費最大約2,000 s」。
- 非線形性: complementaryの`twin`/`stylegram`のgroup特徴（kNN的）が4,000行で超線形に伸びる可能性。2,699行の中では48-60 sと小さい。
- Kaggle側のGPU・ディスク速度のばらつき。2,699行rehearsalはprivate commit run、hiddenはcompetition rerunで、環境差は未確認。
- V1の行あたり時間は2点（60行と404行）から推定した概算。

## 判定を確定する証拠

優先度順:
1. `.682`（ref 58565764）の**competition rerunの実所要時間**。Kaggleの提出詳細で見えるか、またはユーザーが確認できる場合は、parent段の実測そのものになる。
2. 4,000行相当のtiming rehearsal（trainの2,699行を重複させて約4,000行にするなど）。行あたり時間と固定費を直接分離できる。重複行はtwin/kNN特徴に影響するため、補助的な位置づけ。GPU枠を使うため別途承認が要る。
3. 400行・2,699行に加えて、もう1点（例: 1,350行）のrehearsal。切片の食い違い（積み上げ約3,560 s vs 線形約5,577 s）を解消できる。
4. 提出前に、V1の対象行数とrerankerの有無を事前に読めるよう、`report.json`と`matched-prompt-rerank-runtime.json`のステータスを確認する手順を決めておく。

## 次の判断への示唆

- 完走リスクは低いが、効果の維持は期待できない。W125を提出候補として扱う場合は、**GLMとrerankerが縮小・スキップされる前提**でLB効果を見る必要がある。
- 時間を取り戻す具体策の候補（いずれも挙動変更なので別specが必要）: q8v5とll8v5の並列化（約+2,800 s分の短縮余地、4,000行換算）、重いcore stageの整理。今回は変更しない。
