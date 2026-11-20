---
date: 2026-11-21
project: kaggle-name-that-llm
type: research-brief
status: ready
intended_runner: 別セッションの Claude Code（Opus・effort xhigh 想定）
---

# Name That LLM — 性能を伸ばす方針の調査ブリーフ

このファイルは、調査担当のエージェントに最初に読ませる指示書です。読んだら、下の「読む資料」を読み、「調べてほしい問い」に答え、「出力」の形で保存してください。

## 役割と禁止事項

- 役割は **読み取り専用の調査と提案** だけです。
- してはいけないこと: GPU/CPUのjob起動・停止、Kaggleへのpush・提出、git push、specの作成・承認、既存ファイルの編集（出力ファイルの新規作成とそのコミットは除く）。
- 実行中のjob（下記）には触れないでください。Kaggle担当エージェント（Codex CLI または Claude Code）が別に動いています。
- 結果・スコア・締切を捏造しないでください。公開情報の数字は「作者の記載」か「提出記録で確認済み」かを区別して書いてください。

## 現在地（2026-11-21 08:00 JST時点）

- コンペ: Kaggle「Name That LLM」。Code Competition（Notebookのみ、Internetなし、GPU 9時間以内、出力`submission.parquet`）。1日5提出、最終2件。締切は2027-01-13 UTC（Timelineの早い方）。公開test 3行、hidden test 約4,000行。評価はbalanced accuracy（18クラス）。
- Public LB首位: `.776`（11/20時点、約6,500チーム）。
- 最終提出は **2本立て**（spec 2026-11-21節）:
  - **strict系（主）**: 予測に使う外部の重み・データは明示ライセンス（MIT・Apache・CC BY・CC BY-SA など）のものだけ。現bestはPublic **`.626`**（Nishant Dahal `.620`公開Notebook ＋ 自前OLMo2-7B add-on）。
  - **permissive系（保険）**: このコンペ向けにKaggleで公開された重みなら、license欄が`Other`・空でも使う。現bestはPublic **`.682`**（`.676`公開系統＋matched-prompt reranker）。`.704`公開Notebookの無改変forkを11/21に提出済み（ref `58638747`、採点待ち）。
- `.682`/`.70x`系がstrict系で使えない理由の部品: OQ4（`nuridudak/ntl-q14-lora-v4`、Q14 LoRA、`.70x`で重み0.72）、native Qwen3-Embedding-8B task重み（`lightningv08/ntl-olmo2-native24-final-inference-assets`内、share 0.4）、GSQ（Qwen3.8-27B tail adapter）、ntl666 prefit cache。writeup（mizuno0522）によれば`.684`系からOQ4を外すと`.671`。
- 手元のCVとLBの対応が弱い: 自前CVで+.078の改善がLBでは+.019（v12 `.541`→v13 `.560`）。同一コードでもLBは`.009`程度ぶれるという報告があり、採否の閾値はPublic `+.005`。

## 実行中の学習（触らない）

- 自前Qwen3-14B adapter（OQ4の置き換え）: 全データ学習がHost142 GPU1（11/23夜完了見込み）、fold0 OOFがHost141 GPU0（11/24朝見込み）。
- 自前native Qwen3-Embedding-8B（native task重みの置き換え）: Stage 1がHost141 GPU1+2で2 GPU DDP（11/24頃完了見込み）、その後fold別Stage 2（各約1.6 h）。
- これらが揃ったら、strict系で`.704`構成をOQ4・native置換で再現する予定（`notebooks/name-that-llm-private-alex704-qwen14-own/`、未push）。
- GPU資源: Host142（A4000 16GB×1、RTX PRO 4500 32GB×1）、Host141（A4000 16GB×3、他ユーザーと共用）。11/23〜24まで全て埋まっている。Kaggle側GPUは週30時間。

## 既に試して棄却・保留したもの（調べ直さない）

- 手元CV系の小改良: Spectral mean-field単体（LBで+.019止まり）、Qwen3-8B/1.7B・4-view SVC・prompt-centered Twin SVCの固定1/4追加、punctuation prior、typography guard、sibling-style residual、pairwise verifier、family-mass rerank、hierarchical SVC、Kirill close-pair rule。
- モデル系: DeBERTa-v3-large固定addition（primary gate不通過）、ModernBERT Base/Large、Qwen3-4B、Qwen3-14B QLoRA（A4000では資源gate不通過）、OLMo2単体（BA −.004）。
- LB上のadd-on: `.626`＋Mistral NF4 `.629`（+.003）、`.682`＋Mistral NF4 `.676`（−.006）、`.626`＋Qwen17 `.624`、Spectral v2 `.622`。Mistral add-onは繰り返さない。
- 公開Notebook: `.70x`系のほぼ全てがOQ4・native重みを使用（監査ログ参照）。Alex Chilton「all public」v24（作者記載`.683`）もnative・GSQを使うためstrict不可。
- W125（GLM likelihood add-on）: train全行rehearsalで6h15m、hidden 4,000行では9時間上限を超える恐れがあり未提出。

