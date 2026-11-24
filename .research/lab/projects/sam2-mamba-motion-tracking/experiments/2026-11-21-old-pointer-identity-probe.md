---
date: 2026-11-21
project: sam2-mamba-motion-tracking
type: experiment
status: provisional
spec: ../specs/2026-11-21-old-pointer-identity-probe-spec.md
tags: [experiment, mot, dancetrack, mot17, object-pointer, identity, probe, provisional, dancetrack-on-hold]
---

# 古い object pointer で、長く隠れた後に再び現れた人を見えている候補の中から選べるか（完走・DanceTrack の判定は保留・暫定）

> ユーザーの事後確認（`runs/2026-11-21-old-pointer-probe/user-check/`）がまだなら、このファイルの結果を読む前に済ませてください（spec：「結果を読む前に」判定する）。

承認済みの [spec](../specs/2026-11-21-old-pointer-identity-probe-spec.md) を実行した。手順3（DanceTrack の「隠れている」の判定を決める段階）で、Codex 判定者の利用上限により一度止まったが（11/21 夕）、回復後に再開して **全441件の判定を2つの判定者とも失敗0で完走した**（11/22 3:24）。**選び方の条件（当たり具合70%以上など）を満たす候補が A・C・A∩C のどれにもなかったので、spec の手順4・選び方5どおり DanceTrack での判定は保留にした。** DanceTrack の top-1 と決定表への当てはめは行っていない。MOT17 は spec どおり記述だけ行った（判定には使わない）。ユーザーの事後確認が未実施なので、この記録はすべて **暫定** である。

## 判断に使う2つの数字と判定

| # | 数字 | 値 | 判定 |
|---|---|---|---|
| 1 | top1(H_first+mid) − top1(H_first)（DanceTrack train、L ≥ 16） | 未算出（候補の採用基準を満たさず保留） | DanceTrack は保留・暫定 |
| 2 | top1(H_first+mid) − top1(H_first+pre)（1 が改善のときだけ） | 未算出（候補の採用基準を満たさず保留） | DanceTrack は保留・暫定 |

- **判定：DanceTrack は保留（候補の当たり具合が70%に届かない）・暫定（ユーザーの事後確認が未実施）**
- 決定表への当てはめ：適用しない（DanceTrack の判定が保留のため）
- val の向きの確認：行っていない（train の数字がないため）
- MOT17 の記述：下の「MOT17 の記述」。spec どおり判定には使わず、**MOT17 の値は DanceTrack の判定の代わりにしない**
- **案A（pointer を入力にする物体ごとの Mamba）へ進む／進まないの判断は、この試験の結果からは言えない**

## 結果と判定（暫定）

### 手順3：「隠れている」の判定の選び方（DanceTrack train、L ≥ 16）

各候補から100件を抜き取り、2つの AI（Claude、Codex）が独立に判定した。当たり具合（保守）= 2つの AI がともに正例とした件数 ÷（判定数 − 2つともが判定不能とした件数）。集計の出力：[selection_out.txt](figures/2026-11-21-old-pointer-identity-probe/selection_out.txt)

| 候補 | 母集団（区間） | 両正例 | 両負例 | 両不能 | 食い違い | AI 一致率 | 当たり具合（保守） | 食い違いを除いた値 | 一致して判定できた件数 | 間が粗い |
|---|---|---|---|---|---|---|---|---|---|---|
| A（足元で前後を決める） | 1,432 | 0 | 92 | 0 | 8 | 92% | 0/100 = 0.0% | 0.0% | 92 | 20 |
| C（マスクで見えている面積を測る） | 722 | 12 | 49 | 1 | 38 | 62% | 12/99 = 12.1% | 19.7% | 61 | 6 |
| A∩C | 650 | 9 | 46 | 0 | 45 | 55% | 9/100 = 9.0% | 16.4% | 55 | 6 |

