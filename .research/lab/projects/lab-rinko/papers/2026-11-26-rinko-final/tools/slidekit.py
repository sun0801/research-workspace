"""量子化勉強会スライド共通ビルダー（3案で共用）。

数式（2026-11-16 追加）: `d.equation(slide, r"LaTeX", left, top, width, size=32)` で PowerPoint の数式オブジェクト（OMML，Fallback は画像）を置く．戻り値は置いた高さ（EMU）．


コード枚（2026-11-20 追加）: `d.code(slide, lines, left, top, width, size=16, highlight={行番号}, label="After")` で
等幅フォント（DejaVu Sans Mono）の暗い枠にコードを置く．highlight に入れた行（0 始まり）は背景帯＋黄色の太字で目立たせる
（Before/After の「変えた行」）．行頭が `#` の行は注釈色．行の高さは固定（size×1.35）なので帯と文字がずれない．戻り値は置いた下端（EMU）．

使い方の例:
    from slidekit import Deck
    d = Deck()                                  # tools/template.pptx（研究室テンプレートのマスター）から開始
    d.title_slide("量子化入門", "2026-11-20 研究室勉強会\n油谷")
    d.section("1. 量子化とは")
    d.bullets("量子化とは", ["連続値を少ない段階の整数に丸める", ("lvl1の項目", 1)], notes="読み上げ原稿…", source="出典…")
    d.two_col("比較", left=[...], right_image="figures/x.png", notes="…")
    d.image("全体図", "figures/x.png", caption="…", notes="…", source="…")
    d.table("結果", [["見出し1", "見出し2"], ["a", "b"]], notes="…", source="…")
    d.save("out.pptx")

規約（見本スライドの照合メモに準拠）:
- 本文は「，」を使い，文末に「。」を付けない．タイトルは1行（40pt）に収める．
- 文字列には言語タグ（日本語 ja-JP）とテーマフォント参照（+mn-ea）を付ける（本ライブラリが自動で付ける）．
- 出典は各スライド下部の小さな文字（12pt）．引用書式は「名前 [第一著者+, 会議名年]」．
- ノートは読み上げ原稿．
"""
import copy
import os
import re

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template.pptx")
L_TITLE, L_CONTENT, L_SECTION, L_TWO, L_TITLEONLY = 0, 1, 2, 3, 5
SLIDE_W, SLIDE_H = 12192000, 6858000
LEFT, FULL_W = 332507, 11578443
BODY_TOP, BODY_H = 1263316, 5594684
SRC_TOP = 6382512  # 出典の位置（下端）
ACCENT = RGBColor(0xC0, 0x39, 0x2B)


def _tag_runs(txBody, size=None):
    """全ての run に言語タグを付ける（書体はテーマから継承させる）．"""
    for r in txBody.iter(qn("a:r")):
        rPr = r.find(qn("a:rPr"))
        if rPr is None:
            rPr = etree.SubElement(r, qn("a:rPr"))
            r.insert(0, rPr)
        text = r.find(qn("a:t")).text or ""
        has_ja = bool(re.search(r"[　-鿿＀-￯]", text))
        rPr.set("lang", "ja-JP" if has_ja else "en-US")
        rPr.set("altLang", "en-US" if has_ja else "ja-JP")
        # 書体は指定しない（テーマから継承：英数字は Arial，日本語は Noto Sans JP．タイトルは太字版）
        for tag in ("a:latin", "a:ea"):
            el = rPr.find(qn(tag))
            if el is not None and el.get("typeface") in ("+mn-ea", "+mn-lt"):
                rPr.remove(el)
        if size:
            rPr.set("sz", str(int(size * 100)))


