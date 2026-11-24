"""Appendix A images: interval grid and single-frame crop."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CELL = 256
try:
    FONT = ImageFont.load_default(size=18)
except TypeError:
    FONT = ImageFont.load_default()


def crop_cell(img, box, color, label, dotted):
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    cw, ch = 2 * w, 2 * h
    s = min(CELL / cw, CELL / ch)
    x0, y0 = cx - cw / 2, cy - ch / 2
    # region of the source covered by the (padded) crop
    canvas = Image.new("RGB", (int(round(cw)) + 1, int(round(ch)) + 1), (0, 0, 0))
    sx0, sy0 = max(0, int(round(x0))), max(0, int(round(y0)))
    sx1, sy1 = min(img.width, int(round(x0 + cw))), min(img.height, int(round(y0 + ch)))
    if sx1 > sx0 and sy1 > sy0:
        canvas.paste(img.crop((sx0, sy0, sx1, sy1)), (sx0 - int(round(x0)), sy0 - int(round(y0))))
    nw, nh = max(1, int(round(canvas.width * s))), max(1, int(round(canvas.height * s)))
    canvas = canvas.resize((nw, nh), Image.BILINEAR)
    cell = Image.new("RGB", (CELL, CELL), (0, 0, 0))
    ox, oy = (CELL - nw) // 2, (CELL - nh) // 2
    cell.paste(canvas, (ox, oy))
    d = ImageDraw.Draw(cell)
    bx0, by0 = ox + (x - x0) * s, oy + (y - y0) * s
    bx1, by1 = bx0 + w * s, by0 + h * s
    if dotted:
        for (a, b, c2, d2) in ((bx0, by0, bx1, by0), (bx1, by0, bx1, by1), (bx1, by1, bx0, by1), (bx0, by1, bx0, by0)):
            L = max(abs(c2 - a), abs(d2 - b)); n = int(L // 6) + 1
            for k in range(0, n, 2):
                t0, t1 = k / n, min(1, (k + 1) / n)
                d.line([(a + (c2 - a) * t0, b + (d2 - b) * t0), (a + (c2 - a) * t1, b + (d2 - b) * t1)], fill=color, width=2)
    else:
        d.rectangle([bx0, by0, bx1, by1], outline=color, width=2)
    if label is not None:
        d.rectangle([0, 0, 70, 22], fill=(0, 0, 0))
        d.text((3, 1), label, fill=(255, 255, 255), font=FONT)
    return cell


def grid(cells, cols=4):
    rows = (len(cells) + cols - 1) // cols
    g = Image.new("RGB", (cols * CELL, rows * CELL), (40, 40, 40))
    for i, c in enumerate(cells):
        g.paste(c, ((i % cols) * CELL, (i // cols) * CELL))
    return g
