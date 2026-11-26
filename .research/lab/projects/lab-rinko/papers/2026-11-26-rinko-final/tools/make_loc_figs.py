"""図8.21(a) に赤枠を描き、数式がモデルのどこに当たるかを示す図を作る（figures/made/）。
使い方: python tools/make_loc_figs.py   （先に make_book_figs.py で figures/book/fig8_21a.png を作っておく）"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "figures/book/fig8_21a.png")
OUT = os.path.join(HERE, "figures/made")
RED = (192, 57, 43)
BOXES = {  # 図8.21(a)（1280×725）上の座標
    "loc_repadapter": [(352, 186, 423, 478), (862, 372, 1178, 444)],          # RepAdapter（ViT と LLM）
    "loc_repadapter_sa": [(352, 186, 508, 478), (862, 292, 1178, 444)],       # RepAdapter＋SA（まとめる範囲）
    "loc_adapter": [(652, 172, 738, 481)],                                    # 画像エンコーダ後のアダプタ
}
os.makedirs(OUT, exist_ok=True)
for name, boxes in BOXES.items():
    im = Image.open(SRC).convert("RGB")
    d = ImageDraw.Draw(im)
    for b in boxes:
        d.rectangle(b, outline=RED, width=9)
    im.save(os.path.join(OUT, name + ".png"))
    print(name)
