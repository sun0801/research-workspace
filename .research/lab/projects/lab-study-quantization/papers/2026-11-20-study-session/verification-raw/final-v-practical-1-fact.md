---
date: 2026-11-20
type: verification
scope: 実践編 S49〜S54 検査① 事実・API・出典
---

# 検査①（事実・API・出典）: 実践編 S49〜S54

結論: 必須修正 1 件（S53）。推奨 5 件、好み 3 件。ハンズオン実測値の混入、「本環境の実測」タグ、旧 API・削除済み引数の使用はなし。

## 指摘表

| # | スライド | 指摘（引用） | 根拠 | 重大度 | 修正案 |
|---|---|---|---|---|---|
| 1 | S53 | After コードが `trainer = Trainer(plugins=precision)` で終わり、モデルをどこで作るかが無い。スライドとノートのどちらにも「Trainer に渡すだけで量子化される」と読める | Lightning precision ガイド（precision_intermediate）の `BitsandbytesPrecision` 例は、plugin の直後に `class MyModel(LightningModule): def configure_model(self): # instantiate your model in this hook` を載せている。公式は configure_model 内でモデルを作る形を示している。依頼文 (5) は「前提条件を明確に」を要求 | 必須修正 | 注記欄かノートに 1 文足す。例:「公式の例では、モデルは LightningModule の configure_model フックの中で作っています」。余裕があれば After に `class MyModel(LightningModule): def configure_model(self): self.model = ...` の 2 行を足す。ここは公式で確認済みなので新規の憶測にはならない |
| 2 | S54 | After コードが `torch.bfloat16` と `AutoModelForImageTextToText` を使うが、`import torch` と `AutoModelForImageTextToText` の import が無い（Before にも無い）。After の import は `from transformers import BitsAndBytesConfig` のみ | S52・S53 は import を全部載せており不揃い。依頼文 (5)「必要な import を明確に」。`ast.parse` では通るが、そのまま貼ると NameError になる | 推奨 | After 1 行目を `import torch` と `from transformers import AutoModelForImageTextToText, BitsAndBytesConfig` にする。スペースが足りなければ Before 側に import を移す |
| 3 | S50 | 時間計測が `ProfilerActivity.CPU` と `cpu_time_total` だけ。GPU で動かす自分のモデル（S54 の VLM など）の層ごとの時間はこれでは見えない | profiler レシピは CUDA も扱い、sort_by に `cuda_time_total`・`self_cuda_time_total` を使う。practical_api_verified.md A2 にも記載あり。ノートに CPU 限定の断りが無い | 推奨 | ノートに 1 文:「GPU で動かすモデルは、ProfilerActivity に CUDA も入れ、並べ替えのキーも CUDA の時間にします。公式のレシピに書かれています」 |
| 4 | S51 | PTQ / QAT の定義が S51 にも S51 のノートにも無い（「まず PTQ。維持できなければ QAT」のみ）。依頼文 (2) は「PTQ = 通常精度で学習済みのモデルを量子化、QAT = Fake Quantization で量子化誤差を考慮しながら学習」と定義の維持を求める | 実践編 S49〜S54 内に定義文が無い。既存の前半スライドで定義済みかは本検査では未確認（確認範囲外） | 推奨 | ノートの該当箇所に 1 文:「PTQは、学習済みのモデルをあとから量子化する方法。QATは、量子化の誤差を入れて学習し直す方法です」。QLoRA の文との対比にもなる |
| 5 | S53 ノート | 「【左下を指す】【右のAfterを指す】」と連続しており、左下の「bf16-mixed = 混合精度 ≠ 量子化」の枠を指した後に何も話さない。直前の「ここで重要なことがあります。bf16-mixedは…」は【左下を指す】より前に置かれている | BRIEF_NOTES 基準 4（動作指示と読み上げの対応） | 推奨 | 「【左下を指す】」の直後に「bf16-mixed は…量子化ではありません。BFloat16 を使った混合精度です」を移す |
| 6 | S53 | 出典欄が「BitsandbytesPrecision API」と並記しており、`CUDA と Linux のみ` の根拠は API ページではなく precision ガイド側（API ページ本文に "Only supports CUDA…" は無い。ガイドの Note にある）。practical_api_verified.md A3 はこれを API ページ由来と書いている | 両ページを取得して照合。API ページは experimental 警告・optimizer 注意・引数説明のみ。CUDA/Linux はガイドのみ | 好み | スライドの出典欄は両方挙げているので許容。md の帰属だけ直すなら「CUDA/Linux はガイド」。bitsandbytes のインストールが必要な点はスライドに無い（公式の本文では明示確認できず、plugin の説明が "quantizing weights with bitsandbytes"）ので、書くなら「bitsandbytes を使う plugin」と添える程度 |
| 7 | S52 ノート | 「古い書き方の、int8_weight_onlyという関数を渡す形は、今は推奨されていません」 | quant_api.py の warning は「Passing a generic Callable to `quantize_` is no longer recommended and will be deprecated」。`int8_weight_only` という名前自体は main で定義を確認できなかった（practical_api_verified.md A1 にも同記載）。趣旨は合っているが、関数名を断定的に旧 API と呼ぶ根拠は warning の「Callable を渡す形は非推奨」のみ | 好み | 「関数など Callable を渡す古い形は、今は推奨されていません」とすると公式の文言に近い |
| 8 | S50 | `named_modules()` と `parameters(recurse=False)` のコードに公式出典が無い（出典欄は「PyTorch Profiler レシピ」のみ） | 作者メモ自身が「PyTorch 標準 API・今回は個別 URL 確認なし」と記載。構文・API は標準で問題ない | 好み | 出典欄に「named_modules は PyTorch 標準 API」と一言。ノートの「公式ドキュメントに沿った書き方」は profiler 側にだけ当てはまる点に注意 |
| 9 | S54 ノート | 「公式に、速度向上の数値はありません」 | bitsandbytes ガイドには速度に触れる記述がある（8bit の閾値 0.0 で推論が大きく速くなる、4bit の compute dtype を bf16 にして計算を速くする）。ただし数値は無い。「数値は無い」は正確。「速度は上がるとは限らない」の断定は避けている | 好み | 変更不要。聞かれたら「compute dtype を bf16 にすると計算が速くなるとはガイドにあるが、メモリ削減とは別」と答えられるよう作者に一言 |

