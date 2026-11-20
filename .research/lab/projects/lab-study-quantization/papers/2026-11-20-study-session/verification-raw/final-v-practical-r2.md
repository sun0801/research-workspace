---
date: 2026-11-20
type: verification
scope: 実践編 S49〜S54 再検査（検査①③の直しの確認）
---

# 再検査 r2: 実践編 S49〜S54

結論: 必須修正 0 件。前回の必須（S53）と推奨はすべて直っている。新規は推奨 3 件、好み 4 件。

## 1. 前回指摘ごとの結果

| # | 前回指摘 | 結果 | 確認内容 |
|---|---|---|---|
| ① 必須 | S53 configure_model 前提 | 直った | After に `class MyModel(LightningModule): def configure_model(self): ... self.model = ...` を追加。副題「モデルは configure_model の中で作る」、注記、ノート「Trainerにpluginを渡すだけでは、量子化されません」あり。「渡すだけで量子化される」と読める箇所は無い |
| ① 推奨 | S54 import | 直った | Before・After とも `import torch` と `AutoModelForImageTextToText` あり。After は `BitsAndBytesConfig` も import |
| ① 推奨 | S50 ノート CUDA・named_modules | 直った | ノートに「ProfilerActivityにCUDAも入れて、並べ替えのキーもCUDAの時間」。出典欄に「named_modules は PyTorch 標準 API」。コード内コメントにも「GPU は CUDA も」 |
| ① 推奨 | S51 PTQ/QAT/QLoRA 定義 | 直った | ノートに PTQ・QAT の定義、QLoRA は別枠組みで「QATとの違いは私の整理」。スライドの表にも QLoRA の行あり。定義文はノートのみ（スライド上は無い）が許容範囲 |
| ① 推奨 | S53 ノート順 | 直った | 【左下を指す】の直後に bf16-mixed の説明が来る |
| ① 推奨 | S52 旧API言い方 | 直った | 「関数など、Callableを渡す古い形は、今は推奨されていません」 |
| ③ 推奨 | コード 16pt | 直った | python-pptx で S50（2枠）・S52〜S54 の全コード枠が 16pt |
| ③ 推奨 | After ハイライトが変更行のみ | ほぼ直った | S52 は only_mlp 定義と quantize_ のみ、S54 は import 行・cfg・quantization_config・print のみ、S53 は plugin・Trainer・configure_model。新規指摘 N3 参照 |
| ③ 推奨 | S49 矢印 | 直った | 原寸で赤い縦線が灰色文字に重ならない（線の上端は文字の下） |
| ③ 推奨 | 語中改行 | 一部直っていない | S50 出典欄は直った。S52 出典欄に「公式ド／キュメント準拠」の語中改行が残る（新規 N2） |
| ③ 推奨 | S54 の詰まり | 直った | 本文は 2 行、本文と出典欄の間に余白あり |
| ③ 推奨 | 流れ図の小文字（S52〜S54） | 直った | 流れ図を削除。S50 の図は列を 4 つにして文字は約 14pt |
| ③ 推奨 | S51 表の折り返し | 直った | 「メモリ削減」は 1 行 |

## 2. 新規指摘

| # | スライド | 指摘 | 根拠 | 重大度 | 修正案 |
|---|---|---|---|---|---|
| N1 | S47（既存） | 副題が「自分のコードで量子化するときの入口．コード例は載せない」のまま。直後の S52〜S54 にコード例がある | 画像。S47 は変更不可の既存枚（許可された変更は S40 と S48 ノートのみ） | 推奨 | ユーザーに判断を仰ぐ。S47 の副題を直す許可を出すか、発表時に「ここでは載せていないが、次の 6 枚で出す」と口頭で補う。変更は S47 だけ |
| N2 | S52 | 出典欄の「公式ド／キュメント準拠」で語中改行。Weight-／only（本文）も語の途中で改行 | 画像 S52。check_overflow は 0（はみ出しではない） | 推奨 | 出典欄の文を短くするか、「コードは書き方の例で、」の前に改行。本文は「Weight-only」を語として保つ言い回しにする |
| N3 | S50 | 「変更行のハイライト」が Before / After の対比ではない枠にも付いている。`for n, m in model.named_modules():` と `with profile(...)` の行が黄色で、何が変更かの意味にならない | 画像 S50 | 好み | S50 のコードはハイライトを外すか、「見る所」の意味で付けていると口頭で補う |
| N4 | S50 | 表の「処理時間」列（想定セル）の文字が罫線にほぼ接している。表文字は約 14pt | 画像 S50 | 好み | 現状で判読は可能。余裕があれば文言を短縮 |
| N5 | S53 | ノートの順序: 「置き換わるのはLinear層です」の説明のあとに【configure_modelの行を指す】が来る。指す動作が説明の後ろ | S53 ノート | 好み | 【configure_modelの行を指す】を「Trainerにpluginを渡すだけでは、量子化されません」の前に移す |
| N6 | S54 | Before の `import torch` が Before コードでは使われていない。ノートで「二重量子化も指定できます」と言うがコードには無い | S54 コード・ノート | 好み | Before から `import torch` を削る（After と対比にならないが誤りではない）。ノートは「コードには書いていませんが」と添える |
| N7 | S50 | `sort_by` のキーは公式レシピでは `device + "_time_total"` で組み立てており、`cuda_time_total` という文字列そのものは載っていない。ノートの「CUDAの時間」は合う。新しい PyTorch で名称が変わる可能性は未確認 | レシピ原文を取得して確認 | 好み | 変更不要。聞かれたら「レシピは device 名からキーを作る」と答える |

