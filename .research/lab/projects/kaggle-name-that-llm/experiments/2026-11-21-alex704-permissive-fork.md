---
date: 2026-11-21
project: kaggle-name-that-llm
tags: [submission, permissive, public-notebook]
line: permissive
---

# `.704` 無改変private fork（permissive系）

- 方針: [spec 2026-11-21「最終提出の2本立て」](../specs/2026-11-06-gpu-autonomous-first-place-spec.md)のpermissive系。11/16節の「公開Notebookのprivate forkをそのまま提出」の承認範囲。ユーザー指示（2026-11-21 07:50頃「spec追記して両方進めて」）。
- Source: `alexchilton/name-that-llm-0-704-what-moved-the-board` v1（code cellsはscored ref `58585786` Public `.704`と同一と作者記載、11/20 21:44にpull済みのcache）。Notebookはbyte一致でコピー（`cmp`一致）、metadataは`id`・`title`・`code_file`・`is_private=true`だけ変更（Internet無効・T4・docker image・添付は親のまま）。コードはRules 3.6.bで利用。
- 予測に使う`Other`/空ライセンスの部品: OQ4（`nuridudak/ntl-q14-lora-v4`）、native Q8 task重み、GSQ、ntl666 prefit。strict系の最終候補にはしない。
- 07:57 JST: Kaggle GPU quota 14.43h used / 15.57h remaining（refresh 11/21 09:00 JST）を確認後、`suntree0801/name-that-llm-private-alex704-permissive` v1をpush（`RUNNING`）。interactive実行は親のFAST_COMMIT（3行preview）経路。
- 08:02 JST: v1 `COMPLETE`。出力の`submission.parquet`は3×2（`id, model`）、null 0、IDは公開test 3行と順序一致、labelは全て学習domain内（FAST_COMMIT preview）。
- 08:04 JST: competition submit（`--kernel … --version 1 --file submission.parquet`）、ref `58638747`。UTC 11/20枠の2件目。hidden rerunで全処理が走る。結果待ち。

## 入賞ライセンス条項の確認（2026-11-21 13:38 JST）

Kaggle公式Rulesページ（Kaggle MCP、`name-that-llm`, Rules）では、winner license typeをCC BY 4.0、competition data useをCC BY-SA 4.0と表示する一方、§2.5(a)(1)はwinning submissionとsource codeを商用利用を制限しないOSI承認ライセンスで許諾するよう定める。§2.5(a)(3)は、互換しないlicenseのinput data / pretrained modelsについては、そのOSS許諾を与える必要がないと明記。§2.6はexternal dataが無料かつ参加者に等しく利用可能であることを要求する。

一次資料との照合: [Kaggle Rules](https://www.kaggle.com/competitions/name-that-llm/rules)、[OSI approved licenses](https://opensource.org/licenses)、[Creative Commons FAQ](https://creativecommons.org/faq/)、[CC BY 4.0 legal code](https://creativecommons.org/licenses/by/4.0/legalcode.en)。OSIのapproved listではCC BY 4.0を確認できず、Creative Commons自身もCC licenseをsoftwareに使うことを推奨していない。

判断（規則からの推論であり、主催者の解釈確認ではない）: CC BY 4.0とOSI-software-license条件の関係は条文上明瞭でない。§2.5(a)(3)はincompatibleなpretrained assetsの再許諾を免除するが、`Other`/空欄assetの利用権そのものを証明しない。よってpermissive .704 forkは自動失格とは断定できない一方、最終2件に選ぶ前にこの残るリスクをユーザーへ報告し、判断を得る。今回の提出・選定は行っていない。

## 提出結果・最終選定ゲート（2026-11-21 14:25 JST）

- Kaggle submission ref `58638747` is `COMPLETE`, Public score `.703`. It is `.021` above the prior permissive best `.682`; this is the unchanged `.704` parent fork submitted earlier, not a new score for the self-Q14 candidate.
- This makes the fork the current permissive Public best, but it is **not selected as a final entry**. It reads public competition weights/assets with `Other`/blank license metadata (including OQ4 and other task assets), so it carries the license risk above. Rules §2.5(a)(3) exempts incompatible pretrained assets from the winner-code OSS license requirement, but does not itself prove underlying asset usage rights; §2.6 still requires public, equally accessible external data at no cost. This reading is an inference, not a ruling from Kaggle or the sponsor.
- The user-approved spec requires reporting this risk before selecting a permissive entry and requires user approval for the final two. No further submission or final selection was made.
