"""実践編の追加 6 枚（実践編 ③〜⑧）。build_final.py の「実践編 ②: 進め方」の直後から呼ぶ:
    import practical_slides; practical_slides.add(globals())
ns には build_final.py の名前空間（d, table, figure, lead_text, reg, S5 ...）を渡す。
コードはすべて「公式ドキュメント準拠・未実行」（2026-11-20 ユーザー指示）。確認の出所は tools/practical_api_verified.md。
ノートは tools/notes_practical.json（キー "1"〜"6" = 追加順）。apply_notes_final.py が新しい枚番号へ割り当てる。
"""
import json
import os

from pptx.dml.color import RGBColor
from pptx.util import Emu

NOTES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes_practical.json"), encoding="utf-8")) if os.path.exists(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes_practical.json")) else {}
N_NEW = 6
UNRUN = "公式ドキュメント準拠・未実行"
PROF = "公式: PyTorch Profiler レシピ"
RED = RGBColor(0xC0, 0x39, 0x2B)


def add(ns):
    d, table, figure, lead_text, reg = ns["d"], ns["table"], ns["figure"], ns["lead_text"], ns["reg"]
    S5, FIG, LEFT, FULL_W, BODY_TOP, SRC_TOP = ns["S5"], ns["FIG"], ns["LEFT"], ns["FULL_W"], ns["BODY_TOP"], ns["SRC_TOP"]
    L_TITLEONLY, _tag_runs = ns["L_TITLEONLY"], ns["_tag_runs"]
    nt = lambda k: NOTES.get(str(k), "")  # noqa: E731

    # ---------- ③ 全体の流れ ----------
    figure("実践編 ③: 全体の流れ",
           ["前の 2 枚（道具・進め方）から，自分のコードでの判断と実装へ"],
           f"{FIG}/f-prac-flow.png", nt(1),
           "参考（公式）: TensorRT Best Practices，PyTorch Profiler レシピ，ONNX Runtime 量子化，OpenVINO NNCF 基本フロー／この 5 段は複数の資料からの発表者の整理で，単一の公式手順ではない（最初に広く量子化して敏感な層を戻す方法もある）",
           S5, 1.0, lead_size=22)

    # ---------- ④ どこを量子化するか ----------
    s = d._new(L_TITLEONLY)
    s.shapes.title.text = "実践編 ④: どこを量子化するか"
    _tag_runs(s.shapes.title.text_frame._txBody)
    top = BODY_TOP
    h_img = 2750000
    d._place_image(s, f"{FIG}/f-prac-where.png", LEFT, top, FULL_W, h_img)
    top += h_img + 40000
    wl, wr, gap = 4800000, 6600000, 178443
    d.code(s, ["for n, m in model.named_modules():",
               "    k = sum(p.numel() for p in",
               "        m.parameters(recurse=False))",
               "    if k: print(n, k)"],
           LEFT, top, wl, size=16, highlight={0}, label="1・2 構造と数（公式準拠・未実行）", label_size=15)
    d.code(s, ["from torch.profiler import profile, ProfilerActivity",
               "acts = [ProfilerActivity.CPU]  # GPU は CUDA も",
               "with profile(activities=acts) as prof:",
               "    model(x)",
               "print(prof.key_averages().table(",
               "    sort_by=\"cpu_time_total\", row_limit=10))"],
           LEFT + wl + gap, top, wr, size=16, highlight={2}, label="3 処理時間（公式ドキュメント準拠・未実行）", label_size=15)
    d.source(s, "公式: PyTorch Profiler レシピ．named_modules は PyTorch 標準 API／コードは書き方の例（" + UNRUN + "）／図の数値・出力は架空の例（実測ではない）／候補の選び方は発表者の解釈")
    d._notes(s, nt(2))
    d.main_count += 1
    reg("実践編 ④: どこを量子化するか", S5, 2.0)

    # ---------- ⑤ どの方式を選ぶか ----------
    table("実践編 ⑤: どの方式を選ぶか",
          ["実践編 ④ で決めた対象に，どの設定を当てるか（判断の目安）"],
          [["決めること", "判断の目安", "注意・既存の枚との対応"],
           ["メモリ削減", "重みだけ量子化（Weight-only）．活性は動かさないので較正は不要", "速度は保証されない"],
           ["演算も高速化", "活性も量子化（W+A，較正が必要）．実機の INT8 演算と kernel を調べて測る", "演習④で見たように，速さは kernel 次第"],
           ["INT8 か INT4 か", "まず INT8．INT4 は粒度を細かく（per-channel・group）", "演習②で見たように，4bit は粒度が効く"],
           ["PTQ か QAT か", "まず PTQ．維持できなければ QAT", "QAT は学習の手間が増える"],
           ["QLoRA は別物", "凍結した 4bit ベース + LoRA を学習．QAT とは別の枠組み", "原典: QLoRA abstract／整理は解釈"]],
          [1.9, 4.6, 3.7], nt(3),
          "原典: QLoRA 論文 abstract（arXiv 2305.14314）／公式: ONNX Runtime 量子化（CPU は S8S8+QDQ から）／選び方の整理は発表者の解釈（演習の傾向は 45 枚目の確認項目）．実測値は使わない",
          S5, 2.0, size=17, row_h=600000, lead_size=22)

    # ---------- コード枚の共通 ----------
    def code_slide(title, lead, before, before_hl, after, after_hl, notes_k, before_label, after_label, bottom, source, minutes, wl=4100000, size=16, side=None):
        s = d._new(L_TITLEONLY)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        y = lead_text(s, [lead], 22)
        gap = 178443
        wr = FULL_W - wl - gap
        b1 = d.code(s, before, LEFT, y, wl, size=size, highlight=before_hl, label=before_label, label_color=RGBColor(0x55, 0x55, 0x55))
        b2 = d.code(s, after, LEFT + wl + gap, y, wr, size=size, highlight=after_hl, label=after_label)
        if side:
            d.textbox(s, side, LEFT, b1 + 70000, wl, 1100000, size=16)
        yb = b2 + 70000
        d.textbox(s, bottom, LEFT, yb, FULL_W, SRC_TOP - yb - 60000, size=16)
        d.source(s, source)
        d._notes(s, nt(notes_k))
        d.main_count += 1
        reg(title, S5, minutes)
        return s

    # ---------- ⑥ PyTorch (torchao) ----------
    code_slide("実践編 ⑥: PyTorch (torchao)",
               "④の分析と⑤の判断を，torchao の指定に写す（自分のモデルの例）",
               ["model = MyModel().eval()", "acc = evaluate(model)"], set(),
               ["import torch.nn as nn",
                "from torchao.quantization import (",
                "    quantize_, Int8WeightOnlyConfig)",
                "# 対象: nn.Linear で名前に mlp を含む層",
                "def only_mlp(module, fqn):",
                "    return (isinstance(module, nn.Linear)",
                "            and \"mlp\" in fqn)",
                "quantize_(model, Int8WeightOnlyConfig(),",
                "          filter_fn=only_mlp)"],
               {4, 5, 6, 7, 8}, 4, "Before", f"After（書き方の例・{UNRUN}）",
               "filter_fn は (module, fqn) を受け取り，True の層だけ変換（既定は nn.Linear のみ）．model は直接書き換わる．活性は動かさないので較正は不要．INT4 の GPU・dtype 制約と対応ハードウェアは公式で確認できていない → 要確認．速度が上がるかは想定で，測る",
               "公式: torchao quant_api.py，torchao README（確認 2026-11-20）／コードは書き方の例（" + UNRUN + "）／only_mlp と mlp が対象という前提は架空の例",
               2.0, wl=4000000, side="つながり\n④ 分析: mlp の Linear（架空）\n⑤ 判断: INT8 Weight-only")

    # ---------- ⑦ Lightning ----------
    code_slide("実践編 ⑦: PyTorch Lightning",
               "Trainer に量子化 plugin を渡す．モデルは configure_model の中で作る",
               ["trainer = Trainer(", "    precision=\"bf16-mixed\")"], set(),
               ["from lightning.pytorch.plugins import (",
                "    BitsandbytesPrecision)",
                "precision = BitsandbytesPrecision(",
                "    mode=\"nf4\", ignore_modules={\"lm_head\"})",
                "trainer = Trainer(plugins=precision)",
                "class MyModel(LightningModule):",
                "    def configure_model(self):",
                "        # この中でモデルを作る（公式の例）",
                "        self.model = ..."],
               {2, 3, 4, 6, 7}, 5, "Before（混合精度）", f"After（書き方の例・{UNRUN}）",
               "bf16-mixed は混合精度で，INT8/INT4 量子化ではない．置き換わるのは Linear 層で，ignore_modules で除外．mode は nf4・fp4・int8 など．CUDA と Linux のみ・experimental．16bit で 1 台に載るなら遅くなる恐れ（公式）．Trainer・LightningModule の import は公式例も省略．Lightning は学習の枠組みで，どのモデルも自動で量子化されるわけではない",
               "公式: Lightning precision ガイド，BitsandbytesPrecision API（確認 2026-11-20）．コードは書き方の例で，" + UNRUN + "．Fabric 側の import は未確認のため載せない",
               2.0, wl=3900000, side="precision=\"bf16-mixed\"\n= BFloat16 の混合精度\n= INT8/INT4 量子化ではない（公式）")

    # ---------- ⑧ Hugging Face ----------
    code_slide("実践編 ⑧: Hugging Face",
               "from_pretrained に BitsAndBytesConfig を渡して 4bit で読む（VLM も同じ形の想定）",
               ["from transformers import (",
                "    AutoModelForImageTextToText)",
                "model = (",
                "  AutoModelForImageTextToText",
                "  .from_pretrained(model_id,",
                "      device_map=\"auto\"))"], set(),
               ["import torch",
                "from transformers import (",
                "    AutoModelForImageTextToText, BitsAndBytesConfig)",
                "cfg = BitsAndBytesConfig(",
                "    load_in_4bit=True, bnb_4bit_quant_type=\"nf4\",",
                "    bnb_4bit_compute_dtype=torch.bfloat16)",
                "model = AutoModelForImageTextToText.from_pretrained(",
                "    model_id, quantization_config=cfg,",
                "    device_map=\"auto\")",
                "print(model.get_memory_footprint())"],
               {2, 3, 4, 5, 7, 9}, 6, "Before", f"After（書き方の例・{UNRUN}）",
               "公式: 4bit で重みメモリ約 1/4（量子化されない層があれば全体では 1/4 にならない）．速度は上がるとは限らない．VLM のクラス・除外する部分は各モデルカードで確認．QLoRA は凍結した 4bit ベース + LoRA（QAT とは別，発表者の整理）",
               "公式: Transformers bitsandbytes ガイド，PEFT 量子化ガイド，Transformers v5 移行ガイド，QLoRA 論文 abstract（確認 2026-11-20）．コードは書き方の例で，" + UNRUN + "．Qwen 系 VLM の bnb 4bit 公式例は未確認",
               2.0, wl=4300000)
    assert len(d.prs.slides) >= N_NEW
