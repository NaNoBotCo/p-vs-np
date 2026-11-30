"""Share cards for the P vs NP site.

Run `python3 tools/card.py` from anywhere. It writes:
  docs/card.jpg                          default card, 1200x630
  docs/cards/status-{en,th}.jpg          status card, 1200x630
  docs/cards/status-story-{en,th}.jpg    status card, 1080x1920
  docs/cards/<event id>-{en,th}.jpg      one card per event in data/events.json

Fonts come from fonts/ (Kanit, SIL OFL 1.1). Random seeds are fixed and the
script reads no clock, no system font and no network, so a rerun gives the
same bytes. Dates come from the data files.
"""
import json, math, pathlib, random, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
DOCS = ROOT / "docs"
ADDRESS = "nanobotco.github.io/p-vs-np"

BONE, GHOST, GOLD = (243, 238, 224), (141, 255, 192), (255, 210, 74)
DIM, DARK, GROUND = (185, 179, 162), (4, 5, 10), (2, 3, 6)

TH_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
             "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
EN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
REPORT_TYPES = {
    "rumour": ("Rumour", "ข่าวลือ"),
    "hearsay": ("Hearsay", "คำบอกเล่า"),
    "prediction": ("Prediction", "คำทำนาย"),
    "released": ("Released work", "งานที่เผยแพร่แล้ว"),
    "evaluation": ("Outside check", "การตรวจจากภายนอก"),
    "market": ("Betting market", "ตลาดพนัน"),
    "project": ("Project", "โครงการ"),
}
STANDING = {
    "scaffolding": ("Review open", "ยังตรวจไม่เสร็จ"),
    "carved": ("Written up by experts", "ผู้เชี่ยวชาญเขียนอธิบายแล้ว"),
}

# ---------------------------------------------------------------- fonts

_cache = {}


def font(name, size):
    key = (name, int(size))
    if key not in _cache:
        _cache[key] = ImageFont.truetype(str(FONTS / (name + ".ttf")), int(size))
    return _cache[key]


HEAVY, MEDIUM = "Kanit-ExtraBold", "Kanit-Medium"

# ---------------------------------------------------------------- Thai text
# Pillow without raqm places a tone mark at the height of the base letter. When
# the mark follows an upper vowel (ิ ี ึ ื ั ็ ํ) it lands inside the vowel and
# disappears. th_draw draws that mark alone, lifted by TONE_LIFT (TONE_LIFT_HEAVY for the heavy weight) of the font size
# and nudged left by TONE_SHIFT, so it sits above the vowel.

UPPER_VOWELS = set("ัิีึื็ํ")
TONE_MARKS = set("่้๊๋์")
LEADING_VOWELS = set("เแโใไ")
NO_LINE_START = set("ะาำๅๆฯ")
TONE_LIFT, TONE_LIFT_HEAVY, TONE_SHIFT = 0.14, 0.19, -0.05


def is_mark(ch):
    return unicodedata.category(ch) == "Mn" or ch in NO_LINE_START


def clusters(s):
    """Split into units that stay together: leading vowels with their consonant, marks with their base."""
    out = []
    for ch in s:
        if out and (is_mark(ch) or out[-1][-1] in LEADING_VOWELS):
            out[-1] += ch
        else:
            out.append(ch)
    return out


OMEGA = "\u03c9"  # no Kanit or Sarabun glyph: drawn as a vector shape


def omega_box(fnt):
    """Top, height and advance of the drawn omega, matched to the x-height of fnt."""
    b = fnt.getbbox("x")
    xh = b[3] - b[1]
    return b[1], xh, xh * 1.2 + fnt.size * .12


def draw_omega(d, x, y, fnt, fill):
    top, h, adv = omega_box(fnt)
    sx = 4
    w = int(adv) + 4
    m = Image.new("L", (w * sx, int(h + 8) * sx), 0)
    md = ImageDraw.Draw(m)
    lw = max(2, fnt.size * .105) * sx
    pts = []
    for i in range(121):
        t = i / 120
        px = (2 + t * (adv - fnt.size * .12 - 2)) * sx + lw / 2
        py = (4 + h * (.5 - .5 * math.cos(4 * math.pi * t) * (.75 + .25 * math.cos(2 * math.pi * t)))) * sx
        pts.append((px, py))
    md.line(pts, fill=255, width=int(lw), joint="curve")
    for px, py in (pts[0], pts[-1]):
        md.ellipse([px - lw / 2, py - lw / 2, px + lw / 2, py + lw / 2], fill=255)
    m = m.resize((w, int(h + 8)), Image.LANCZOS)
    d._image.paste(Image.new("RGB", m.size, fill), (int(round(x)), int(round(y + top - 4))), m)
    return adv


