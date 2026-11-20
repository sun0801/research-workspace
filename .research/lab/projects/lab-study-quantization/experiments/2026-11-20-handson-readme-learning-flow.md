---
date: 2026-11-20
project: lab-study-quantization
type: documentation
source: ユーザー依頼（過去の勉強会教材との比較を踏まえたREADME改善方針を承認）
---

# ハンズオンREADMEを参加者の読む順序に再構成

## 変更内容

対象: `/mnt/HDD10TB-2/aburatani/quantization_handson/README.md`。

- 題名を「CNN・Transformerで学ぶ量子化ハンズオン」に変更。冒頭でCIFAR-10の画像分類、ResNet18（CNN）・DeiT-Tiny（Transformer）、演習の目的を紹介。
- データセット・モデルの公式資料へのリンクと、同じ評価画像でFP32／fake-quantを比較するMermaid図を追加。
- clone→環境作成→最初の演習という順序に整理。演習①〜③をCPUで順に試せるコマンドと、GPUを使う場合の切り替え方法を記載。
- 各演習に「変えるもの」「見る出力」「考える点」を追加。②はビット数・粒度、③は活性のビット数・較正方法を一度に混同せず比較する案内。
- ④のCPU INT8評価と、未学習ViT-Base＋乱数入力によるGPU NF4メモリ実演の位置付けを明記。
- 配布済みの全比較表・QAT・層感度の結果へのリンクと、自分のモデルへ考え方を移すときの確認点を追加。
- コード読解ガイドを維持。元の仕様、評価条件、処理フロー、出力指標、QAT、補助描画の既知の制限、再学習手順、確認済み環境、④のAPI経路選定理由は後半の折りたたみ4項目へ配置。
- QAT結果は配布済みの `results/qat_resnet18.json`・`results/qat_deit_tiny.json` を案内。`qat.py` の既定出力先 `results/qat_table.json` との違いも説明。

READMEの文書編集のみ。実装・実験設計・データ・重み・スライドは変更していない。外部リポジトリへの差分適用はREADMEのみに限定。

## 確認

- 外部教材リポジトリは作業前の `git status --short` が出力なし。作業後は `README.md` のみ変更。
- ローカルリンク26件の存在、目次アンカー5件を確認。
- bashコードブロック内のPythonコマンド14件について、スクリプト名・オプション・選択肢をソースのargparse定義と照合（静的確認）。
- コードフェンスと折りたたみ4ブロックの対応を確認。
- `git diff --check` が成功。
- 新規の公式リンク3件（CIFAR-10、torchvision ResNet18、timm DeiT-Tiny）をWebで開き、リンク先と内容を確認。
- 以前の技術説明を保持したことを読み返して確認。演習の計算処理は変更せず、今回は学習・評価・ベンチマークを再実行していない。記載の所要時間は既存READMEの測定目安を継承し、新規実測として扱わない。
- Mermaid図はソースを確認。GitHubでの実表示は未確認。

## 状態

ローカルREADMEへ反映済み。コミット・pushは実施していない。
勉強会プロジェクトはユーザー指定によりMTG資料・エントリの自動作成対象外。

## 関連

- [比較・改善方針メモ](../../../../secretary/notes/brainstorm/2026-11-20-quantization-readme-learning-flow.md)
- [教材README](/mnt/HDD10TB-2/aburatani/quantization_handson/README.md)
- [前回のコード説明追加](2026-11-20-handson-code-documentation.md)
