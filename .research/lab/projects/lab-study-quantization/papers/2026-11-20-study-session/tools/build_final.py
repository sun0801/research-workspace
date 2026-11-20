"""本番版（A案ベース）のスライドを作る。
使い方: pptvenv/bin/python build_final.py   （図は先に make_figs_a.py で作る。a_data.py は quantization_handson の .venv で実行）
出力: ../2026-11-20-quantization-study-final.pptx
"""
import json
import os
import sys

from pptx.util import Emu, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slidekit import (BODY_TOP, FULL_W, L_TITLEONLY, LEFT, SRC_TOP, Deck, _tag_runs)  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)  # papers/2026-11-20-study-session
P = os.path.dirname(os.path.dirname(os.path.dirname(SS)))  # lab-study-quantization project root... adjusted below
P = "/mnt/HDD10TB-2/aburatani/research-workspace/.research/lab/projects/lab-study-quantization"
FIG = f"{SS}/figures/final"
EXP = f"{P}/experiments/figures"
RES = "/mnt/HDD10TB-2/aburatani/quantization_handson/results"
M = json.load(open(f"{RES}/ptq_table.json"))["models"]
Q = {m: json.load(open(f"{RES}/qat_{m}.json"))["models"][m] for m in ("resnet18", "deit_tiny")}
SENS = json.load(open(f"{RES}/sensitivity.json"))

d = Deck()
_orig_notes = d._notes
d._notes = lambda s_, notes: _orig_notes(s_, notes.replace("，", "、").replace("．", "。") if notes else notes)  # ノートは「、。」（見本に合わせる）
SLIDES = []  # (番号, 節, タイトル, 分)
_orig_source = d.source
def _src(s_, text, left=LEFT, width=FULL_W - 800000):
    _orig_source(s_, text, left, width)
    if text and _tw(text, 12) > (width / 12700 - 16):  # 2 行になる長い出典は少し上げて下端切れを防ぐ
        s_.shapes[-1].top = Emu(SRC_TOP - 80000)


d.source = _src


def reg(title, sec, minutes):
    SLIDES.append((len(d.prs.slides), sec, title, minutes))


def _wlen(t):
    return sum(1.0 if ord(c) > 0x2E80 or ord(c) in range(0x2000, 0x2400) else 0.55 for c in t)


from PIL import ImageFont  # noqa: E402

_FONTS = {}


def _tw(text, size):
    """文字列の幅（pt）。Noto Sans CJK で実測する。"""
    key = round(size * 4)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", size * 4, index=0)
    return _FONTS[key].getlength(text) / 4


def lead_text(s, lines, size=24, top=BODY_TOP):
    avail = FULL_W / 12700 - 16
    n = sum(max(1, -(-int(_tw(t, size) * 1.04) // int(avail))) for t in lines)
    h = int(n * size * 1.3 * 12700 + 40000)
    d.textbox(s, "\n".join(lines), LEFT, top, FULL_W, h, size=size)
    return top + h + 60000


def pre_items(items):
    """数式・補助文を縦に並べる。items: ("eq", latex, size) / ("txt", text, size) / ("lab", label, latex, size)"""
    def run(s, top):
        for it in items:
            if it[0] == "eq":
                h = d.equation(s, it[1], LEFT, top, FULL_W, it[2])
                top += h + 40000
            elif it[0] == "txt":
                top = lead_text(s, [it[1]], it[2], top) - 60000
            else:  # lab: 左に見出し，右に左寄せの式
                lw = 3000000
                d.textbox(s, it[1], LEFT, top, lw, 460000, size=24)
                h = d.equation(s, it[2], LEFT + lw, top, FULL_W - lw, it[3], align="left")
                top += max(h, 460000) + 30000
        return top + 60000
    return run


def figure(title, lead, img, notes, source, sec, minutes, caption="", lead_size=24, pre=None, cap_h=420000):
    """文字は上，図は下。"""
    s = d._new(L_TITLEONLY)
    s.shapes.title.text = title
    _tag_runs(s.shapes.title.text_frame._txBody)
    top = lead_text(s, lead, lead_size) if lead else BODY_TOP
    if pre:
        top = pre(s, top)
    cap_h = cap_h if caption else 0
    bottom = SRC_TOP - 40000
    d._place_image(s, img, LEFT, top, FULL_W, bottom - top - cap_h)
    if caption:
        d.textbox(s, caption, LEFT, bottom - cap_h, FULL_W, cap_h, size=16)
    d.source(s, source)
    d._notes(s, notes)
    d.main_count += 1
    reg(title, sec, minutes)
    return s


def table(title, lead, rows, widths, notes, source, sec, minutes, size=20, row_h=560000, highlight=None, pre=None, lead_size=24):
    s = d._new(L_TITLEONLY)
    s.shapes.title.text = title
    _tag_runs(s.shapes.title.text_frame._txBody)
    top = lead_text(s, lead, lead_size) if lead else BODY_TOP
    if pre:
        top = pre(s, top)
    nr, nc = len(rows), len(rows[0])
    gf = s.shapes.add_table(nr, nc, Emu(LEFT), Emu(top), Emu(FULL_W), Emu(row_h * nr))
    t = gf.table
    tot = sum(widths)
    for i, w in enumerate(widths):
        t.columns[i].width = Emu(int(FULL_W * w / tot))
    for i, row in enumerate(rows):
        t.rows[i].height = Emu(row_h)
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = str(v)
            for p in c.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.bold = i == 0 or bool(highlight and (i, j) in highlight)
            _tag_runs(c.text_frame._txBody)
    d.source(s, source)
    d._notes(s, notes)
    d.main_count += 1
    reg(title, sec, minutes)
    return s


def bullets(title, items, notes, source, sec, minutes):
    s = d.bullets(title, items, notes=notes, source=source)
    reg(title, sec, minutes)
    return s


def section(title, sub, notes, sec, minutes):
    s = d.section(title, sub, notes=notes)
    reg(title, sec, minutes)
    return s


LOG = "結果ログ"  # 2026-11-13-quantization-study 実験ログ
S0, S1, S2, S3, S4, S5 = "0 導入", "1 数値表現と一様量子化", "2 粒度と外れ値", "3 活性と較正", "4 PTQ・QAT・手法", "5 まとめ"
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402

# ---- 説明用の計算例（実測ではない）: 範囲 [-1.0, 3.0]，4bit 非対称。コードで計算して確かめる ----
_LO, _HI, _B = -1.0, 3.0, 4
CS = (_HI - _LO) / (2 ** _B - 1)
CZ = round(-_LO / CS)
assert abs(CS - 4 / 15) < 1e-12 and CZ == 4


def _qdq(x):
    q = min(max(round(x / CS) + CZ, 0), 2 ** _B - 1)
    return q, CS * (q - CZ)


assert _qdq(0.5)[0] == 6 and abs(_qdq(0.5)[1] - 0.5333) < 1e-3 and abs(abs(_qdq(0.5)[1] - 0.5) - 0.0333) < 1e-3
assert round(3.2 / CS) + CZ == 16 and _qdq(3.2)[0] == 15 and abs(_qdq(3.2)[1] - 2.9333) < 1e-3 and abs(3.2 - _qdq(3.2)[1] - 0.2667) < 1e-3
assert abs(CS / 2 - 0.1333) < 1e-3 and abs(0.5 / CS - 1.875) < 1e-9

EXPF = f"{EXP}/2026-11-20-final"
CALC = "説明用の計算例（実測ではない．範囲 [−1.0, 3.0]，4bit 非対称，s = 4/15，z = 4．コードで計算して確認）"


def exercise(title, top, cmds, points, notes, source, sec, minutes):
    """演習: 上に1行，コマンドの枠，結果で見るポイント1〜2行。"""
    s = d._new(L_TITLEONLY)
    s.shapes.title.text = title
    _tag_runs(s.shapes.title.text_frame._txBody)
    y = lead_text(s, [top], 24)
    h = int((len(cmds) * 20 * 1.45 + 24) * 12700)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(LEFT), Emu(y), Emu(FULL_W), Emu(h))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x2B, 0x2F, 0x36)
    box.line.fill.background()
    box.adjustments[0] = 0.06
    tf = box.text_frame
    tf.word_wrap = True
    from pptx.enum.text import PP_ALIGN as _A
    for k, c in enumerate(cmds):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = _A.LEFT
        r = p.add_run()
        r.text = c
        r.font.size = Pt(20)
        r.font.color.rgb = RGBColor(0xE8, 0xE8, 0xE8)
    _tag_runs(tf._txBody)
    for r in tf._txBody.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}r"):
        for t in ("latin", "ea"):
            el = r.find("{http://schemas.openxmlformats.org/drawingml/2006/main}rPr").find("{http://schemas.openxmlformats.org/drawingml/2006/main}" + t)
            el.set("typeface", "DejaVu Sans Mono")
    y += h + 150000
    d.textbox(s, "結果で見るポイント", LEFT, y, FULL_W, 450000, size=24, bold=True, color=RGBColor(0xC0, 0x39, 0x2B))
    lead_text(s, points, 24, y + 450000)
    d.source(s, source)
    d._notes(s, notes)
    d.main_count += 1
    reg(title, sec, minutes)
    return s