def th_draw(d, xy, s, fnt, fill):
    """Draw s with its top-left at xy; returns the end x."""
    x, y = xy
    size = fnt.size
    lift = TONE_LIFT_HEAVY if "ExtraBold" in fnt.path else TONE_LIFT
    run = ""
    for c in clusters(s):
        if c == OMEGA:
            d.text((x, y), run, font=fnt, fill=fill)
            x += fnt.getlength(run) + draw_omega(d, x + fnt.getlength(run), y, fnt, fill)
            run = ""
        elif len(c) > 2 and c[-1] in TONE_MARKS and c[-2] in UPPER_VOWELS:
            run += c[:-1]
            d.text((x, y), run, font=fnt, fill=fill)
            x += fnt.getlength(run)
            d.text((x + size * TONE_SHIFT, y - size * lift), c[-1], font=fnt, fill=fill)
            run = ""
        else:
            run += c
    if run:
        d.text((x, y), run, font=fnt, fill=fill)
        x += fnt.getlength(run)
    return x


def width(s, fnt):
    n = s.count(OMEGA)
    return fnt.getlength(s.replace(OMEGA, "")) + n * (omega_box(fnt)[2] if n else 0)


def draw_line(d, x, y, s, fnt, fill, align="l"):
    w = width(s, fnt)
    if align == "r":
        x -= w
    elif align == "c":
        x -= w / 2
    th_draw(d, (x, y), s, fnt, fill)
    return w


# ---------------------------------------------------------------- wrapping


def break_token(tok, fnt, maxw):
    """Split one long token between clusters, never before a mark or after a leading vowel."""
    lines, cur = [], ""
    for c in clusters(tok):
        if cur and width(cur + c, fnt) > maxw:
            lines.append(cur)
            cur = c
        else:
            cur += c
    lines.append(cur)
    return lines


def wrap(text, fnt, maxw, allow_break):
    lines, cur = [], ""
    toks = []
    for tok in text.split(" "):
        if toks and (tok in ("\u2260", "=") or toks[-1].split(" ")[-1] in ("\u2260", "=")):
            toks[-1] += " " + tok  # an operator stays between its two operands
        else:
            toks.append(tok)
    for tok in toks:
        cand = (cur + " " + tok) if cur else tok
        if width(cand, fnt) <= maxw:
            cur = cand
            continue
        if cur:
            lines.append(cur)
            cur = ""
        if width(tok, fnt) > maxw:
            if not allow_break:
                return None
            parts = break_token(tok, fnt, maxw)
            lines += parts[:-1]
            cur = parts[-1]
        else:
            cur = tok
    if cur:
        lines.append(cur)
    return lines


def fit(text, name, box_w, box_h, max_size, min_size, line_k, max_lines=4, step=2, clean_min=48):
    """Largest size whose wrapped text fits the box. Breaks at spaces down to clean_min,
    then allows a break between clusters inside a long word."""
    for allow, lo in ((False, max(min_size, clean_min)), (True, min_size)):
        for size in range(max_size, lo - 1, -step):
            fnt = font(name, size)
            lines = wrap(text, fnt, box_w, allow)
            if lines and len(lines) <= max_lines and len(lines) * size * line_k <= box_h:
                return fnt, lines
    raise ValueError("does not fit: " + text)


def fit_line(text, name, box_w, max_size, min_size=12):
    for size in range(max_size, min_size - 1, -1):
        fnt = font(name, size)
        if width(text, fnt) <= box_w:
            return fnt
    raise ValueError("line too wide: " + text)


# ---------------------------------------------------------------- scene


def add_glow(img, layer, parts):
    base = np.asarray(img).astype("int16")
    for blur, k in parts:
        base = base + (np.asarray(layer.filter(ImageFilter.GaussianBlur(blur))).astype("int16") * k).astype("int16")
    return Image.fromarray(np.clip(base, 0, 255).astype("uint8"))


