---
date: 2026-11-20
project: lab-study-quantization
type: api-verification
---

# 実践編 API 確認メモ（2026-11-20 確認）

方針（ユーザー指示 2026-11-20）: 実践編のコードは実際に動かさない。ハンズオン環境での実行（旧B）は中止し、実行結果は作っていない（`experiments/2026-11-20-practical-extension-runs.md` は作成せず、`tools/practical_runs/` も削除した）。
下表のコードは全て「公式ドキュメント準拠・未実行」。メモリ・速度の効果は、公式に数値の記載があるものだけ数値を載せ、それ以外は「想定」と書く。

確認度: 公式 = 公式ドキュメント/公式リポジトリの本文を確認。二次 = 公式以外。確認できず。
確認方法: 各 URL を取得して本文を読んだ（要約を介した引用を含むため、スライドへの逐語引用は原文で再確認すること）。PyPI 最新版（2026-11-20 時点）: transformers 5.23.0 / torchao 0.18.0 / lightning 2.6.6 / peft 0.22.0 / bitsandbytes 0.50.2。

## 1. 確認結果（項目別）

### A1. torchao

| 事実 | URL | 確認度 |
|---|---|---|
| `quantize_(model: nn.Module, config: AOBaseConfig, filter_fn: Optional[Callable[[nn.Module, str], bool]] = _is_linear, device: Optional[torch.types.Device] = None)`。model は in-place で変更される | https://github.com/pytorch/ao/blob/main/torchao/quantization/quant_api.py | 公式（ソース） |
| filter_fn は `(module, fqn)` の 2 引数を受け取り、`config` を適用したいなら True を返す。既定 `_is_linear` は nn.Linear のみ対象（`NonDynamicallyQuantizableLinear`、QAT の fake-quant 重み、量子化済みの重みは除外） | 同上 | 公式（ソース） |
| `from torchao.quantization import quantize_, Int8WeightOnlyConfig`（`Int4WeightOnlyConfig` も同じ）。`Int8WeightOnlyConfig(group_size=None, granularity=PerRow(), set_inductor_config=True, version=2)`。docstring: "int8 weight-only symmetric per-channel quantization to linear layers" | 同上、README の diffusers 例に `from torchao.quantization import Int8WeightOnlyConfig` | 公式 |
| `Int8WeightOnlyConfig(version=1)` は ValueError（削除済み）。granularity は PerTensor / PerRow / PerGroup | 同上 | 公式（ソース） |
| `Int4WeightOnlyConfig(group_size=128, int4_packing_format=PLAIN, int4_choose_qparams_algorithm=TINYGEMM, ...)`。docstring: "only groupwise quantization is supported" | 同上 | 公式（ソース） |
| README の INT4 例: `Int4WeightOnlyConfig(group_size=32, int4_packing_format="tile_packed_to_4d", int4_choose_qparams_algorithm="hqq")` | https://github.com/pytorch/ao/blob/main/README.md | 公式 |
| 旧 API `int8_weight_only()` / `int4_weight_only()` は main の `quant_api.py` に定義が見つからなかった。`quantize_` に関数（Callable）を渡す書き方は "no longer recommended and will be deprecated" と記載（config を渡す形が現行） | quant_api.py の該当 warning（約 363 行目） | 公式（ソース）。旧関数の削除時期は確認できず |
| INT4 weight-only の GPU/dtype 制約（CUDA 必須か、bf16 必須か）。README・config の docstring には明記なし | - | 確認できず（`docs.pytorch.org/ao/stable/...` の API ページは 404 だった） |
| 対応ハードウェアの一覧（INT8 weight-only が CPU で動くか等）の公式記述 | - | 確認できず |

注意: ハンズオン環境の torchao は 0.18.0（PyPI 最新と同じ）。

### A2. torch.profiler

出典: https://docs.pytorch.org/tutorials/recipes/recipes/profiler_recipe.html（公式。確認日 2026-11-20）

- `with profile(activities=[ProfilerActivity.CPU], record_shapes=True) as prof:`
- `with record_function("model_inference"):`
- `print(prof.key_averages().table(sort_by="cpu_time_total", row_limit=10))`
- sort_by のキー: CPU は `cpu_time_total` / `self_cpu_time_total`。CUDA は `cuda_time_total` / `self_cuda_time_total`（レシピ内で `device + "_time_total"` として組み立てられている）。
- import: `from torch.profiler import profile, record_function, ProfilerActivity`（レシピ冒頭。取得結果には import 行の引用が無かったので、スライドに載せる前に公式 import 行を再確認）。
- 確認度: 公式。

### A3. Lightning

