"""教科書の写真から図を切り出す（ゆがみ補正つき）。
1) ページ写真を page-dewarp（https://github.com/lmmx/page-dewarp）で平らにする:
   page-dewarp -nb 1 -z 1.0 -x 8 -y 8 p321.png ...   → p321_thresh.png（2値化なしのグレースケール）
   入力 pNNN.png は、写真を正立させてページ部分だけ切り出したもの
2) このスクリプトで、平らにしたページから図を切り出し、背景を白く・文字を濃くする
使い方: python make_book_figs.py <page-dewarp の出力フォルダ> <出力フォルダ>
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
# (ページ, x0, y0, x1, y1)：ページ全体に対する割合（%）
CROPS = {
    "tab8_1": (321, 9.5, 9.6, 96.5, 39.8),
    "fig8_20": (322, 31.5, 7.3, 79.5, 43.1),
    "fig8_21a": (324, 14.0, 8.3, 64.0, 27.9),
    "fig8_21b": (324, 66.3, 8.3, 90.5, 27.4),
    "fig8_22": (326, 32.0, 8.4, 75.5, 26.8),
    "fig8_23": (328, 13.0, 8.0, 93.5, 20.4),
}


def normalize(page):
    """照明のむらを割り算で消す（ページ全体で背景の明るさを推定）。"""
    import cv2

    a = np.asarray(page.convert("L"), dtype=np.float32)
    small = cv2.resize(a, (a.shape[1] // 16, a.shape[0] // 16), interpolation=cv2.INTER_AREA)
    bg = cv2.dilate(small, np.ones((9, 9), np.uint8))          # 文字を消して紙の明るさだけ残す
    bg = cv2.GaussianBlur(bg, (0, 0), 6)
    bg = cv2.resize(bg, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)
    return a / np.maximum(bg, 1)


def clean(n):
    """n: 紙＝1 に正規化した明るさ。裏写り（紙より数%暗い）は白に、線は黒に。"""
    white, black = 0.90, 0.38
    b = np.clip((n - black) / (white - black), 0, 1) ** 1.1 * 255
    out = Image.fromarray(b.astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.5, percent=50, threshold=2))


_cache = {}
for name, (p, x0, y0, x1, y1) in CROPS.items():
    if p not in _cache:
        _cache[p] = normalize(Image.open(f"{SRC}/p{p}_thresh.png"))
    n = _cache[p]
    H, W = n.shape
    c = n[int(H * y0 / 100):int(H * y1 / 100), int(W * x0 / 100):int(W * x1 / 100)]
    clean(c).save(f"{OUT}/{name}.png")
    print(name, c.shape[::-1])
