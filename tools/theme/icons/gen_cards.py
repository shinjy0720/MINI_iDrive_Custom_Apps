"""The main menu's card icons (7) and the left bar's icons (5) for each theme (1/1 20:06, owner: "go" on the second draft):
every icon is a small badge in the shape language of its theme's centre frame, with the car's own symbol inside, drawn
again with the theme's pen. CarPlay: the mark's shape is the car's own, untouched (no new pen, no slant).

NOT made: CarLife. On a car with Android Auto those two files are not the factory's (another picture, another size in
bytes - car list of 12/31 12:43), so a theme must leave them alone. The left bar's sixth entry has no file of its own.

The car's files: Icons_MainMenu/36x36/MainMenu_<X>/mainmenu_<x>.png 36x36 grey+alpha, seeall_<x>.png 128x128 RGBA,
Icon_Functionbar/Functionbar_<X>/functionbar_<x>.png 46x46 grey+alpha. Grey+alpha holds no colour: those are white.
Where the car shows which size, and whether it tints them, is not known yet (no car has shown them).

    python3 gen_cards.py <the car's .../mini/id6l/assetDB/2D/Icons> <out dir> [--into-derived]
      <out>/<theme>/mini/id6l/assetDB/2D/Icons/... and <out>/sheet.png; --into-derived puts them into ../derived/<theme>.zip
"""
import sys, os, math, io, zipfile, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, disk
S = 4; Cc = 256.0; REL = "mini/id6l/assetDB/2D/Icons/"
NAMES = ["Media_Radio", "Kommunikation", "Navigation", "ConnectedDrive", "Fahrzeug", "Mitteilungen", "Apple_Carplay"]
KO = ["미디어/라디오", "커뮤니케이션", "내비게이션", "MINI Connected", "내 MINI", "알림", "CarPlay"]
BAR = ["Media_Radio", "Kommunikation", "Navigation", "ConnectedDrive", "Fahrzeug"]
BRAND = ("Apple_Carplay",)
ASIS = BRAND + ("Navigation",)          # the flag's squares close up under a new pen: its shape is used as it is, too