class Deck:
    def __init__(self, template=TEMPLATE):
        self.prs = Presentation(template)
        ids = self.prs.slides._sldIdLst
        for sldId in list(ids):  # 既存スライドを全削除（マスターとレイアウトは残す）
            self.prs.part.drop_rel(sldId.rId)
            ids.remove(sldId)
        self.main_count = 0

    # ---- 低レベル ----
    def _new(self, layout):
        return self.prs.slides.add_slide(self.prs.slide_layouts[layout])

    def _fill(self, ph, items, size=None):
        """items: 文字列または (文字列, レベル) のリスト．"""
        tf = ph.text_frame
        first = True
        for it in items:
            text, lvl = (it, 0) if isinstance(it, str) else it
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.level = lvl
            # 先頭が "**" で始まる行は強調（太字）
            bold = text.startswith("**")
            text = text.lstrip("*")
            for k, line in enumerate(text.split("\n")):
                if k:
                    p.add_line_break()
                r = p.add_run()
                r.text = line
                if bold:
                    r.font.bold = True
        _tag_runs(tf._txBody, size)

    def _notes(self, s, notes):
        if notes:
            s.notes_slide.notes_text_frame.text = notes
            _tag_runs(s.notes_slide.notes_text_frame._txBody)

    def textbox(self, s, text, left, top, width, height, size=16, bold=False, color=None, align=None):
        tb = s.shapes.add_textbox(Emu(left), Emu(top), Emu(width), Emu(height))
        tf = tb.text_frame
        tf.word_wrap = True
        for k, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            if align:
                p.alignment = align
            r = p.add_run()
            r.text = line
            r.font.size = Pt(size)
            r.font.bold = bold
            if color is not None:
                r.font.color.rgb = color
        _tag_runs(tf._txBody)
        return tb

    def code(self, s, lines, left, top, width, size=16, highlight=(), label=None, label_color=None, label_size=18):
        """等幅のコード枠．highlight: 目立たせる行（0 始まり）．label: 枠の上に置く見出し（Before / After など）．下端（EMU）を返す．"""
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Pt as _Pt

        if label:
            self.textbox(s, label, left, top, width, 360000, size=label_size, bold=True, color=label_color or ACCENT)
            top += 380000
        lh = int(size * 1.35 * 12700)
        padx, pady = 120000, 90000
        h = lh * len(lines) + 2 * pady
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(left), Emu(top), Emu(width), Emu(h))
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(0x2B, 0x2F, 0x36)
        box.line.fill.background()
        box.adjustments[0] = 0.04
        for i in sorted(set(highlight)):
            bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(left + 40000), Emu(top + pady + i * lh), Emu(width - 80000), Emu(lh))
            bar.fill.solid()
            bar.fill.fore_color.rgb = RGBColor(0x6B, 0x55, 0x1A)
            bar.line.fill.background()
        tb = s.shapes.add_textbox(Emu(left + padx), Emu(top + pady), Emu(width - 2 * padx), Emu(lh * len(lines)))
        tf = tb.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        hl = set(highlight)
        for k, line in enumerate(lines):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            p.line_spacing = _Pt(size * 1.35)
            r = p.add_run()
            r.text = line if line else " "
            r.font.size = _Pt(size)
            if k in hl:
                r.font.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xD8, 0x66)
            elif line.lstrip().startswith("#"):
                r.font.color.rgb = RGBColor(0x9F, 0xB4, 0xC8)
            else:
                r.font.color.rgb = RGBColor(0xE8, 0xE8, 0xE8)
        _tag_runs(tf._txBody)
        for r in tf._txBody.iter(qn("a:r")):
            rPr = r.find(qn("a:rPr"))
            for t in ("a:latin", "a:ea"):
                rPr.find(qn(t)).set("typeface", "DejaVu Sans Mono")
        return top + h

    def source(self, s, text, left=LEFT, width=FULL_W):
        """出典（12pt）．スライド下端に置く．"""
        if text:
            self.textbox(s, text, left, SRC_TOP, width, 384048, size=12)

    # ---- スライド種別 ----
    def title_slide(self, title, subtitle="", notes=""):
        s = self._new(L_TITLE)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        if subtitle:
            s.placeholders[1].text = subtitle
            _tag_runs(s.placeholders[1].text_frame._txBody)
        self._notes(s, notes)
        return s

    def section(self, title, sub="", notes=""):
        s = self._new(L_SECTION)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        ph = s.placeholders[1]
        if sub:
            ph.text = sub
            _tag_runs(ph.text_frame._txBody)
        else:
            ph._element.getparent().remove(ph._element)
        self._notes(s, notes)
        return s

    def bullets(self, title, items, notes="", source="", size=None):
        s = self._new(L_CONTENT)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        self._fill(s.placeholders[1], items, size)
        self._shrink_body(s, source)
        self.source(s, source)
        self._notes(s, notes)
        self.main_count += 1
        return s

    def _shrink_body(self, s, source):
        if source:  # 出典と重ならないよう本文枠の高さを縮める
            ph = s.placeholders[1]
            ph.left, ph.top, ph.width = Emu(LEFT), Emu(BODY_TOP), Emu(FULL_W)
            ph.height = Emu(SRC_TOP - BODY_TOP - 50000)

    def two_col(self, title, left=None, right=None, left_image=None, right_image=None, notes="", source="", size=None):
        """左右2段．各段は文字列リスト（箇条書き）か画像パス．"""
        s = self._new(L_TWO)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        phs = [p for p in s.placeholders if p.placeholder_format.idx in (1, 2)]
        h = (SRC_TOP - BODY_TOP - 50000) if source else BODY_H
        geo = ((LEFT, 5687293), (6172200, 5738750))
        for (gl, gw), ph, items, img in zip(geo, phs, (left, right), (left_image, right_image)):
            ph.left, ph.top, ph.width, ph.height = Emu(gl), Emu(BODY_TOP), Emu(gw), Emu(h)
            if img:
                self._place_image(s, img, ph.left, ph.top, ph.width, ph.height)
                ph._element.getparent().remove(ph._element)
            else:
                self._fill(ph, items or [], size)
        self.source(s, source)
        self._notes(s, notes)
        self.main_count += 1
        return s

    def _place_image(self, s, path, left, top, width, height):
        from PIL import Image

        w, h = Image.open(path).size
        k = min(width / w, height / h)
        iw, ih = int(w * k), int(h * k)
        return s.shapes.add_picture(path, Emu(int(left + (width - iw) / 2)), Emu(int(top + (height - ih) / 2)), Emu(iw), Emu(ih))

    def image(self, title, path, caption="", notes="", source=""):
        """タイトル＋大きな図．図は本文領域に収まる最大サイズで中央配置．キャプションは図の下（16pt）．"""
        s = self._new(L_TITLEONLY)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        cap_h = 450000 if caption else 0
        bottom = SRC_TOP - 50000
        self._place_image(s, path, LEFT, BODY_TOP, FULL_W, bottom - BODY_TOP - cap_h)
        if caption:
            self.textbox(s, caption, LEFT, bottom - cap_h, FULL_W, cap_h, size=16, align=PP_ALIGN.CENTER)
        self.source(s, source)
        self._notes(s, notes)
        self.main_count += 1
        return s

    def table(self, title, rows, col_widths=None, size=18, notes="", source="", lead=None, highlight=None):
        """rows[0] が見出し行．lead: 表の上に置く1行（24pt）．highlight: 強調するセル (行, 列) の集合．"""
        s = self._new(L_TITLEONLY)
        s.shapes.title.text = title
        _tag_runs(s.shapes.title.text_frame._txBody)
        top = BODY_TOP
        if lead:
            self.textbox(s, lead, LEFT, top, FULL_W, 500000, size=24)
            top += 600000
        nr, nc = len(rows), len(rows[0])
        row_h = 480000
        gf = s.shapes.add_table(nr, nc, Emu(LEFT), Emu(top), Emu(FULL_W), Emu(row_h * nr))
        tbl = gf.table
        if col_widths:
            tot = sum(col_widths)
            for i, w in enumerate(col_widths):
                tbl.columns[i].width = Emu(int(FULL_W * w / tot))
        for i, row in enumerate(rows):
            tbl.rows[i].height = Emu(row_h)
            for j, v in enumerate(row):
                c = tbl.cell(i, j)
                c.text = str(v)
                for p in c.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(size)
                        r.font.bold = i == 0 or bool(highlight and (i, j) in highlight)
                _tag_runs(c.text_frame._txBody)
        self.source(s, source)
        self._notes(s, notes)
        self.main_count += 1
        return s

    def save(self, path):
        self.prs.save(path)
        return path