## 項目別の結果

### (1) 混入チェック（S49〜S54 の本文・コード・出典・ノート）
- 0.69 倍、90.7%、94.1%、4.26、ResNet18、DeiT-Tiny、「本環境の実測」: S49〜S54 に無し（テキスト・表・ノートを全文検索）。図 5 枚（f-prac-*）の生成コードにも ResNet18 等の実測値無し。
- 演習への言及: S51「演習④で見たように速さは kernel 次第」「演習②で見たように 4bit は粒度が効く」、S50 ノート「演習②で最初の層が敏感だった」、S49 ノート「精度とサイズは今日の演習の結果」。概念のつながりの参照のみで数値は出していない。結果ログに conv1 / patch_embed が敏感との記録あり（1 層ずつの Ablation）で、参照は事実と合う。方針の「既存スライドへの参照は概念のつながりとして残してよい」の範囲内。
- 「公式ドキュメント準拠・未実行」: コード枠は S50（2 枠とも見出しに明記）・S52 After・S53 After・S54 After の見出しに明記。出典欄は S50・S52・S53・S54 に明記。Before 枠は読者の既存コードの想定で、枠自体に「未実行」は無い（問題なしと判断）。S49・S51 はコード無し。
- 「約7割」: S50 図は「架空」タグ付き（図内にオレンジの「架空」ラベル）、出典欄に「図の数値・出力は架空の例（実測ではない）」、ノートに「数字は、すべて架空の例です」「架空です」。S50 の他の数値（約 9 割）も図内で「架空」タグ。S52 の「mlp の Linear が対象という前提は架空の例」も明記。OK。

### (2) API 照合（原文を取得して確認）
取得した原文: torchao `quant_api.py`（raw.githubusercontent）、torchao README、Transformers `MIGRATION_GUIDE_V5.md`、PyTorch profiler レシピ、Lightning precision ガイドと BitsandbytesPrecision API、Transformers bitsandbytes ガイド、PEFT 量子化ガイド、arXiv 2305.14314、ONNX Runtime 量子化、TensorRT Best Practices、OpenVINO NNCF Basic Flow。