| 事実 | URL | 確認度 |
|---|---|---|
| `from lightning.pytorch.plugins import BitsandbytesPrecision` | https://lightning.ai/docs/pytorch/stable/common/precision_intermediate.html | 公式 |
| 署名 `BitsandbytesPrecision(mode, dtype=None, ignore_modules=None)`。mode は `'nf4','nf4-dq','fp4','fp4-dq','int8','int8-training'`。dtype は compute dtype。ignore_modules は `set[str]`、「Linear 層を置き換えない submodule」（例 `{"lm_head"}`、文字列は prefix 一致） | https://lightning.ai/docs/pytorch/stable/api/lightning.pytorch.plugins.precision.BitsandbytesPrecision.html | 公式 |
| 使い方: `precision = BitsandbytesPrecision(mode="nf4-dq")`、`trainer = Trainer(plugins=precision)`。dtype 省略時は bfloat16（precision ガイド記載） | 同上 | 公式 |
| 要件: "Only supports CUDA devices and the Linux operating system"（Windows は WSL2）。bitsandbytes が必要 | 同上 | 公式（bitsandbytes のインストール要件の逐語は確認できず） |
| 置き換え対象は Linear 層（ignore_modules の記述から）。Conv などは対象外と読めるが明記は確認できず | API ページ | 公式（Linear のみと明記した文は確認できず） |
| "experimental feature" と警告あり。optimizer は自動で 8bit optimizer に置き換わらない | API ページ | 公式 |
| モデルが 16bit で 1 デバイスに載るなら、このプラグインは速度低下の恐れがあり非推奨 | precision ガイド | 公式 |
| `precision="bf16-mixed"` は torch.autocast による BFloat16 混合精度（勾配スケーリングなし）。INT8/INT4 量子化ではない | precision ガイド | 公式 |
| Fabric 側（`lightning.fabric.plugins`）の import パス | - | 確認できず（今回は PyTorch 側のみ確認） |

### A4. Hugging Face

| 事実 | URL | 確認度 |
|---|---|---|
| `BitsAndBytesConfig(load_in_8bit=False, load_in_4bit=False, llm_int8_threshold=6.0, llm_int8_skip_modules=None, llm_int8_enable_fp32_cpu_offload=False, llm_int8_has_fp16_weight=False, bnb_4bit_compute_dtype=None, bnb_4bit_quant_type='fp4', bnb_4bit_use_double_quant=False, bnb_4bit_quant_storage=None)`。既定の 4bit 型は fp4、compute dtype の既定は float32 | https://huggingface.co/docs/transformers/main/en/main_classes/quantization | 公式 |
| 4bit 設定例（peft ガイド）: `BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)` を `from_pretrained(..., quantization_config=config)` に渡す | https://huggingface.co/docs/peft/main/en/developer_guides/quantization | 公式 |
| bitsandbytes ガイド: 「any model in any modality, as long as it supports Accelerate and contains torch.nn.Linear layers」。LayerNorm 等は量子化されず、4bit 時の既定 dtype は float16（`dtype=` で変更可） | https://huggingface.co/docs/transformers/main/en/quantization/bitsandbytes | 公式 |
| `get_memory_footprint()` の使用例あり: `print(model.get_memory_footprint())` | 同上 | 公式 |
| ハードウェア: NVIDIA GPU（CUDA 11.8-13.0）、Intel XPU、Gaudi、CPU。NF4/FP4 は Pascal 以降、LLM.int8() は Turing 以降 | 同上 | 公式 |
| docs の 4bit 例は `AutoModelForCausalLM` + opt/bloom 等。Qwen 系 VLM を bitsandbytes 4bit で読む例は、取得した Qwen2.5-VL 公式ページと bitsandbytes ページには無かった | https://huggingface.co/docs/transformers/main/en/model_doc/qwen2_5_vl | 確認できず（モデルカードは未確認） |
| Qwen2.5-VL の docs 内の量子化例は bitsandbytes ではなく `TorchAoConfig("int4_weight_only", group_size=128)` + `Qwen2_5_VLForConditionalGeneration`（"only quantize the weights to int4"） | 同上 | 公式 |
| クラス名: `Qwen2_5_VLForConditionalGeneration`（Qwen2.5-VL ページに存在）。`AutoModelForImageTextToText` は v5 移行ガイドで `AutoModelForVision2Seq` の後継として記載 | 同上、MIGRATION_GUIDE_V5.md | 公式 |
| Qwen3-VL の docs ページ・クラス名 | - | 確認できず（未取得） |
| vision tower を除外: `llm_int8_skip_modules` の説明は「8bit に変換しない module のリスト。CausalLM では最後の lm_head は元 dtype のまま」。VLM の vision tower をこれで除外する例は docs に見つからず。他の config（QuantoConfig 等）の `modules_to_not_convert` の説明には「Llava encoder」が例として挙がる | main_classes/quantization | 4bit での挙動・vision 除外の明示例は確認できず |
| 8/4bit 学習は「extra パラメータの学習のみ」対応（warning） | bitsandbytes ガイド | 公式 |
| QLoRA 手順: 4bit 読み込み → `prepare_model_for_kbit_training(model)` → `LoraConfig(r=16, lora_alpha=8, target_modules=[...] または "all-linear", task_type="CAUSAL_LM")` → `get_peft_model(model, config)`。import は `from peft import prepare_model_for_kbit_training, LoraConfig, get_peft_model`。peft ガイドは "you should call prepare_model_for_kbit_training" と記載 | peft ガイド | 公式 |
| QLoRA の説明（peft）: "QLoRA is a method that quantizes a model to 4-bits and then trains it with LoRA" | 同上 | 公式 |
| transformers v5 の変更: `load_in_4bit` / `load_in_8bit` 引数は from_pretrained から削除。`quantization_config=BitsAndBytesConfig(load_in_4bit=True)` を使う。`AutoModelForVision2Seq` は削除され `AutoModelForImageTextToText`。docs の例は `torch_dtype` ではなく `dtype=` | https://github.com/huggingface/transformers/blob/main/MIGRATION_GUIDE_V5.md | 公式 |

