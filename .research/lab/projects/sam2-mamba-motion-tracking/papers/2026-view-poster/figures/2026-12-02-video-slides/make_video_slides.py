#!/usr/bin/env python3
"""ViEW 2026 用の動画スライドの修正分（2枚）を、研究室テンプレートで作る。

1. 定性結果 dancetrack0010：MIRU の発表資料の2枚目の作り直し。SAM2・SAMURAI・手法1 の3本を同時に再生する。
   MIRU 資料では SAMURAI の位置に手法1と同じ動画が入っていたので、正しい SAMURAI の動画を使う。
   再生の設定（スライドが始まると3本とも再生、クリックで一時停止）は MIRU 資料の2枚目のものを写す。
2. 手法2の結果の表（DanceTrack val 25系列、tiny、同じ設定で比較）。

テンプレートと共通部品は研究室輪講の tools（lab-rinko の slidekit.py・template.pptx・render.sh）を使う。
usage: python make_video_slides.py   （python-pptx・opencv が要る。PDF は render.sh＝LibreOffice）
"""
import copy
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import cv2
from lxml import etree
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu

HERE = Path(__file__).resolve().parent
POSTER_DIR = HERE.parents[1]
PROJECTS = POSTER_DIR.parents[2]
TOOLS = PROJECTS / "lab-rinko/papers/2026-11-26-rinko-final/tools"
sys.path.insert(0, str(TOOLS))
from slidekit import BODY_TOP, FULL_W, LEFT, SRC_TOP, Deck, _tag_runs  # noqa: E402

MIRU_DECK = POSTER_DIR.parent / "2026-miru" / "発表資料.pptx"
OUT_PPTX = POSTER_DIR / "2026-12-02-video-slides-update.pptx"
VIS = Path("/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/visualization")
SAM2_0010 = VIS / "sam2/tiny/dancetrack0010.mp4"  # MIRU 資料の SAM2 と同じファイル（サイズ一致）
SAMURAI_0010 = VIS / "samurai/tiny/dancetrack0010.mp4"  # ほかの3系列の SAMURAI と同じフォルダ
POSTER_FRAME = 0  # 表紙（再生前に見える画像）。MIRU 資料と同じく先頭フレーム

# 手法2の表。出どころ: 2025_03_aburatani_sam2/results/m2_tiny_20261126/trackeval25/tiny_{T0,TAb,TBS}/pedestrian_summary.txt
TABLE = [
    ["", "HOTA↑", "DetA↑", "AssA↑", "IDF1↑", "IDSW↓"],
    ["SAM2（Mambaなし）", "53.51", "48.09", "59.92", "61.15", "1580"],
    ["手法2（位置合わせなし）", "53.26", "47.63", "59.85", "60.98", "1510"],
    ["手法2（位置合わせあり）", "55.16", "49.98", "61.16", "63.48", "1384"],
]
NOTES = [
    "Mambaだけを MOSE で学習し，DanceTrack にはそのまま適用（SAM2 は固定）",
    "位置合わせ：9×9パッチのブロックごとの平行移動で状態を運ぶ（学習なし）",
    "物体スコアの閾値 −1，1回の学習（単一 seed）",
    "ポスターの表の SAM2 の行とは推論の設定が異なるため，この表の中で比べる",
]


def grab(video, n, out):
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_FRAMES, n)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError(f"cannot read frame {n} of {video}")
    cv2.imwrite(str(out), frame)
    return out


def miru_slide2(tmp):
    """MIRU 資料の2枚目から、手法1（Ours、下中央、spid 3）の動画と再生の設定（p:timing）を取り出す。"""
    with zipfile.ZipFile(MIRU_DECK) as z:
        xml = z.read("ppt/slides/slide2.xml")
        rels = z.read("ppt/slides/_rels/slide2.xml.rels").decode()
        sld = etree.fromstring(xml)
        pic = sld.xpath('.//p:pic[p:nvPicPr/p:cNvPr/@id="3"]', namespaces=sld.nsmap)[0]
        assert pic.xpath(".//a:off/@x", namespaces=sld.nsmap)[0] == "3905596"  # 下中央＝Ours
        rid = pic.xpath(".//a:videoFile", namespaces=sld.nsmap)[0].get(qn("r:link"))
        target = re.search(rf'Id="{rid}"[^>]*Target="\.\./media/([^"]+)"', rels).group(1)
        ours = Path(tmp) / "ours-dancetrack0010.mp4"
        ours.write_bytes(z.read(f"ppt/media/{target}"))
    timing = sld.find(qn("p:timing"))
    return ours, timing


