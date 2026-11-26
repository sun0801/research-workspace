"""輪講スライド用の追加部品（slidekit.Deck を拡張）。

- 文字の装飾: 本文中の ⟪…⟫ は赤の太字、[著者+, 会議年] は CITES の URL へのリンクになる
- 図形: box（角丸の箱）、arrow（矢印）、callout（吹き出し）、label（自由な文字）
- 位置は cm で指定する（スライドは 33.87 × 19.05 cm）
"""
import os
import re
import sys

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slidekit  # noqa: E402
from slidekit import Deck, _tag_runs  # noqa: E402

RED = RGBColor(0xC0, 0x39, 0x2B)
BLUE = RGBColor(0x2F, 0x55, 0x97)
GRAY = RGBColor(0x60, 0x60, 0x60)
C_FROZEN = RGBColor(0xDD, 0xE3, 0xEA)   # 凍結
C_TRAIN = RGBColor(0xFF, 0xD9, 0xA8)    # 学習する
C_TEXT = RGBColor(0xE3, 0xF0, 0xFB)     # 文・トークン
C_NOTE = RGBColor(0xFF, 0xF7, 0xD6)     # 吹き出し
C_TODAY = RGBColor(0xFD, 0xE2, 0xDF)    # 今日の範囲


def cm(x):
    return int(x * 360000)


CITES = {}  # "[Dai+, NeurIPS2023]" -> URL（build.py で設定）
_PAT = re.compile(r"(⟪.*?⟫|\[[A-Z][A-Za-z\-]*\+?, [A-Za-z]+\d{4}\])")


_MATH = re.compile(r"(\$[^$]+\$)")
_NS_M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_NS_A14 = "http://schemas.microsoft.com/office/drawing/2010/main"
_NS_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"


def _plain(latex):
    """数式が表示できない環境（LibreOffice など）向けの代わりの文字列。"""
    t = re.sub(r"\\(mathbf|boldsymbol|mathrm|mathit)\{([^{}]*)\}", r"\2", latex)
    t = t.replace(r"^\top", "ᵀ").replace(r"\top", "ᵀ")
    for a, b in [(r"\mathbb{R}", "R"), (r"\in", "∈"), (r"\times", "×"), (r"\ll", "≪"), (r"\Delta", "Δ"),
                 (r"\hat{w}", "ŵ"), (r"\hat{\boldsymbol{w}}", "ŵ"), (r"\tau", "τ"), (r"\approx", "≈"), (r"\cdot", "·"), (r"\quad", " "), (r"\qquad", "  "), (r"\le", "≤"), (r"\,", " "), (r"\ ", " ")]:
        t = t.replace(a, b)
    t = re.sub(r"\^\{([^{}]*)\}", r"^(\1)", t)
    t = re.sub(r"_\{([^{}]*)\}", r"_\1", t)
    return t.replace("{", "").replace("}", "")


def add_math(p, latex, size, color=None, bold=False):
    """段落 p の末尾に、文中の数式（PowerPoint の数式オブジェクト）を置く。"""
    om = etree.fromstring(slidekit.latex_to_omml(latex).encode("utf-8"))
    for r in om.iter("{%s}r" % _NS_M):
        rpr = etree.Element("{%s}rPr" % _NS_A, lang="en-US", sz=str(int(size * 100)))
        if bold:
            rpr.set("b", "1")
        if color is not None:
            sf = etree.SubElement(rpr, "{%s}solidFill" % _NS_A)
            etree.SubElement(sf, "{%s}srgbClr" % _NS_A, val=str(color))
        etree.SubElement(rpr, "{%s}latin" % _NS_A, typeface="Cambria Math", panose="02040503050406030204")
        etree.SubElement(rpr, "{%s}ea" % _NS_A, typeface="Cambria Math")
        mrpr = r.find("{%s}rPr" % _NS_M)
        if mrpr is not None:
            mrpr.addnext(rpr)
        else:
            r.insert(0, rpr)
    ac = etree.SubElement(p._p, "{%s}AlternateContent" % _NS_MC, nsmap={"mc": _NS_MC})
    ch = etree.SubElement(ac, "{%s}Choice" % _NS_MC, Requires="a14", nsmap={"a14": _NS_A14})
    m = etree.SubElement(ch, "{%s}m" % _NS_A14)
    m.append(om)
    fb = etree.SubElement(ac, "{%s}Fallback" % _NS_MC)
    fr = etree.SubElement(fb, "{%s}r" % _NS_A)
    frpr = etree.SubElement(fr, "{%s}rPr" % _NS_A, lang="en-US", sz=str(int(size * 100)), i="1")
    if bold:
        frpr.set("b", "1")
    if color is not None:
        sf = etree.SubElement(frpr, "{%s}solidFill" % _NS_A)
        etree.SubElement(sf, "{%s}srgbClr" % _NS_A, val=str(color))
    etree.SubElement(fr, "{%s}t" % _NS_A).text = _plain(latex)
    # endParaRPr は段落の最後に置く決まりなので、数式の後ろへ移す
    epr = p._p.find("{%s}endParaRPr" % _NS_A)
    if epr is not None:
        p._p.remove(epr)
        p._p.append(epr)


