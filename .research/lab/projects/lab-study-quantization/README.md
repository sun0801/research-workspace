---
project: lab-study-quantization
status: completed
summary: 11/20の研究室勉強会「量子化」（90分・演習付き）を実施して完了。演習コードと基準checkpointはGitHubで共有済み。
created: 2026-11-13
last_updated: 2026-11-24
---

# 研究室勉強会「量子化」

## 概要

研究室メンバー向けに、量子化の勉強会（90分）を行う。聞き手は全員コンピュータビジョンを専門とするが、タスク（生成、動画認識など）はばらばら。LLMに限らず、CNN・ViT・生成モデルにも通じる一般論として話す。

- 日時: 2026-11-20（締切）
- 形式: 講義の区切りごとに、手元で動かす短い演習を挟む。待ち時間が出ない構成にする。
- 成果物:
  - スライド（研究室テンプレート）。3パターン作って比較し、1つを選ぶか統合する。
  - ハンズオン用リポジトリ（`/mnt/HDD10TB-2/aburatani/quantization_handson`、新規）。研究室の `simple_cnn_training` の書き方に合わせる。
- 成果物の置き場: [papers/2026-11-20-study-session/](papers/2026-11-20-study-session/)

## 現在の状況

- ハンズオンREADMEを参加者向けに再構成。モデル・データ・比較図→環境構築→演習ごとの変更条件と観察点→コード読解→仕様・再現手順の順へ整理。ローカルリンク・コマンド引数・差分書式を確認（[作業記録](experiments/2026-11-20-handson-readme-learning-flow.md)）。ローカル反映済み、コミット・pushなし。
- spec承認済み（[spec](specs/2026-11-13-quantization-study-session-spec.md)）。tmux `quant-study`（アプリでは「量子化勉強会」）で作成中。
- ハンズオンのPython 15ファイルにコメント、READMEにコード読解ガイドを追加（[作業記録](experiments/2026-11-20-handson-code-documentation.md)）。AST不変・演習①の出力一致を確認。補助描画 `plot_act_dist.py` のCNN集計軸に既存の制限があることを説明に明記（計算処理は未変更）。
- ハンズオンの配布先は[GitHubのPrivateリポジトリ](https://github.com/tamaki-lab/2026_11_aburatani_quantization_handson)。基準checkpoint2個も同梱し、再学習なしで演習できる手順をREADMEに記載。commit `a0ae20b`をpush済み（[配布記録](experiments/2026-11-20-checkpoint-git-distribution.md)）。
- 完了: 既存資料の調査と採用判断、原典PDF15本の取得と引用箇所の抽出、ハンズオン（`/mnt/HDD10TB-2/aburatani/quantization_handson`、GitHubへpush済み）、先行検証・全比較表・QATの事前計算（[結果ログ](experiments/2026-11-13-quantization-handson-results.md)）。新しいvenvでREADMEの手順だけから再現でき、演習①〜④は時間の目安内。
- スライド3案（各本編45枚）を作成し，別エージェントで検査①〜⑤→修正→再検査まで完了（[検査記録](papers/2026-11-20-study-session/2026-11-14-quantization-study-verification.md)，[比較メモ](papers/2026-11-20-study-session/2026-11-14-quantization-study-comparison.md)）。
- 次: 本番環境でのPowerPoint表示確認と通し練習（A案ベースの本番版と演習のGitHub配布は準備済み）。
- 本編に影響する発見: 今回の DeiT-Tiny には LLM型の極端な外れ値チャネルがなく（チャネルごとの最大/中央値は最大4.3）、A4での崩れを外れ値だけでは説明できない。SmoothQuant の動機は「原典（LLM）の主張」とし、③のViTの観測とは分けて語る。演習④では、同じINT8でも ResNet18 は速くなり（約0.7倍）、DeiT-Tiny は weight-only で少し遅く dynamic は約16倍遅い（実行時間の約88%が `aten::_int_mm`）。

## マイルストーン

- [x] 構成・演習・検査方針を決める（2026-11-13）
- [x] specを承認する（2026-11-13）
- [x] 既存の公開資料の調査と採用判断（2026-11-13）
- [x] 原典PDF15本の取得と引用箇所の抽出（2026-11-13、[出典メモ](papers/2026-11-20-study-session/2026-11-13-quantization-study-citations.md)）
- [x] ハンズオン用リポジトリを作り、全演習が時間内に動くことを確認する（2026-11-13、[結果ログ](experiments/2026-11-13-quantization-handson-results.md)）
- [x] スライド3案を作り、検査（事実照合・演習との整合・見た目・時間配分・聞き手目線）を通す
- [x] 3案から1つを選ぶか統合する（目安: 2026-11-18）（11/24にユーザー確認）
- [x] 通しで確認する（目安: 2026-11-19）（11/24にユーザー確認）
- [x] 勉強会を行う（2026-11-20）（11/24にユーザー確認）

## 更新履歴

| 日付 | 内容 |
|---|---|
| 2026-11-24 | 勉強会（11/20）の実施をユーザーが確認。残りのマイルストーン3件を完了にし、statusをcompletedにした。 |
| 2026-11-20 | 過去の勉強会教材との比較を踏まえ、ユーザー承認のもとハンズオンREADMEを参加者の学習順に再構成。モデル紹介・Mermaid比較図・演習の観察点・公式資料リンクを追加し、仕様と再現手順は折りたたみへ配置。コード変更なし、リンクと引数を静的確認。コミット・pushなし（[作業記録](experiments/2026-11-20-handson-readme-learning-flow.md)）。 |
| 2026-11-13 | プロジェクト作成。brainstorm（[2026-11-13-quantization-study-session.md](../../../secretary/notes/brainstorm/2026-11-13-quantization-study-session.md)）とspec案を追加。 |
| 2026-11-13 | specのレビューを受けて改訂（量子化の範囲・時間の測り方・評価条件・後半の絞り込み・調整権限・GPUの割り当て）。承認待ち。 |
| 2026-11-13 | specに既存の公開資料の調査を追加し、GPUの使い方を緩めた。MTG資料の記録対象外にした（AGENTS.mdに追記、作成済みのエントリ1件を削除）。コミットのスコープ名を `quant` にした。 |
| 2026-11-13 | 改訂specを[再レビュー](experiments/2026-11-13-quantization-spec-rereview.md)。前回の主要な懸念はほぼ解消。fake-quantの性能説明・出典と停止条件・端数group・基準checkpoint作成順に修正案を記録。spec本文は未変更、承認待ち。 |
| 2026-11-13 | 再レビューの4点をspecに反映。承認待ち。 |
| 2026-11-13 | specを承認。tmux `quant-study` で作成を開始。 |
| 2026-11-13 | 既存資料の調査（約15分、[調査メモ](papers/2026-11-20-study-session/2026-11-13-quantization-study-existing-materials.md)）。採用判断: 演習①〜③は自作を維持（確認できた資料にfake-quantの対象・粒度・較正3種・固定seedを満たすものがない。MIT Labの中身は未確認）。既存資料は構成の参考・出典付き引用・「さらに学ぶ資料」として使う。演習の下敷きにできるライセンス明記の資料はPozdnyakov（MIT license）のみで、演習④の周辺の参考にとどめる。原典PDF15本を `references/papers/` に取得。ハンズオン用リポジトリの環境（Python 3.12 / torch 2.15 / torchao 0.18 / timm 1.0.31 / bitsandbytes 0.50.2）を作成。 |
| 2026-11-13 | 原典PDF15本の引用箇所を[出典メモ](papers/2026-11-20-study-session/2026-11-13-quantization-study-citations.md)にまとめた（percentileの出典はFP8論文のみ、STE原典は量子化のroundの話ではない、8本の取得元IDは要確認）。ハンズオン完成: 演習①〜④、事前計算（全比較表・QAT・層感度）。QAT（W4A8）は同じ更新回数のfine-tune→PTQより3 seedすべてで高い（ResNet18 93.1 vs 91.2、DeiT-Tiny 93.7 vs 91.8）。 |
| 2026-11-14 | スライド3案（A積み上げ/B問題駆動/C実験先行）を作成。検査①〜⑤→修正→再検査。引用ノートの誤り（JacobはSTEを述べない）と結果ログのBN folding数値（再現せず，再測定）を訂正。結果ログに§7（演習①出力，CPU/GPU差）を追記。比較メモの推奨はB＋Cの演習先行。 |
| 2026-11-14 | 最終ラウンド検査（別エージェント）で必須5件を直し，再確認で未解決の必須0件。比較メモを最終版の枚番号で書き直し。未決: 3案の選択，演習の配布方法，発表者名・所属の書式，ファイル名の日付（2026-11-17 のまま）。未確認: PowerPoint実表示，通し練習，nf4再実行。 |
| 2026-11-16 | 3案の数式をPowerPointの数式オブジェクト（OMML，Fallback画像つき）に置換（A 4枚・B 6枚・C 4枚）。A S9・B S9・C S12 は主役の2式を大きく2行に。別エージェントで見た目③・数値②を検査→修正→再確認（未解決の必須0）。PowerPoint実機での確認枚は[検査記録](papers/2026-11-20-study-session/2026-11-14-quantization-study-verification.md)末尾。 |
| 2026-11-20 | 発表者がA案に決定。発表者の19件の要望を全件反映した本番版 `2026-11-20-quantization-study-final.pptx`（本編50枚＋補足11，作者メモ，PDF）を作成。実践編のツール名は公式ドキュメントで確認したものだけ。ハンズオン演習④の `torch.ao` 警告を抑制。別のエージェントで検査①③④→修正→再検査→最終確認（未解決の必須0）。PowerPoint実機で確認すべき枚は[検査記録](papers/2026-11-20-study-session/2026-11-14-quantization-study-verification.md)末尾。コミットなし。 |
| 2026-11-20 | 本番版 `final` に参考文献のリンク76件（一意URL 30件）を直接埋め込み（引用ノートと公式ドキュメントで確認済みのURLのみ。未確認の文献はリンクなし）。別のエージェントで検査（URL実在・文字不変・見た目）→必須2件（出典欄の短縮で消えた出所）を修正→再確認（未解決の必須0）。 |
| 2026-11-20 | 本番版のノート（読み上げ台本）61枚を全面書き直し（動作指示は【】，式は読まない，4種の区別を声に出す）。別のエージェントで事実照合・時間・台本の質を検査→修正→再検査→最終確認（未解決の必須0）。本編の読み上げは約52分（字数見積もり）。スライド本体は不変。 |
| 2026-11-20 | ユーザー依頼でハンズオンのコード内コメント・READMEの読解ガイドを追加。Python 15ファイルのAST不変、演習①の出力と演習②〜④のヘルプの変更前後一致を確認。補助活性図のCNN集計軸の制限を記録（[作業記録](experiments/2026-11-20-handson-code-documentation.md)）。計算処理・スライドは未変更。コミットなし。 |
| 2026-11-20 | ユーザー依頼で基準checkpoint2個をGitHubのPrivateリポジトリへ同梱配布。READMEを再学習不要の手順へ更新し、関連5ファイルをcommit `a0ae20b`としてmainへpush。Gitから展開した内容で両モデルの読み込み・CPU推論を確認（[配布記録](experiments/2026-11-20-checkpoint-git-distribution.md)）。 |
| 2026-11-20 | 本番版に実践編の追加6枚（S49〜S54: 流れ図・どこを量子化するか・方式選び・torchao・Lightning・Hugging Face）を追加（本編56枚＋補足11枚）。コードは未実行・公式ドキュメント準拠と明記し，ハンズオンの実測から切り離して汎用の書き方に。別のエージェントで検査①③→修正→再検査（未解決の必須0）。未解決: S47 副題とのずれ（ユーザー判断）。追加ノートで約12分増。 |
| 2026-11-20 | 本番版の「白書」の呼び方を廃止（スライド本文・出典欄・ノート・作者メモ）。Krishnamoorthi の解説論文（2018）／Nagel らの解説論文（2021），出典欄は [Krishnamoorthi, arXiv2018]／[Nagel+, arXiv2021]。S4 のノートに「新しい手法ではなく，量子化の基礎と実践をまとめた解説論文」。pptx・PDF に残りなし（grep 0），OVERFLOW 0。 |