# ---------------------------------------------------------------------------
# 数式（PowerPoint の数式オブジェクト = OMML）。2026-11-16 追加。
# LaTeX を pandoc で OMML に変換し，mc:AlternateContent（Choice: a14:m，Fallback: 画像）で埋め込む．
# PowerPoint では編集できる数式として表示され，LibreOffice の画像化では Fallback の画像が使われる（検査③用）．
# ---------------------------------------------------------------------------
import hashlib
import subprocess
import tempfile
import zipfile

_NS_M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_NS_A14 = "http://schemas.microsoft.com/office/drawing/2010/main"
_NS_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_OMML_CACHE = {}
_PNG_DIR = os.path.join(tempfile.gettempdir(), "quant_eq_png")


def latex_to_omml(latex):
    """LaTeX（数式部分のみ）を m:oMath の XML 文字列に変換（pandoc 経由）．"""
    if latex in _OMML_CACHE:
        return _OMML_CACHE[latex]
    with tempfile.TemporaryDirectory() as d:
        md = os.path.join(d, "e.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write("$$" + latex + "$$\n")
        out = os.path.join(d, "e.docx")
        subprocess.run(["pandoc", md, "-o", out], check=True)
        xml = zipfile.ZipFile(out).read("word/document.xml").decode("utf-8")
    root = etree.fromstring(xml.encode("utf-8"))
    om = root.find(".//{%s}oMath" % _NS_M)
    s = etree.tostring(om).decode("utf-8")
    if "\\boldsymbol" in latex:  # pandoc は \boldsymbol を太字（立体）にするので，教科書どおり太字斜体にする
        s = s.replace('m:val="b"', 'm:val="bi"')
    _OMML_CACHE[latex] = s
    return s


def latex_png(latex, size_pt, dpi=300):
    """Fallback 用の透明背景PNG（matplotlib mathtext）．(path, 幅EMU, 高さEMU) を返す．"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(_PNG_DIR, exist_ok=True)
    key = hashlib.md5(f"{latex}|{size_pt}".encode()).hexdigest()[:16]
    path = os.path.join(_PNG_DIR, key + ".png")
    plt.rcParams["mathtext.fontset"] = "cm"
    fig = plt.figure(figsize=(0.1, 0.1))
    fig.text(0, 0, "$" + latex + "$", fontsize=size_pt, color="#222222")
    fig.savefig(path, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    from PIL import Image

    w, h = Image.open(path).size
    return path, int(w / dpi * 914400), int(h / dpi * 914400)


def equation(deck, slide, latex, left, top, width, size=32, align="center", fallback=None):
    """数式オブジェクトを置く．width はこの式が使える横幅（EMU）．置いた高さ（EMU）を返す．
    size は pt（本編の本文 28pt と同程度か大きく）．"""
    png, iw, ih = latex_png(fallback or re.sub(r"\\boxed", "", latex), size * 0.82)  # OMML の Cambria Math と見た目の大きさを揃える係数（\boxed は画像では省く）
    if iw > width:  # 幅に収まらないときは画像（と枠）を縮める
        k = width / iw
        iw, ih = int(iw * k), int(ih * k)
    h = max(ih, int(size * 12700 * 1.5))
    x = {"center": left + (width - iw) // 2, "left": left, "right": left + width - iw}[align]
    shape_id = max([int(i) for i in slide.shapes._spTree.xpath("//p:cNvPr/@id")] + [1]) + 1
    _, rid = slide.part.get_or_add_image_part(png)
    omml = latex_to_omml(latex)
    om = etree.fromstring(omml.encode("utf-8"))
    for r in om.iter("{%s}r" % _NS_M):  # 各 run に文字サイズと数式フォントを付ける
        rpr = etree.Element("{%s}rPr" % _NS_A, lang="en-US", sz=str(int(size * 100)))
        if any(anc.tag == "{%s}borderBox" % _NS_M for anc in r.iterancestors()):  # \boxed{} の中は赤（枠も赤になる）
            sf = etree.SubElement(rpr, "{%s}solidFill" % _NS_A)
            etree.SubElement(sf, "{%s}srgbClr" % _NS_A, val="C0392B")
        etree.SubElement(rpr, "{%s}latin" % _NS_A, typeface="Cambria Math", panose="02040503050406030204")
        etree.SubElement(rpr, "{%s}ea" % _NS_A, typeface="Cambria Math")
        mrpr = r.find("{%s}rPr" % _NS_M)
        if mrpr is not None:
            mrpr.addnext(rpr)
        else:
            r.insert(0, rpr)
    para = etree.Element("{%s}oMathPara" % _NS_M)
    ppr = etree.SubElement(para, "{%s}oMathParaPr" % _NS_M)
    etree.SubElement(ppr, "{%s}jc" % _NS_M).set("{%s}val" % _NS_M, {"center": "center", "left": "left", "right": "right"}[align])
    para.append(om)
    para_xml = etree.tostring(para).decode("utf-8")
    name = f"数式 {shape_id}"
    descr = latex.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "'")
    xml = f"""<mc:AlternateContent xmlns:mc="{_NS_MC}" xmlns:p="{_NS_P}" xmlns:a="{_NS_A}" xmlns:r="{_NS_R}" xmlns:m="{_NS_M}">
<mc:Choice xmlns:a14="{_NS_A14}" Requires="a14">
<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}" descr="{descr}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{left}" y="{top}"/><a:ext cx="{width}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>
<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"><a:noAutofit/></a:bodyPr><a:lstStyle/>
<a:p><a:pPr algn="{ {'center': 'ctr', 'left': 'l', 'right': 'r'}[align] }"/><a14:m>{para_xml}</a14:m></a:p></p:txBody></p:sp>
</mc:Choice>
<mc:Fallback>
<p:pic><p:nvPicPr><p:cNvPr id="{shape_id}" name="{name}" descr="{descr}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>
<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
<p:spPr><a:xfrm><a:off x="{x}" y="{top + (h - ih) // 2}"/><a:ext cx="{iw}" cy="{ih}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>
</mc:Fallback></mc:AlternateContent>"""
    slide.shapes._spTree.append(etree.fromstring(xml.encode("utf-8")))
    return h


Deck.equation = lambda self, slide, latex, left, top, width, size=32, align="center", fallback=None: equation(
    self, slide, latex, left, top, width, size, align, fallback)
