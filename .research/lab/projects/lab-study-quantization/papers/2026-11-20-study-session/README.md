# 研究室勉強会「量子化」（2026-11-20）

- 締切: 2026-11-20（勉強会当日）
- 時間: 90分（講義の区切りごとに演習を挟む）
- 計画: [../../specs/2026-11-13-quantization-study-session-spec.md](../../specs/2026-11-13-quantization-study-session-spec.md)

## 中身

| ファイル | 内容 |
|---|---|
| **[2026-11-20-quantization-study-final.pptx](2026-11-20-quantization-study-final.pptx)**（[PDF](2026-11-20-quantization-study-final.pdf)，[作者メモ](2026-11-20-quantization-study-final-notes.md)，[発表者の要望メモ](2026-11-20-presenter-review-notes.md)） | **本番版**（A案ベース＋発表者の19件を反映。本編50枚＋補足11。ビルド: `tools/build_final.py`，指示: `tools/BRIEF_FINAL.md`，ツール確認: `tools/practice_tools_verified.md`） |
| [2026-11-17-quantization-study-a.pptx](2026-11-17-quantization-study-a.pptx)（[PDF](2026-11-17-quantization-study-a.pdf)，[作者メモ](2026-11-17-quantization-study-a-notes.md)） | A 積み上げ型（本編45枚＋補足8） |
| [2026-11-17-quantization-study-b.pptx](2026-11-17-quantization-study-b.pptx)（[PDF](2026-11-17-quantization-study-b.pdf)，[作者メモ](2026-11-17-quantization-study-b-notes.md)） | B 問題駆動型（本編45枚＋付録9） |
| [2026-11-17-quantization-study-c.pptx](2026-11-17-quantization-study-c.pptx)（[PDF](2026-11-17-quantization-study-c.pdf)，[作者メモ](2026-11-17-quantization-study-c-notes.md)） | C 実験先行型（本編45枚＋補足10） |
| [2026-11-14-quantization-study-comparison.md](2026-11-14-quantization-study-comparison.md) | 3案の比較メモと推奨 |
| [2026-11-14-quantization-study-verification.md](2026-11-14-quantization-study-verification.md) | 検査記録（原本は `verification-raw/`） |
| [2026-11-13-quantization-study-citations.md](2026-11-13-quantization-study-citations.md) / [existing-materials](2026-11-13-quantization-study-existing-materials.md) | 出典メモ／既存資料の調査 |
| [2026-11-16-presenter-prereading.md](2026-11-16-presenter-prereading.md) | 発表者の予習用: 日本語の解説記事とA案の対応 |
| [2026-11-20-presenter-review-notes.md](2026-11-20-presenter-review-notes.md) | A案で発表者がつまずいた所（修正候補） |
| `tools/` | スライド作成ライブラリ（slidekit.py），描画・はみ出し検査，各案のビルドスクリプト，作者・検査者向けの指示書 |

## 本番版PPTXの再生成（2026-11-20追記）

既存のスライド生成用Python環境を使い、このフォルダで実行する。外部の `quantization_handson/results` と、各ツール内で指定されたパスのファイルが必要。

```sh
A_DATA=figures/final/a_data.json python tools/make_figs_final.py
python tools/build_final.py
python tools/apply_notes_final.py
```

`A_DATA` には同梱のJSONを指定する（未指定時は `/tmp/a_data.json` を参照する）。最後に `apply_notes_final.py` を実行して、61枚分の読み上げ台本を適用する。PPTXは既存の `.gitignore` に従ってローカルに保持し、PDF・生成コード・図・台本をGitで管理する。
