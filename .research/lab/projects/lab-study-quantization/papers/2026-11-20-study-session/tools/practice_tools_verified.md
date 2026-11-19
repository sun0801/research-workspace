# 量子化ツール早見表 公式確認結果（確認日: 2026-11-20）

確認度の凡例: 公式で確認 / 二次情報のみ / 確認できず。WebFetch は要約モデル経由のため，数値・文言は「公式ページ取得時の要約」である点に注意（スライド掲載前に重要な1〜2点は目視推奨）。

## 先頭サマリ（名称変更・非推奨・確認できず）

- 名称変更: TensorRT Model Optimizer は 2025-12-08 に「NVIDIA Model Optimizer（ModelOpt）」へ改名（公式 README）。旧 AMMO への言及は公式ページで確認できず。
- 非推奨: `torch.ao.quantization`（FX graph mode 含む）は torchao への移行対象。ただし「2.10 で削除」は計画段階の表現で，現状は削除版が未確定（下記1）。
- 非推奨・メンテ終了: AutoGPTQ（2025-04-11 archive，GPTQModel 推奨），AutoAWQ（2025-05-11 archive，llm-compressor/vLLM へ）。
- 確認できず/弱い: ONNX Runtime の較正データ件数推奨，ONNX Runtime・TensorRT・Model Optimizer 公式での「感度分析で敏感層を高精度に戻す」明示推奨，OpenVINO ignored_scope の説明全文，torch.fake_quantize_per_tensor_affine の個別ページ本文。

---

## 1. PyTorch `torch.ao.quantization` と torchao

- 事実: PyTorch 公式 quantization ページに「We are centralizing all quantization related development to torchao」「We plan to delete `torch.ao.quantization` in 2.10 if there are no blockers」とある。FX graph mode の `prepare_fx`/`convert_fx` は「torchao pt2e quantization API へ移行」と案内。pt2e は torchao に移行済み。
- 補足（pytorch/ao Issue 2259）: 2.10 削除目標は事実上未達で，2.12 時点でも legacy API は公開されたまま。削除版は未設定（メンテナ発言）。deprecation warning は出荷済み。→ スライドは「2.10 で削除予定」と断定せず「torchao へ移行中・削除予定」とするのが安全。
- torchao の位置づけ（pytorch/ao README）: PTQ は手軽だが低ビットで精度劣化しやすく，QAT で回復する，という整理。主入口は `quantize_`（Int4/Int8/Float8 の各 Config），QAT は `QATConfig`（prepare → 学習 → convert）。README 自体は `torch.ao.quantization` の非推奨に言及していない。
- torchao QAT docs: `quantize_` 経由が推奨，Quantizer クラスと torchtune 連携は legacy。現状 QATConfig の base config は `Int4WeightOnlyConfig` のみ対応（カスタムは IntxFakeQuantizeConfig）。
- URL:
  - https://docs.pytorch.org/docs/2.15/quantization.html
  - https://github.com/pytorch/ao/issues/2259
  - https://github.com/pytorch/ao
  - https://docs.pytorch.org/ao/stable/workflows/qat.html
- 確認度: 公式で確認（削除版は「未確定」まで確認）

## 2. CPU・エッジ INT8（torchao / ONNX Runtime / OpenVINO NNCF）

- ONNX Runtime（公式）: 動的量子化は RNN・Transformer 系，静的量子化は CNN 系に推奨。CPU は「S8S8 + QDQ がデフォルトで最初の選択肢」，精度が大きく落ちる時のみ U8U8。「S8S8 + QOperator は x86-64 CPU で遅く避けるべき」。GPU は S8S8 のみ，Tensor Core INT8 対応デバイスが必要。精度が足りなければ QAT は元フレームワークで行う（ORT は QAT を提供しない）。
  URL: https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html
- OpenVINO NNCF（公式）: PTQ は「小さな（約300サンプルの）較正データセット」で実行。PyTorch に限り QAT 対応。精度制御付き PTQ（Accuracy Control）は別アルゴリズムとして提供。
  URL: https://github.com/openvinotoolkit/nncf ，https://docs.openvino.ai/2026/openvino-workflow/model-optimization-guide/quantizing-models-post-training/basic-quantization-flow.html