def two_tables(title, lead, t1, w1, t2, w2, notes, source, sec, minutes, size=16, row_h=470000, gap=1):
    s = d._new(L_TITLEONLY)
    s.shapes.title.text = title
    _tag_runs(s.shapes.title.text_frame._txBody)
    top = lead_text(s, lead) if lead else BODY_TOP
    for rows, widths in ((t1, w1), (t2, w2)):
        nr, nc = len(rows), len(rows[0])
        t = s.shapes.add_table(nr, nc, Emu(LEFT), Emu(top), Emu(FULL_W), Emu(row_h * nr)).table
        tot = sum(widths)
        for i, w in enumerate(widths):
            t.columns[i].width = Emu(int(FULL_W * w / tot))
        for i, row in enumerate(rows):
            t.rows[i].height = Emu(row_h)
            for j, v in enumerate(row):
                c = t.cell(i, j)
                c.text = str(v)
                for p in c.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(size)
                        r.font.bold = i == 0
                _tag_runs(c.text_frame._txBody)
        top += row_h * nr + 260000 * gap + (row_h // 2 if nr > 3 else 0)
    d.source(s, source)
    d._notes(s, notes)
    d.main_count += 1
    reg(title, sec, minutes)
    return s


LOGS = "本環境の実測: 結果ログ"

# ================= 0 導入 (10分) =================
d.title_slide("量子化入門: 基礎から積み上げる", "油谷（名工大 玉木・丁研）\n2026-11-20 研究室勉強会",
              notes="今日は量子化の勉強会です．最初に「こんなときに困る」という場面を三つ見て，それに答えられるように，数値表現から順に積み上げます．前半は式と演習で基礎を固め，後半は PTQ と QAT，外れ値への対策，そして実際に速くなるのかを見ます．最後は，自分のコードで使うときの道具と進め方です．90分，よろしくお願いします．")
reg("量子化入門", S0, 0.5)
section("0. 導入", "困りごと／今日の地図", "最初の10分で，困りごと，今日のゴールと地図，そして一番大事な注意を共有します．", S0, 0.3)

figure("困りごと1: 14B が載らない",
       ["14B のモデルを 16GB の GPU に載せたい → FP16 の重みだけで 28GB（14B × 2 byte）"],
       f"{FIG}/memory_14b.png",
       "一つ目の困りごとです．140億パラメータの LLM を16GBの GPU で動かしたいとします．FP16では1パラメータ2byteなので重みだけで28GBあり，16GBに載りません．1byteにすると14GB，0.5byte，つまり4bit にすると7GBです．ただし重みの保存だけの計算で，計算途中のテンソルや KV cache は別に要ります．この数字は説明用の計算例で，実測ではありません．",
       "説明用の計算例: 14B × 2 / 1 / 0.5 byte（実測ではない）．重みの保存のみ，計算途中のメモリは含まない", S0, 1.5)

table("困りごと2・3: エッジと速度",
      ["2 エッジで動かしたい，3 速くしたい．3 は演習④の結果を先に一部見る"],
      [["困りごと", "何が言えるか", "出所"],
       ["2 エッジで動かしたい", "8bit でサイズ 1/4，データ移動 4 倍効率，典型 2〜3 倍高速（著者らの記述）", "原典: Krishnamoorthi の解説論文（2018）§1"],
       ["3 速くしたい", "ResNet18 INT8（FX）: 約0.69倍の遅延，速い", "本環境の実測 §2-5"],
       ["", "DeiT-Tiny 重みのみ INT8: 約10%遅い，動的: 約16倍遅い", "本環境の実測 §2-5"]],
      [2.8, 6.6, 2.4],
      "二つ目はエッジ実行です．Krishnamoorthi の解説論文（2018）は，8bit化でサイズ4分の1，データ移動4倍効率，典型的に2から3倍の高速化と述べていますが，これは原典の記述です．三つ目は速くしたいです．先に演習④の結果を一部だけ見せます．ResNet18 の INT8 は速くなりましたが，DeiT-Tiny の重みのみ INT8 は約10%遅く，動的 INT8 は約16倍遅くなりました．量子化すれば速いとは限りません．理由は演習④で説明します．共有マシンでの測定で雑音があります．",
      "原典: [Krishnamoorthi, arXiv2018] §1／本環境の実測: 結果ログ §2-5（CPU 8 スレッド，batch 32，中央値，実際の低精度実行）", S0, 2.0, size=18, row_h=640000)

bullets("今日のゴール: 困りごとに答える",
        ["一様量子化を式とコードで説明する", "重みと活性の精度を CNN と ViT で測る", "自分のモデルへ移す判断基準を持つ",
         "PTQ（再学習なし）・QAT・外れ値対策", "「量子化すれば速い」とは限らない"],
        "困りごとに答えるための今日のゴールは五つです．一つ目，scale と zero-point を使った一様量子化を，式とコードで説明できること．二つ目，重みだけ，重みと活性の量子化で精度がどう落ちるかを，ResNet18 と DeiT-Tiny で測って読めること．三つ目，自分のモデルに移すときの判断基準を持つこと．四つ目，PTQ と QAT の違いと外れ値対策の考え方を，分類表の上で位置づけられること．五つ目，量子化すれば速くなるとは限らない理由を説明できること．",
        "本日の到達目標（発表者の構成）", S0, 1.2)

figure("重みと活性",
       ["量子化する対象は 2 つ: 重みと活性（activation）"],
       f"{FIG}/f-weight-activation.png",
       "ここで言葉を一つ決めます．量子化の対象は，重みと活性の二つです．重みは学習で決まる固定のパラメータです．活性，英語で activation は，入力ごとに変わる，層から層へ流れる値で，中間出力や特徴マップのことです．ReLU や GELU のような活性化関数とは別物です．W8A8 の A は，この活性です．重みは固定なので範囲が最初から分かりますが，活性は入力で変わるので，範囲を事前に知れません．そこで，あとで出てくる較正が要ります．",
       "原典: 用語は[Nagel+, arXiv2021] §2 の用法，W8A8 の A／発表者の整理（図は説明用の概念図）", S0, 1.2)

figure("今日の積み上げ地図",
       ["基礎から順に積み上げる，演習①〜③は fake-quant，④は実際の低精度実行"],
       f"{FIG}/a-stack-map.png",
       "今日は，階段を一段ずつ上がります．数値表現，一様量子化，粒度，較正，そして手法．演習は，一様量子化で①，粒度で②，較正で③，最後に手法の章で④です．①から③は fake-quant といって，誤差を模擬するだけの演習です．④だけが実際に低ビットで動かす演習です．この違いは次のスライドで説明します．分からなくなったら一段戻って聞いてください．",
       "本日の構成（発表者）", S0, 1.5)

figure("fake-quant と実際の低精度実行",
       ["fake-quant の精度の結果は，高速化・省メモリと結び付けない"],
       f"{FIG}/f-fakequant-vs-real.png",
       "いちばん大事な区別です．演習①②③は fake-quant です．値を量子化してすぐ元のスケールに戻し，計算は FP32 のまま行います．精度への影響は分かりますが，速くもならず，メモリも減りません．演習④は実際の低精度実行で，低ビットで保存し，対応する kernel で計算します．サイズ，速度，メモリが本当に変わるかを見るのはこちらです．今日の精度の数字はすべて fake-quant で，速度の話は④の結果だけで行います．",
       "原典: [Nagel+, arXiv2021] §2.3（量子化シミュレーション）／呼称の区別は本演習の定義", S0, 1.8)

# ================= 1 数値表現と一様量子化 (18分) =================
section("1. 数値表現と一様量子化", "演習①", "ここから18分で，量子化の中身である式を押さえます．最後に演習①で，式の動きを手元で確かめます．", S1, 0.3)

table("数値表現とビット数",
      ["量子化 = 実数を少ない数の格子点に丸めること", "n bit で区別できるビット列は 2 の n 乗個（計算）",
       "別枠: 一様でない数値形式 FP8（E4M3・E5M2）・NF4 は補足で紹介"],
      [["形式", "ビット数", "ビット列の数", "格子の間隔"],
       ["FP32", "32", "約 43 億", "不均一（浮動小数点）"],
       ["FP16", "16", "65,536", "不均一（浮動小数点）"],
       ["INT8", "8", "256", "等間隔"],
       ["INT4", "4", "16", "等間隔"]],
      [1.2, 1.2, 1.6, 2.6],
      "量子化とは，連続的な実数を，少ない数の格子点に丸めて表すことです．n ビットなら区別できるビット列は2のn乗個です．FP32 なら約43億，FP16 なら65,536，INT8 なら256，INT4 ならたったの16個です．浮動小数点は値によって間隔が違いますが，整数は等間隔です．今日の主役は，この等間隔の格子，つまり一様量子化です．FP8 や NF4 のように間隔が一様でない形式は，補足に表があります．FP8 は指数を持つので，0の近くは細かく遠くは粗くなる8ビットの浮動小数点です．NF4 は重みの分布に合わせて格子を不均等にした4ビットです．今日は紹介だけにとどめます．",
      "説明用の計算例（2 の n 乗，FP32 は 2 の 32 乗 ≈ 43 億）／別枠: FP8 [Micikevicius+, arXiv2022]，NF4 QLoRA [Dettmers+, NeurIPS2023]", S1, 1.7)

figure("量子化は段階の番号で記録する",
       ["連続値を，最も近い段階の「番号」に丸めて記録する．読み戻すと少しずれる"],
       f"{FIG}/f-steps-numbers.png",
       "量子化は，5段階評価に似ています．本当の満足度が3.3でも，記録するのは「3」という番号です．下の図は4bit，つまり16段階の例で，範囲はマイナス1.0から3.0です．青い0から15は値ではなく，段階の番号です．その上の数字が，その番号が表す実数です．実数の0が来る番号は4です．範囲の端が−1.07と2.93なのは，0を誤差なく表すために4番に置いたためです．16段階しかないので，間の値は丸められます．",
       "説明用のたとえ（5 段階評価）と" + CALC, S1, 2.2)

table("例で手順を追う: x = 0.5",
      ["0〜15 は値ではなく段階の番号．16 段階しかないので 0.5 は 0.533 に丸められる（誤差は最大 s/2 = 0.133）"],
      [["手順", "言葉", "数値"],
       ["① 段階の幅 s", "範囲 4.0 を 15 区間に分ける", "s = (3.0 − (−1.0)) / 15 = 0.267"],
       ["② 0 の番号 z", "実数 0 が来る番号", "z = round(1.0 / 0.267) = 4"],
       ["③ 記録する", "s で割って丸め，z を足す", "0.5 / (4/15) = 1.875 → 2，2 + 4 = 番号 6"],
       ["④ 読み戻す", "番号から z を引いて s を掛ける", "(6 − 4) × 0.267 = 0.533（誤差 0.033）"]],
      [1.8, 3.2, 4.4],
      "例で手順を追います．範囲はマイナス1.0から3.0，4bit です．まず段階の幅 s は，範囲の長さ4.0を15区間に分けて0.267．次に，実数の0が来る番号 z は4です．x が0.5なら，s で割って1.875，丸めて2，z を足して番号6として記録します．読み戻すときは，番号6から z を引いて s を掛け，0.533です．元の0.5との差0.033が丸め誤差で，最大でも s の半分，0.133です．",
      CALC, S1, 2.0, size=20, row_h=620000)

figure("式にすると",
       [],
       f"{FIG}/f-affine-grid.png",
       "さっきの手順を式にします．x を s で割って丸め，z を足し，q の下限と上限にクリップします．これが量子化です．戻すときは，q から z を引いて s を掛けます．s は段階の幅，z は0の番号，q は記録する番号，x ハットは読み戻した値です．非対称なら q は0から2の b 乗マイナス1，対称で符号付きなら z をゼロにして，マイナス2の b−1乗から2の b−1乗マイナス1です．対称のときの s は，絶対値の最大を q の上限で割ります．演習のコードはこの形です．原典では s は範囲から (b − a)/(n − 1) と決めます．なお q_min と q_max は整数側の範囲で，Nagel らの解説論文の q_min = −sz は実数側の限界で別のものです．",
       "原典: [Nagel+, arXiv2021] §2.2 式(4)(6)(7)，Jacob+ [CVPR2018] §2.1，§3／図: 説明用の計算例（実測ではない，範囲 [−1.0, 3.0]）", S1, 2.0,
       pre=pre_items([
           ("eq", r"q=\operatorname{clamp}\!\left(\operatorname{round}\!\left(\dfrac{x}{s}\right)+z,\ q_{\min},\ q_{\max}\right)", 30),
           ("eq", r"\hat{x}=s\,(q-z)", 30),
           ("lab", "非対称", r"q_{\min}=0,\quad q_{\max}=2^{b}-1", 26),
           ("lab", "対称・符号付き", r"z=0,\ q_{\min}=-2^{b-1},\ q_{\max}=2^{b-1}-1,\ s=\dfrac{\max|x|}{q_{\max}}", 24),
           ("txt", "s = 段階の幅，z = 0 の番号，q = 記録する番号，x̂ = 読み戻した値", 20)]))

figure("対称と非対称",
       ["対称: z = 0 に固定，非対称: z で範囲をずらし，片側の分布を無駄なく使う", "本演習: 重みは対称，活性は非対称（一般的な選択）"],
       f"{FIG}/a-sym-asym.png",
       "格子の置き方には二つあります．対称は z をゼロに固定します．計算が簡単ですが，ReLU のあとのように値が正にしかない分布では，負側の格子点が無駄になります．ここで言っているのは符号付きの対称です．非対称は z を持つので，範囲をずらして全部の格子点を使えます．ただし z を持つぶん，追加の計算が要ります．Nagel らの解説論文は，重みは対称，活性は非対称にするのが一般的な選択だと述べていて，今日の演習もこの組み合わせです．図は計算例で，範囲 0 から 6 のデータを 4bit で表したものです．",
       "原典: [Nagel+, arXiv2021] §2.2.1，§2.4.1，§3.5／図: 説明用の計算例（4bit，範囲 0〜6）", S1, 1.5)

figure("計算例: 丸め誤差とクリップ誤差",
       ["x = 0.5（範囲内）: 番号 6 → 0.533，丸め誤差 0.033（≤ s/2）",
        "x = 3.2（範囲外）: 12 + 4 = 16 → 15 にクリップ → 2.933，誤差 0.267"],
       f"{FIG}/f-round-clip-example.png",
       "同じ例で，誤差の二種類を見ます．範囲の内にある x が0.5は，番号6に丸められ，戻すと0.533で，誤差0.033は s の半分以下です．これが丸め誤差です．範囲の外の x が3.2は，s で割って12，z を足すと16ですが，番号の上限は15なので15にクリップされ，戻すと2.933で，誤差は0.267と大きくなります．これがクリップ誤差です．範囲の端は2.933で，これより外の値は端に押し込まれます．",
       CALC + "．式は[Nagel+, arXiv2021] §2.2", S1, 1.8, lead_size=22)

figure("丸め誤差とクリップ誤差のトレードオフ",
       ["範囲を広げる: クリップ誤差は減るが，scale が増えて丸め誤差が増える", "最適な範囲は両者の折り合い（較正で決める）"],
       f"{FIG}/a-round-clip.png",
       "範囲の決め方にはトレードオフがあります．範囲を広げれば，クリップ誤差は減りますが，scale が大きくなるので丸め誤差が増えます．逆に狭めると丸めは細かくなりますが，端の値が切れます．図は標準正規分布の4096個を4bit対称で量子化した計算例で，合計が最小になる範囲が2.5付近にあります．この折り合いをどう決めるかが，あとで出てくる較正の中身です．",
       "原典: [Nagel+, arXiv2021] §2.2／図: 説明用の計算例（N(0,1) 4096 個，seed 0，4bit 対称，範囲 [−c, c]）", S1, 1.5)

exercise("演習①: テンソル 1 つを量子化",
         "fake-quant（CPU，数秒）．環境は事前に作ってある．表が数秒で出れば準備完了",
         ["cd quantization_handson && source .venv/bin/activate", "python ex1_tensor.py                 # 動作確認（外れ値なし）",
          "python ex1_tensor.py --outlier 20    # 要素の 1 つを 20 にする"],
         ["SQNR（信号÷誤差，dB，大きいほど良い）は 8→2bit でどう下がるか", "外れ値 20 を入れると，同じビット数で SQNR がどう変わるか"],
         "演習①です．まず環境に入って，引数なしで ex1_tensor.py を実行します．数秒で SQNR の表が出れば準備完了です．GPU を使わない人は，演習②以降で device cpu と threads 8 を付けてください．誤差の指標 SQNR は，信号の大きさを誤差の大きさで割ってデシベルにしたもので，大きいほど誤差が小さいです．次に outlier 20 を付けて，同じビット数で誤差がどう変わるかを比べてください．手元で2分ほど時間を取ります．詰まったら手を挙げてください．",
         "本環境の実測: 結果ログ §2-4（ex1 は CPU で 2 秒）／コード: quantization_handson/ex1_tensor.py，手順: README", S1, 3.0)

figure("演習①の結果: 外れ値 1 つ",
       ["外れ値 1 つ（20）で SQNR が低下: 8bit 40.5→27.2 dB，4bit 15.5→2.6 dB"],
       f"{FIG}/a-ex1-sqnr.png",
       "演習①の結果です．青は標準正規分布の4096個，赤は同じデータの一つを20にしたものです．対称 per-tensor で，8bit では40.5dBが27.2dBに，4bit では15.5dBが2.6dBまで落ちます．理由は，範囲が外れ値で決まるので scale が大きくなり，ほかの大多数の値が粗い格子に載るからです．外れ値が一つあるだけで全体の精度が下がる，この現象が次の粒度の話につながります．合成データの結果で，実モデルの精度ではありません．",
       "本環境の実測: 演習①の出力（結果ログ §7-1，合成データ N(0,1) 4096 個，seed 0，対称 per-tensor），実モデルの精度ではない", S1, 2.0)

# ================= 2 粒度と外れ値 (17分) =================
section("2. 粒度と外れ値", "演習②", "次は粒度です．scale を何個持つかで，精度が大きく変わることを演習②で見ます．", S2, 0.3)

figure("粒度: scale を共有する単位",
       ["演習①: 外れ値 1 つで全体の精度が下がった → scale の持ち方（粒度）で対処する",
        "per-tensor / channel / group: 細かいほど精度は上がるが，scale が増える"],
       f"{FIG}/a-granularity.png",
       "演習①で，外れ値が一つあると全体の精度が下がることを見ました．その対処が粒度です．粒度とは，scale を共有する単位のことです．per-tensor はテンソル全体で一組，per-channel は出力チャネルごとに一組，per-group は，さらに入力側を64要素ずつに区切って一組持ちます．細かくするほど精度は上がりますが，保存する scale が増えます．図は4行8列の模式図で，同じ色が同じ scale を共有します．",
       "原典: [Nagel+, arXiv2021] §2.2.3／図: 説明用の概念図（4×8 の模式図，本演習の group は 64 要素）", S2, 2.1,
       lead_size=22, caption="図は 4×8 の模式図，本演習の group は 64 要素")

figure("なぜ細かくするのか: 原典の例",
       ["原典の結果（演習ではない）: 物差し 1 本だと MobileNet は壊れ，チャネルごとなら戻る", "重み 8bit のみ，ImageNet top-1 精度（0.001 = 全滅，1000 クラスの当てずっぽうと同じ）"],
       f"{FIG}/f-why-fine.png",
       "なぜ細かくするのか，原典の例です．重みだけを8bitにして ImageNet の top-1 を測りました．MobileNet は，テンソル単位つまり per-layer だと0.001，これは1000クラスを当てずっぽうで当てる確率と同じで，全滅です．per-channel にすると0.704まで戻ります．ResNet や Inception は per-layer でもほとんど落ちません．理由は，チャネル間で重みの範囲が100倍以上違うことがあり，1つの物差しだと小さいチャネルが0に丸められるからです．1メートル刻みの物差しで，ビルと蟻を測るようなものです．数字は原典の表記のまま小数です．",
       "原典: [Krishnamoorthi, arXiv2018] §3.1.3 Table 2，Jacob+ [CVPR2018] §3（範囲差 100 倍超）／たとえは説明用", S2, 2.3, lead_size=22)

figure("外れ値と細かくする代償",
       ["外れ値 1 つが全要素の精度を下げる → 細かくすると scale が増える（group 64・32bit の scale は 1 要素 0.5 bit）",
        "活性の per-channel が難しい理由: 足し合わせる向き = 入力チャネル"],
       f"{FIG}/f-fc-layer.png",
       "ここまでをまとめます．外れ値は全要素の精度を下げ，細かくすると scale が増えます．QLoRA の例では，32bit の scale を group size 64で持つと1パラメータあたり0.5bitです．もう一つ，活性の per-channel が難しい理由を，入力2，出力2の全結合層で見ます．行列積は入力チャネルの向きに足し合わせます．活性が per-tensor，重みが per-channel なら，scale を括弧の外に括り出して，整数のまま足し合わせられます．活性を per-channel にすると，入力チャネルごとに scale が違うので括り出せず，整数だけで計算できません．そこで，重みは細かく，活性は per-tensor が一般的です．",
       "原典: LLM.int8() §3，QLoRA §3（32/64 = 0.5 bit），[Nagel+, arXiv2021] §2.4.2／式: 説明用（2 入力・2 出力）", S2, 2.5, lead_size=22,
       pre=pre_items([("txt", "活性 per-tensor・重み per-channel: s を括り出せる", 22),
                      ("eq", r"y_1=s_x\,s_{w1}\,(a_1 b_{11}+a_2 b_{12})", 28),
                      ("txt", "活性 per-channel: 入力チャネルごとの s₁，s₂ が括り出せない", 22),
                      ("eq", r"y_1=s_{w1}\,(s_1 a_1 b_{11}+s_2 a_2 b_{12})", 28)]))

exercise("演習②: 重みだけを量子化",
         "fake-quant で重みのみ量子化し，精度を出す．目安: GPU 約 7 秒，CPU 約 13 秒（--device cpu）",
         ["python ex2_weight.py -m resnet18 -w 4 -g per_channel", "python ex2_weight.py -m resnet18 -w 4 -g per_tensor    # 粒度を変えて比べる",
          "# 余裕があれば: -g per_group，-w 8"],
         ["W4（重み 4bit）で per_tensor と per_channel の精度（acc）の差", "基準 FP32: ResNet18 93.45%，DeiT-Tiny 95.00%"],
         "演習②です．重みだけを fake-quant して，精度を測ります．まず ResNet18 の4bit per-channel を動かし，次に粒度を per_tensor に変えて比べます．余裕があれば per_group と8ビットも試してください．1回はGPUなら約7秒，CPUなら8スレッドで約13秒です．評価は CIFAR10 の test から seed で固定した2000枚で，FP32 の基準は ResNet18 が93.45%，DeiT-Tiny が95.00%です．各自2から3条件で十分です．",
         "本環境の実測: 結果ログ §2-3，§2-4（ResNet18 96px，DeiT-Tiny 112px，CIFAR10 test 2,000 枚，seed 0）", S2, 3.0)

figure("演習②の結果: 重みのみ",
       ["W8（重み 8bit）は ±0.3 pp 以内，W4 は per-tensor 約 29%，per-channel 90.7〜91.9%，group 92.3〜94.1%"],
       f"{EXPF}-weight-only-granularity.png",
       "定量結果です．重みだけの fake-quant で，横軸がビット数，縦軸が精度（top-1 acc，演習の出力の acc と同じもの），点線が FP32 です．W8 は，どの粒度でも FP32 から0.3ポイント以内で，ほぼ無劣化です．W4 になると，per-tensor は ResNet18 で29.2%，DeiT-Tiny で28.55%まで崩れます．per-channel にすると90.70%と91.90%に回復し，per-group の64ではさらに92.25%と94.05%です．3bit 以下では per-channel でも崩れます．fake-quant の精度で，速度の話ではありません．",
       "本環境の実測: 結果ログ §4（fake-quant，重みのみ，eval2000，1 回の実行，精度 % の差は pp）", S2, 2.3)

_s = table("Ablation: 最初の層は敏感",
      ["演習②は全層 4bit → ここでは 1 層だけ W4（per-channel）にして，効く層を見る（事前計算，当日は回さない）"],
      [["モデル／層", "FP32", "W4 のみ"],
       ["ResNet18 conv1（最初）", "93.45", "92.50"],
       ["ResNet18 fc（最後）", "93.45", "93.55"],
       ["DeiT-Tiny patch_embed（最初）", "95.00", "93.70"],
       ["DeiT-Tiny head（最後）", "95.00", "95.10"]],
      [3.6, 1.4, 1.6],
      "演習②は全層を4ビットにしました．ここでは1層だけ重みを4ビットにして，どの層が効いているかを見ます．これは事前計算で，当日は回しません．ResNet18 の最初の conv1 は92.50と，FP32の93.45から約1ポイント落ちます．全層 W4 の2.75ポイント低下のうちの約1ポイントです．DeiT-Tiny の最初の patch_embed も93.70に下がります．最後の層の fc と head の+0.10は，評価2000枚のうち2枚の差で，誤差の範囲です．実用では，最初の層を量子化しない選択肢があります．",
      "本環境の実測: 結果ログ §3（results/sensitivity.json，fake-quant，W4 per-channel を 1 層のみ，eval2000）／+0.10 が 2000 枚中 2 枚（1 枚 = 0.05 pp）は説明用の計算／実用への示唆は発表者の解釈", S2, 2.0,
      )
d.textbox(_s, "最初の 1 層だけで約 1 ポイント低下（ResNet18: 全層 W4 の −2.75 のうち −0.95）→ 実用では最初の層を量子化しない選択肢も．最後の層の +0.10 は 2000 枚中 2 枚の差で誤差の範囲",
          LEFT, 5000000, FULL_W, 1100000, size=22)

figure("DeiT-Tiny の活性: 外れ値は小さい",
       ["次の節で活性を量子化する前に，LLM で問題になる外れ値が今回の ViT にもあるかを見る",
        "【実測】各チャネルの max|x| ÷ 中央値は，この 2 層では最大 4.26 倍（全 50 層でも最大 4.31 倍）．【原典】LLM は約 20 倍（横線）"],
       f"{EXP}/2026-11-20-final-act-channel-ratio-deit.png",
       "なぜここで活性の分布を見るかです．次の節で活性を per-tensor で量子化します．その前に，LLM で問題になる外れ値チャネルが，今回の ViT にもあるかを確かめます．図は，入力の各チャネルの最大値を，そのチャネルの中央値で割った倍率で，左右の縦軸をそろえています．赤い横線は，LLM.int8 の論文が報告する約20倍です．左は attention の qkv の入力で，LLM.int8 が外れ値を報告している種類の層です．右は，1層だけ A4 にしたとき最も精度が落ちる層で，比は4.26です．全50層の最大は blocks.0.mlp.fc1 の4.31でほぼ同じです．結果は，今回の DeiT-Tiny には極端な外れ値はなかった，です．これは，後で A4 が崩れる理由が外れ値だけでは説明できないことを意味します．SmoothQuant は LLM の話として紹介します．ResNet18 の全層の最大は5.14で，DeiT より大きい層もあります．ViT 一般に外れ値が小さいとは言いません．",
       "実測: 結果ログ §3，verification-raw/2-exercise-consistency.md／原典: 約20倍 LLM.int8() §1（SmoothQuant §3 は約100倍）／解釈: 発表者", S2, 2.5,
       lead_size=22, caption="左: 外れ値が報告される種類の層（原典 §4.1）．右: 1 層だけ A4 で最も落ちる層．20 倍の線は定義が完全には同じでない\n【解釈】極端な外れ値はない → A4 の崩れは外れ値だけでは説明できない（発表者の解釈）",
       cap_h=700000)

# ================= 3 活性と較正 (17分) =================
section("3. 活性の量子化と較正", "演習③", "活性は入力ごとに値が変わります．範囲をどう決めるか，つまり較正の話です．", S3, 0.3)


def pre_img(path, h):
    def run(s, top):
        d._place_image(s, path, LEFT, top, FULL_W, h)
        return top + h + 60000
    return run


table("較正: 範囲の決め方 3 手法",
      ["活性は入力で変わる → 範囲をどう決めるか（身長と物差しのたとえ）"],
      [["手法", "どこを端にするか", "良い点", "悪い点"],
       ["minmax", "最小〜最大", "全員入る", "外れ値 1 つで目盛りが粗い"],
       ["percentile", "両端 0.01% ずつ無視（範囲外は端に押し込む）", "大多数が細かくなる", "何% かは人が決める（99.99% は今回選んだ値．論文で決まった値ではない）"],
       ["MSE", "範囲を 0.1〜1.0 倍に縮めた 91 通りを試し，ずれが最小のもの", "自動でバランス", "計算が増える"]],
      [1.4, 3.6, 2.2, 3.6],
      "活性は入力ごとに変わるので，較正データを流して範囲を決めます．身長のたとえで考えます．ほとんどの人は150から180センチで，1人だけ210センチ．目盛りは16個です．minmax は最小から最大，つまり150から210を16目盛りで，1目盛り4センチです．全員入りますが，1人のために目盛りが粗くなります．percentile は両端0.01%ずつを無視する方法で，150から180を2センチ刻みで使い，210センチの人は端に押し込みます．何%を無視するかは人が決めます．今回の99.99%は，私たちが選んだ値で，論文で決まった値ではありません．MSE は，範囲を0.1倍から1.0倍の91通り試して，量子化前後のずれの二乗和が最小のものを選びます．自動でバランスが取れますが，計算が増えます．",
      "原典: minmax・MSE は[Nagel+, arXiv2021] §3.1，percentile は FP8 [Micikevicius+, arXiv2022] §4.2（候補のみ）／図: 説明用のたとえ／設定: 結果ログ §1", S3, 1.7,
      size=16, row_h=470000, pre=pre_img(f"{FIG}/f-calib-ruler.png", 1900000))

figure("較正: 合成データで比べる",
       ["活性は入力で変わる → 較正データ 512 枚で範囲を決め，固定する（静的）",
        "合成データ 4bit: minmax は MSE 0.213，MSE 法 0.027（縦軸は個数の対数）"],
       f"{FIG}/f-calib-ranges.png",
       "較正データ，今回は512枚を流して範囲を決め，評価中は固定します．これを静的な量子化といいます．図は合成データでの4bit非対称の計算例で，縦軸は個数の対数です．分布の裾の外れ値が少数あります．minmax は範囲が広くて MSE が0.213，MSE 法は0.027です．percentile はその中間の範囲になります．minmax と MSE は Nagel らの解説論文が原典で，percentile は FP8 の論文が較正の候補として挙げているだけです．",
       "原典: [Nagel+, arXiv2021] §3.1，FP8 [Micikevicius+, arXiv2022] §4.2／図: 説明用の計算例（合成データ，4bit 非対称）／較正の設定: 結果ログ §1", S3, 2.5, lead_size=22)

figure("BN folding",
       ["BN を前の Conv に畳み込んでから，重みを量子化する（ResNet18）"],
       f"{FIG}/a-bn-folding.png",
       "ResNet18 では，BN を前の Conv に畳み込んでから重みを量子化します．推論では BN は固定の掛け算と足し算なので，重みとバイアスに吸収できます．式は W_fold が γ W 割る ルート σ二乗プラスイプシロンです．ここで大事なのは，出力チャネルごとに違う γ と σ が重みに掛かるので，畳み込んだあとの重みはチャネル間で範囲が大きく変わりうることです．先ほどの粒度の話と，つながっています．folding の実装は，fp64 で前後の出力差が1.8e-14，単精度では1.1e-5であることを確認しています．",
       "原典: 整数演算のみの推論 [Jacob+, CVPR2018] §3.2 式(14)，[Nagel+, arXiv2021] §2.3.1 式(11)(12)／検証: 本環境の実測: 結果ログ §2-3", S3, 2.5,
       pre=pre_items([("eq", r"W_{\mathrm{fold}}=\dfrac{\gamma\,W}{\sqrt{\sigma^{2}+\varepsilon}}", 34)]))

two_tables("WxAy: 何を・どう量子化するか",
           ["BN folding（前準備）→ 演習のルール表．WxAy = 対象演算の重み x bit・入力活性 y bit（fake-quant）"],
           [["①何を量子化するか", "量子化する", "FP32 のまま"],
            ["ResNet18", "Conv2d・Linear の重みと入力", "pooling，残差の加算，BN（Conv に吸収，BN folding）"],
            ["DeiT-Tiny", "QKV・出力射影・MLP の Linear，patch_embed，head", "QK^T・AV，Softmax，LayerNorm，GELU，残差"]],
           [2.3, 3.6, 3.8],
           [["②どう量子化するか", "方式", "選択肢"],
            ["重み", "対称・符号付き", "per-tensor / channel / group(64)"],
            ["活性", "非対称・per-tensor・静的", "較正: minmax / percentile / mse"]],
           [2.3, 3.2, 3.8],
           "WxAy という書き方を定義します．対象演算の重みをxビット，入力活性をyビットにする fake-quant のことです．表は二つに分けました．上は，何を量子化するか．すべての Conv2d と Linear の重みと入力活性で，ViT では patch_embed と head も対象です．Attention の行列積や Softmax，LayerNorm，GELU，残差の足し算は FP32 のままです．ResNet18 の BN は，前の BN folding で Conv に吸収されて消えています．下は，どう量子化するか．重みは対称で符号付き，活性は非対称で per-tensor の静的で，選択肢は粒度と較正方法です．",
           "本演習の設定（quantization_handson/README.md，結果ログ §1）", S3, 2.5, size=18, row_h=600000)

exercise("演習③: 較正方法を比べる",
         "W8 + 活性 A4 を 3 つの較正方法で比べる（DeiT-Tiny）．目安: GPU 約 15 秒，CPU 約 27〜39 秒（--device cpu）",
         ["python ex3_act.py -m deit_tiny -w 8 -a 4 -c minmax percentile mse", "python plot_act_dist.py --out act.png    # 活性の分布（CPU で動く）",
          "# 余裕があれば: -m resnet18，-a 8"],
         ["A4 で，較正方法によって精度がどれだけ変わるか", "A8 にすると差はどうなるか"],
         "演習③です．重みは8ビットのままで，活性のビット数と較正方法を変えて比べます．DeiT-Tiny の A4 を，minmax，percentile，mse の三つの方法でまとめて回します．GPU なら約15秒，CPU なら27から39秒です．余裕があれば ResNet18 や A8 も試して，モデルやビット数による違いを見てください．活性の分布は，plot_act_dist.py に画像の名前を渡すと描けます．",
         "本環境の実測: 結果ログ §2-4（③ W8A8 の 3 較正方法，GPU 12 s / 16 s，CPU 27 s / 39 s）", S3, 3.0)

figure("演習③の結果: 活性と較正",
       ["A8 は較正法によらず ±0.3 pp 以内，DeiT-Tiny の A4 は 25〜71%"],
       f"{EXPF}-act-calibration.png",
       "定量結果です．重み8bit per-channel に，活性を8，6，4ビットにしたときの精度（top-1 acc）です．A8 は，ResNet18 も DeiT-Tiny も，三つの較正法で FP32 から0.3ポイント以内で，ほぼ無劣化です．A4 になると差が出ます．ResNet18 は86.7から91.3の範囲で耐えますが，DeiT-Tiny は minmax が24.9，mse が47.6，percentile が71.05と，較正方法で大きく変わります．FP32 は95.00です．どの方法が良いかは，ビット数とモデルによって変わります．fake-quant の精度です．CPU で回すと DeiT-Tiny の A4 は最大0.55ポイントずれますが，順位は同じです．",
       "本環境の実測: 結果ログ §4，§7-2（fake-quant，W8 per-channel + 活性，eval2000，図は GPU の値）", S3, 2.5,
       caption="CPU で回すと DeiT-Tiny の A4 は minmax 25.45，percentile 70.70（最大 0.55 pp 差，順位は同じ）")

figure("A4 の崩壊をどう読むか",
       ["実測・解釈・対策の方向を分けて読む（A4 の数値表は補足）", "1 層だけ A4（mse）: DeiT-Tiny は最大 95.00 → 92.55（blocks.0.mlp.fc2）"],
       f"{FIG}/f-a4-flow.png",
       "ここまでの実測と，その読み方を分けます．実測として，DeiT-Tiny の A4 は較正法で25から71%と大きく変わる，1層だけの A4 なら最大でも2.45ポイントの低下，そして外れ値チャネルは大きくない，の三つがあります．ここから私の解釈ですが，全層を A4 にしたときの崩れは，層をまたいだ誤差の累積と考えられます．ただし検証していません．原典では PTQ4ViT が，GELU のあとの分布が非対称で CNN の想定と違うと指摘しています．私たちの最も敏感な層が GELU のあとの fc2 だったことと整合しますが，因果は確かめていません．対策の方向として，較正方法を複数比べること，敏感な層だけ8ビットに戻すことが考えられます．これも解釈で，効果は測っていません．",
       "本環境の実測: 結果ログ §3，§4／解釈: 発表者の解釈（未検証）／原典: PTQ4ViT [Yuan+, ECCV2022] §3.2", S3, 2.0, lead_size=22)

# ================= 4 PTQ・QAT・手法 (18分) =================
section("4. PTQ・QAT と手法", "演習④（実演）", "最後の章です．学習で精度を取り戻す QAT，外れ値への対策，そして実際に速くなるかを見ます．", S4, 0.3)

figure("PTQ と QAT",
       ["PTQ: 再学習しない，QAT: 量子化を模擬しながら学習する", "8bit は PTQ で足りることが多い，低ビットは QAT が有利（学習コスト大）"],
       f"{FIG}/a-ptq-qat.png",
       "PTQ は，学習済みモデルを再学習せずに量子化します．較正データを一度流して範囲を決めるだけです．QAT は，学習中に fake-quant を挟んで，量子化の誤差込みで重みを更新します．Nagel らの解説論文は，8bit は PTQ で足りることが多く，活性の4bit のような低ビットでは QAT が有利になりうるが，学習時間，ラベル付きデータ，ハイパーパラメータ探索のコストがかかると述べています．今日の演習で PTQ は③までに見ました．QAT は事前計算した結果を見ます．",
       "原典: [Nagel+, arXiv2021] Abstract，§4／整数演算のみの推論 [Jacob+, CVPR2018] §3（学習中の疑似量子化）", S4, 1.6)

figure("QAT の勾配: STE",
       ["① 丸めは階段なので勾配がほぼ 0 → 重みが更新されない（学習が止まる）",
        "② 逆伝播だけ点線の直線（傾き 1）で置換．差は最大 0.5 目盛りで，だいたい合う"],
       f"{FIG}/f-ste.png",
       "QAT の鍵は STE，straight-through estimator です．QAT では順伝播に丸めを挟みますが，丸めは階段なので勾配がほぼ至る所で0で，そのままでは重みが更新されず，学習が止まります．そこで逆伝播のときだけ，階段ではなく点線の直線，つまり傾き1の恒等とみなして通します．丸めと元の値の差は最大0.5目盛りなので，直線とみなしてもだいたい合います．Nagel らの解説論文の式36です．STE の原典の Bengio らの論文は確率的ニューロンの文脈で，量子化の丸めに STE と明記しているのは Krishnamoorthi と Nagel らの解説論文です．",
       "原典: [Nagel+, arXiv2021] §4.1 式(36)，[Krishnamoorthi, arXiv2018] §3.2，STE は確率的ニューロンの文脈 [Bengio+, arXiv2013] §4（量子化への適用は解説論文）／概念図", S4, 2.3, lead_size=22,
       pre=pre_items([("eq", r"\dfrac{\partial\,\operatorname{round}(y)}{\partial y}\;\to\;1", 28)]))

figure("QAT の結果（1 設定）",
       ["事前計算の結果（演習ではない）: PTQ で落ちた精度が，QAT（約 1 エポック）でほぼ戻る", "ResNet18 90.65→93.12（FP32 93.45），DeiT 91.90→93.70．3 seed 平均，1 設定のみ"],
       f"{EXPF}-qat.png",
       "QAT の事前計算の結果です．W4 per-channel に A8 mse の条件で，同じ390 step，約1エポックだけ学習しています．PTQ のみだと ResNet18 が90.65，DeiT-Tiny が91.90です．QAT は3 seed の平均で，93.1と93.7まで回復し，ResNet18 は FP32 の93.45にほぼ戻りました．オレンジの棒は，同じ回数だけ通常の fine-tune をしてから PTQ した対照で，追加学習の効果だけではないことを確かめるものです．91.2と91.8で，3 seed すべてで QAT が上回りました．ただし学習率やエポック数は調整していない1設定の結果で，QAT が一般に PTQ より優れるとは言いません．fake-quant の精度です．",
       "本環境の実測: 結果ログ §5（fake-quant，3 seed 平均，学習率・epoch は未調整）", S4, 2.0, lead_size=22, caption="橙の棒（fine-tune→PTQ）: 同じ更新回数だけ通常の学習をして PTQ．追加学習の効果だけではないことを確かめる対照")

table("外れ値対策: SmoothQuant",
      ["外れ値 → SmoothQuant: 活性の per-channel は kernel に載せにくい（原典 §3）→ 大きいチャネルを割って小さくし，その分を重みへ掛ける"],
      [["入力チャネル j", "1", "2", "3"],
       ["max(|Xⱼ|)（活性）", "2", "16", "4"],
       ["max(|Wⱼ|)（重み）", "2", "1", "4"],
       ["sⱼ（α = 0.5）", "1", "4", "1"],
       ["変換後 max(|X̂ⱼ|) / max(|Ŵⱼ|)", "2 / 2", "4 / 4", "4 / 4"]],
      [3.4, 1.2, 1.2, 1.2],
      "外れ値への対策の代表として SmoothQuant を見ます．活性の per-channel は，行列積の kernel に載せにくいので，per-tensor が基本です．そこで，活性のチャネル j を s_j で割って小さくし，その分を，重みの対応する入力チャネルに s_j を掛けて，per-channel にできる重み側へ移します．x_j 割る s_j かける w_j かける s_j は x_j かける w_j なので，出力は同じです．α が0.5のとき s_j は，活性の最大割る重みの最大のルートで，変換後の活性と重みの最大がそろいます．下の表は3チャネルの計算例で，チャネル2は活性の最大が16から4になり，物差しが4倍細かくなります．活性を s で割る処理は，多くの場合，前の層，たとえば LayerNorm に組み込めるので，推論のコストは増えません．残差の足し算から来る入力には，追加のスケーリングが要ります．BN folding と同じ発想ですが，これは私の解釈です．数値は説明用で，実測ではありません．",
      "原典: SmoothQuant [Xiao+, ICML2023] §4 式(3)(4)（前の層への組み込みも §4）／数値: 説明用の計算例（α = 0.5，3 チャネル，実測ではない）／BN folding との類比は発表者の解釈", S4, 3.2, size=18, row_h=420000, lead_size=22,
      pre=pre_items([("eq", r"s_j=\sqrt{\dfrac{\max(|X_j|)}{\max(|W_j|)}}\quad(\alpha=0.5),\qquad (x_j/s_j)\,(w_j s_j)=x_j w_j", 28)]))
d.textbox(d.prs.slides[-1], "活性の最大 16 → 4：物差しが 4 倍細かくなる．s で割る処理は多くの場合，前の層（LayerNorm など）に組み込める → 推論コストは増えない（BN folding と同じ発想: 発表者の解釈）",
          LEFT, 5470000, FULL_W, 850000, size=20)

table("手法の分類表",
      ["軸ごとに位置づける，詳しく扱ったのは PTQ・QAT・SmoothQuant の 3 つだけ"],
      [["軸", "例", "一言"],
       ["いつ量子化するか", "PTQ / QAT", "再学習なし / 学習中に模擬"],
       ["丸め・較正の工夫（PTQ）", "AdaRound，BRECQ，GPTQ", "丸めや誤差配分を最適化"],
       ["外れ値・スケール", "LLM.int8()，SmoothQuant，AWQ", "外れ値を別扱い / スケールで移す"],
       ["数値形式", "INT8/INT4，FP8，NF4", "格子の作り方"],
       ["量子化モデルの上の fine-tune", "QLoRA", "NF4 で凍結 + LoRA"],
       ["対象ドメイン", "PTQ4ViT，Q-Diffusion", "ViT・拡散モデルの分布に合わせる"]],
      [2.6, 2.8, 3.0],
      "最後に，今日触れなかった手法を，軸ごとに位置づけます．軸を混ぜないことが大事です．いつ量子化するかは PTQ と QAT．PTQ の丸めや較正の工夫が AdaRound，BRECQ，GPTQ．外れ値とスケールの扱いが LLM.int8，SmoothQuant，AWQ．数値形式が INT，FP8，NF4．量子化モデルの上で fine-tune するのが QLoRA．対象ドメインに合わせたのが PTQ4ViT と Q-Diffusion です．演習で測ったのは PTQ，QAT，SmoothQuant の考え方だけで，AdaRound や GPTQ などの数値は測っていません．論文ごとに FP32 基準の設定が違うので，BRECQ と AdaRound の数値は同じ表に並べません．",
      "原典: [Nagel+, arXiv2021]，AdaRound，BRECQ，GPTQ，LLM.int8()，SmoothQuant，AWQ，QLoRA，PTQ4ViT，Q-Diffusion（会議名・年は S67）／軸は発表者の解釈",
      S4, 2.4, size=16, row_h=470000)

exercise("演習④: 実際の低精度実行（実演）",
         "低ビットで保存し，kernel（計算の実装）で計算して比べる．結果は事前計算を表示，回すのは任意（約 20 秒／85 秒／11 秒）",
         ["python ex4_lowprec.py fx_int8    # ResNet18: FX グラフモード INT8", "python ex4_lowprec.py torchao    # DeiT-Tiny: 重みのみ INT8 と動的 INT8",
          "python ex4_lowprec.py nf4        # ViT-Base: 4bit（GPU）"],
         ["サイズ・遅延・精度を FP32 と比べる．FP32 が 2 回出る: 1 回目は初回で遅めに出る（原因は未特定）ので，比較には測り直し（2 回目）を使う",
          "スクリプトが警告を抑制．torch.ao は torchao へ移行中・削除予定（S47）"],
         "演習④です．ここから実際の低精度実行に入ります．重みのみ INT8 は，重みだけを INT8 で保存し，計算の前に FP に戻す方式，動的 INT8 は，実行時に活性も INT8 にして INT8 の行列積を使う方式，FX は PyTorch の torch.ao の FX グラフモードの量子化です．ResNet18 は FX の INT8，DeiT-Tiny は torchao の重みのみと動的，4bit の NF4 は ViT-Base です．所要時間は20秒，85秒，11秒ですが，共有マシンが混むと torchao は約128秒かかりました．皆さんが回すのは任意で，回すなら fx_int8 の約20秒にしてください．nf4 の約11秒は GPU のある人だけです．torchao は約85秒，混むと約128秒かかるので，事前計算の結果を見ます．FP32 が2回出ますが，1回目は初回で遅めに出るので，比較には測り直しの2回目を使います．",
         "本環境の実測: 結果ログ §2-4，§2-5，§7-2（fx_int8 約 20 s，torchao 約 85 s（混雑時 約 128 s），nf4 約 11 s）／FP32 測り直し: 結果ログ §2-5「測定順の影響」", S4, 1.8)

table("④の結果: サイズ・速度・精度",
      ["CPU 8 スレッド，batch 32，中央値，共有マシンで雑音あり（単一マシン）"],
      [["経路", "モデル", "サイズ", "遅延 ms", "精度"],
       ["FP32", "ResNet18", "44.80 MB", "53〜55", "93.45"],
       ["INT8 FX（x86）", "ResNet18", "11.30 MB", "37〜38（約 0.69×）", "93.55"],
       ["FP32", "DeiT-Tiny", "22.04 MB", "45〜49", "95.00"],
       ["INT8 重みのみ", "DeiT-Tiny", "6.24 MB", "50〜54（約 10% 遅い）", "95.00"],
       ["INT8 動的", "DeiT-Tiny", "6.24 MB", "約 790（約 16 倍）", "94.90"]],
      [2.0, 1.6, 1.5, 2.8, 1.0],
      "実測の結果です．サイズは，ResNet18 が44.80MBから11.30MBへ約4分の1，DeiT-Tiny は22.04MBから6.24MBへ約3.5分の1です．速度は様々で，ResNet18 の INT8 は FP32 の約0.69倍の遅延，つまり速くなりました．DeiT-Tiny の重みのみ INT8 は10%ほど遅く，動的 INT8 は約16倍も遅くなりました．精度は，ほぼ FP32 と同じです．FP32 の基準は，量子化モデルを測ったあとに測り直した値です．同じ INT8 でも，速くなる，ほぼ同じ，大きく遅いと分かれました．",
      "本環境の実測: 結果ログ §2-5（Xeon E5-2699 v3，8 スレッド，batch 32，warm-up 30 回のあと 30 回の中央値）", S4, 2.4)

figure("速度はモデルと kernel 次第",
       ["動的 INT8 の実行時間の約 88% が aten::_int_mm: この CPU・torch 2.15 でこの kernel は速くない（確認できた事実）", "原典の高速化は GPU・専用 kernel の値．fake-quant（①〜③）は高速化と結び付けない"],
       f"{FIG}/f-ex4-chart.png",
       "遅延を FP32 を1とした比で見ます．縦軸は対数です．ResNet18 の INT8 は0.69倍，DeiT-Tiny の重みのみは約1.1倍，動的は約16倍です．なぜ遅いのか，動的 INT8 を torch.profiler で見ると，実行時間の約88%が aten::_int_mm，INT8の行列積でした．遅いのは活性の量子化処理ではなく，この CPU とこのバージョンでの INT8 行列積の実装で，他の CPU やバージョンでは変わりえます．右はメモリです．NF4 で ViT-Base のパラメータ保持量が165MiBから43MiBになりました．未学習の初期値での測定です．原典の SmoothQuant の最大1.56倍や AWQ の3倍超は，GPU と専用の kernel での値で，この実測とは混ぜません．",
       "実測: 結果ログ §2-5（記載値）／原典: SmoothQuant Abstract，AWQ Abstract（GPU 上）", S4, 2.0, lead_size=22)

# ================= 5 まとめ (10分) =================
section("5. 実際に使うときの判断", "まとめ・質疑", "最後の10分で，自分のモデルに移すときの判断基準，今日の困りごとへの答え，実際に使うときの道具と進め方，そしてまとめです．", S5, 0.3)

table("自分のモデルに移す: 確認項目",
      ["理論的にはこうなっている → 自分のモデルではこうしよう．今日の実測を根拠に，何を確認するか"],
      [["確認項目", "今日の根拠"],
       ["何を量子化するか", "最初の層は敏感（Ablation），重みのみから始める"],
       ["重みの粒度", "W4 は per-tensor で崩れ，per-channel・group で回復"],
       ["活性の較正", "A8 は差なし，A4 は較正法で大差（DeiT-Tiny）"],
       ["評価", "固定した評価セットで FP32 との差を pp で見る"],
       ["速度", "実機・kernel で測る，fake-quant は不可"]],
      [2.2, 5.6],
      "自分のモデルに移すときの確認項目を，今日の実測に結び付けます．一つ目，何を量子化するか．最初の層は敏感なので，高精度に残す選択肢があります．二つ目，重みの粒度．4bit にするなら per-channel か group です．三つ目，活性の較正．8bit ならどの方法でも差がなく，4bit では差が大きいので複数を試します．四つ目，評価．較正と評価のデータを分けて固定し，FP32 との差をポイントで比べます．五つ目，速度．実機の kernel で測ります．今日の1モデル1データセットの結果に基づく整理で，発表者の解釈を含みます．",
      "本環境の実測: 結果ログ §2-5，§3，§4／整理は発表者の解釈", S5, 1.8, size=20)

table("困りごと → 今日の答え",
      ["最初の 3 つの困りごと（と，その先で出た問題）への答え．次は，自分のコードで使うときの道具と進め方"],
      [["困りごと", "今日の答え", "根拠"],
       ["14B が載らない", "重みを INT8・4bit に（28→14→7 GB）", "説明用の計算例"],
       ["エッジで動かしたい", "8bit でサイズ 1/4（原典）．速さは実機で測る", "原典・実測"],
       ["速くしたい", "モデル・kernel 次第．ResNet18 約 0.69 倍，DeiT 動的は約 16 倍遅い", "実測 §2-5"],
       ["4bit で崩れた", "per-channel・group で W4 は 90.7〜94.1%", "実測 §4"],
       ["活性も量子化", "W8A8 はほぼ無劣化，A4 は較正に左右される", "実測 §4"],
       ["まだ足りない", "QAT（W4A8，PTQ のみ比 +1.8〜2.5 pp，1 設定）", "実測 §5"]],
      [2.2, 5.4, 1.8],
      "最初の三つの困りごとと，その先で出てきた問題への答えを並べます．載らない問題は，重みを INT8 や4bit にすると28から14，7ギガに減るという計算例．エッジは，原典は8bitでサイズ4分の1と述べますが，速さは実機で測る必要があります．速くしたいは，モデルとkernel次第です．4bit で崩れる問題は，per-channel や group で90.7から94.1%に回復します．活性は，W8A8はほぼ無劣化で，A4は較正で変わります．足りないときは QAT で，W4A8の1設定でPTQのみに比べて1.8から2.5ポイント上でしたが，一般化はしません．では，自分のコードで使うときの道具と進め方を見ます．",
      "各枚の出典のとおり（計算例: 14B × 2/1/0.5 byte，実測: 結果ログ §2-5，§4，§5）", S5, 1.2, size=18, row_h=520000)

PRAC = "確認 2026-11-20，practice_tools_verified.md"
table("実践編 ①: 目的別ツール早見表",
      ["自分のコードで量子化するときの入口．コード例は載せない"],
      [["目的", "ツール", "一言"],
       ["PyTorch で量子化・QAT", "torchao（quantize_，QATConfig）", "torch.ao.quantization は torchao へ移行中・削除予定"],
       ["CPU・エッジの INT8", "ONNX Runtime，OpenVINO NNCF", "ORT は CPU で S8S8 + QDQ から．NNCF は約 300 サンプルで PTQ"],
       ["NVIDIA GPU の本番推論", "NVIDIA Model Optimizer（ModelOpt）+\vTensorRT / vLLM", "PTQ・QAT 両対応"],
       ["HF モデルを 4・8bit で読込", "transformers + bitsandbytes（NF4），PEFT で QLoRA", "較正不要．学習は追加パラメータのみ"],
       ["LLM の 4bit・ローカル実行", "GPTQModel，llm-compressor／llama.cpp（GGUF）", "AutoGPTQ・AutoAWQ は archive 済み（後継あり）"],
       ["研究で新しい層を試す", "自作 fake-quant，torchao QAT，Brevitas", "Brevitas は PTQ・QAT 両対応"]],
      [3.0, 4.0, 3.8],
      "実際に自分のコードで量子化するときの入口を，目的別に並べました．公式のドキュメントで現在の状況を確認したものだけです．PyTorch で始めるなら torchao です．torch.ao.quantization は torchao へ移行中で，削除予定とされています．CPU やエッジの INT8 は ONNX Runtime や OpenVINO の NNCF です．NVIDIA GPU の本番推論は，NVIDIA Model Optimizer，略称 ModelOpt と TensorRT や vLLM．Hugging Face のモデルを4bitや8bitで読み込むなら bitsandbytes で，QLoRA にもつながります．LLM の4bit配布は GPTQModel や llm-compressor，ローカルの推論は llama.cpp の GGUF で，AutoGPTQ と AutoAWQ は archive 済みなので後継を使います．研究で新しい層を試すなら，自作の fake-quant，torchao の QAT，Brevitas です．ツールは更新が速いので，使う前に公式を確認してください．",
      "原典（公式）: " + PRAC + "．選び方の整理は発表者の解釈", S5, 2.0, size=16, row_h=560000)

table("実践編 ②: 進め方",
      ["1 段ずつ進めて，落ちたところで原因を調べる（段の順は発表者の解釈）"],
      [["テクニック", "根拠・出所"],
       ["較正データは自分のタスクの代表的なデータ", "公式: NNCF・TensorRT（代表的なデータ），NNCF は約 300 サンプル"],
       ["落ちたら敏感な層だけ量子化から外す（今日の Ablation）", "公式: NNCF ignored_scope，ORT nodes_to_exclude"],
       ["較正法を比べ，足りなければ短い QAT", "発表者の解釈（実測: 較正で大差，QAT は 1 設定）"],
       ["速度は本番のハード・実行環境で測る", "今日の演習④の実測，HF docs も実測を推奨"]],
      [4.8, 5.4],
      "進め方のテクニックです．FP32の精度を測って基準にし，重み8bit，W8A8，必要なら4bitと，1段ずつ進めます．この順番は私の整理です．較正データは，自分のタスクの代表的なデータを使います．OpenVINO の NNCF は約300サンプルを例にしています．落ちたら，敏感な層だけ量子化から外します．NNCF の ignored_scope や，ONNX Runtime の量子化デバッグと nodes_to_exclude が公式で確認できました．今日の Ablation と同じ考え方です．較正方法を比べ，足りなければ短い QAT を試すのは，今日の実測からの私の解釈です．速度は本番のハードと実行環境で測ります．",
      "公式: NNCF・TensorRT・ORT・HF docs（" + PRAC + "）／解釈: 段の順，較正比較→短い QAT／実測: 結果ログ §2-5，§4，§5",
      S5, 1.7, size=18, row_h=540000, pre=pre_img(f"{FIG}/f-practice-flow.png", 1300000))

# ---- 実践編の追加 6 枚（実践編 ③〜⑧）。S48 の直後・「今日のまとめ」の前（2026-11-20 追加）----
import practical_slides  # noqa: E402
practical_slides.add(globals())

figure("今日のまとめ",
       ["節のキーワードと，今日の結果"],
       f"{FIG}/f-summary.png",
       "まとめです．一つ目，一様量子化は scale，zero-point，ビット数で決まり，範囲は丸め誤差とクリップ誤差の折り合いです．二つ目，重みは8bit ならほぼ無劣化で，4bit は per-tensor で崩れ，per-channel や group で回復します．三つ目，活性は8bit ならどの較正でもほぼ無劣化で，DeiT-Tiny の4bit は較正方法で大きく変わりました．四つ目，QAT は今回の1設定で効きましたが，一般化はしません．五つ目，INT8 の速度はモデルと kernel 次第で，fake-quant は高速化の証拠になりません．演習のコードは quantization_handson にあります．",
       "本環境の実測: 結果ログ §2-5，§4，§5（まとめは発表者）", S5, 1.2)

bullets("さらに学ぶ・質疑",
        ["MIT 6.5940 EfficientML.ai（Han Lab）: 講義と Lab", "CUHK CMSC5743 Mo03: PTQ・QAT・STE のスライド",
         "DeepLearning.AI × HF: Quantization in Depth", "Poznanski: ResNet18×CIFAR-10 の PTQ・QAT（Notebook）",
         "日本語: joisino，PFN「LLMと低精度数値表現」",
         "FP4（MXFP4・NVFP4）: ブロックごとに scale を共有する点は今日の per-group と同じ発想（scale の型と要素が FP4 な点が違う）"],
        "さらに学ぶための資料です．英語では，MIT の EfficientML.ai，CUHK の講義スライド，DeepLearning.AI と Hugging Face のコース，ResNet18 と CIFAR-10 の Notebook があります．日本語では，joisino さんの高速化のスライドと，PFN の LLM と低精度数値表現があります．これらは公開ページの記述に基づく紹介で，内容は私が確認していないものを含みます．最近は FP4，MXFP4 や NVFP4 のように，小さなブロックごとに scale を共有する形式が使われ始めています．今日の per-group と同じ発想です．違いは，scale 自体が低 bit の浮動小数で，要素が FP4 であることです．動画や生成のモデルへの移し方は，補足の動画・生成モデルの表にまとめてあります．ご質問をどうぞ．",
        "さらに学ぶ: 既存資料の調査（内容は未確認を含む）／FP4: OCP MX Spec v1.0 Table 1（MXFP4: FP4 E2M1，32 要素，scale E8M0），NVIDIA ブログ Introducing NVFP4（16 要素，scale E4M3 + FP32 テンソル scale）／per-group は発表者の整理", S5, 1.8)

n_main = len(d.prs.slides)

# ================= 補足（付録，本編外）=================
d.section("補足", "全比較表・条件の詳細", notes="ここからは補足です．質疑で必要になったときに使います．")

def rows_weight():
    rows = [["bit", "R18 tensor", "R18 chan", "R18 group", "DeiT tensor", "DeiT chan", "DeiT group"]]
    for b in (8, 6, 4, 3, 2):
        r = [str(b)]
        for m in ("resnet18", "deit_tiny"):
            for g in ("per_tensor", "per_channel", "per_group"):
                x = [e for e in M[m]["runs"] if e["table"] == "weight_only" and e["w_bits"] == b and e["granularity"] == g][0]
                r.append(f"{x['acc']:.2f}")
        rows.append(r)
    return rows


def rows_act(table_name):
    rows = [["A bit", "R18 minmax", "R18 pct", "R18 mse", "DeiT minmax", "DeiT pct", "DeiT mse"]]
    for a in (8, 6, 4, 3, 2):
        r = [str(a)]
        ok = False
        for m in ("resnet18", "deit_tiny"):
            for c in ("minmax", "percentile", "mse"):
                x = [e for e in M[m]["runs"] if e["table"] == table_name and e["a_bits"] == a and e["calib"] == c]
                r.append(f"{x[0]['acc']:.2f}" if x else "-")
                ok = ok or bool(x)
        if ok:
            rows.append(r)
    return rows


def appendix_table(title, lead, rows, widths, notes, source, size=16):
    s = d._new(L_TITLEONLY)
    s.shapes.title.text = title
    _tag_runs(s.shapes.title.text_frame._txBody)
    top = lead_text(s, [lead]) if lead else BODY_TOP
    t = s.shapes.add_table(len(rows), len(rows[0]), Emu(LEFT), Emu(top), Emu(FULL_W), Emu(440000 * len(rows))).table
    tot = sum(widths)
    for i, w in enumerate(widths):
        t.columns[i].width = Emu(int(FULL_W * w / tot))
    for i, row in enumerate(rows):
        t.rows[i].height = Emu(440000)
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = str(v)
            for p in c.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.bold = i == 0
            _tag_runs(c.text_frame._txBody)
    d.source(s, source)
    d._notes(s, notes)


appendix_table("補足: 重みのみの全比較表", "ResNet18（FP32 93.45）／DeiT-Tiny（FP32 95.00），fake-quant，eval2000", rows_weight(),
               [0.7, 1.3, 1.3, 1.3, 1.4, 1.4, 1.4],
               "重みのみの全比較表です．ビット数8，6，4，3，2と，per-tensor，per-channel，per-group 64を並べています．",
               "本環境の実測: 結果ログ §4（重みのみ，fake-quant，eval2000，1 回の実行）")
appendix_table("補足: W8 + 活性の全比較表", "重み 8bit per-channel + 活性（非対称・per-tensor・静的）", rows_act("act_w8"),
               [0.8, 1.3, 1.2, 1.2, 1.4, 1.2, 1.2],
               "重み8bit per-channel に，活性のビット数と較正方法を組み合わせた全比較表です．A4 の DeiT-Tiny の較正法の差が目立ちます．",
               "本環境の実測: 結果ログ §4（pct = percentile 99.99）")
appendix_table("補足: W4 + 活性の全比較表", "重み 4bit per-channel + 活性（非対称・per-tensor・静的）", rows_act("act_w4"),
               [0.8, 1.3, 1.2, 1.2, 1.4, 1.2, 1.2],
               "重み4bit per-channel に活性を組み合わせた表です．活性は8，6，4ビットだけ測っています．",
               "本環境の実測: 結果ログ §4（pct = percentile 99.99）")

appendix_table("補足: A4 の数値と，1 層だけの A4", "Ablation: DeiT-Tiny で 1 層だけ A4（mse）にすると，最大 95.00 → 92.55（blocks.0.mlp.fc2）",
               [["条件（A4）", "minmax", "percentile", "mse"],
                ["ResNet18 W8", "86.70", "91.30", "90.85"], ["ResNet18 W4", "83.80", "88.00", "88.35"],
                ["DeiT-Tiny W8", "24.90", "71.05", "47.60"], ["DeiT-Tiny W4", "19.90", "53.10", "28.90"]],
               [2.2, 1.5, 1.5, 1.5],
               "A4 の数値の表です．DeiT-Tiny は重みが8bitでも4bitでも較正方法で大きく変わります．1層だけ A4 にすると最大の低下は blocks.0 の mlp.fc2 で95.00が92.55，ほとんどの層は0.3ポイント以内です．最初の層も A4 に敏感で，ResNet18 conv1 は92.05，DeiT patch_embed は93.65です．",
               "本環境の実測: 結果ログ §4，§3（1 層のみ: results/sensitivity.json）")
appendix_table("補足: SmoothQuant の結果（原典）", "OPT-175B: 素朴な W8A8 は崩れ，SmoothQuant は FP16 に近い．本環境の DeiT-Tiny には直接は当てはまらない（解釈）",
               [["手法（OPT-175B）", "7 タスク平均", "PPL（小さいほど良い）"], ["FP16", "66.9%", "10.99"], ["W8A8（素朴）", "35.5%", "93080"],
                ["LLM.int8()", "66.7%", "11.10"], ["SmoothQuant-O3", "66.8%", "11.17"]],
               [3.0, 2.0, 2.0],
               "SmoothQuant の原典の結果です．OPT-175B で，素朴な W8A8 は7タスク平均が35.5%，perplexity が93,080と崩れます．LLM.int8 は66.7%，SmoothQuant のO3は66.8%で，FP16 の66.9%に近い値です．これは LLM の外れ値チャネルへの対策で，DeiT-Tiny は外れ値チャネルが小さかったので直接は当てはまりません．ViT で SmoothQuant の効果は本環境では測っていません．",
               "原典: SmoothQuant [Xiao+, ICML2023] §5.2 Table 3／本環境の実測: 結果ログ §3／解釈: 発表者の解釈")
appendix_table("補足: 動画・生成モデルに移すとき", "移し方の手がかり（動画への移し方は発表者の解釈）",
               [["対象", "手がかり", "出所"],
                ["動画認識（ViT 系）", "②③の手順（粒度・較正・感度）を移せる．時間方向の分布は未測定", "発表者の解釈"],
                ["ViT", "post-softmax・GELU の分布に合わせる（PTQ4ViT）", "原典 PTQ4ViT §3.2"],
                ["拡散モデル", "timestep ごとに活性分布が変わる → 較正データを全 timestep から取る", "原典 Q-Diffusion §3.1，§3.3"],
                ["拡散 4bit 重み", "FID（小さいほど良い）: 通常の PTQ で 100 超，Q-Diffusion で 5.09（FP32 は 4.22）", "原典 §4.2 Table 1"]],
               [2.0, 5.4, 2.6],
               "動画や生成のモデルに移すときの手がかりです．動画認識が ViT 系なら，今日の手順は移せると考えますが，時間方向の分布は測っていません．ViT は PTQ4ViT が post-softmax と post-GELU の分布に合わせます．拡散モデルは Q-Diffusion が，timestep ごとの分布の変化に対し，全 timestep から較正データを取ります．CIFAR-10 の4bit重みで，通常の PTQ は FID が100を超え，Q-Diffusion は5.09で，FP32 の4.22に近い値でした．原典の設定での結果です．",
               "原典: PTQ4ViT [Yuan+, ECCV2022] §3.2，Q-Diffusion [Li+, ICCV2023] §3.1，§3.3，§4.2／動画への移し方は発表者の解釈", size=14)

def appendix_fp8():
    appendix_table("補足: 一様でない数値形式", "格子の間隔が一定でない形式（本編では紹介のみ）",
                   [["形式", "構成", "特徴"],
                    ["FP8 E4M3", "符号1・指数4・仮数3", "最大値 448，重み・活性向きと推奨"],
                    ["FP8 E5M2", "符号1・指数5・仮数2", "最大値 57,344，勾配向き"],
                    ["NF4", "4bit，正規分布の分位点", "非一様，0 を表せる，QLoRA で使用"]],
                   [1.3, 2.2, 3.4],
                   "一様でない数値形式の補足です．FP8 には E4M3 と E5M2 があり，符号，指数，仮数のビット数の配分が違います．E4M3 は最大値448で範囲は狭いが精度が高く，重みと活性に推奨されています．E5M2 は最大値57,344で範囲が広く，勾配向けです．NF4 は QLoRA で使われる4bit形式で，重みが正規分布に従うと仮定し，その分位点から格子を作ります．",
                   "原典: FP8 [Micikevicius+, arXiv2022] §3 Table 1，QLoRA [Dettmers+, NeurIPS2023] §3")


appendix_fp8()
q = Q
appendix_table("補足: QAT の 3 seed の数値", "W4 per-channel + A8 mse，同じ更新回数 390 step，fake-quant",
               [["モデル", "FP32", "PTQ のみ", "fine-tune→PTQ（3 seed）", "QAT（3 seed）"],
                ["ResNet18", "93.45", "90.65", " / ".join(f"{v}" for v in q["resnet18"]["finetune_then_ptq"]),
                 " / ".join(f"{v}" for v in q["resnet18"]["qat"])],
                ["DeiT-Tiny", "95.00", "91.90", " / ".join(f"{v}" for v in q["deit_tiny"]["finetune_then_ptq"]),
                 " / ".join(f"{v}" for v in q["deit_tiny"]["qat"])]],
               [1.3, 0.9, 1.2, 2.6, 2.4],
               "QAT の3 seed の個別の値です．どの seed でも QAT が上回りましたが，学習率とエポック数は調整しておらず，1設定です．",
               "本環境の実測: 結果ログ §5")

appendix_table("補足: 実験条件", "",
               [["項目", "内容"],
                ["モデル", "ResNet18（96px），DeiT-Tiny（112px），CIFAR10 で 5 epoch fine-tune"],
                ["評価・較正", "test 2,000 枚・train 512 枚（seed 0 固定），TF32 無効"],
                ["環境", "torch 2.15.0，torchao 0.18.0，Python 3.12"],
                ["速度", "Xeon E5-2699 v3，8 スレッド，batch 32，中央値"],
                ["FP32 全 10,000 枚", "ResNet18 94.29，DeiT-Tiny 95.23（参考，eval2000 は 93.45 / 95.00）"],
                ["再現性", "GPU と CPU で W8A8 などは ±0.1〜0.2 pp，DeiT A4 は最大 0.55 pp（§7-2）"]],
               [1.4, 6.0],
               "実験条件の詳細です．評価は固定した2000枚で，GPU と CPU で，W8A8 などは±0.1から0.2ポイント，DeiT-Tiny の A4 は最大0.55ポイントの違いが出ます．順位は同じです．",
               "本環境の実測: 結果ログ §1，§2，§7-2")

appendix_table("補足: 原典を読むときの注意", "",
               [["項目", "注意"],
                ["percentile", "原典は FP8 論文 §4.2 のみ（解説論文にはない）"],
                ["STE", "Bengio は確率的ニューロン，量子化への適用は解説論文"],
                ["ViT の外れ値", "直接扱う原典は PTQ4ViT のみ，LLM の外れ値は LLM の話"],
                ["BRECQ と AdaRound", "FP32 基準が違うので同じ表に載せない"],
                ["速度の数字", "原典は GPU・専用 kernel，本環境と混ぜない"]],
               [1.8, 5.6],
               "原典を読むときの注意です．percentile の較正は FP8 論文だけが述べています．STE の原典は量子化の丸めを扱っていません．ViT の外れ値を直接扱うのは PTQ4ViT だけです．BRECQ と AdaRound は FP32 の基準が違います．速度の数字は GPU の値です．",
               "原典: 引用箇所ノート 付録B")

from lxml import etree as _et  # noqa: E402
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
for _i, _s in enumerate(d.prs.slides, 1):
    if _s.slide_layout.name in (d.prs.slide_layouts[0].name, d.prs.slide_layouts[2].name):
        continue
    _tb = _s.shapes.add_textbox(Emu(LEFT + FULL_W - 700000), Emu(SRC_TOP + 20000), Emu(700000), Emu(300000))
    _tb.text_frame.word_wrap = True
    _p = _tb.text_frame.paragraphs[0]
    _p.alignment = 3
    _fld = _et.SubElement(_p._p, f"{{{_A}}}fld", id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
    _rpr = _et.SubElement(_fld, f"{{{_A}}}rPr", lang="en-US", sz="1200")
    _et.SubElement(_fld, f"{{{_A}}}t").text = str(_i)
from links import apply_links  # noqa: E402
apply_links(d.prs, f"{HERE}/links_report.md")
OUT = f"{SS}/2026-11-20-quantization-study-final.pptx"
d.save(OUT)
json.dump(dict(n_main=n_main, slides=SLIDES), open(f"{SS}/figures/final/_slides.json", "w"), ensure_ascii=False, indent=1)
print(OUT, "main", n_main, "total", len(d.prs.slides))