## 調べてほしい問い（優先順）

1. **首位帯（`.75`以上）は何で稼いでいるか。** 公開Discussion・writeup・上位チームの発言・公開Notebook（例: 過去に見た`.742` DeBERTa系レビュー `experiments/2026-11-10-jaime-oliver-deberta-0742-notebook-review.md`）から、`.70`→`.77`の差を生んでいる要素を特定する。外部データ（生成データの量・出所）、モデル規模、テスト構造の利用、後処理のどれが大きいか。
2. **strict系で`.70`台に届く道。** `.704`構成の各部品について、ライセンス上の可否、自前で作り直す場合のGPU時間（手元の実測: Q14 full-fitはA4000で約16 s/update×23,926、native Q8 Stage 1は2×A4000で約40–49 s/update×6,642）、期待回収幅を見積もる。OQ4・native以外に置き換えが要る部品（GSQ、prefit cache、その他）の洗い出しも含む。
3. **テスト構造を使う後処理。** hidden testもprompt単位で最大18行（18モデル）が並ぶ前提で、割り当て（Hungarian・Sinkhorn・matched-prompt rerank）がどこまで効くか。公開系統で既に使われているものと、まだ使われていない余地。public test 3行と hidden の構成差のリスクも。
4. **LBと相関するvalidation。** 手元CV（prompt-grouped 5-fold）がLBを予測できない原因の仮説と、改善案（公開の k=2 validation design `yukikanek0/name-that-llm-validation-design` など）。提出枠を節約できる設計か。
5. **残り約7週間の計画。** GPU 5枚（上記）とKaggle週30時間で、strict系・permissive系それぞれ何をどの順で回すか。9時間runtime上限との兼ね合いも。

## 読む資料（パスはリポジトリルート `/mnt/HDD10TB-2/aburatani/research-workspace` から）

- `.research/lab/projects/kaggle-name-that-llm/README.md`（「現在の状況」）
- `.research/lab/projects/kaggle-name-that-llm/specs/2026-11-06-gpu-autonomous-first-place-spec.md`（特に11/16・11/18・11/19・11/21の改訂節）
- 監査ログ: `.research/lab/projects/kaggle-name-that-llm/experiments/2026-11-1{6,7,8,9}-source-audit-log.md`、`2026-11-20-source-audit-log.md`、`2026-11-21-source-audit-log.md`
- 主な実験ログ（同ディレクトリ）: `2026-11-17-public-684-system-private-runtime.md`、`2026-11-19-publicbest-matched-prompt-rerank.md`、`2026-11-20-publicbest-glm-likelihood-addon.md`、`2026-11-18-qwen3-14b-own-adapter.md`、`2026-11-20-native-qwen3-embedding-8b-own.md`、`2026-11-21-alex704-permissive-fork.md`、`2026-11-10-jaime-oliver-deberta-0742-notebook-review.md`、`2026-11-02-competition-intelligence.md`
- 公式情報: `experiments/2026-11-20-official-competition-status.md`
- Kaggle CLIは `/mnt/HDD10TB-2/aburatani/kaggle/.venv/bin/kaggle`（認証は `set -a; . /mnt/HDD10TB-2/aburatani/kaggle/.env; set +a`）。公開情報の読み取りだけに使う。

## 出力

- 保存先: `.research/secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-findings.md`（新規）。
- 構成:
  1. 要約（5行以内）: 首位との差の主因と、strict系で最も見込みのある道。
  2. 問い1〜5への回答。根拠には出典URL・版・「作者記載／提出記録確認済み」の区別を付ける。
  3. **提案（5件以内）**: それぞれ「系統（strict/permissive）」「期待改善幅（根拠つき、不確かなら幅で）」「GPU時間」「リスク」「必要なspecの要点」「前提条件（どのjob完了待ちか）」。優先順に並べる。
  4. やらない方がよいこと（理由つき）。
- コミットは出力ファイルだけを対象に、件名 `調査(kaggle): 性能改善方針の調査結果` で行ってよい（pushしない）。
- 調査担当は、終わったらユーザーへ日本語で要約を報告する。提案の採否・spec化はユーザーとKaggle担当が決める。