- torchao（公式 README）: INT8 は `Int8WeightOnlyConfig`，`Int8DynamicActivationIntxWeightConfig` 等。CPU エッジ向けの公式推奨文言は README では確認できず（HF 側の表では torchao は CUDA/XPU/CPU 対応，4・8bit）。
- 確認度: ORT・NNCF は公式で確認。torchao のエッジ INT8 推奨は「確認できず」（対応設定の存在のみ公式で確認）。

## 3. NVIDIA GPU 本番推論（TensorRT / Model Optimizer）

- Model Optimizer: 2025-12-08「NVIDIA TensorRT Model Optimizer is now officially rebranded as NVIDIA Model Optimizer」。リポジトリは NVIDIA/Model-Optimizer，略称 ModelOpt。PTQ（モデルサイズ 2〜4x 削減）と QAT/蒸留に対応，FP8・NVFP4 対応。量子化済みチェックポイントは TensorRT-LLM / vLLM / SGLang でデプロイ可。ONNX 入力と ONNX PTQ 例もあり。旧名 AMMO は公式ページで確認できず。
  URL: https://github.com/NVIDIA/Model-Optimizer
- TensorRT docs: Quantization Workflows（PTQ・QAT），Explicit Quantization（Q/DQ ネットワーク）の各ページあり。PTQ は代表的な較正データが必要で，複雑なモデルや敏感な層では精度劣化しうる。QAT は PTQ より回復力が高いが時間とラベル付き全学習データが必要。Q/DQ の埋め込みは ONNX エクスポート前に較正して行う流れ。Model Optimizer が QAT モデル作成・PTQ レシピを提供すると記載。implicit quantization の非推奨は取得ページでは確認できず。
  URL: https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/quantized-types-workflows.html
- 確認度: 公式で確認（implicit quantization 非推奨は確認できず。AMMO 旧名も確認できず）

## 4. Hugging Face（bitsandbytes・QLoRA・対応手法一覧）

- bitsandbytes 統合（公式 docs）: `BitsAndBytesConfig(load_in_8bit=True)` / `load_in_4bit=True`。4bit は `bnb_4bit_quant_type="nf4"`，`bnb_4bit_compute_dtype=torch.bfloat16`，`bnb_4bit_use_double_quant=True`（追加で約0.4 bit/param 節約）。「NF4 は 4bit ベースモデルの学習に使うべき」。8/4bit 学習は追加パラメータ（LoRA 等）のみ。PEFT で QLoRA 微調整。
  URL: https://huggingface.co/docs/transformers/main/en/quantization/bitsandbytes
- 手法一覧（Choose a method 表，main 版）: AQLM, AutoRound, AWQ, BitNet, bitsandbytes, compressed-tensors, EETQ, FBGEMM FP8, Fine-grained FP8, Four Over Six, FP-Quant, GGUF, GPTQ, HIGGS, HQQ, Metal, MXFP4, NVFP4, Quanto, Quark, SINQ, SpQR, torchao, VPTQ。AWQ・GGUF・AutoRound・compressed-tensors は事前量子化済みチェックポイントの読込のみ（量子化は各ライブラリ側）。目的別推奨: 手軽さは bitsandbytes，QLoRA は bitsandbytes NF4，torch.compile 高速化は torchao，4bit 精度最優先は GPTQ（AWQ・AutoRound も選択肢）。「本番前に自分のタスク・ハードで精度と速度を測れ」の TIP あり。
  URL: https://huggingface.co/docs/transformers/main/en/quantization/selecting ，https://huggingface.co/docs/transformers/main/en/quantization/overview
- 確認度: 公式で確認（main ブランチ版。リリース版との差は未確認）

## 5. LLM の4bit配布（GPTQ・AWQ・GGUF）

- AutoGPTQ: 2025-04-11 に owner が archive，read-only。README が unmaintained とし「GPTQModel を使うことを推奨」。
  URL: https://github.com/AutoGPTQ/AutoGPTQ
- AutoAWQ: 2025-05-11 archive，README に「officially deprecated and will no longer be maintained」。後継として vLLM プロジェクトの llm-compressor（AWQ を採用），Mac は MLX-LM を案内。
  URL: https://github.com/casper-hansen/AutoAWQ
- GPTQModel（ModelCloud）: 活発に開発中（取得時点で v7.11.x が最新ニュース，日付は確認できず）。GPTQ・AWQ ほか多数形式に対応，vLLM/SGLang で配備可。AutoGPTQ との関係は同ページに記載なし（AutoGPTQ 側が後継として名指し）。
  URL: https://github.com/ModelCloud/GPTQModel