def scene(W, H, rl, house, moon, graves, stars, seed=7):
    """Night sky, moon, hill, house and gravestones. house=(x, unit); moon=(x, y, r); graves=(x0, count, step, size)."""
    r = random.Random(seed)
    top, bot = (3, 4, 10), (22, 32, 58)
    ys = np.minimum(1, np.arange(H) / (H * .78))[:, None, None]
    arr = np.array(top)[None, None, :] + (np.array(bot) - np.array(top))[None, None, :] * ys
    img = Image.fromarray(np.repeat(arr, W, axis=1).astype("uint8"))
    d = ImageDraw.Draw(img)
    sc = min(W, H) / 630
    for _ in range(stars):
        x, y, s = r.random() * W, r.random() * H * .6, (r.random() * 1.4 + .4) * max(1, sc * .8)
        d.ellipse([x - s, y - s, x + s, y + s], fill=BONE)
    mx, my, mr = moon
    halo = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(halo).ellipse([mx - mr * 2.2, my - mr * 2.2, mx + mr * 2.2, my + mr * 2.2], fill=(70, 70, 66))
    img = add_glow(img, halo, [(mr * .9, 1.0)])
    d = ImageDraw.Draw(img)
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=BONE)
    for cx, cy, cr in [(-.3, -.2, .22), (.25, .3, .16), (.1, -.45, .1)]:
        d.ellipse([mx + cx * mr - cr * mr, my + cy * mr - cr * mr, mx + cx * mr + cr * mr, my + cy * mr + cr * mr],
                  fill=(200, 198, 190))

    def ridge(x, k):
        return H * (rl + .1 * k) + math.sin(x / ((190 + 70 * k) * sc) + k * 2.1) * H * .03 + math.sin(x / (83 * sc) + k) * H * .008

    step = max(4, int(10 * sc))
    xs = range(0, W + 2 * step, step)
    d.polygon([(0, H)] + [(x, ridge(x, 0)) for x in xs] + [(W, H)], fill=(12, 18, 32))
    hx, u = house
    hy = ridge(hx, 0) + u * .6
    d.rectangle([hx - 4 * u, hy - 6 * u, hx + 4 * u, hy], fill=DARK)
    d.polygon([(hx - 4.8 * u, hy - 6 * u), (hx, hy - 10 * u), (hx + 4.8 * u, hy - 6 * u)], fill=DARK)
    d.rectangle([hx + 3 * u, hy - 11 * u, hx + 5.6 * u, hy], fill=DARK)
    d.polygon([(hx + 2.5 * u, hy - 11 * u), (hx + 4.3 * u, hy - 15 * u), (hx + 6.1 * u, hy - 11 * u)], fill=DARK)
    d.rectangle([hx - 2.6 * u, hy - 10.2 * u, hx - 1.6 * u, hy - 7.6 * u], fill=DARK)
    for sx, sy in [(-3, -5), (1, -5), (-1, -2.6), (3.7, -9.6), (3.7, -3.4)]:
        d.rectangle([hx + sx * u, hy + sy * u, hx + (sx + 1.1) * u, hy + (sy + 1.5) * u], fill=GOLD)
    d.polygon([(0, H)] + [(x, ridge(x, 1)) for x in xs] + [(W, H)], fill=GROUND)
    gx0, n, gstep, gs = graves
    for i in range(n):
        gx = gx0 + i * gstep + r.random() * gstep * .3
        gy = ridge(gx, 1) + 4 * sc
        s = gs * (1 + r.random() * .5)
        if i % 3 == 1:
            d.rectangle([gx - .18 * s, gy - 2.2 * s, gx + .18 * s, gy], fill=GROUND)
            d.rectangle([gx - .7 * s, gy - 1.7 * s, gx + .7 * s, gy - 1.36 * s], fill=GROUND)
        else:
            d.rectangle([gx - .7 * s, gy - 1.2 * s, gx + .7 * s, gy], fill=GROUND)
            d.ellipse([gx - .7 * s, gy - 1.9 * s, gx + .7 * s, gy - .5 * s], fill=GROUND)
    return img


def sign_metrics(size):
    """Width and cap height of the sign at a font size."""
    f = font(HEAVY, size)
    gap = size * .09
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    w = width("P", f) + gap + width("=", f) + gap + width("NP", f)
    b = d.textbbox((0, 0), "P", font=f)
    return w, b[3] - b[1]