- C で判定できない ID（基準フレームなし、または r = 0）：36（C と A∩C の区間から除いた）
- 見逃しの確認（重なり率10%以上なのに候補が「見えている」としたフレーム、各50件）：2つの AI がともに「半分以上見えている」とした件数は、A 49（98%）、C 48（96%）、A∩C 45（90%）。高重なりの場面での見逃しの目安で、全体の見逃し率ではない
- **選び方4（当たり具合70%以上・一致して判定できた件数50件以上・イベント数の下限）をすべて満たす候補は0**。一致して判定できた件数は3候補とも50件以上だが、当たり具合が最大の C でも 12.1%（食い違いを除いても 19.7%）で、70%に届かない
- → spec の手順4・選び方5どおり、**DanceTrack での判定は保留**
- **計算していないもの**：DanceTrack（train・val）のイベント・履歴の時刻・候補集合とその件数、top-1、bootstrap、val の向き。採用できる候補がないので計算しても判定に使えず、また結果を見て候補や基準を選び直す方向に動かないよう、意図的に計算しなかった

**所見（解釈。暫定）**

- A の「隠れている」区間は、100件のどれも、2つの AI がともに「区間の全フレームで体の半分以上が隠れている」とは判定しなかった（両正例0、両負例92）。足元の前後で手前・奥を決める A は、奥にいると判定された人でも、体の半分以上が見えているフレームを含む区間を多く拾っている可能性がある
- C と A∩C は食い違いが多く（38件、45件）、2つの判定者の間でも正例・負例の基準が割れている。食い違いを除いた値でも 20% 未満で、70% の線には遠い
- 判定の基準（正例の定義・文面）や閾値を調整して採用に近づけることは行っていない（spec で結果を見る前に固定したため）

### MOT17 の記述（判定に使わない）

MOT17 train 7系列（FRCNN 版の GT、L ≥ 16）。「隠れている」は spec の MOT17 の定義（可視度 < 0.5、または出現期間の途中で GT が欠ける）。可視度の作り方（MOT16 の論文での確認）は**未確認**のまま。数値の出典：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe/results_VIS.json`

| 数字 | 差 | 95% 区間（系列単位の bootstrap） | 読み | 不正解→正解 / 正解→不正解 | 系列（改善／悪化／差0） |
|---|---|---|---|---|---|
| top1(H_first+mid) − top1(H_first) | +0.0831 | [0.032, 0.1154] | 改善 | 43 / 18 | 6 / 1 / 0 |
| top1(H_first+mid) − top1(H_first+pre) | −0.0166 | [−0.0619, 0.0358] | 未決 | 16 / 21 | 3 / 4 / 0 |

- イベント数 n = 301（L ≥ 7 の 447件のうち L ≥ 16）、イベントのある系列 7
- 参考の top-1（同じ 301件、`results_VIS.json` の `mot17.top1`）：H_first 0.203、H_first+pre 0.302、H_first+mid 0.286
- 系列が7本で区間が不安定なので、値と区間の記述にとどめる（spec）。DanceTrack の判定が保留なので、決定表は適用しない。spec の未決事項では、保留になったときに限り「MOT17 を判定の代わりにする方法」を相談するとしており、その相談はまだしていない
- MOT17 は DanceTrack と衣装の似方・遮蔽の定義・fps などが違うので、この値から DanceTrack での結果は推測しない

### 次の行動の選択肢（決めるのはユーザー）

まず、spec どおりユーザーの事後確認（候補ごと20件、計60枚、候補名を伏せてシャッフル済み）を、結果を読む前に行う。どれかの候補で AI（2つが一致したもの）との一致率が80%未満なら「要再検討」とする。その後の選択肢として、次のようなものがある（どれを取るかは未定）。

- 「隠れている」の判定基準や候補（A・C の作り方、正例の定義）を見直す。見直す場合は、今回の結果を見た後の変更になるので、spec の改訂として扱う
- spec の未決事項にある「DanceTrack で保留になった場合の扱い」（MOT17 を判定の代わりにする方法：ID 単位の bootstrap、MOT20 の追加など）を相談する
- 結果をそのまま MTG で報告し、案A の扱いを相談する

## 停止と再開の記録

1. **11/21 夕、1回目の停止**：判定者2（Codex）の呼び出しが、441件中286件で3回の再試行後も失敗した
    - 原因は ChatGPT の利用上限（`You've hit your usage limit ... try again at 6:22 PM`、出力の JSON が空）
    - 候補ごとの失敗件数と率（各候補の判定対象は、抜き取り100件＋見逃しの確認50件＝150件。共有した画像は、それを含む各候補で数えた）：A 96/150（64%）、C 97/150（65%）、A∩C 98/150（65%）
    - 3候補とも 5% を超えたので、spec の止まる条件「判定の呼び出しの失敗が候補ごとに5%を超えた場合」に該当し、「実行環境の問題」として止めた
    - 判定の呼び出しの失敗は、spec どおり判定不能には数えていない。判定者1（Claude）は 441/441 件成功（失敗0）