def add_rich(p, text, size=None, bold=False, color=None, math_size=None):
    """段落 p に装飾付きの文字列を足す。⟪…⟫ は赤の太字、$…$ は文中の数式、[著者+, 会議年] はリンク。"""
    for part in _PAT.split(text):
        if not part:
            continue
        red = part.startswith("⟪")
        body = part[1:-1] if red else part
        col = RED if red else color
        for piece in _MATH.split(body):
            if not piece:
                continue
            if piece.startswith("$") and piece.endswith("$") and len(piece) > 2:
                add_math(p, piece[1:-1], size or math_size or 24, color=col, bold=(bold or red))
                continue
            r = p.add_run()
            r.text = piece
            if size:
                r.font.size = Pt(size)
            if bold or red:
                r.font.bold = True
            if col is not None:
                r.font.color.rgb = col
            if piece.startswith("[") and piece in CITES:
                r.hyperlink.address = CITES[piece]


def _fill(self, ph, items, size=None):
    tf = ph.text_frame
    first = True
    for it in items:
        text, lvl = (it, 0) if isinstance(it, str) else it
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        for k, line in enumerate(text.split("\n")):
            if k:
                p.add_line_break()
            add_rich(p, line)
    _tag_runs(tf._txBody, size)


Deck._fill = _fill


def text(s, t, x, y, w, h, size=18, bold=False, color=None, align=None, anchor=None, bullets=False):
    """自由な位置の文字（複数行は \\n）。⟪⟫ とリンクが使える。"""
    tb = s.shapes.add_textbox(Emu(cm(x)), Emu(cm(y)), Emu(cm(w)), Emu(cm(h)))
    tf = tb.text_frame
    tf.word_wrap = True
    if anchor:
        tf.vertical_anchor = anchor
    for k, line in enumerate(t.split("\n")):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        if align:
            p.alignment = align
        add_rich(p, line, size=size, bold=bold, color=color)
    _tag_runs(tf._txBody)
    return tb


def box(s, t, x, y, w, h, fill=C_FROZEN, size=16, bold=False, color=None, line=GRAY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, dash=False):
    sh = s.shapes.add_shape(shape, Emu(cm(x)), Emu(cm(y)), Emu(cm(w)), Emu(cm(h)))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = 0.12
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1.25)
        if dash:
            sh.line.dash_style = 4  # MSO_LINE.DASH
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(cm(0.15))
    tf.margin_top = tf.margin_bottom = Emu(cm(0.05))
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for k, ln in enumerate(t.split("\n")):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        add_rich(p, ln, size=size, bold=bold, color=color if color is not None else RGBColor(0x22, 0x22, 0x22))
    _tag_runs(tf._txBody)
    return sh


def arrow(s, x1, y1, x2, y2, color=GRAY, width=2.0, head=True):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Emu(cm(x1)), Emu(cm(y1)), Emu(cm(x2)), Emu(cm(y2)))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if head:
        ln = c.line._get_or_add_ln()
        te = etree.SubElement(ln, qn("a:tailEnd"))
        te.set("type", "triangle")
        te.set("w", "med")
        te.set("len", "med")
    return c


