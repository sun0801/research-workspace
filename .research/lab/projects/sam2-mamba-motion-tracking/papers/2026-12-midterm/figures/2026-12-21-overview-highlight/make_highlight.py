"""全体図（../2026-12-19-overview-from-poster/overview_relabeled.png）を、SAM2 の枠（緑）の中と外で塗り分けた図を作る（中間発表の8・9枚目用）。
- overview_candidate_selection.png（8枚目）：SAM2 の中を薄くし、外（候補選択モジュール・入力動画・追跡結果）を残す。
  候補の選び方に affinity score を使うので、affinity head とその線だけは中でも残す。
- overview_feature_update.png（9枚目）：SAM2 の外を薄くし、中（memory attention・temporal Mamba・mask decoder など）を残す。
12/21 にユーザーの方針で、モジュールの部分だけを残す形から変更した。"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw
HERE = Path(__file__).parent
SRC = HERE.parent / '2026-12-19-overview-from-poster' / 'overview_relabeled.png'
S = 6330 / 2576  # 表示座標（幅2576）→ 元画像の座標
# SAM2 の枠（緑の背景）の形。上の段は mask decoder の右で切れ、下の段は右端まで伸びる
PANEL_POLY = [(242, 38), (1385, 38), (1385, 262), (2600, 262), (2600, 490), (242, 490)]
FEATURE_LABEL = [(730, 10, 1100, 50)]  # 「時系列特徴更新モジュール」の文字（枠の上端にかかる）
AFFINITY = [(1355, 175, 1378, 350),   # mask decoder の出力から下りる線
            (1375, 300, 1900, 360),   # affinity head への線と affinity head
            (1890, 270, 2175, 345)]   # affinity score の文字と、マスク候補選択へ上がる線
# 黒い線が枠の境を横切る部分（線の黒だけを残し、枠の緑の線は残さない）
CROSS8 = [(1372, 168, 1400, 186),     # mask decoder → 候補マスクの矢印
          (2150, 250, 2172, 280)]     # affinity score → マスク候補選択の線
FADE = 0.75  # 残さない部分を白に寄せる割合
PANEL = (232, 247, 242)  # SAM2 の枠の背景色

im = Image.open(SRC).convert('RGB')
faded = Image.blend(im, Image.new('RGB', im.size, 'white'), FADE)
r, g, b = ImageChops.difference(im, Image.new('RGB', im.size, PANEL)).split()
notpanel = ImageChops.add(ImageChops.add(r, g), b).point(lambda v: 255 if v > 12 else 0)
sc = lambda pts: [(int(round(x * S)), int(round(y * S))) for x, y in pts]

inside = Image.new('L', im.size, 0)
ImageDraw.Draw(inside).polygon(sc(PANEL_POLY), fill=255)

def add_boxes(mask, boxes):
    # 枠の背景色の画素は薄いままにして、四角い跡を残さない
    for box in boxes:
        x0, y0, x1, y1 = (int(round(v * S)) for v in box)
        mask.paste(ImageChops.lighter(mask.crop((x0, y0, x1, y1)), notpanel.crop((x0, y0, x1, y1))), (x0, y0))
    return mask

# 8枚目は枠の線も SAM2 側として薄くするため、中の形を線の太さぶん外へ広げる
inside8 = inside.copy()
ImageDraw.Draw(inside8).polygon(sc(PANEL_POLY), outline=255, width=24)
keep8 = add_boxes(ImageChops.invert(inside8), AFFINITY)
dark = im.convert('L').point(lambda v: 255 if v < 80 else 0)
for box in CROSS8:
    x0, y0, x1, y1 = (int(round(v * S)) for v in box)
    keep8.paste(ImageChops.lighter(keep8.crop((x0, y0, x1, y1)), dark.crop((x0, y0, x1, y1))), (x0, y0))
keep9 = add_boxes(inside.copy(), FEATURE_LABEL)
for name, mask in (('overview_candidate_selection.png', keep8), ('overview_feature_update.png', keep9)):
    Image.composite(im, faded, mask).save(HERE / name)
    print('saved', name)