2. **1回目の再開**：ユーザーから「回復した」と連絡があり、失敗した286件の出力ファイル（`"result": null`）を消して `judge.py` を再実行した。この時点では実際には上限が回復しておらず、新たに18件が失敗した。この18件の失敗ファイルも削除した
3. **`judge.py` の変更と自動再開**：`judge.py` を「利用上限のエラーを検知したら、再試行せず、失敗ファイルも作らずに中断する」形に変え、[resume_judge.py](figures/2026-11-21-old-pointer-identity-probe/resume_judge.py) で「エラーの文面の回復時刻（＋5分）まで待って `judge.py` を再実行する」を繰り返すようにした（下の「spec に書かれていないことで決めたこと」）。途中で Codex は2回目の利用上限に当たった（回復時刻の表示は 3:15）が、自動で待って再開した
4. **11/22 3:24、完走**：全441件で、Claude・Codex とも判定に成功した（失敗0。最終的に再試行後も失敗した件はない）

- 判定の文面・画像・モデル（Claude：`--model opus`、Codex：`gpt-6.2-astra`、reasoning effort high）は、停止の前後を通じて全件で同一。モデルは途中で変えていない（変更する案はユーザーと相談して見送った）
- Codex の代わりに別の判定者を使うことはしていない（spec に無いため）

## ここまでの実施内容と確認結果

### 手順0：開始時の確認（合格）

- GPU：`NVIDIA RTX A4000`（`CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0`）
- 本線のコード（`2025_03_aburatani_sam2`）の HEAD：`26268cde32615a9a2070ccc3f0344235579a4887`
- `git status --porcelain`：untracked の `sam2/configs/sam2.1_training/short_clip/` 下の yaml 4本のみ（ユーザーの別作業）。各手順の開始時に確認し、変化なし
- 実効設定（`step0.json`）：`eval`（training false）、`samurai_mode` False、adapter `None`、`min_obj_score_logits` 0.0、`fill_hole_area` 8、`dynamic_multimask_via_stability` true、fp32・TF32 無効、`sam2.__file__` は本線（`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/sam2/__init__.py`）
- 環境：本線の `.venv-sam2`（torch 2.10.0+cu128）
- スクリプト：[step0.py](figures/2026-11-21-old-pointer-identity-probe/step0.py)

### 手順1：単体確認（1・2・3・5 合格、4 は観察）

出力：[unit_out.txt](figures/2026-11-21-old-pointer-identity-probe/unit_out.txt)、スクリプト：[unit.py](figures/2026-11-21-old-pointer-identity-probe/unit.py)、[compare_official.py](figures/2026-11-21-old-pointer-identity-probe/compare_official.py)

- 対象：DanceTrack val `dancetrack0004` の4フレーム（1・250・500・750）、GT 枠13個
- 1（video predictor の経路と直接の `track_step` の経路）：合格。pointer の最大絶対差 1.28e-06、cos の最小 1.000000、logit の最大差 3.81e-06、マスクの IoU の最小 1.00000、境界の枠として外した数 0
    - video predictor は穴埋め後のマスクを保存するので、直接の経路のマスクにも穴埋めを掛けて比べた