def sign(img, x, cap_top, size):
    """Neon sign 'P ≠ NP': equals sign with a fully lit slash. x is the left edge, cap_top the top of the capitals."""
    W, H = img.size
    f = font(HEAVY, size)
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    ld = ImageDraw.Draw(layer)
    gap = size * .09
    pb = ld.textbbox((0, 0), "P", font=f)
    ph = pb[3] - pb[1]
    y = cap_top - pb[1]
    ld.text((x, y), "P", font=f, fill=GHOST)
    px = x + width("P", f) + gap
    ld.text((px, y), "=", font=f, fill=GHOST)
    ew = width("=", f)
    ld.text((px + ew + gap, y), "NP", font=f, fill=GHOST)
    eb = ld.textbbox((px, y), "=", font=f)
    cxm, cym = px + ew / 2, (eb[1] + eb[3]) / 2
    a = math.radians(24)
    hw, hl = ph * .058, ph * .56
    pts = [(cxm + sx * math.cos(a) - sy * math.sin(a), cym + sx * math.sin(a) + sy * math.cos(a))
           for sx, sy in [(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)]]
    ld.polygon(pts, fill=GHOST)
    k = size / 230
    img = add_glow(img, layer, [(34 * k, .55), (12 * k, .7)])
    mask = layer.convert("L").point(lambda v: 255 if v > 40 else 0)
    img.paste(Image.new("RGB", (W, H), (226, 255, 238)), (0, 0), mask)
    return img


# ---------------------------------------------------------------- data


def load():
    status = json.loads((ROOT / "data" / "status.json").read_text(encoding="utf-8"))
    events = json.loads((ROOT / "data" / "events.json").read_text(encoding="utf-8"))
    return status, events


def date_en(iso):
    y, m, dd = iso[:10].split("-")
    return "%d %s %s" % (int(dd), EN_MONTHS[int(m) - 1], y)


def date_th(iso):
    y, m, dd = iso[:10].split("-")
    return "%d %s %s" % (int(dd), TH_MONTHS[int(m) - 1], y)


def strings(status, lang):
    checked = (date_en if lang == "en" else date_th)(status["sources_checked_at"])
    label = status["official_label"][lang]
    if lang == "en":
        strip = "P vs NP: %s · sources checked %s" % (label, checked)
        pn = "P vs NP"
        src = "sources checked " + checked
    else:
        strip = "P กับ NP: %s · ตรวจที่มาเมื่อ %s" % (label, checked)
        pn = "P กับ NP"
        src = "ตรวจที่มาเมื่อ " + checked
    return dict(strip=strip, label=label, checked=checked, pn=pn, src=src)


def save(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, quality=88)
    print(path.relative_to(ROOT))


# ---------------------------------------------------------------- cards


def default_card(status):
    W, H = 1200, 630
    img = scene(W, H, .72, (930, 19), (1030, 120, 62), (640, 9, 62, 20), 170)
    size = 270
    while sign_metrics(size)[0] > 740:
        size -= 5
    sw, ph = sign_metrics(size)
    img = sign(img, 60, 50, size)
    d = ImageDraw.Draw(img)
    y = 50 + ph + 28
    d.text((64, y), "A GHOST STORY", font=font(HEAVY, 58), fill=BONE)
    th_draw(d, (66, y + 78), "เรื่องผี", font(MEDIUM, 40), DIM)
    q_en = "Can every answer that is easy to check also be easy to find? Nobody knows."
    q_th = "คำตอบที่ตรวจได้เร็ว จะหาได้เร็วด้วยไหม ยังไม่มีใครรู้"
    fe, le = fit(q_en, MEDIUM, 760, 90, 30, 22, 1.25, 2)
    ty = 418
    for i, ln in enumerate(le):
        th_draw(d, (66, ty + i * 30 * 1.25), ln, fe, BONE)
    ty += len(le) * fe.size * 1.25 + 4
    ft = fit_line(q_th, MEDIUM, 760, 28)
    th_draw(d, (66, ty), q_th, ft, DIM)
    s = strings(status, "en")
    th_draw(d, (66, 558), s["strip"], fit_line(s["strip"], MEDIUM, 1060, 25), BONE)
    d.text((66, 592), ADDRESS, font=font(MEDIUM, 25), fill=GOLD)
    save(img, DOCS / "card.jpg")