注意: `BitsAndBytesConfig(load_in_4bit=True)` の引数は v5 でも有効（削除されたのは from_pretrained 直下の `load_in_4bit=True`）。

### A5. QLoRA 論文

- arXiv:2305.14314 は正しい。題名 "QLoRA: Efficient Finetuning of Quantized LLMs"（Dettmers, Pagnoni, Holtzman, Zettlemoyer）。arXiv API で abstract を確認（確認度: 公式）。URL: https://arxiv.org/abs/2305.14314
- abstract の該当文: "QLoRA backpropagates gradients through a frozen, 4-bit quantized pretrained language model into Low Rank Adapters (LoRA)."
- 「通常の QAT とは異なる」という文は abstract には書かれていない。依頼文のこの記述は、上記の abstract（凍結した 4bit ベースに LoRA を学習）からの解釈として扱い、論文の主張として書かない。スライドでは「QLoRA = 凍結した 4bit ベース + LoRA の学習（abstract）。ベース重みの量子化誤差を考慮して学習する QAT とは別の枠組み（解釈）」のように区別する。
- 同 abstract の数値（公式）: 65B モデルを 48GB GPU 1 枚で finetune、NF4・二重量子化・paged optimizer の 3 点。

### A6. TensorRT Best Practices

- URL: https://docs.nvidia.com/deeplearning/tensorrt/latest/performance/best-practices.html（確認度: 公式）
- 見つかった趣旨: 「measure first, optimize, then measure again」、チェックリスト "Measure first: Establish a reproducible latency/throughput baseline"、層ごとの性能を TensorRT 組み込み profiler で計測、"Without a stable measurement baseline, every optimization you try is a guess."
- 見つからなかった記述: 「実機の低精度演算・kernel の対応を調べてから判断する」趣旨の文は、このページには無かった。関連ページ（work-quantized-types）にも該当する記述なし（確認度: 確認できず）。精度制御の章（Precision Control）へのリンクはある。
- 結論: 「計測してから判断する」は公式で言える。「対応する低精度演算・kernel を調べる」は TensorRT の出典としては載せない（別の出典を探すか、発表者の整理として書く）。

## 2. スライドに載せてよいコード（全て 公式ドキュメント準拠・未実行）