- 2（1枠ずつとまとめて処理）：合格。pointer の最大絶対差 1.28e-06、cos の最小 1.000000、logit の最大差 3.81e-06
- 3（記憶を使っていない）：合格。`memory_attention` の hook の呼び出し 0回、`maskmem_features` は `None`
- 4（観察、判定には使わない）：`dancetrack0004` の100〜129フレームで、同じ ID の連続フレームどうしの cos の中央値 0.972（n=116）、同じフレームの別の ID どうしの cos の中央値 0.643（n=174）
- 5（公式 SAM2 との一致）：合格。公式は `/mnt/HDD10TB-2/aburatani/sam2_official`（本線から clone し、上流 `2b90b9f` を checkout、未編集）。本線（`min_obj_score_logits=0`）と pointer・logit・マスクとも差0で一致
- → **使う実装は本線のコード（`min_obj_score_logits=0`）** に決めた
- **行えなかったこと**：spec は照合に「logit が −1・−0.5・0 付近になる枠」を含めるとしているが、作れなかった。テストの13枠と1,500個のランダム枠で、箱プロンプトの物体スコア logit は 12〜24 で、−1〜0 付近の枠は見つからなかった。そのため、閾値の境目での照合は実質行えていない

### 手順2：全フレーム・全員の処理（完了）

- 対象：DanceTrack train1/train2（40系列）・val（25系列）・MOT17 FRCNN（7系列、クラス1・考慮フラグ1のみ）、計72系列の全フレームの全員の GT 枠
- 保存したもの：pointer、物体スコアの logit、マスクの前景面積（logit > 0、元画像の大きさに双線形で戻したマスク全体）、排他後の前景面積（枠が重なる人どうしで、画素ごとに logit が最大の1人に割り当て）
- 所要時間：13,488 秒（約3.7時間）
- キャッシュの検査：全72系列で、GT の（フレーム, ID）と完全に一致（不一致0）
- キャッシュの大きさ：約 721MB（`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe/cache/`）
- スクリプト：[run_all.py](figures/2026-11-21-old-pointer-identity-probe/run_all.py)、[common.py](figures/2026-11-21-old-pointer-identity-probe/common.py)

### 手順3：「隠れている」の判定を決める（一度停止→再開して完了）

- train で A・C・A∩C を計算した（[defs.py](figures/2026-11-21-old-pointer-identity-probe/defs.py)）
    - C で判定できない ID（基準フレームなし、または r = 0）：C、A∩C とも 36 ID
- L ≥ 16 の「イベントの形をした区間」の母集団の大きさ：A 1,432、C 722、A∩C 650
- 抜き取り（[sample.py](figures/2026-11-21-old-pointer-identity-probe/sample.py)）：候補ごとに100件（seed 123）。同じ区間は共有して、区間の画像は 291 枚。そのうち間の確認が粗い（上限16枚に当たった）ものは 32 件
- 見逃しの確認：候補ごとに50件。共有後 150 コマ
- 画像は合計 441 枚（[render.py](figures/2026-11-21-old-pointer-identity-probe/render.py)、付録Aに沿って作成。1枚を目視で確認した）
- 判定（[judge.py](figures/2026-11-21-old-pointer-identity-probe/judge.py)）：最初の1件で、2つの判定者に画像が届き、形式どおりの JSON が返ることを確かめてから全件を回した。1件目は2者の判定が食い違った（Claude は undeterminable、Codex は negative）が、これは結果の読み取りには使わない
- 全件の実行で Codex の失敗が候補ごとに 64〜65% となり一度止めたが、再開して全441件を失敗0で完了した（上の「停止と再開の記録」）
- 選び方 1〜3 の計算結果は上の「結果と判定」。採用できる候補は0

### 手順4・5（DanceTrack は保留、MOT17 は記述のみ）