def video_slide(d, tmp):
    ours, timing = miru_slide2(tmp)
    s = d._new(5)  # タイトルのみ
    s.shapes.title.text = "定性結果：dancetrack0010"
    _tag_runs(s.shapes.title.text_frame._txBody)
    label_h, gap = 400000, 80000
    vh = (SRC_TOP - BODY_TOP - 2 * (label_h + gap) - 60000) // 2
    vw = vh * 16 // 9
    top2 = BODY_TOP + vh + label_h + 2 * gap
    cx = LEFT + FULL_W // 2
    place = {  # 名前: (動画, left, top, MIRU 資料での spid)
        "SAM2": (SAM2_0010, cx - vw - 300000, BODY_TOP, "4"),
        "SAMURAI": (SAMURAI_0010, cx + 300000, BODY_TOP, "5"),
        "手法1（Ours）": (ours, cx - vw // 2, top2, "3"),
    }
    spid = {}
    for name, (video, left, top, old) in place.items():
        poster = grab(video, POSTER_FRAME, Path(tmp) / f"poster-{old}.png")
        mv = s.shapes.add_movie(str(video), Emu(left), Emu(top), Emu(vw), Emu(vh),
                                poster_frame_image=str(poster), mime_type="video/mp4")
        spid[old] = str(mv.shape_id)
        d.textbox(s, name, left, top + vh + gap // 2, vw, label_h, size=20, align=PP_ALIGN.CENTER)
    # python-pptx が付けた再生の設定（クリックで再生）を、MIRU 資料の設定（3本同時に自動再生）に置き換える
    sld = s._element
    for old_t in sld.findall(qn("p:timing")):
        sld.remove(old_t)
    t = copy.deepcopy(timing)
    for tgt in t.iter(qn("p:spTgt")):
        tgt.set("spid", spid[tgt.get("spid")])
    ext = sld.find(qn("p:extLst"))
    if ext is not None:
        ext.addprevious(t)
    else:
        sld.append(t)
    d.source(s, "DanceTrack val．全対象を正解の枠で初期化．枠の色と番号は track ID")
    d._notes(s, "上の左がSAM2，右がSAMURAI，下が手法1．3本は同時に再生される（クリックで一時停止）")
    return s


def table_slide(d):
    s = d.table("手法2（SAM2の内側）の結果", TABLE, col_widths=[3.4, 1.32, 1.32, 1.32, 1.32, 1.32], size=20,
                lead="DanceTrack val 25系列．SAM2.1 Hiera-tiny を固定し，同じ設定で比較",
                highlight={(3, j) for j in range(1, 6)},
                notes="同じ設定のSAM2（53.51）と比べると，位置合わせありの手法2は HOTA +1.65，IDSW 1580→1384．"
                      "系列ごとの差の95%区間は，HOTA は0をわずかにまたぎ，IDF1・IDSW は0をまたがない")
    top = BODY_TOP + 600000 + 480000 * len(TABLE) + 300000
    d.textbox(s, "\n".join("• " + n for n in NOTES), LEFT, top, FULL_W, SRC_TOP - top, size=18)
    return s


def main():
    d = Deck()
    with tempfile.TemporaryDirectory() as tmp:
        video_slide(d, tmp)
        table_slide(d)
        # テンプレートに残る元の資料のセクション情報（消したスライドを指す）を外す。残すと PowerPoint が修復を求めうる
        for sec in list(d.prs.part._element.iter("{http://schemas.microsoft.com/office/powerpoint/2010/main}sectionLst")):
            ext = sec.getparent()
            ext.getparent().remove(ext)
        d.save(str(OUT_PPTX))
    subprocess.run(["bash", str(TOOLS / "render.sh"), str(OUT_PPTX), str(HERE / "render")], check=True)
    pdf = HERE / "render" / (OUT_PPTX.stem + ".pdf")
    # LibreOffice の PDF は動画を埋め込むので約300MBになる。Ghostscript で書き直して動画を外す（表紙の静止画は残る）
    out_pdf = POSTER_DIR / pdf.name
    subprocess.run(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/prepress",
                    f"-sOutputFile={out_pdf}", str(pdf)], check=True)
    pdf.unlink()
    print("wrote", OUT_PPTX, out_pdf)


if __name__ == "__main__":
    main()