# ---- the car's symbol as lines and filled parts, and drawn again with another pen (as gen_icon_all.py)
def trace(alpha, lum=None):
    """the symbol as centre lines, filled parts, line ends and its own stroke width (all at S times the size)"""
    a = np.clip(ndi.zoom(alpha, S, order=1), 0, 1); m = a > 0.45
    if m.sum() < 20: return None
    dist = ndi.distance_transform_edt(m); sk = skeletonize(m)
    hw = float(np.median(dist[sk])) if sk.any() else 1.0
    hw = max(hw, 0.6 * S)
    r = int(round(hw * 2.1)) + 1
    fill = ndi.binary_opening(m, structure=disk(r)) if r < min(m.shape) // 3 else np.zeros_like(m)
    fill = ndi.binary_dilation(fill, structure=disk(max(1, int(hw * 0.9)))) & m
    lines = sk & ~fill
    nb = ndi.convolve(lines.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") - lines
    ends = np.argwhere(lines & (nb == 1))
    # how bright the factory drew each part: dimmed parts (the unlit bars of a signal icon) must stay dimmed - that is their meaning
    lm = np.ones_like(a)
    # the parts the factory draws faintly (the unlit bars of a signal icon): kept as they are, faint - that is their meaning
    dim = np.where(ndi.binary_dilation(m, structure=disk(max(1, int(hw * 2)))), 0, a) if True else None
    lm = ndi.grey_dilation(lm, size=int(hw * 4) | 1)
    return dict(m=m, lines=lines, fill=fill, hw=hw, ends=[(int(x), int(y)) for y, x in ends], shape=m.shape, lum=lm, dim=np.clip(dim, 0, 1))

def redraw(t, factor, square=False):
    """the traced symbol drawn again with a pen 'factor' times the factory stroke"""
    if factor > 1.0:                                           # heavier than the factory pen only where its stroke is thin: chevrons, solid arrows keep their weight
        thick = t["hw"] / (0.034 * t["shape"][0])              # 1 = an ordinary factory stroke for this icon size
        factor = 1.0 + (factor - 1.0) * float(np.clip(1.9 - thick, 0.0, 1.0))
    w = max(1.0, t["hw"] * factor)
    if not t["lines"].any(): body = np.zeros_like(t["m"])
    elif square: body = ndi.maximum_filter(t["lines"], size=int(2 * w) | 1)
    else: body = ndi.distance_transform_edt(~t["lines"]) <= w
    fill = t["fill"]
    if factor > 1.05 and fill.any(): fill = ndi.binary_dilation(fill, structure=disk(max(1, int(t["hw"] * (factor - 1)))))
    out = (body | fill).astype(np.float32)
    return np.maximum(np.clip(ndi.gaussian_filter(out, 0.45 * S / 2) * 1.15, 0, 1), t["dim"])

def bbox(a):
    ys, xs = np.where(a > 0.3)
    return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else (0, 0, a.shape[1] - 1, a.shape[0] - 1)

def colour(a, stops):
    h, w = a.shape; t = np.linspace(0, 1, h)[:, None].repeat(w, 1) * (len(stops) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(stops) - 2); f = (t - i)[..., None]; c = np.array(stops, np.float32)
    out = np.zeros((h, w, 4), np.float32); out[..., :3] = c[i] * (1 - f) + c[i + 1] * f; out[..., 3] = a * 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

def finish(im, shape): return im.resize((shape[1] // S, shape[0] // S), Image.LANCZOS)
def shrink(a, k, dy=0.0):
    """the drawing reduced about its own middle (room for what a theme adds), moved by dy of the height"""
    h, w = a.shape
    return ndi.affine_transform(a, [[1 / k, 0], [0, 1 / k]], offset=[h / 2 - h / (2 * k) - dy * h / k, w / 2 - w / (2 * k)], order=1)

def base(t, factor, brand, k, dy=0.0):
    a = np.clip(ndi.zoom(t["a0"], S, order=1), 0, 1) if "m" not in t else redraw(t, factor)
    return shrink(a, k, dy)
def layer(a_shape): return Image.new("L", (a_shape[1], a_shape[0]), 0)
def over(im, mask, col):
    c = Image.new("RGBA", im.size, col + (0,)); c.putalpha(mask); return Image.alpha_composite(im, c)
def arr(mask): return np.array(mask).astype(np.float32) / 255

def poly_line(d, pts, width, closed=True):
    pts = list(pts) + ([pts[0], pts[1]] if closed else []); d.line(pts, fill=255, width=int(width), joint="curve")
def glyph(t, brand, factor, k, stops, dy=0.0, skew=0.0):
    a = base(t, factor, brand, k, dy)
    if skew and not brand: a = np.clip(ndi.affine_transform(a, [[1, 0], [skew, 1]], offset=[0, -skew * Cc], order=1), 0, 1)
    return a, colour(a, stops)
def clear(im, mask, px):                       # a gap between the symbol and what is drawn beside it
    cut = np.clip(1 - ndi.maximum_filter(arr(mask), size=int(px) | 1), 0, 1); im.putalpha(Image.fromarray((np.array(im.getchannel("A")) * cut).astype(np.uint8))); return im
def under(im, mask, col, alpha=1.0):
    c = Image.new("RGBA", im.size, col + (0,)); c.putalpha(mask.point(lambda v: int(v * alpha))); return Image.alpha_composite(c, im)

def gp(t, brand):          # a cut-cornered plate leaning forward, a red bar above and below (the GP frame)
    a, im = glyph(t, brand, 1.25, 0.60, [(255, 255, 255), (214, 218, 226)], skew=0.14)
    m = layer(a.shape); d = ImageDraw.Draw(m); r, c = 232, 62
    pts = [(-r + c, -r * 0.80), (r - c, -r * 0.80), (r, -r * 0.80 + c), (r, r * 0.80 - c), (r - c, r * 0.80), (-r + c, r * 0.80), (-r, r * 0.80 - c), (-r, -r * 0.80 + c)]
    sk = lambda p: (Cc + p[0] * 0.92 - 0.14 * p[1], Cc + p[1])
    poly_line(d, [sk(p) for p in pts], 15)
    b = layer(a.shape); db = ImageDraw.Draw(b)
    for s in (-1, 1):
        y = s * r * 0.80; db.polygon([sk((-84, y - 15)), sk((84, y - 15)), sk((70, y + 15)), sk((-98, y + 15))], fill=255)
    m = Image.fromarray((arr(m) * (1 - ndi.maximum_filter(arr(b), size=21)) * 255).astype(np.uint8))
    return over(under(im, m, (196, 202, 212)), b, (232, 18, 40))
def tailored(t, brand):    # a sewn label: a rounded square of stitches with a fine edge outside
    a, im = glyph(t, brand, 1.15, 0.58, [(250, 240, 220), (226, 190, 140)])
    m = layer(a.shape); d = ImageDraw.Draw(m); d.rounded_rectangle((18, 18, 494, 494), radius=96, outline=255, width=9)
    s = layer(a.shape); ds = ImageDraw.Draw(s); R, rad = 196, 66; per = []
    for (cx, cy, a0) in ((R - rad, -R + rad, -90), (R - rad, R - rad, 0), (-R + rad, R - rad, 90), (-R + rad, -R + rad, 180)):
        per += [(Cc + cx + rad * math.cos(math.radians(a0 + i * 9)), Cc + cy + rad * math.sin(math.radians(a0 + i * 9))) for i in range(11)]
    dense_pts = []; per.append(per[0])
    for (x0, y0), (x1, y1) in zip(per, per[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3)); dense_pts += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    step = len(dense_pts) / 28.0
    for i in range(28):
        seg = dense_pts[int(i * step):int(i * step + step * 0.58)]
        if len(seg) > 1: ds.line(seg, fill=255, width=14)
    return over(under(im, m, (150, 128, 100)), s, (224, 104, 66))
def spring(t, brand):      # a ribbon ring with petals on it (the pink frame)
    a, im = glyph(t, brand, 1.30, 0.58, [(255, 255, 255), (255, 214, 226), (246, 150, 190)])
    m = layer(a.shape); d = ImageDraw.Draw(m); R = 226; d.ellipse((Cc - R, Cc - R, Cc + R, Cc + R), outline=255, width=12)
    p = layer(a.shape)
    for ang, sz in ((-52, 1.0), (-28, 0.72), (128, 1.0), (152, 0.72), (208, 0.6)):
        one = layer(a.shape); d1 = ImageDraw.Draw(one); x, y = Cc + R * math.cos(math.radians(ang)), Cc + R * math.sin(math.radians(ang)); w, h = 46 * sz, 24 * sz
        d1.polygon([(x - w + 2 * w * i / 16, y - h * math.sin(math.pi * i / 16)) for i in range(17)] + [(x + w - 2 * w * i / 16, y + h * math.sin(math.pi * i / 16)) for i in range(17)], fill=255)
        p = Image.fromarray(np.maximum(np.array(p), np.array(one.rotate(-(ang + 58), center=(x, y), resample=Image.BICUBIC))))
    m = Image.fromarray((arr(m) * (1 - ndi.maximum_filter(arr(p), size=17)) * 255).astype(np.uint8))
    return over(under(im, m, (255, 190, 214)), p, (244, 76, 160))
def summer(t, brand):      # a bubble half full of water: the symbol stands in it, a wave across
    a, im = glyph(t, brand, 1.10, 0.56, [(255, 255, 255), (190, 255, 246), (110, 226, 240)], dy=-0.03)
    m = layer(a.shape); d = ImageDraw.Draw(m); R = 232; d.ellipse((Cc - R, Cc - R, Cc + R, Cc + R), outline=255, width=13)
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32); disc = (xx - Cc) ** 2 + (yy - Cc) ** 2 < (R - 26) ** 2
    wave = Cc + 92 + 15 * np.sin((xx - Cc) / 34.0); water = Image.fromarray((disc & (yy > wave)).astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(1.5))
    crest = Image.fromarray((disc & (np.abs(yy - wave) < 8)).astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(1.2))
    g = layer(a.shape); dg = ImageDraw.Draw(g); dg.arc((Cc - R + 40, Cc - R + 40, Cc + R - 40, Cc + R - 40), 200, 250, fill=255, width=12)
    return over(over(under(under(im, water, (58, 172, 232), 0.55), m, (150, 255, 240)), crest, (225, 255, 252)), g, (255, 255, 255))
def autumn(t, brand):      # a ring of three woven strands, thick in the middle and running out to a point (the orange frame)
    a, im = glyph(t, brand, 1.30, 0.58, [(255, 236, 170), (255, 204, 132), (250, 150, 60)])
    s1, s2 = layer(a.shape), layer(a.shape)
    for j, (lay, a0, R, wmax) in enumerate(((s1, -110, 226, 17), (s2, 10, 214, 13), (s1, 130, 226, 17))):
        d = ImageDraw.Draw(lay)
        for i in range(140):
            s = i / 139.0; ang = math.radians(a0 + 170 * s); r = R + 12 * math.sin(s * math.pi * 2); w = 2 + wmax * math.sin(s * math.pi) ** 0.8
            x, y = Cc + r * math.cos(ang), Cc + r * math.sin(ang); d.ellipse((x - w, y - w, x + w, y + w), fill=255)
    s1 = Image.fromarray((arr(s1) * (1 - ndi.maximum_filter(arr(s2), size=13)) * 255).astype(np.uint8))
    return over(under(im, s1, (255, 104, 22)), s2, (255, 204, 132))
def winter(t, brand):      # an ice hexagon with cut facets and a glint (the ice blue frame)
    a, im = glyph(t, brand, 0.90, 0.56, [(255, 255, 255), (226, 240, 255), (150, 198, 255)])
    m = layer(a.shape); d = ImageDraw.Draw(m); R = 240; V = [(Cc + R * math.cos(math.radians(60 * i - 90)), Cc + R * 1.0 * math.sin(math.radians(60 * i - 90))) for i in range(6)]
    poly_line(d, V, 13); f = layer(a.shape); df = ImageDraw.Draw(f)
    for i, (x, y) in enumerate(V):
        df.line((x, y, Cc + (x - Cc) * 0.76, Cc + (y - Cc) * 0.76), fill=255, width=7)
        x2, y2 = V[(i + 1) % 6]; df.line((Cc + (x - Cc) * 0.76, Cc + (y - Cc) * 0.76, Cc + (x2 - Cc) * 0.76, Cc + (y2 - Cc) * 0.76), fill=255, width=5)
    g = layer(a.shape); dg = ImageDraw.Draw(g); x, y = V[1]; Rg, rg = 50, 11
    dg.polygon([(x + (Rg if i % 2 == 0 else rg) * math.cos(math.radians(i * 45 - 90)), y + (Rg if i % 2 == 0 else rg) * math.sin(math.radians(i * 45 - 90))) for i in range(8)], fill=255)
    cutg = 1 - ndi.maximum_filter(arr(g), size=19); m = Image.fromarray((arr(m) * cutg * 255).astype(np.uint8)); f = Image.fromarray((arr(f) * cutg * 255).astype(np.uint8))
    glow = Image.new("RGBA", im.size, (104, 172, 255, 0)); glow.putalpha(Image.fromarray((np.clip(a + arr(m), 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.5)))
    return over(under(under(Image.alpha_composite(glow, im), f, (150, 198, 255), 0.6), m, (226, 240, 255)), g, (255, 255, 255))
def coral(t, brand):       # a plate with a waving edge, a ribbon of light along one side (the coral frame)
    a, im = glyph(t, brand, 1.18, 0.56, [(255, 255, 255), (255, 214, 202), (255, 170, 150)])
    m = layer(a.shape); d = ImageDraw.Draw(m); R = 222
    P = [(Cc + R * (1 + 0.055 * math.sin(8 * th)) * math.cos(th), Cc + R * (1 + 0.055 * math.sin(8 * th)) * math.sin(th)) for th in np.linspace(0, 2 * math.pi, 240, endpoint=False)]
    poly_line(d, P, 12); rb = layer(a.shape); dr = ImageDraw.Draw(rb)
    for i in range(120):
        s = i / 119.0; th = math.radians(20 + 150 * s); r = R * (1 + 0.055 * math.sin(8 * th)); w = 3 + 15 * math.sin(s * math.pi); x, y = Cc + r * math.cos(th), Cc + r * math.sin(th); dr.ellipse((x - w, y - w, x + w, y + w), fill=255)
    return over(under(im, m, (255, 170, 150)), rb, (255, 64, 62))
THEMES = [("gp", "GP", gp), ("tailored", "테일러드", tailored), ("spring", "핑크", spring), ("summer", "아쿠아", summer), ("autumn", "오렌지", autumn), ("winter", "아이스 블루", winter), ("coral", "코랄", coral)]

def la(im):                # the car's small icons are grey + alpha: white, the drawing in the alpha
    return Image.merge("LA", (Image.new("L", im.size, 255), im.getchannel("A")))
def handset(a0):
    """1/1 20:14 (owner: "the phone could do without the speech bubble"): the badge is the frame already, so of the car's
    communication symbol only the handset is kept - the part inside the bubble - made as large as the other symbols."""
    lab, k = ndi.label(a0 > 0.35); sizes = ndi.sum(np.ones_like(lab), lab, range(1, k + 1)); order = np.argsort(sizes)[::-1]
    if k < 2: return a0
    m = ndi.binary_dilation(lab == 1 + int(order[1]), iterations=2); part = a0 * m; ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    n = a0.shape[0]; f = 0.86 * n / max(y1 - y0, x1 - x0); im = Image.fromarray((part[y0:y1, x0:x1] * 255).astype(np.uint8)).resize((int(round((x1 - x0) * f)), int(round((y1 - y0) * f))), Image.LANCZOS)
    out = Image.new("L", (n, n), 0); out.paste(im, ((n - im.width) // 2, (n - im.height) // 2)); return np.array(out).astype(np.float32) / 255
def load(src, n):
    low = n.lower(); d = os.path.join(src, "Icons_MainMenu/36x36/MainMenu_" + n)
    big = Image.open(os.path.join(d, "seeall_%s.png" % low)).convert("RGBA"); a0 = np.array(big)[..., 3].astype(np.float32) / 255
    bb = bbox(a0)
    if n == "Kommunikation": a0 = handset(a0)
    t = dict(a0=a0) if n in ASIS + ("Kommunikation",) else dict(trace(a0), a0=a0)      # the handset, too: a new pen makes a plain hook of it
    bar = "Icon_Functionbar/Functionbar_%s/functionbar_%s.png" % (n, low)
    return dict(t=t, big=big, small=Image.open(os.path.join(d, "mainmenu_%s.png" % low)), bar=Image.open(os.path.join(src, bar)) if n in BAR else None, bb=bb,
                rel=("Icons_MainMenu/36x36/MainMenu_%s/" % n, bar, low))
def bar_fit(hi, it):       # the drawing placed where the left bar's own symbol stands (its 46x46 picture has a margin)
    fa = np.array(it["bar"])[..., 1].astype(np.float32) / 255; fx0, fy0, fx1, fy1 = bbox(fa); x0, y0, x1, y1 = it["bb"]
    k = ((fx1 - fx0) / (x1 - x0) + (fy1 - fy0) / (y1 - y0)) / 2; n = hi.size[0]; side = 128 * k
    cx, cy = (fx0 + fx1 + 1) / 2 - ((x0 + x1 + 1) / 2 - 64) * k, (fy0 + fy1 + 1) / 2 - ((y0 + y1 + 1) / 2 - 64) * k
    K = 8; can = Image.new("RGBA", (46 * K, 46 * K), (0, 0, 0, 0)); s = hi.resize((int(round(side * K)),) * 2, Image.LANCZOS); can.alpha_composite(s, (int(round((cx - side / 2) * K)), int(round((cy - side / 2) * K))))
    return can.resize((46, 46), Image.LANCZOS)
def make(src):
    """{theme: {path below .../data/ro: picture}}, and the car's own pictures for the sheet"""
    items = {n: load(src, n) for n in NAMES}; made = {}
    for key, title, fn in THEMES:
        made[key] = {}
        for n, it in items.items():
            hi = fn(it["t"], n in BRAND); r = it["rel"]
            made[key][REL + r[0] + "seeall_%s.png" % r[2]] = hi.resize((128, 128), Image.LANCZOS)
            made[key][REL + r[0] + "mainmenu_%s.png" % r[2]] = la(hi.resize((36, 36), Image.LANCZOS))
            if it["bar"] is not None: made[key][REL + r[1]] = la(bar_fit(hi, it))
    return made, items
def png(im):
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return b.getvalue()
def sheet(made, items, path):
    F = lambda s: ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", s, index=1)
    nc = len(NAMES); cw, rh, x0 = 132, 178, 130; W = x0 + nc * cw + 30 + 5 * 96 + 20; sh = Image.new("RGB", (W, 64 + 8 * rh), (24, 26, 31)); d = ImageDraw.Draw(sh)
    d.text((x0 + nc * cw // 2, 16), "메인 카드 (큰 그림 128 · 아래 작은 것이 실제 크기 36)", fill=(200, 204, 212), font=F(15), anchor="mm"); d.text((x0 + nc * cw + 30 + 240, 16), "왼쪽 바 (2배 확대 · 아래 실제 크기 46)", fill=(200, 204, 212), font=F(15), anchor="mm")
    for i, n in enumerate(NAMES): d.text((x0 + i * cw + cw // 2, 44), KO[i], fill=(150, 154, 162), font=F(13), anchor="mm")
    for i, n in enumerate(BAR): d.text((x0 + nc * cw + 30 + i * 96 + 48, 44), KO[NAMES.index(n)], fill=(150, 154, 162), font=F(11), anchor="mm")
    for r, (key, title) in enumerate([(None, "순정")] + [(k, t) for k, t, _ in THEMES]):
        y = 64 + r * rh; d.text((65, y + 70), title, fill=(235, 235, 235), font=F(19), anchor="mm"); d.line((10, y - 4, W - 10, y - 4), fill=(44, 47, 54))
        for i, n in enumerate(NAMES):
            it = items[n]; rr = it["rel"]
            big = it["big"] if key is None else made[key][REL + rr[0] + "seeall_%s.png" % rr[2]]; sm = (it["small"] if key is None else made[key][REL + rr[0] + "mainmenu_%s.png" % rr[2]]).convert("RGBA")
            sh.paste(big, (x0 + i * cw + 2, y), big); sh.paste(sm, (x0 + i * cw + 48, y + 134), sm)
            if n in BAR:
                b = (it["bar"] if key is None else made[key][REL + rr[1]]).convert("RGBA"); bx = x0 + nc * cw + 30 + BAR.index(n) * 96
                b2 = b.resize((92, 92), Image.LANCZOS); sh.paste(b2, (bx + 2, y + 18), b2); sh.paste(b, (bx + 25, y + 124), b)
    sh.save(path)
if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; made, items = make(src)
    for key, files in made.items():
        for rel, im in files.items():
            p = os.path.join(out, key, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(png(im))
        if "--into-derived" in sys.argv:       # the theme's icon file is made from this zip (make_themes.py): these entries are put in, the rest stays
            zp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "derived", key + ".zip")
            with zipfile.ZipFile(zp) as z: old = {i.filename: z.read(i) for i in z.infolist() if i.filename not in files}
            with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
                for nme in sorted(set(old) | set(files)): z.writestr(zipfile.ZipInfo(nme, (2027, 1, 1, 0, 0, 0)), old[nme] if nme in old else png(files[nme]))
    sheet(made, items, os.path.join(out, "sheet.png")); print({k: len(v) for k, v in made.items()})