- 選び方4を満たす候補がないので、手順4の指示どおり DanceTrack の判定を保留とし、MOT17 の集計と記述まで進めて終えた
- MOT17 の集計結果は上の「MOT17 の記述」（出力：`runs/2026-11-21-old-pointer-probe/results_VIS.json`、`events_VIS.pkl`）
- キャッシュの検査（再確認）：72系列で GT との不一致0（0 of 72）

### 実行していないこと

- DanceTrack（train・val）のイベント・履歴の時刻・候補集合の作成と件数、top-1、bootstrap、val の向き（候補を採用できないため。上の「結果と判定」）
- 集計コード（[defs.py](figures/2026-11-21-old-pointer-identity-probe/defs.py)、[analysis.py](figures/2026-11-21-old-pointer-identity-probe/analysis.py)、[report.py](figures/2026-11-21-old-pointer-identity-probe/report.py)）の DanceTrack での実行は、`dancetrack0001` の1系列の動作確認だけ（その結果は使わない）
- MOT17 の可視度の作り方（MOT16 の論文での確認）：未確認のまま
- ユーザーの事後確認：**未実施**（準備は済み。下の「ユーザーの事後確認」）

## ユーザーの事後確認（未実施）

- 用意したもの：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe/user-check/`
    - `images/check01.png`〜`check60.png`：候補ごとに20件（候補の間で重複なし）、計60枚。候補を混ぜてシャッフルし、候補名を伏せた
    - `answers.csv`（記入用）、`README.txt`（判定の基準）
    - `KEY_*.json`（答え合わせ用の対応表）は、記入が終わるまで開かない
- spec の手順：ユーザーが**結果を読む前に**判定する。どれかの候補で AI（2つが一致したもの）との一致率が80%未満なら、自動では出し直さず「要再検討」としてユーザーが決める。事後確認が終わるまで、判定は「暫定」
- 結果はこの節に追記し、「暫定」を外すか「要再検討」にする

## spec に書かれていないことで決めたこと

- **Claude 判定者の追加フラグ**：`--strict-mcp-config`、`--mcp-config '{"mcpServers":{}}'`、`--disable-slash-commands`、`--setting-sources ""` の4つを付けた。1回の呼び出しの文脈が約12万トークン・約 0.98 USD になったため、判定の中身（画像・文面・出力形式・モデル）を変えずにコストを下げる目的で追加した（試したところ約 0.05 USD に下がった）
- **前景面積（C 用）**：枠の内側に限らず、マスク全体の logit > 0 の画素数とした（spec は「前景はマスクの logit > 0 の画素」で、枠内への制限を書いていない）
- **排他**：「枠が交差する人どうし」のグループで行い、logit が同点のときは添字が小さい方を勝ちとした
- **抜き取りの乱数**：候補ごとに別の `numpy.random.default_rng(123)` を作り、`choice(replace=False)` で抜いた（単純無作為）
- **単体確認の対象**：DanceTrack val 1系列・4フレーム・13枠に限った（境界の logit の枠が作れなかったため）
- **止めた時点**：判定の失敗が5%を超えた時点で、利用上限の回復を待たずに止めた（spec の文言どおり。待って再試行する案もあるが、spec に無いので行わなかった）
- **再開（11/21〜11/22）**：再開はユーザーの連絡を受けて行った。失敗した呼び出し（1回目の286件、1回目の再開での18件）の出力ファイルは削除し、その画像を判定し直した。判定の文面・画像・モデルは変えていない
- **利用上限への対応（spec にない運用の変更）**：`judge.py` を、利用上限のエラー（出力に `usage limit` を含む）を検知したら、その呼び出しを再試行せず、失敗ファイルも作らずに全体を中断する形に変えた（終了コード 3）。[resume_judge.py](figures/2026-11-21-old-pointer-identity-probe/resume_judge.py) が、エラーの文面の回復時刻＋5分まで待って `judge.py` を再実行することを、全件が終わるまで繰り返す。spec の「失敗は1件につき最大3回まで再試行し、失敗の件数を記録する」に対し、利用上限で中断した呼び出しは失敗にも再試行にも数えていない。利用上限以外の失敗（ネットワーク、タイムアウト、JSON の崩れ）の扱いは spec どおり。最終的に、再試行後も失敗した件は0
- **DanceTrack のイベントを数えなかったこと**：spec の手順4は候補ごとにイベントの件数を数えてから選び方4・5を当てはめる流れだが、当たり具合（選び方4の条件の1つ）で3候補とも条件を外れ、件数を数えても採用できる候補が出ないので、イベント・top-1 以降は計算しなかった（結果を見て候補を選び直す方向に動かないため）
- **出力の名前**：判定用ディレクトリ名や出力は spec の指定どおり。`judge.py` の出力ファイル名は `<画像名>.png.json`

## 詳細

### 判定者のコマンド

- 判定者1（Claude）：`claude -p --model opus --tools Read --strict-mcp-config --mcp-config '{"mcpServers":{}}' --disable-slash-commands --setting-sources "" --json-schema <付録B> --no-session-persistence --output-format json`
    - モデルは opus に固定（ユーザーの指定）
- 判定者2（Codex）：`~/.local/share/codex-stable/current/bin/linux-x86_64/codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C <dir> --skip-git-repo-check --ephemeral --output-schema <schema> -o <out> -i <img> -`（codex-cli 0.169.0-alpha.11.1）
- 判定用ディレクトリ：`/tmp/old-pointer-probe-judge/<連番>/`。画像 `img.png` だけを置いた

### 判定の実行状況

| 判定者 | 11/21 停止時点の成功 / 失敗 | 最終（11/22 3:24）の成功 / 失敗 |
|---|---|---|
| Claude | 441 / 0 | 441 / 0 |
| Codex | 155 / 286 | 441 / 0 |

- Claude のラベルの内訳（11/21 停止時点の集計。参考。判定には使わない）：positive 219、negative 203、undeterminable 19。区間の判定と見逃しの確認のコマを合わせた合計で、候補ごとの当たり具合ではない（区間の判定と見逃しの確認では positive の意味が違う）
- 抜き取りの区間の画像 291 枚、見逃しの確認のコマ 150 枚（[selection_out.txt](figures/2026-11-21-old-pointer-identity-probe/selection_out.txt) の `sample kinds`）

### 出力の場所

- 小さな出力・スクリプト（研究ワークスペース）：[`figures/2026-11-21-old-pointer-identity-probe/`](figures/2026-11-21-old-pointer-identity-probe/)
- 大きな出力（本線の Git 管理外）：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe/`
    - `step0.json`（実効設定）、`unit_*.npz`（単体確認）、`run_all.log`、`cache/`（72系列）
    - `judge/img/NNNN.png`（シャッフル済みの番号の画像 441 枚）、`judge/mapping.json`（画像と候補・区間の対応表）、`judge/draws.json`（母集団の大きさと抽出）、`judge/out/claude/`・`judge/out/codex/`（判定の生の出力）、`judge/run.log`
    - `results_VIS.json`・`events_VIS.pkl`（MOT17 の集計とイベント）
    - `user-check/`（ユーザーの事後確認用。未実施）

## 更新履歴

| 日付 | 内容 |
|---|---|
| 2026-11-21 | 手順0〜2を完了。手順3で Codex 判定者が利用上限により候補ごと 64〜65% 失敗し、spec の止まる条件で停止 |
| 2026-11-22 | Codex 利用上限で中断→回復後に再開して完走（3:24、全441件・失敗0）。選び方を満たす候補が0で、DanceTrack の判定は保留。MOT17 は記述のみ。ユーザーの事後確認が未実施のため暫定 |

## 関連

- [spec](../specs/2026-11-21-old-pointer-identity-probe-spec.md)、[査読](../specs/2026-11-21-old-pointer-identity-probe-review.md)
- [DanceTrack での遮蔽と ID の維持（11/21）](2026-11-21-dancetrack-occlusion-id-keep.md)
