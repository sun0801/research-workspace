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


def add_rich(p, text, size=None, bold=False, color=None):
    """段落 p に装飾付きの文字列を足す。"""
    for part in _PAT.split(text):
        if not part:
            continue
        r = p.add_run()
        red = part.startswith("⟪")
        r.text = part[1:-1] if red else part
        if size:
            r.font.size = Pt(size)
        if bold or red:
            r.font.bold = True
        if red:
            r.font.color.rgb = RED
        elif color is not None:
            r.font.color.rgb = color
        if part.startswith("[") and part in CITES:
            r.hyperlink.address = CITES[part]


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


def eq(d, s, latex, x, y, w, size=28, align="center"):
    """数式（OMML、画像化では PNG）。置いた高さ（cm）を返す。"""
    h = slidekit.equation(d, s, latex, cm(x), cm(y), cm(w), size, align)
    return h / 360000
