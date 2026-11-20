"""参考文献・公式ドキュメントへのハイパーリンクを pptx の run 単位で埋め込む（文字は変えない）。

LINKS: (正規表現, URL, 確認の出所, 適用範囲)
 適用範囲: "all" = 出典欄・補足・S40/S47/S48/S50 など全ての文字，"bare" = S40 の表と出典欄，補足「原典を読むときの注意」の表だけ
リンクは「確認済み」のものだけ。arXiv ID が引用ノートで未確認の文献（AdaRound，LLM.int8()，SmoothQuant，AWQ，QLoRA）と，
URL が確認結果にないもの（llm-compressor，vLLM，PEFT）は文字のまま。
"""
import re
from copy import deepcopy

from pptx.text.text import _Run

CIT = "引用ノート 2026-11-13-quantization-study-citations.md"
TOOLS = "tools/practice_tools_verified.md"
EXM = "既存資料の調査 2026-11-13-quantization-study-existing-materials.md（ページ内容は未確認）"
ARX = "https://arxiv.org/abs/"

LINKS = [
    # --- 論文（引用ノート）---
    (r"\[Nagel\+(?:, arXiv2021)?\]", ARX + "2106.08295", f"{CIT} ファイル一覧: arXiv:2106.08295v1（PDF 表紙）", "all"),
    (r"\[Krishnamoorthi, arXiv2018\]", ARX + "1806.08342", f"{CIT} ファイル一覧: arXiv:1806.08342v1（PDF 表紙）", "all"),
    (r"(?:整数演算のみの推論 \[Jacob\+, CVPR2018\]|Jacob\+ \[CVPR2018\])", ARX + "1712.05877", f"{CIT} 付録C: Jacob+ = CVPR 2018（1712.05877）", "all"),
    (r"\[Bengio\+, arXiv2013\]", ARX + "1308.3432", f"{CIT} ファイル一覧: arXiv:1308.3432v1（PDF 表紙）", "all"),
    (r"BRECQ \[Li\+, ICLR2021\]", ARX + "2102.05426", f"{CIT} ファイル一覧: arXiv:2102.05426v2（PDF 表紙）", "all"),
    (r"GPTQ \[Frantar\+, ICLR2023\]", ARX + "2210.17323", f"{CIT} ファイル一覧: arXiv:2210.17323v2（PDF 表紙）", "all"),
    (r"(?:FP8 \[Micikevicius\+, arXiv2022\]|FP8 論文)", ARX + "2209.05433", f"{CIT} ファイル一覧: arXiv:2209.05433v2（PDF 表紙）", "all"),
    (r"PTQ4ViT \[Yuan\+, ECCV2022\]", ARX + "2111.12293", f"{CIT} 付録C: PTQ4ViT = ECCV 2022（2111.12293）", "all"),
    (r"Q-Diffusion \[Li\+, ICCV2023\]", ARX + "2302.04304", f"{CIT} 付録C: Q-Diffusion = ICCV 2023（2302.04304）", "all"),
    (r"Bengio(?= は)", ARX + "1308.3432", f"{CIT} ファイル一覧: arXiv:1308.3432v1", "bare"),
    (r"BRECQ", ARX + "2102.05426", f"{CIT} ファイル一覧: arXiv:2102.05426v2", "bare"),
    (r"GPTQ(?!Model)", ARX + "2210.17323", f"{CIT} ファイル一覧: arXiv:2210.17323v2", "bare"),
    (r"PTQ4ViT", ARX + "2111.12293", f"{CIT} 付録C: 2111.12293", "bare"),
    (r"Q-Diffusion", ARX + "2302.04304", f"{CIT} 付録C: 2302.04304", "bare"),
    # --- ツール・公式ドキュメント（practice_tools_verified.md の確認済み URL）---
    (r"torch\.ao\.quantization", "https://docs.pytorch.org/docs/2.15/quantization.html", f"{TOOLS} §1", "tools"),
    (r"torchao", "https://github.com/pytorch/ao", f"{TOOLS} §1（pytorch/ao README）", "tools"),
    (r"ONNX Runtime|ORT", "https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html", f"{TOOLS} §2", "tools"),
    (r"NNCF", "https://github.com/openvinotoolkit/nncf", f"{TOOLS} §2", "tools"),
    (r"TensorRT", "https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/quantized-types-workflows.html", f"{TOOLS} §3", "tools"),
    (r"NVIDIA Model Optimizer（ModelOpt", "https://github.com/NVIDIA/Model-Optimizer", f"{TOOLS} §3", "tools"),
    (r"bitsandbytes", "https://huggingface.co/docs/transformers/main/en/quantization/bitsandbytes", f"{TOOLS} §4", "tools"),
    (r"HF docs", "https://huggingface.co/docs/transformers/main/en/quantization/selecting", f"{TOOLS} §4（Choose a method）", "tools"),
    (r"GPTQModel", "https://github.com/ModelCloud/GPTQModel", f"{TOOLS} §5", "tools"),
    (r"llama\.cpp", "https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md", f"{TOOLS} §5", "tools"),
    (r"AutoGPTQ", "https://github.com/AutoGPTQ/AutoGPTQ", f"{TOOLS} §5", "tools"),
    (r"AutoAWQ", "https://github.com/casper-hansen/AutoAWQ", f"{TOOLS} §5", "tools"),
    (r"Brevitas", "https://github.com/Xilinx/brevitas", f"{TOOLS} §6", "tools"),
    (r"OCP MX Spec v1\.0 Table 1", "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf", f"{TOOLS} §7", "tools"),
    (r"Introducing NVFP4", "https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/", f"{TOOLS} §7", "tools"),
    # --- 実践編 ③〜⑧（practical_api_verified.md の確認済み URL．適用範囲 "prac"）---
    (r"TensorRT Best Practices", "https://docs.nvidia.com/deeplearning/tensorrt/latest/performance/best-practices.html", "practical_api_verified.md §A6", "prac"),
    (r"PyTorch Profiler レシピ", "https://docs.pytorch.org/tutorials/recipes/recipes/profiler_recipe.html", "practical_api_verified.md §A2", "prac"),
    (r"ONNX Runtime 量子化", "https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html", f"{TOOLS} §2", "prac"),
    (r"OpenVINO NNCF 基本フロー", "https://docs.openvino.ai/2026/openvino-workflow/model-optimization-guide/quantizing-models-post-training/basic-quantization-flow.html", f"{TOOLS} §2", "prac"),
    (r"torchao quant_api\.py", "https://github.com/pytorch/ao/blob/main/torchao/quantization/quant_api.py", "practical_api_verified.md §A1", "prac"),
    (r"torchao README", "https://github.com/pytorch/ao/blob/main/README.md", "practical_api_verified.md §A1", "prac"),
    (r"Lightning precision ガイド", "https://lightning.ai/docs/pytorch/stable/common/precision_intermediate.html", "practical_api_verified.md §A3", "prac"),
    (r"BitsandbytesPrecision API", "https://lightning.ai/docs/pytorch/stable/api/lightning.pytorch.plugins.precision.BitsandbytesPrecision.html", "practical_api_verified.md §A3", "prac"),
    (r"Transformers bitsandbytes ガイド", "https://huggingface.co/docs/transformers/main/en/quantization/bitsandbytes", "practical_api_verified.md §A4", "prac"),
    (r"PEFT 量子化ガイド", "https://huggingface.co/docs/peft/main/en/developer_guides/quantization", "practical_api_verified.md §A4", "prac"),
    (r"Transformers v5 移行ガイド", "https://github.com/huggingface/transformers/blob/main/MIGRATION_GUIDE_V5.md", "practical_api_verified.md §A4", "prac"),
    (r"QLoRA 論文(?: abstract)?", "https://arxiv.org/abs/2305.14314", "practical_api_verified.md §A5（arXiv API で abstract 確認）", "prac"),
    # --- さらに学ぶ（既存資料の調査ノートに記載の URL）---
    (r"MIT 6\.5940 EfficientML\.ai", "https://hanlab.mit.edu/courses/2024-fall-65940", EXM, "tools"),
    (r"CUHK CMSC5743 Mo03", "https://www.cse.cuhk.edu.hk/~byu/CMSC5743/2024Fall/slides/Mo3-quant.pdf", EXM, "tools"),
    (r"Quantization in Depth", "https://www.deeplearning.ai/short-courses/quantization-in-depth/", EXM, "tools"),
    (r"Poznanski", "https://arikpoz.github.io/posts/2025-04-16-neural-network-quantization-in-pytorch", EXM, "tools"),
    (r"joisino", "https://speakerdeck.com/joisino/shen-ceng-moderunogao-su-hua", EXM, "tools"),
    (r"PFN「LLMと低精度数値表現", "https://speakerdeck.com/pfn/20240508-hpckenkyukai-pfn-llm", EXM, "tools"),
]

