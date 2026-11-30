"""Share card, 1200x630: the neon sign over the night hill, house and graves, and the title in English and Thai."""
import math, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = pathlib.Path(__file__).resolve().parent.parent / "docs" / "card.jpg"
W, H = 1200, 630
BONE, GHOST, GOLD, DARK = (243, 238, 224), (141, 255, 192), (255, 210, 74), (4, 5, 10)
img = Image.new("RGB", (W, H))
d = ImageDraw.Draw(img)
top, bot = (3, 4, 10), (22, 32, 58)
for y in range(H):
    u = min(1, y / (H * .78))
    d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * u) for i in range(3)))
r = random.Random(7)
for _ in range(170):
    x, y, s = r.random() * W, r.random() * H * .6, r.random() * 1.4 + .4
    d.ellipse([x - s, y - s, x + s, y + s], fill=BONE)
# moon and halo
halo = Image.new("RGB", (W, H), (0, 0, 0))
hd = ImageDraw.Draw(halo)
mx, my, mr = 1030, 120, 62
hd.ellipse([mx - mr * 2.2, my - mr * 2.2, mx + mr * 2.2, my + mr * 2.2], fill=(70, 70, 66))
glow = halo.filter(ImageFilter.GaussianBlur(55))
img = Image.fromarray(np.clip(np.asarray(img).astype("int16") + np.asarray(glow).astype("int16"), 0, 255).astype("uint8"))
d = ImageDraw.Draw(img)
d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=BONE)
for cx, cy, cr in [(-.3, -.2, .22), (.25, .3, .16), (.1, -.45, .1)]:
    d.ellipse([mx + cx * mr - cr * mr, my + cy * mr - cr * mr, mx + cx * mr + cr * mr, my + cy * mr + cr * mr], fill=(200, 198, 190))

def ridge(x, k):
    return H * (.72 + .1 * k) + math.sin(x / (190 + 70 * k) + k * 2.1) * H * .03 + math.sin(x / 83 + k) * H * .008

d.polygon([(0, H)] + [(x, ridge(x, 0)) for x in range(0, W + 20, 10)] + [(W, H)], fill=(12, 18, 32))
# house
hx, u = 930, 19
hy = ridge(hx, 0) + u * .6
d.rectangle([hx - 4 * u, hy - 6 * u, hx + 4 * u, hy], fill=DARK)
d.polygon([(hx - 4.8 * u, hy - 6 * u), (hx, hy - 10 * u), (hx + 4.8 * u, hy - 6 * u)], fill=DARK)
d.rectangle([hx + 3 * u, hy - 11 * u, hx + 5.6 * u, hy], fill=DARK)
d.polygon([(hx + 2.5 * u, hy - 11 * u), (hx + 4.3 * u, hy - 15 * u), (hx + 6.1 * u, hy - 11 * u)], fill=DARK)
d.rectangle([hx - 2.6 * u, hy - 10.2 * u, hx - 1.6 * u, hy - 7.6 * u], fill=DARK)
for sx, sy in [(-3, -5), (1, -5), (-1, -2.6), (3.7, -9.6), (3.7, -3.4)]:
    d.rectangle([hx + sx * u, hy + sy * u, hx + (sx + 1.1) * u, hy + (sy + 1.5) * u], fill=GOLD)
# near ridge and graves
d.polygon([(0, H)] + [(x, ridge(x, 1)) for x in range(0, W + 20, 10)] + [(W, H)], fill=(2, 3, 6))
for i in range(9):
    gx = 640 + i * 62 + r.random() * 20
    gy = ridge(gx, 1) + 4
    s = 16 + r.random() * 8
    if i % 3 == 1:
        d.rectangle([gx - .18 * s, gy - 2.2 * s, gx + .18 * s, gy], fill=(2, 3, 6))
        d.rectangle([gx - .7 * s, gy - 1.7 * s, gx + .7 * s, gy - 1.36 * s], fill=(2, 3, 6))
    else:
        d.rectangle([gx - .7 * s, gy - 1.2 * s, gx + .7 * s, gy], fill=(2, 3, 6))
        d.ellipse([gx - .7 * s, gy - 1.9 * s, gx + .7 * s, gy - .5 * s], fill=(2, 3, 6))

F = "/System/Library/Fonts/Supplemental/"
sign = ImageFont.truetype(F + "Impact.ttf", 230)
big = ImageFont.truetype(F + "Impact.ttf", 74)
th = ImageFont.truetype(F + "Tahoma Bold.ttf", 54)
small = ImageFont.truetype(F + "Courier New Bold.ttf", 27)
thsmall = ImageFont.truetype(F + "Tahoma.ttf", 29)

# neon sign: P = NP with the slash drawn through the equals sign
layer = Image.new("RGB", (W, H), (0, 0, 0))
ld = ImageDraw.Draw(layer)
x, y = 60, 44
ld.text((x, y), "P", font=sign, fill=GHOST)
px = x + ld.textlength("P", font=sign) + 22
ld.text((px, y), "=", font=sign, fill=GHOST)
ew = ld.textlength("=", font=sign)
ld.text((px + ew + 22, y), "NP", font=sign, fill=GHOST)
cxm, cym = px + ew / 2, y + 150
a = math.radians(24)
hw, hl = 11, 98
pts = []
for sx, sy in [(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)]:
    pts.append((cxm + sx * math.cos(a) - sy * math.sin(a), cym + sx * math.sin(a) + sy * math.cos(a)))
ld.polygon(pts, fill=GHOST)
base = np.asarray(img).astype("int16")
for blur, k in [(34, .55), (12, .7)]:
    base = base + (np.asarray(layer.filter(ImageFilter.GaussianBlur(blur))).astype("int16") * k).astype("int16")
img = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
mask = layer.convert("L").point(lambda v: 255 if v > 40 else 0)
img.paste(Image.new("RGB", (W, H), (226, 255, 238)), (0, 0), mask)
d = ImageDraw.Draw(img)
d.text((64, 322), "A GHOST STORY", font=big, fill=BONE)
d.text((66, 408), "เรื่องผี", font=th, fill=(185, 179, 162))
d.text((66, 492), "Nobody has seen it. The furniture is moving.", font=small, fill=BONE)
d.text((66, 530), "ยังไม่มีใครเห็นตัว แต่ข้าวของในบ้านขยับเอง", font=thsmall, fill=(185, 179, 162))
d.text((66, 580), "nanobotco.github.io/p-vs-np", font=small, fill=GOLD)
img.save(out, quality=88)
print(out)