- llm-compressor: AutoAWQ README 経由で後継として確認。HF 側も compressed-tensors で llm-compressor 製チェックポイントを読込可と記載。リポジトリ自体の現況ページは未取得。
- llama.cpp GGUF: quantize README に Q2〜Q6・IQ1〜IQ4・Q4_K_S/Q4_K_M/Q5_K_M/Q8_0 等の一覧と Llama-3.1-8B での実測（Q4_K_M 4.89 bpw・4.58 GiB，Q8_0 8.50 bpw，F16 16.00 bpw）。K-quant の内部定義の説明は README 内にはなく（`--pure` が「k-quant の混合を無効化」と記述，PR へのリンクのみ）。imatrix（`--imatrix`）で量子化損失を減らせる。16/32bit 元モデルから量子化し，量子化済みの再量子化は品質を大きく落とす。
  URL: https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md
- 確認度: AutoGPTQ・AutoAWQ・GPTQModel・GGUF は公式で確認。Q4_K_M の「混合方式の詳細説明」は確認できず。

## 6. 研究で新しい層を調べる（fake quantize と QAT ライブラリ）

- `torch.fake_quantize_per_tensor_affine`: 公式 docs URL（stable → 2.15 へリダイレクト）の存在は確認したが，取得できたのはリダイレクト通知のみで本文（シグネチャ・非推奨表記）は未確認。→ 確認できず（要目視）。
  URL: https://docs.pytorch.org/docs/2.15/generated/torch.fake_quantize_per_tensor_affine.html
- torchao QAT: 維持中（`QATConfig`，fake quantization の定義は公式 docs に記載。上記1参照）。
- Brevitas（Xilinx）: PTQ・QAT 両対応，v0.13.4（2026-09-23）までリリース履歴あり，活発。README は「research project であり公式 Xilinx 製品ではない」と明記。MX 形式対応は取得ページでは確認できず。
  URL: https://github.com/Xilinx/brevitas
- 確認度: torchao QAT・Brevitas は公式で確認。fake_quantize 関数は確認できず。

## 7. FP4（MXFP4 / NVFP4）

- OCP MX 仕様 v1.0（PDF 本文から確認）: Table 1 で MXFP4 は要素 FP4(E2M1)，スケーリングブロックサイズ k=32，スケール型 E8M0（8bit）。MXFP6・MXFP8・MXINT8 も k=32。
  URL: https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf
- NVFP4（NVIDIA 技術ブログ）: 16値ごとのマイクロブロック，ブロックスケールは FP8 E4M3，加えてテンソル単位の FP32 スケール（二段階）。「グループサイズを32から16に減らし MXFP4 より細かい scaling」と明記。MXFP4 は32値・E8M0（2の冪のみ）。
  URL: https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/
- 「今日の per-group と同じ考え方か」: 部分的にYES。いずれも「小さな連続ブロック（グループ）で1つのスケールを共有する」形式で，per-group 量子化と同じ発想。違いは (a) スケール自体が低bit浮動小数（E8M0 は2の冪のみ，E4M3 は非冪）(b) NVFP4 は更に FP32 のテンソルスケールの二段階。要素は INT でなく FP4(E2M1)。→「ブロック単位スケールの点で同じ，スケールの表現と要素型が違う」と書くのが正確。（この比較の言い回しは確認済み事実からの当方の整理）
- Model Optimizer docs: 「4bit では per-block 形式が通常必要」との記述（二次的裏付け）。
  URL: https://nvidia.github.io/Model-Optimizer/guides/_basic_quantization.html
- 確認度: 公式で確認

## 8. 進め方のテクニックの出典

- 「較正データは代表的なものを数百枚」:
  - OpenVINO NNCF 公式: 「representative calibration dataset」，例として約300サンプル，`subset_size` の default は 300。 https://docs.openvino.ai/2026/openvino-workflow/model-optimization-guide/quantizing-models-post-training/basic-quantization-flow.html ，https://github.com/openvinotoolkit/nncf
  - TensorRT 公式: PTQ には「representative calibration data」が必要（件数の記載なし）。 https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/quantized-types-workflows.html
  - ONNX Runtime: 件数・代表性の推奨は確認できず（較正データを使う旨のみ）。
  - 確認度: 「代表的なデータ」は NNCF・TensorRT で，「数百（約300）」は NNCF のみ公式で確認。「自タスクの代表」という言い回しそのものは確認できず。