SRC_TOP = 6382512
BARE_SLIDES = ("手法の分類表", "補足: 原典を読むときの注意")
PRAC_SLIDES = ("実践編 ③: 全体の流れ", "実践編 ④: どこを量子化するか", "実践編 ⑤: どの方式を選ぶか", "実践編 ⑥: PyTorch (torchao)",
               "実践編 ⑦: PyTorch Lightning", "実践編 ⑧: Hugging Face")
TOOL_SLIDES = ("実践編 ①: 目的別ツール早見表", "実践編 ②: 進め方", "さらに学ぶ・質疑")


def _scopes(slide_title, in_source, table):
    sc = {"all"}
    if slide_title in BARE_SLIDES:
        sc.add("bare")
    if slide_title in TOOL_SLIDES:
        sc.add("tools")
    if slide_title in PRAC_SLIDES:
        sc.add("prac")
    return sc


def _link_paragraph(p, scopes, slide_no, report):
    for r in list(p.runs):
        text = r.text
        if not text:
            continue
        hits = []
        for pat, url, src, scope in LINKS:
            if scope not in scopes:
                continue
            for m in re.finditer(pat, text):
                if not any(m.start() < e and s < m.end() for s, e, *_ in hits):
                    hits.append((m.start(), m.end(), url, src))
        if not hits:
            continue
        hits.sort()
        pieces, pos = [], 0
        for s, e, url, src in hits:
            if s > pos:
                pieces.append((text[pos:s], None))
            pieces.append((text[s:e], url))
            pos = e
        if pos < len(text):
            pieces.append((text[pos:], None))
        elm = r._r
        for t, url in pieces:
            new = deepcopy(elm)
            new.find("{http://schemas.openxmlformats.org/drawingml/2006/main}t").text = t
            elm.addprevious(new)
            if url:
                _Run(new, p).hyperlink.address = url
                report.append((slide_no, t, url))
        elm.getparent().remove(elm)