- torchao: `quantize_(model, config, filter_fn=_is_linear, device=None)` で `filter_fn: Callable[[Module, str], bool]`（module と fqn）、model は in-place。`from torchao.quantization import quantize_, Int8WeightOnlyConfig` は README に同形の import あり（quant_api の docstring は `from torchao import quantize_`）。`Int8WeightOnlyConfig()` は version=2 が既定で `version=1` は ValueError（スライドは未使用）。旧 API（関数形）は未使用。INT4 の group 単位は docstring と README 例（group_size=32）に合う。OK。
- torch.profiler: レシピに `from torch.profiler import profile, ProfilerActivity, record_function`、`sort_by="cpu_time_total"`・`"self_cpu_time_total"` あり。スライドの `import profile, ProfilerActivity`、`profile(activities=[ProfilerActivity.CPU])`、`key_averages().table(sort_by="cpu_time_total", row_limit=10)` は整合。OK（指摘 3 以外）。
- Lightning: `from lightning.pytorch.plugins import BitsandbytesPrecision`（ガイドに同形）、`BitsandbytesPrecision(mode, dtype=None, ignore_modules=None)`、mode の 6 種、`ignore_modules` は「その Linear 層を置き換えない」・文字列は前方一致、`Trainer(plugins=precision)`、dtype 省略時 bfloat16、experimental 警告、"Only supports CUDA devices and the Linux operating system"（ガイド）、「16bit で 1 デバイスに載るなら slow down」（ガイド）、`precision="bf16-mixed"` は torch.autocast の bfloat16 混合精度で量子化ではない。いずれも一致。ガイド内に `from lightning.pytorch import Trainer` の import 行は取得本文では見つからず（Lightning の標準的な import で、構文上も問題なし。未確認と明記しておく）。指摘 1 の configure_model 以外は OK。
- Transformers v5: 移行ガイドは `load_in_4bit` / `load_in_8bit` の削除、`quantization_config=BitsAndBytesConfig(load_in_4bit=True)`、`AutoModelForVision2Seq` 削除→`AutoModelForImageTextToText` を記載。スライドは `quantization_config=cfg`、`AutoModelForImageTextToText` で一致、削除済み引数は不使用。`torch_dtype` も不使用。`BitsAndBytesConfig(load_in_4bit, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype, bnb_4bit_use_double_quant)` は PEFT ガイド・bitsandbytes ガイドの例と一致。`get_memory_footprint()` は bitsandbytes ガイドに例あり。「Linear 層が対象」「LayerNorm などは別の dtype のまま」「4bit でメモリ 4x 削減」はガイド本文と一致。
- PEFT/QLoRA: `prepare_model_for_kbit_training`、`LoraConfig(..., target_modules="all-linear")`、"QLoRA is a method that quantizes a model to 4-bits and then trains it with LoRA" を確認。スライドは QLoRA の説明のみでコードは載せていない（S54 は 1 文）。
- 構文: S50（2 枠）・S52・S53・S54（Before / After）の 6 コードを `ast.parse` で確認（実行はしていない）。全て構文エラー無し。名前未定義の問題は指摘 2 のみ（実行しないが NameError になる）。

### (3) 断定できない主張の混入
- Qwen VLM の bitsandbytes 例: スライドは「VLM も同じ形の想定」「Qwen 系 VLM を bnb 4bit で読む例は公式で未確認（想定）」と明記。Qwen の固有名詞はコードに出さず `model_id` と汎用クラス。OK。
- vision tower の除外: 「VLM のクラスと除外する部分は各モデルカードで確認」にとどめ、`llm_int8_skip_modules=["visual"]` のような断定は無し。OK。
- INT4 の GPU・dtype 制約: S52 で「公式で確認できていない → 要確認」。OK。
- 速度向上: S51「速度は保証されない」、S52「想定。測る」、S53「遅くなる恐れ（公式）」、S54「上がるとは限らない」。断定無し。OK。
- TensorRT Best Practices: S49 の出典欄に「参考（公式）」として列挙しているのみで、個別の主張に TensorRT を紐づけていない。取得した本文には "measure first, optimize, then measure again" とチェックリスト、層ごとの組み込み profiler の記載がある。「実機の低精度演算・kernel を調べてから判断」を TensorRT の主張として書いた箇所は無し（S51 の kernel の話は発表者の解釈と出典欄に明記）。OK。ONNX Runtime「CPU は S8S8+QDQ から」は ORT ページの "S8S8 with QDQ is the default... It should be the first choice" に合う。
- QLoRA と QAT の違い: S51 表と出典欄で「違いの整理は解釈」、ノートで「論文の abstract に QAT との違いは書かれていません。私の整理です」。S54 の注記・ノートにも「発表者の整理」。arXiv abstract は "QLoRA backpropagates gradients through a frozen, 4-bit quantized pretrained language model into Low Rank Adapters" で、「凍結した 4bit ベース + LoRA」と一致。OK。
- PTQ/QAT の定義: 指摘 4。QAT を「Fake Quantization で誤差を考慮して学習」とする依頼文の定義と食い違う記述は無いが、定義文そのものが S49〜S54 に無い。