| ライブラリ | コード（最小） | 出所 |
|---|---|---|
| torch.profiler | `from torch.profiler import profile, record_function, ProfilerActivity` / `with profile(activities=[ProfilerActivity.CPU], record_shapes=True) as prof:` / `    with record_function("model_inference"): model(x)` / `print(prof.key_averages().table(sort_by="self_cpu_time_total", row_limit=10))` | profiler_recipe（A2）。import 行は要再確認 |
| named_modules | `for name, m in model.named_modules(): ...`（`nn.Module.named_modules()` は PyTorch 標準 API。今回は個別に URL 確認していない） | PyTorch 標準（今回の確認対象外） |
| torchao | `from torchao.quantization import quantize_, Int8WeightOnlyConfig` / `quantize_(model, Int8WeightOnlyConfig())` | quant_api.py、README |
| torchao（対象指定） | `def only_mlp(module, fqn): return isinstance(module, nn.Linear) and "mlp" in fqn` / `quantize_(model, Int8WeightOnlyConfig(), filter_fn=only_mlp)`（filter_fn が `(module, fqn)` を受けることは公式。この関数自体は発表者側の例で、未実行） | quant_api.py の署名 |
| Lightning | `from lightning.pytorch import Trainer` / `from lightning.pytorch.plugins import BitsandbytesPrecision` / `precision = BitsandbytesPrecision(mode="nf4", dtype=torch.bfloat16, ignore_modules={"lm_head"})` / `trainer = Trainer(plugins=precision)` | precision_intermediate、API ページ（`Trainer` の import 行は今回個別確認なし） |
| Hugging Face | `from transformers import AutoModelForImageTextToText, BitsAndBytesConfig` / `cfg = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)` / `model = AutoModelForImageTextToText.from_pretrained(model_id, quantization_config=cfg, device_map="auto")` / `print(model.get_memory_footprint())` | bitsandbytes ガイド、peft ガイド、v5 移行ガイド。Qwen VL をこの書き方で読む例は公式に未確認なので、「VLM でも同じ書き方になる想定」と明記し、`Qwen2_5_VLForConditionalGeneration` に置き換えられることは Qwen2.5-VL ページ（TorchAoConfig 例）が根拠 |
| QLoRA（peft） | `from peft import prepare_model_for_kbit_training, LoraConfig, get_peft_model` / `model = prepare_model_for_kbit_training(model)` / `model = get_peft_model(model, LoraConfig(r=16, lora_alpha=8, target_modules="all-linear", task_type="CAUSAL_LM"))` | peft ガイド（VLM では task_type が異なりうる。VLM 用の例は確認できず） |

### 効果の書き方（公式の数値か想定か）

- 公式に書かれた数値: bitsandbytes ガイドの「8bit でメモリ半減」「4bit でメモリ 4 分の 1（reduces your memory-usage by 4x）」、nested quantization で「約 0.4 bit/parameter 追加削減」、QLoRA 論文の「65B を 48GB GPU 1 枚」。
- 想定（公式に数値なし）: 自分のモデル・VLM でのメモリ削減量、torchao INT8 weight-only の速度向上、Lightning でのメモリ・速度。スライドでは「想定」「要計測」と書く。
- 速度: bitsandbytes の 4bit/8bit は速くなるとは限らない（Lightning 公式も「16bit で載るなら速度低下の恐れ」と記載）。公式に速度向上の数値は無い。
- 「4x」は重みのメモリの話で、層の一部（lm_head・norm・vision tower など）が量子化されない場合は全体で 4x にならない（`get_memory_footprint()` で確認する、という流れで書く）。

## 3. スライドに載せてはいけない（確認できない・古い）

- `int8_weight_only()` / `int4_weight_only()` を `quantize_(model, int8_weight_only())` の形で書く旧 API（現行は config クラス。main に旧関数定義なし）。
- `Int8WeightOnlyConfig(version=1)`（ValueError）。
- `from_pretrained(..., load_in_4bit=True)`（v5 で削除。`quantization_config` に入れる）。
- `AutoModelForVision2Seq`（v5 で削除。`AutoModelForImageTextToText`）。
- `torch_dtype=`（docs は `dtype=`。移行ガイドの該当箇所は今回本文確認できていないので、スライドでは `dtype=` を使い、`torch_dtype` は書かない）。
- 「Qwen VL の vision tower は `llm_int8_skip_modules=["visual"]` で除外できる」（docs に例なし。モジュール名はモデルごとに異なる。確認できず）。
- 「QLoRA 論文の abstract が QAT との違いを述べている」（述べていない）。
- 「TensorRT Best Practices に、対応する低精度演算・kernel を調べてから判断せよとある」（見つからなかった）。
- 「INT4 weight-only（torchao）は CPU でも動く／GPU 必須」「bf16 必須」（確認できず）。
- 「bitsandbytes 4bit は推論が速くなる」「Lightning の BitsandbytesPrecision は Conv 層も量子化する」（根拠なし）。
- 手元のハンズオン環境で実行した数値（ResNet18/DeiT-Tiny の profiler・torchao 結果）は作っていない。実践編に載せる実測値は無い。

## 4. 確認できなかった項目（まとめ）

1. torchao: INT4/INT8 weight-only の GPU・dtype の公式制約、対応ハードウェアの一覧、旧 API の削除時期。
2. Qwen 系 VLM の bitsandbytes 4bit 読み込み例（docs ページ上）、Qwen3-VL ページ、vision tower の除外方法。
3. Lightning Fabric 側の import パス。
4. TensorRT Best Practices の「低精度演算・kernel の対応を調べる」趣旨の記述。
5. QLoRA 論文 abstract の「通常の QAT とは異なる」という文（abstract に無い）。