- 「感度分析で敏感な層だけ高精度に戻す」:
  - NNCF: `ignored_scope` で層を量子化対象外にできる（公式 basic flow ページ）。「Quantizing with Accuracy Control」では，精度劣化が最も大きい演算を元精度に残す（Wav2Vec2 ノートブックの記述，`max_drop` default 0.01。公式 docs のノートブック）。ただし精度制御ページ本文は未取得。
    https://docs.openvino.ai/2025/notebooks/speech-recognition-quantization-wav2vec2-with-output.html
  - ONNX Runtime: 量子化デバッグで差が大きいテンソルを特定し「avoid quantizing these tensors, or choose another quantization/calibration method」。`nodes_to_exclude` で除外。
    https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html
  - TensorRT: 「敏感な層で劣化しうる」とまでで，高精度に戻す助言は確認できず。Model Optimizer の該当ガイド（Best practices）は未取得。
  - bitsandbytes（HF）: `llm_int8_skip_modules` で特定モジュールをスキップ可，LLM.int8() は外れ値を fp16 で保持。
    https://huggingface.co/docs/transformers/main/en/quantization/bitsandbytes
  - 確認度: NNCF・ORT で公式に確認（「感度分析」という語での明示推奨は ORT のデバッグ節と NNCF 精度制御）。TensorRT・PyTorch 側では確認できず。

---

## スライドに載せてよいツール名と推奨（確認度が「公式で確認」のもののみ）

| 目的 | ツール | 一言の位置づけ |
|---|---|---|
| PyTorch で新しく量子化・QAT を始める | torchao（`quantize_`，`QATConfig`） | PyTorch の量子化開発の集約先。`torch.ao.quantization`（FX graph mode 含む）は torchao へ移行中・削除予定（削除版は未確定） |
| CPU/エッジの INT8（汎用） | ONNX Runtime 量子化 | CPU は S8S8+QDQ が最初の選択肢。動的は Transformer 系，静的は CNN 系。QAT は元フレームワークで行う |
| Intel/OpenVINO 向け INT8 | OpenVINO NNCF の PTQ | 約300サンプルの代表データ。足りなければ精度制御付き PTQ，PyTorch は QAT も可 |
| NVIDIA GPU の本番推論（FP8・NVFP4・INT 系） | NVIDIA Model Optimizer（旧 TensorRT Model Optimizer，2025-12 改名）＋ TensorRT / TensorRT-LLM / vLLM | PTQ・QAT 両対応。名称は「Model Optimizer（ModelOpt）」 |
| LLM を手軽に 4/8bit で載せる・QLoRA | Hugging Face transformers + bitsandbytes（NF4）＋ PEFT | 較正不要で読込時に量子化。学習できるのは追加パラメータのみ |
| LLM の 4bit 配布（精度優先） | GPTQModel（GPTQ・AWQ）／llm-compressor | AutoGPTQ・AutoAWQ は archive 済み。後継へ |
| ローカル/CPU で LLM 推論 | llama.cpp の GGUF（Q4_K_M 等） | 量子化は 16/32bit 元モデルから。imatrix で損失低減 |
| 新しい層の QAT を研究で試す | torchao QAT／Brevitas | torchao は `QATConfig`（現状 Int4 weight-only 中心）。Brevitas は PTQ・QAT 両対応で活発 |
| FP4 の概念説明 | MXFP4（OCP MX，32要素・E8M0）／NVFP4（16要素・E4M3＋FP32 テンソルスケール） | ブロック単位スケールという点で per-group と同発想。スケール型と要素型が違う |
| 進め方（較正・感度） | 代表的な較正データ（NNCF で約300），敏感な層は除外/精度制御（NNCF `ignored_scope`・ORT デバッグ） | 出典: NNCF・ORT 公式 docs |

載せない（確認できず/注意）: 「2.10 で削除」の断定，TensorRT の implicit quantization 非推奨，AMMO 旧名，K-quant の内部方式，fake_quantize 関数の詳細，TensorRT・PyTorch が感度分析を推奨するという主張。