### (4) URL
依頼文の 4 公式 URL（TensorRT、PyTorch Profiler、ONNX Runtime、OpenVINO NNCF）は HTTP 200 で本文を取得でき、S49 の出典欄の主張（目的設定→分析→量子化→評価、広く量子化して戻す方法もあるは発表者の整理）と矛盾しない。arXiv 2305.14314 は存在し題名・abstract が合う。他の出典（torchao、Lightning、HF、PEFT、移行ガイド）も取得でき、上記の主張と合う。スライドの出典欄に URL 自体は載せていない（好み: 発表資料としては名称のみで足りる）。

### (5) 既存スライドの変更
バックアップ（final-before-practical.pptx、61 枚）と現行（67 枚）を、旧 1〜48 ↔ 新 1〜48、旧 49〜61 ↔ 新 55〜67 の対応で、テキスト・表・ノート・図形の位置とサイズ・画像のハッシュまで全枚比較。
- 内容の差分は許可された 2 点のみ: S40 出典欄「会議名・年は S61」→「S67」、S48 ノート末尾に「ここまでが、一般的な進め方です。次の6枚で、自分のコードでは、どう判断して、どう書くかを見ます。」を追記。
- 他の差分はページ番号の更新のみ（旧 49→新 55 … 旧 61→新 67 のページ番号欄。旧 51 は番号欄に差分なしと出たが、対象外の表示ゆえ問題なし）。図形・画像の差分はゼロ。
- 枚番号参照: 全スライド・ノートを検索し、番号付き参照は S40 の「S67」（更新済み）、S41 の出典欄の「S47」（挿入位置より前で不変）、S51 の「45 枚目」（不変）のみ。他に旧番号を指す参照は無し。
- S48 追記の「次の6枚」は S49〜S54 の 6 枚と合う。

### (6) ノート台本（BRIEF_NOTES.md の基準）
- 話し言葉・です・ます、【】の動作指示（6 枚とも使用）、スライド番号を読まない: 満たす。S49〜S54 のノート長は約 445〜737 字で 1 枚 1.4〜2.3 分。
- 「私は実行していません」: コードのある S50・S52・S53・S54 に明言あり。
- 新しい事実を足さない: S50 の「重みを持たない演算にも、時間がかかります」は図内の記載と一般論（公式の記載ではない）。出典欄で「想定: 一般的な説明」と区別されている。許容。S53 の「Fabric の import は話さない」は確認範囲を示しており問題なし。
- 指摘 3・4・5 のみ修正推奨。

## 確認範囲

- 確認した: S49〜S54 の本文・表・コード・出典欄・ノート全文（python-pptx で抽出）、上記の公式ページ原文の取得と照合、6 コードの `ast.parse`、旧 pptx との全枚比較（文字・表・ノート・図形・画像ハッシュ）。
- 確認していない: スライド画像の見た目・はみ出し（検査③の担当）、図 PNG の目視（生成コードのテキストのみ確認）、実行（一切していない）、S49〜S54 以外のスライドで PTQ/QAT が定義されているか、Qwen3-VL や Fabric の API、torchao INT4 の GPU 制約（公式で確認できないことは作者メモのとおり）、時間配分（検査④の担当）。
- WebFetch の要約ではなく curl で原文 HTML・ソースを取得した（Lightning・HF・PEFT は HTML をテキスト化して検索）。TensorRT・ORT・OpenVINO・arXiv も同様。
