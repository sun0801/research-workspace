# 輪講 最終回（8.4.5〜8.6, p320〜329, 2026-11-26）

| ファイル | 内容 |
|---|---|
| **[2026-11-26-rinko-8.4.5-8.6.pptx](2026-11-26-rinko-8.4.5-8.6.pptx)**（[PDF](2026-11-26-rinko-8.4.5-8.6.pdf)） | 初版（33枚）。PPTXのノート欄に台本。PPTXとPDFは教科書の切り抜き図を含むためローカルに保管 |
| [2026-11-24-rinko-outline.md](2026-11-24-rinko-outline.md) | 構成案 |
| [2026-11-24-rinko-fact-check.md](2026-11-24-rinko-fact-check.md) | 補足の事実確認の記録 |
| `tools/` | `build.py`（全スライドの中身）、`rinkokit.py`（箱・矢印・吹き出し・リンク）、`slidekit.py`・`template.pptx`（量子化勉強会から流用）、`render.sh`、`check_overflow.py` |
| `figures/book/` | 教科書の写真から切り抜いた図（著作物のため Git 管理外）。ゆがみ補正済み（下記） |
| `figures/made/loc_*.png` | 図8.21(a) に赤枠を重ねた位置図（Git 管理外）。`tools/make_loc_figs.py` で生成 |

## 再生成

ローカルの `tools/template.pptx` と `figures/book/` の図を用意し、python-pptx・Pillow・matplotlib の入った Python で、このフォルダから実行する。

```sh
python tools/make_loc_figs.py
python tools/build.py
bash tools/render.sh 2026-11-26-rinko-8.4.5-8.6.pptx /tmp/render   # PDF と画像
python tools/check_overflow.py 2026-11-26-rinko-8.4.5-8.6.pptx /tmp/render/2026-11-26-rinko-8.4.5-8.6.pdf
```

本文の ⟪…⟫ は赤の太字、`[著者+, 会議年]` は `build.py` の `CITES` の URL へのリンクになる。

## 教科書の図の作り方（2026-11-24 追記）

写真のままだと傾き・ページの反り・裏写りがあるので、次の2段階で補正している。

1. [page-dewarp](https://github.com/lmmx/page-dewarp)（`pip install page-dewarp`）で、ページの文字の行を手がかりに反りと傾きを平らにする。入力は写真を正立させてページ部分だけ切り出した PNG（`references/book/` の写真から作る）。
   `page-dewarp -nb 1 -z 1.0 -x 8 -y 8 p321.png p322.png p324.png p326.png p328.png`
2. `python tools/make_book_figs.py <page-dewarp の出力フォルダ> figures/book` で、図を切り出し、照明のむらを消して背景を白く（裏写りも消える）、線を濃くする。切り出し範囲は `CROPS`（ページに対する %）。

## 書体と箇条書き（2026-11-24 追記）

- 書体は指定せず、テンプレートのテーマから継承する（英数字は Arial、日本語は Noto Sans JP、タイトルはそれぞれの太字）。数式だけ Cambria Math。
- 箇条書きは `build.py` の `bl()` が、テンプレートの本文プレースホルダー（■ / • の記号・字下げ・色・28pt/24pt）にそのまま流し込む。文字の大きさは全スライドでマスターどおり（■ 28pt、• 24pt）。収まらない分は文を短くし、詳しい説明はノートに回した。表・吹き出し・図中の文字は 15〜18pt。
- このPCの LibreOffice には Arial がないため、PDF では見た目の近い Liberation Sans で表示される。PowerPoint で開けば Arial になる。

## 文中の数式（2026-11-25 追記）

- 本文・吹き出し・図の中の変数（$\mathbf{W}_d \in \mathbb{R}^{r\times d}$ など）は、`$…$` で書くと PowerPoint の数式オブジェクト（文中に埋め込む形）になる（`rinkokit.add_math`）。6章のスライドと同じく、変数も数式で表示する。
- LibreOffice は文中の数式を表示できないため、このフォルダの PDF では代わりの文字（斜体の `W_d ∈ R^(r×d)` など）が出る。配布用の PDF は PowerPoint から書き出す。

## 形式レビューを受けた調整（2026-11-25）

研究室の見本（発表者の6章、石川・大倉・緒方・小林の資料）との比較で次を合わせた。補足の内容は減らしていない。

- 出典：左下の出典行をやめ、手法名が最初に出る箇所に `[著者+, 会議年]` のリンクを付ける（6章・大倉・石川の形）。`new(src=…)` は控えとしてコードに残すだけで描画しない。
- 赤字：1枚あたり1〜2か所の結論の語だけにした（以前は33枚中30枚・136か所）。
- 文字の大きさ：吹き出しは 18pt 以上（`rinkokit.callout`）、表は 17pt 以上（`rinkokit.table`）。
- 表の見出し行の色はそのまま（ユーザー判断）。
