# ViEW 用の動画スライドの修正分（2026-12-02）

ViEW では MIRU の発表資料（[../../../2026-miru/発表資料.pptx](../../../2026-miru/)、ローカルのみ）の比較動画を使う。直した部分だけを、研究室テンプレートで2枚に作り直した（ユーザーの依頼）。手法2の動画は作らない（12/2 ユーザー判断：手法2の効果は全体で小さく、動画で見せても差が見えにくい）。

- 出力: [../../2026-12-02-video-slides-update.pptx](../../2026-12-02-video-slides-update.pptx)（約280MB、動画は埋め込み、Git 管理外）、[../../2026-12-02-video-slides-update.pdf](../../2026-12-02-video-slides-update.pdf)（動画の部分は表紙の静止画）、確認用の画像 `render/p-{1,2}.png`
- 生成: `make_video_slides.py`。研究室テンプレートと部品は研究室輪講の tools（`lab-rinko/papers/2026-11-26-rinko-final/tools/` の `template.pptx`・`slidekit.py`・`render.sh`）を使う。python-pptx 1.0.2・opencv は scratchpad の venv で実行。PDF は LibreOffice（`render.sh`）で書き出し、動画が埋め込まれて約300MBになるので Ghostscript で書き直して動画を外した（約0.3MB）。

| # | スライド | 中身 |
|---|---|---|
| 1 | 定性結果：dancetrack0010 | MIRU 資料の2枚目の作り直し。上の左が SAM2、右が SAMURAI、下が手法1（Ours）。動画は SAM2 `visualization/sam2/tiny/dancetrack0010.mp4`（MIRU 資料の SAM2 と md5 一致）、SAMURAI `visualization/samurai/tiny/dancetrack0010.mp4`（md5 `b0b1465b5e…`。MIRU 資料では手法1と同じ動画が入っていた）、手法1 は MIRU 資料に埋め込まれた動画をそのまま取り出した（`visualization/` 側は 9/17 に上書き済み）。再生の設定（スライドが始まると3本とも再生、クリックで一時停止）は MIRU 資料の2枚目の `p:timing` を写した。表紙は各動画の先頭フレーム |
| 2 | 手法2（SAM2の内側）の結果 | DanceTrack val 25系列、tiny を固定した同じ設定での SAM2（Mamba なし）・手法2（位置合わせなし）・手法2（位置合わせあり）。値は `results/m2_tiny_20261126/trackeval25/tiny_{T0,TAb,TBS}/pedestrian_summary.txt` で確認（[手書きの下書き](../../2026-12-01-method2-poster-handwriting.md)の「同じ設定の比較」と同じ）。位置合わせありの行を太字 |

- テンプレートに残っていた元の資料のセクション情報（消したスライドを指す）は外した。
- PowerPoint での表示・再生はこちらでは確認していない（LibreOffice での書き出しと画像では崩れなし）。
- MIRU 資料のセクション名から分かる元の構成: 0010＝全部うまくいっているシーケンス、0025・0073＝Ours が比較的高いシーケンス、0034＝動き予測を入れることで改悪しているシーケンス。

## 更新履歴

- 2026-12-02: 作成（MIRU 資料のデザインのまま2枚）。
- 2026-12-02: 研究室テンプレートで作り直した（ユーザーの依頼）。手法名の表記を「手法1（Ours）」にし、条件の説明を1枚目の下と2枚目の表の下に入れた。
