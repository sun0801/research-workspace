---
date: 2026-12-02
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md
---

## ViEW の発表物の準備（手法2の追加）

11/27 MTG の「ViEW の動画に手法2を追加する」「手法2の結果をポスターに書き込む」への対応．

- 動画：手法2の動画は作らず，MIRU の比較動画（SAM2・SAMURAI・手法1，4系列）を使う（ユーザー判断）
    - 理由：同じ設定の比較で，手法2の効果は全体では小さく（当時の値で，位置合わせなし HOTA −0.25，位置合わせあり +1.65．後処理を戻して閾値 0 で回し直すと −0.38，+1.50），系列ごとのばらつきも大きいので，動画で見せても差が見えにくい
    - MIRU 資料の dancetrack0010 のスライドで，SAMURAI の位置に手法1と同じ動画が入っていたのを直した
    - 代わりに，手法2の結果の表（tiny の SAM2・手法2の位置合わせなし・あり）のスライドを1枚足した
- ポスター：表の「手法2」の行に，位置合わせありの値（HOTA 55.16）を手で書き込む．上の行の SAM2（51.27）とは推論の設定が違うので，同じ設定の SAM2（53.51）との差は口頭で補う
    - 注（12/10）：55.16・53.51 は，SAM2 の穴埋めの後処理が抜けていた期間の run（閾値 −1）の値．後処理を戻して閾値 0 で回し直した値は 55.40・53.90（[位置合わせのエントリ](2026-12-02-view-blockshift-tiny.md)）．発表はすでに終わっているので，ポスター・発表の値は直さない
- 発表原稿：手法2の結果を話す節（約35秒）と想定質問を足した
- **→ 相談：「動画に手法2を追加する」を，結果の表のスライドで代えたが問題ないか**
- 詳細: [動画スライドの修正分](../../papers/2026-view-poster/figures/2026-12-02-video-slides/manifest.md)，[手書きの下書き](../../papers/2026-view-poster/2026-12-01-method2-poster-handwriting.md)，[発表原稿](../../papers/2026-view-poster/2026-11-27-presentation-script.md)