def callout(s, t, x, y, w, h, tail=None, size=16, fill=C_NOTE):
    size = max(size, 18)  # 見本に近づけるため吹き出しの文字は 18pt 以上
    """吹き出し。tail=(tx, ty) は尻尾の先の位置（cm）。"""
    shape = MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT if tail else MSO_SHAPE.ROUNDED_RECTANGLE
    sh = s.shapes.add_shape(shape, Emu(cm(x)), Emu(cm(y)), Emu(cm(w)), Emu(cm(h)))
    if tail:  # 尻尾は近くを指すときだけ使う
        tx, ty = tail
        sh.adjustments[0] = (tx - (x + w / 2)) / w
        sh.adjustments[1] = (ty - (y + h / 2)) / h
    else:
        sh.adjustments[0] = 0.12
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = RGBColor(0xB0, 0x8D, 0x2A)
    sh.line.width = Pt(1.25)
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(cm(0.25))
    tf.margin_top = tf.margin_bottom = Emu(cm(0.1))
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for k, ln in enumerate(t.split("\n")):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        add_rich(p, ln, size=size, color=RGBColor(0x22, 0x22, 0x22))
    _tag_runs(tf._txBody)
    return sh


def picture(s, path, x, y, w=None, h=None):
    """幅か高さ（cm）を指定して画像を置く。両方なら枠に収まる最大サイズで中央に置く。"""
    from PIL import Image

    iw, ih = Image.open(path).size
    if w and h:
        k = min(cm(w) / iw, cm(h) / ih)
        pw, ph = int(iw * k), int(ih * k)
        return s.shapes.add_picture(path, Emu(cm(x) + (cm(w) - pw) // 2), Emu(cm(y) + (cm(h) - ph) // 2), Emu(pw), Emu(ph))
    if w:
        return s.shapes.add_picture(path, Emu(cm(x)), Emu(cm(y)), width=Emu(cm(w)))
    return s.shapes.add_picture(path, Emu(cm(x)), Emu(cm(y)), height=Emu(cm(h)))


def table(s, rows, x, y, w, col_w, row_h=1.1, size=16, head_fill=RGBColor(0x2F, 0x55, 0x97), fills=None, bold_cells=()):
    size = max(size, 17)
    """表。fills: {(行, 列): RGB}。セルの文字にも ⟪⟫ が使える。"""
    nr, nc = len(rows), len(rows[0])
    gf = s.shapes.add_table(nr, nc, Emu(cm(x)), Emu(cm(y)), Emu(cm(w)), Emu(cm(row_h * nr)))
    tbl = gf.table
    tot = sum(col_w)
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Emu(int(cm(w) * cw / tot))
    for i, row in enumerate(rows):
        tbl.rows[i].height = Emu(cm(row_h))
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Emu(cm(0.15))
            c.margin_top = c.margin_bottom = Emu(cm(0.05))
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.word_wrap = True
            for k, ln in enumerate(str(v).split("\n")):
                p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                add_rich(p, ln, size=size, bold=(i == 0 or (i, j) in bold_cells),
                         color=RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else None)
            _tag_runs(tf._txBody)
            if i == 0:
                c.fill.solid()
                c.fill.fore_color.rgb = head_fill
            elif fills and (i, j) in fills:
                c.fill.solid()
                c.fill.fore_color.rgb = fills[(i, j)]
            else:
                c.fill.solid()
                c.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i % 2 else RGBColor(0xF2, 0xF4, 0xF7)
    return gf


def _mpl_matrix(latex):
    """matplotlib（画像の代わり）は bmatrix を描けないので，1〜2行の行列を \\genfrac で近似する。"""
    def conv(m):
        rows = [r.strip() for r in m.group(1).split(r"\\") if r.strip()]
        cells = [" \\quad ".join(c.strip() for c in r.split("&")) for r in rows]
        if len(cells) == 1:
            return r"\left[" + cells[0] + r"\right]"
        return r"\left[\genfrac{}{}{0}{0}{" + cells[0] + "}{" + cells[1] + r"}\right]"
    return re.sub(r"\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}", conv, latex)


def eq(d, s, latex, x, y, w, size=28, align="center", fallback=None):
    """数式（OMML、画像化では PNG）。置いた高さ（cm）を返す。fallback は画像用の別の LaTeX（行列など）。"""
    if fallback is None and "bmatrix" in latex:
        fallback = re.sub(r"\\boxed", "", _mpl_matrix(latex))
    h = slidekit.equation(d, s, latex, cm(x), cm(y), cm(w), size, align, fallback)
    return h / 360000