def apply_links(prs, report_path):
    report = []
    for no, slide in enumerate(prs.slides, 1):
        title = slide.shapes.title.text if slide.shapes.title is not None else ""
        for sh in slide.shapes:
            if sh.has_text_frame:
                in_src = bool(sh.top and sh.top >= SRC_TOP - 1000)
                sc = _scopes(title, in_src, False)
                if in_src:
                    sc = sc | {"bare"} if title in BARE_SLIDES else sc
                    if title in TOOL_SLIDES:
                        sc.add("tools")
                for p in sh.text_frame.paragraphs:
                    _link_paragraph(p, sc, no, report)
            elif sh.has_table:
                sc = _scopes(title, False, True)
                for row in sh.table.rows:
                    for c in row.cells:
                        for p in c.text_frame.paragraphs:
                            _link_paragraph(p, sc, no, report)
    srcs = {}
    for pat, url, src, scope in LINKS:
        srcs[url] = src
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# pptx 内のリンク一覧（自動生成: tools/links.py）\n\n")
        f.write("リンクは確認済みのものだけ。arXiv ID が引用ノートで未確認の文献（AdaRound，LLM.int8()，SmoothQuant，AWQ，QLoRA）と，確認結果に URL がないもの（llm-compressor，vLLM，PEFT）は文字のまま。\n\n")
        f.write(f"リンク数: {len(report)}\n\n| スライド | 表示文字 | URL | 確認の出所 |\n|---|---|---|---|\n")
        for no, t, url in report:
            f.write(f"| {no} | {t} | {url} | {srcs.get(url, '')} |\n")
    return report