## 3. 公式ドキュメントでの再確認（今日取得）

- Lightning precision ガイド: `from lightning.pytorch.plugins import BitsandbytesPrecision`、`precision = BitsandbytesPrecision(mode="nf4-dq")`、`BitsandbytesPrecision(mode="int8-training", dtype=torch.float16, ignore_modules={"lm_head"})`、`trainer = Trainer(plugins=precision)`、`class MyModel(LightningModule): def configure_model(self): # instantiate your model in this hook / self.model = MyModel()`、Note "Only supports CUDA devices and the Linux operating system" を確認。S53 の After（plugin → Trainer → configure_model の順、`ignore_modules={"lm_head"}`）は公式の例と合う。import を載せない理由「Trainer・LightningModule の import は公式例も省略」は取得本文と一致（ガイドは BitsandbytesPrecision の import のみ）。mode="nf4" は前回検査で mode 6 種に含まれると確認済み。
- PyTorch Profiler レシピ: `from torch.profiler import profile, ProfilerActivity, record_function`、`activities += [ProfilerActivity.CUDA]`、`sort_by=device+"_time_total"` を確認。S50 の import と、CUDA を入れる説明は合う。
- S54 の import（`AutoModelForImageTextToText`、`BitsAndBytesConfig`、`import torch`）: 前回確認済みの v5 移行ガイドと bitsandbytes ガイドの形と一致。今回は再取得していない。
- 構文: 8 コード（S50 の 2 枠、S52 の Before / After、S53 の Before / After、S54 の Before / After）を `ast.parse` で確認、すべて OK（実行はしていない）。

## 4. 見た目

- 原寸（1333x750、tools/render.sh）で S46〜S56 を 1 枚ずつ目視。はみ出し・重なりなし。`check_overflow.py` は OVERFLOW 0、67 枚。
- 「公式ドキュメント準拠・未実行」: S50（2 枠の見出し）、S52〜S54（After 見出し、赤字）と出典欄の全てに表示。
- After の強調: S52・S53・S54 は変更行のみ黄色（S53 の `class MyModel(...)` 行は帯なし、def 行は帯あり。許容）。
- S50 の図: 表文字は約 14pt、「架空」「想定」バッジは読める。許容と判断（図は補助で、コード枠が 16pt）。
- S46・S47・S48・S55・S56 に崩れなし。ページ番号は章扉（S1、2、9、19、27、35、44、57）を除き全枚で枚番号と一致。
- 同梱 PDF: 67 枚、`pdftotext` の全文一致、50dpi 全ページ画像一致（バイトは再描画時刻で異なる）。

## 5. 混入・既存スライド

- ハンズオン実測値（0.69 倍、90.7%、94.1%、4.26、ResNet18、DeiT-Tiny、「本環境の実測」）は S49〜S54 の本文・ノートに無し。演習への言及は S50・S51 の「演習②・④で見たように」だけで数値なし。
- 変更前 pptx（61 枚）との全枚比較（テキスト・表・図形位置・画像ハッシュ・ノート）: 差分は S40 出典欄（S61→S67）、S48 ノート末尾の 1 文、ページ番号のみ。

## 6. ノート品質・時間

- S49〜S54 のノート合計 3,932 字、325 字/分で約 12.1 分（S48 追記を含めても約 12.2 分）。90 分枠からのはみ出しは要調整（ユーザー了承済みの方針）。
- 話し言葉（です・ます）。動作指示は【】。コードのある S50・S52・S53・S54 に「私は実行していません」あり。S49・S51（コード無し）は不要。
- 「（公式）」「想定」「架空」「私の整理」の区別がノートでも保たれている。

## 確認していない範囲

- 実機 PowerPoint での表示（LibreOffice のみ、DejaVu Sans Mono の代替の可能性）。
- 投影環境での読みやすさ。
- S54 の v5 移行ガイド・bitsandbytes ガイドの再取得（前回検査の確認に依拠）。
- 6 コードの実行（方針により実行していない）。