def status_card(status, lang):
    W, H = 1200, 630
    s = strings(status, lang)
    img = scene(W, H, .78, (1125, 8), (1100, 100, 40), (880, 6, 55, 12), 90, seed=11)
    img = sign(img, 60, 48, 105)
    d = ImageDraw.Draw(img)
    lk = 1.2 if lang == "en" else 1.5
    th_draw(d, (62, 166), s["pn"], font(MEDIUM, 58), BONE)
    f = fit_line(s["label"], HEAVY, 1010, 190, 60)
    th_draw(d, (60, 232 if lang == "en" else 226), s["label"], f, BONE)
    th_draw(d, (64, 232 + f.size * (1.25 if lang == "en" else 1.5) + 4), s["src"],
            fit_line(s["src"], MEDIUM, 1000, 44), BONE)
    d.text((64, 588), ADDRESS, font=font(MEDIUM, 25), fill=GOLD)
    save(img, DOCS / "cards" / ("status-%s.jpg" % lang))


def status_story(status, lang):
    W, H = 1080, 1920
    s = strings(status, lang)
    img = scene(W, H, .80, (810, 34), (900, 330, 90), (60, 8, 105, 52), 260, seed=13)
    size = 230
    while sign_metrics(size)[0] > 900:
        size -= 5
    sw, ph = sign_metrics(size)
    img = sign(img, 90, 420, size)
    d = ImageDraw.Draw(img)
    y = 420 + ph + 110
    th_draw(d, (94, y), s["pn"], font(MEDIUM, 110), BONE)
    f = fit_line(s["label"], HEAVY, 900, 230, 60)
    k = 1.25 if lang == "en" else 1.5
    th_draw(d, (90, y + 190), s["label"], f, BONE)
    th_draw(d, (94, y + 190 + f.size * k + 30), s["src"], fit_line(s["src"], MEDIUM, 900, 56), BONE)
    d.text((94, 1450), ADDRESS, font=fit_line(ADDRESS, MEDIUM, 900, 44), fill=GOLD)
    save(img, DOCS / "cards" / ("status-story-%s.jpg" % lang))


def event_card(status, ev, lang):
    W, H = 1200, 630
    s = strings(status, lang)
    img = scene(W, H, .80, (1092, 9), (1115, 95, 38), (900, 5, 70, 12), 70, seed=17)
    img = sign(img, 60, 40, 100)
    d = ImageDraw.Draw(img)
    th = lang == "th"
    if ev["kind"] == "report":
        label = REPORT_TYPES[ev["report_type"]][1 if th else 0]
    else:
        label = ev["how"][lang]
    date = (date_th if th else date_en)(ev["published_at"])
    th_draw(d, (62, 128), label, fit_line(label, MEDIUM, 900, 32), DIM)
    x = 62
    f = font(MEDIUM, 32)
    th_draw(d, (x, 170), date, f, BONE)
    x += width(date, f) + 24
    tag = STANDING.get(ev.get("standing"))
    if tag:
        t = tag[1 if th else 0]
        tf = font(MEDIUM, 24)
        tw = width(t, tf)
        top = 172 if not th else 170
        d.rounded_rectangle([x, top, x + tw + 28, top + 40], radius=8, outline=GHOST, width=2)
        th_draw(d, (x + 14, top + (2 if not th else 4)), t, tf, GHOST)
    k = 1.2 if not th else 1.5
    hf, lines = fit(ev["headline_" + lang], HEAVY, 940, 268, 76, 34, k, 4)
    y = 238 + (28 if th else 0)
    for i, ln in enumerate(lines):
        th_draw(d, (60, y + i * hf.size * k), ln, hf, BONE)
    th_draw(d, (62, 548), s["strip"], fit_line(s["strip"], MEDIUM, 1060, 25), BONE)
    d.text((62, 585), ADDRESS, font=font(MEDIUM, 25), fill=GOLD)
    save(img, DOCS / "cards" / ("%s-%s.jpg" % (ev["id"], lang)))


def main():
    status, events = load()
    default_card(status)
    for lang in ("en", "th"):
        status_card(status, lang)
        status_story(status, lang)
    for ev in events:
        for lang in ("en", "th"):
            event_card(status, ev, lang)


if __name__ == "__main__":
    main()
