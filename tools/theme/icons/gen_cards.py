"""The main menu's card icons (7) and the left bar's icons (5) for each theme (1/1 20:06, owner: "go" on the second draft):
every icon is a small badge in the shape language of its theme's centre frame, with the car's own symbol inside, drawn
again with the theme's pen. CarPlay: the mark's shape is the car's own, untouched (no new pen, no slant).
Communication: the handset alone, without the car's speech bubble (1/1 20:14) - the badge is its frame.

NOT made: CarLife. On a car with Android Auto those two files are not the factory's (another picture, another size in
bytes - car list of 12/31 12:43), so a theme must leave them alone. The left bar's sixth entry has no file of its own.

The car's files: Icons_MainMenu/36x36/MainMenu_<X>/mainmenu_<x>.png 36x36 grey+alpha, seeall_<x>.png 128x128 RGBA,
Icon_Functionbar/Functionbar_<X>/functionbar_<x>.png 46x46 grey+alpha. Grey+alpha holds no colour: those are white.
Where the car shows which size, and whether it tints them, is not known yet (no car has shown them).
Also the left bar's cursor plate (three files), see cursors().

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
# used in the car's own shape, not drawn again: the mark; the flag (its squares close up under a new pen); the handset (a new
# pen makes a plain hook of it)
ASIS = BRAND + ("Navigation", "Kommunikation")

# ---- the car's symbol as lines and filled parts, and drawn again with another pen (as gen_icon_all.py)
def trace(alpha):
    """the symbol as centre lines, filled parts and its own stroke width (all at S times the size)"""
    a = np.clip(ndi.zoom(alpha, S, order=1), 0, 1); m = a > 0.45
    dist = ndi.distance_transform_edt(m); sk = skeletonize(m)
    hw = max(float(np.median(dist[sk])) if sk.any() else 1.0, 0.6 * S)
    r = int(round(hw * 2.1)) + 1
    fill = ndi.binary_opening(m, structure=disk(r)) if r < min(m.shape) // 3 else np.zeros_like(m)
    fill = ndi.binary_dilation(fill, structure=disk(max(1, int(hw * 0.9)))) & m
    return dict(m=m, lines=sk & ~fill, fill=fill, hw=hw, shape=m.shape)

def redraw(t, factor):
    """the traced symbol drawn again with a pen 'factor' times the factory stroke"""
    if factor > 1.0:                                           # heavier than the factory pen only where its stroke is thin: chevrons, solid arrows keep their weight
        thick = t["hw"] / (0.034 * t["shape"][0])              # 1 = an ordinary factory stroke for this icon size
        factor = 1.0 + (factor - 1.0) * float(np.clip(1.9 - thick, 0.0, 1.0))
    w = max(1.0, t["hw"] * factor)
    if not t["lines"].any(): body = np.zeros_like(t["m"])
    else: body = ndi.distance_transform_edt(~t["lines"]) <= w
    fill = t["fill"]
    if factor > 1.05 and fill.any(): fill = ndi.binary_dilation(fill, structure=disk(max(1, int(t["hw"] * (factor - 1)))))
    out = (body | fill).astype(np.float32)
    return np.clip(ndi.gaussian_filter(out, 0.45 * S / 2) * 1.15, 0, 1)

def bbox(a):
    ys, xs = np.where(a > 0.3)
    return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else (0, 0, a.shape[1] - 1, a.shape[0] - 1)

def colour(a, stops):
    h, w = a.shape; t = np.linspace(0, 1, h)[:, None].repeat(w, 1) * (len(stops) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(stops) - 2); f = (t - i)[..., None]; c = np.array(stops, np.float32)
    out = np.zeros((h, w, 4), np.float32); out[..., :3] = c[i] * (1 - f) + c[i + 1] * f; out[..., 3] = a * 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

def shrink(a, k, dy=0.0):
    """the drawing reduced about its own middle (room for what a theme adds), moved by dy of the height"""
    h, w = a.shape
    return ndi.affine_transform(a, [[1 / k, 0], [0, 1 / k]], offset=[h / 2 - h / (2 * k) - dy * h / k, w / 2 - w / (2 * k)], order=1)

def layer(a_shape): return Image.new("L", (a_shape[1], a_shape[0]), 0)
def over(im, mask, col):
    c = Image.new("RGBA", im.size, col + (0,)); c.putalpha(mask); return Image.alpha_composite(im, c)
def arr(mask): return np.array(mask).astype(np.float32) / 255

def poly_line(d, pts, width, closed=True):
    pts = list(pts) + ([pts[0], pts[1]] if closed else []); d.line(pts, fill=255, width=int(width), joint="curve")
def glyph(t, brand, factor, k, stops, dy=0.0, skew=0.0):
    """the symbol at k of the picture, in the theme's colours: drawn again with a pen 'factor' times the car's, or - a
    symbol of ASIS - in the car's own shape. A mark (brand) is not slanted either."""
    a = shrink(redraw(t, factor) if "lines" in t else np.clip(ndi.zoom(t["a0"], 128.0 * S / t["a0"].shape[0], order=1), 0, 1), k, dy)
    if skew and not brand: a = np.clip(ndi.affine_transform(a, [[1, 0], [skew, 1]], offset=[0, -skew * Cc], order=1), 0, 1)
    return a, colour(a, stops)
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
    t = dict(a0=a0) if n in ASIS else dict(trace(a0), a0=a0)
    bar = "Icon_Functionbar/Functionbar_%s/functionbar_%s.png" % (n, low)
    return dict(t=t, big=big, small=Image.open(os.path.join(d, "mainmenu_%s.png" % low)), bar=Image.open(os.path.join(src, bar)) if n in BAR else None, bb=bb,
                rel=("Icons_MainMenu/36x36/MainMenu_%s/" % n, bar, low))
def bar_fit(hi, it):       # the drawing placed where the left bar's own symbol stands (its 46x46 picture has a margin)
    fa = np.array(it["bar"])[..., 1].astype(np.float32) / 255; fx0, fy0, fx1, fy1 = bbox(fa); x0, y0, x1, y1 = it["bb"]
    k = ((fx1 - fx0) / (x1 - x0) + (fy1 - fy0) / (y1 - y0)) / 2; side = 128 * k
    cx, cy = (fx0 + fx1 + 1) / 2 - ((x0 + x1 + 1) / 2 - 64) * k, (fy0 + fy1 + 1) / 2 - ((y0 + y1 + 1) / 2 - 64) * k
    K = 8; can = Image.new("RGBA", (46 * K, 46 * K), (0, 0, 0, 0)); s = hi.resize((int(round(side * K)),) * 2, Image.LANCZOS); can.alpha_composite(s, (int(round((cx - side / 2) * K)), int(round((cy - side / 2) * K))))
    return can.resize((46, 46), Image.LANCZOS)
# ---- the left bar's cursor: the plate behind the icon the controller stands on. The car's is a white disc, 65x65 RGBA, in three
# files (full, 80 %, 60 % opacity). 1/1 20:30 (owner, on the preview: "the left bar should carry the theme, too"): the plate
# in the shape of the theme's badge and in the theme's strong colour, lighter in the middle, a fine pale rim.
CUR = "mini/id6l/widgetasset/mainmenu_functionbar_cursor/resources/function_bar_cursor_%d.png"
CURSOR = {"gp": (232, 18, 40), "tailored": (224, 104, 66), "spring": (244, 76, 160), "summer": (58, 172, 232), "autumn": (255, 104, 22), "winter": (104, 172, 255), "coral": (255, 64, 62)}
def cursor_shape(key, n=65, K=8):
    """the plate's outline at n*K, as a list of points about the middle"""
    R = n * K * 0.47; th = np.linspace(0, 2 * math.pi, 360, endpoint=False)
    if key == "gp": c = R * 0.30; return [(-R + c, -R * 0.86), (R - c, -R * 0.86), (R, -R * 0.86 + c), (R, R * 0.86 - c), (R - c, R * 0.86), (-R + c, R * 0.86), (-R, R * 0.86 - c), (-R, -R * 0.86 + c)]
    if key == "tailored": q = 4.0; return [(R * np.sign(math.cos(t)) * abs(math.cos(t)) ** (2 / q), R * np.sign(math.sin(t)) * abs(math.sin(t)) ** (2 / q)) for t in th]
    if key == "winter": return [(R * math.cos(math.radians(60 * i - 90)), R * math.sin(math.radians(60 * i - 90))) for i in range(6)]
    if key == "coral": return [(R * 0.95 * (1 + 0.055 * math.sin(8 * t)) * math.cos(t), R * 0.95 * (1 + 0.055 * math.sin(8 * t)) * math.sin(t)) for t in th]
    return [(R * math.cos(t), R * math.sin(t)) for t in th]
def cursors(key, n=65, K=8):
    N = n * K; c = N / 2; m = Image.new("L", (N, N), 0); ImageDraw.Draw(m).polygon([(c + x, c + y) for x, y in cursor_shape(key, n, K)], fill=255)
    a = np.array(m, np.float32) / 255; yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); r = np.hypot(xx - c, yy - c) / (N / 2)
    col = np.array(CURSOR[key], np.float32); rgb = col[None, None, :] * (1.12 - 0.30 * r[..., None]) + 255 * 0.16 * np.clip(1 - r * 1.6, 0, 1)[..., None]
    rim = a * (1 - ndi.binary_erosion(a > 0.5, iterations=int(1.6 * K))); rgb = rgb * (1 - rim[..., None] * 0.75) + 255 * rim[..., None] * 0.75
    out = {}
    for pct in (100, 80, 60):
        px = np.dstack([np.clip(rgb, 0, 255), a * 255 * pct / 100]).astype(np.uint8); out[CUR % pct] = Image.fromarray(px, "RGBA").resize((n, n), Image.LANCZOS)
    return out
# ---- the cards' large pictures (1/1 20:37, owner on a car photo: the large CarPlay picture of the card beside the middle one was
# still the car's - "everything made so far was made to change that one, too"). The car's folder .../2D/Baukasten/MainMenu:
#   Widget_Baidu_Apple/global_widget_carplay.png 152x152            the CarPlay card: the theme's badge, the mark's shape the car's own
#   Pads/Widget_ConnectedDrive/[gokart_]widget_connecteddrive_{center,small}.png   the MINI Connected card: the badge where the car's globe stands
#   Pads/Widget_ConnectedDrive/coverart_playerimages_hm_{global,gokart}_connecteddrive.png 360x360   its faint picture in the frame: empty (fully see-through)
#   Pads/Widget_Navigation/globe_naviloading_{175,206}.png, Widget_Baidu_Apple_Navi/..._{carplay,carlife}.png.png   see nav(); the small mark on it untouched
# NOT made: global_widget_baidu.png - on a car with Android Auto it is not the factory's file (13,926 bytes, factory 12,235).
BIG = "mini/id6l/assetDB/2D/Baukasten/MainMenu/"
# 1/1 22:35 (car photo, coral, 1.0.0): the map card of the main menu still showed the car's grey globe - it takes it from a second
# copy of the 206 picture (the same 42,460 bytes on every car list seen), not from the Baukasten folder. The theme changes both.
NAV_START = "mini/id6l/assetDB/nav/illustration_nav_map_startmenu_layer/globe_naviloading_206.png"
def _placed(hi, factory, level, grow=1.14):
    """the badge where the factory picture's own symbol stands (its pixels above level of its strongest alpha), a little larger"""
    fa = np.array(factory.convert("RGBA"))[..., 3].astype(np.float32); ys, xs = np.nonzero(fa > level * fa.max())
    side = int(round(max(xs.max() - xs.min(), ys.max() - ys.min()) * grow)); cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    out = Image.new("RGBA", factory.size, (0, 0, 0, 0)); b = hi.resize((side, side), Image.LANCZOS)
    out.alpha_composite(b, (max(0, min(factory.width - side, int(round(cx - side / 2)))), max(0, min(factory.height - side, int(round(cy - side / 2)))))); return out
# ---- the navigation card's large picture (1/1 20:43, owner: "make the navigation shape more creative" - the car's globe only
# toned was too little): a round map in the theme's own make (see _globe) inside the theme's badge, and over it a compass needle in the theme's own
# object - GP a double racing chevron, tailored a sewing needle with its eye, pink a petal, aqua a map pin that is a water
# drop, orange a leaf, ice blue a shard of ice, coral a waving ribbon. The needle leans to the upper left, clear of the
# corner where the car's small CarPlay / CarLife mark sits on two of the six files.
NAVK = {"gp": (0.60, 0.0, 0.14), "tailored": (0.58, 0.0, 0), "spring": (0.58, 0.0, 0), "summer": (0.56, -0.03, 0), "autumn": (0.58, 0.0, 0), "winter": (0.56, 0.0, 0), "coral": (0.56, 0.0, 0)}   # each badge's size, shift, slant of its symbol
def _globe(key):
    """the round map in the theme's own make (1/1 20:45, owner: "that round map, more in the theme"): GP a cut, low-poly globe of
    straight lines; tailored a ball of yarn; pink a round blossom; aqua a water world with waving latitudes; orange a woven
    wicker ball; ice blue a faceted crystal; coral a globe of flowing ribbons."""
    m = Image.new("L", (512, 512), 0); d = ImageDraw.Draw(m); c, R, w = 256.0, 226.0, 22
    ell = lambda rx, ry, rot=0.0, cx=c, cy=c, t0=0.0, t1=2 * math.pi, n=90: [(cx + rx * math.cos(t) * math.cos(rot) - ry * math.sin(t) * math.sin(rot), cy + rx * math.cos(t) * math.sin(rot) + ry * math.sin(t) * math.cos(rot)) for t in np.linspace(t0, t1, n)]
    line = lambda pts, width=w - 4: d.line(pts, fill=255, width=int(width), joint="curve")
    ring = lambda: d.ellipse((c - R, c - R, c + R, c + R), outline=255, width=w)
    inside = True
    if key == "gp":
        V = [(c + R * math.cos(math.radians(45 * i + 22.5)), c + R * math.sin(math.radians(45 * i + 22.5))) for i in range(8)]; line(V + V[:2], w)
        line([(c, c - R * 0.92), (c - R * 0.46, c), (c, c + R * 0.92)]); line([(c, c - R * 0.92), (c + R * 0.46, c), (c, c + R * 0.92)])
        for y in (-0.40, 0.40): line([(c - R, c + R * y), (c + R, c + R * y)], w - 6)
    elif key == "tailored":
        ring()
        for rot, ry in ((0.55, 0.30), (0.55, 0.62), (-0.75, 0.22), (-0.75, 0.55), (1.45, 0.40)): line(ell(R * 1.0, R * ry, rot), w - 8)
    elif key == "spring":
        ring()
        for i in range(5):
            an = math.radians(72 * i - 90); line(ell(R * 0.50, R * 0.30, an, c + R * 0.50 * math.cos(an), c + R * 0.50 * math.sin(an)), w - 8)
        d.ellipse((c - R * 0.15, c - R * 0.15, c + R * 0.15, c + R * 0.15), fill=255)
    elif key == "summer":
        ring(); line(ell(R * 0.44, R, 0.0), w - 6)
        for y, ph in ((-0.42, 0.0), (0.0, 1.6), (0.42, 3.1)): line([(x, c + R * y + 15 * math.sin((x - c) / 30.0 + ph)) for x in np.arange(c - R, c + R + 1, 4)], w - 8)
    elif key == "autumn":
        ring()
        for rot in (math.pi / 4, -math.pi / 4):
            for ry in (0.22, 0.62): line(ell(R, R * ry, rot), w - 6)
    elif key == "winter":
        O = [(c + R * math.cos(math.radians(60 * i - 90)), c + R * math.sin(math.radians(60 * i - 90))) for i in range(6)]; I = [(c + R * 0.50 * math.cos(math.radians(60 * i - 60)), c + R * 0.50 * math.sin(math.radians(60 * i - 60))) for i in range(6)]
        line(O + O[:2], w); line(I + I[:2], w - 8)
        for i in range(6): line([O[i], I[i]], w - 10); line([O[(i + 1) % 6], I[i]], w - 10)
        inside = False
    else:
        ring()
        for k in (-0.55, 0.0, 0.55): line([(c + R * k * math.cos((y - c) / R * 1.35) + 26 * math.sin((y - c) / 52.0 + k * 3), y) for y in np.arange(c - R, c + R + 1, 4)], w - 6)
        for y in (-0.45, 0.45): line([(x, c + R * y + 16 * math.sin((x - c) / 44.0)) for x in np.arange(c - R, c + R + 1, 4)], w - 10)
    a = np.array(m, np.float32) / 255
    if inside and key != "gp":                                               # the inner lines end at the round edge
        yy, xx = np.mgrid[0:512, 0:512]; a *= (np.hypot(xx - c, yy - c) <= R + 1)
    elif key == "gp":
        k8 = Image.new("L", (512, 512), 0); ImageDraw.Draw(k8).polygon([(c + (R + w / 2) * math.cos(math.radians(45 * i + 22.5)), c + (R + w / 2) * math.sin(math.radians(45 * i + 22.5))) for i in range(8)], fill=255); a *= np.array(k8, np.float32) / 255
    return a
def _needle(key):
    """the needle standing upright about the middle of a 512 picture (then turned): the strong part, and a pale part or None"""
    m = Image.new("L", (512, 512), 0); d = ImageDraw.Draw(m); pale = Image.new("L", (512, 512), 0); dp = ImageDraw.Draw(pale); c = 256
    lens = lambda dr, x, y0, y1, hw: dr.polygon([(x + hw * math.sin(math.pi * i / 24) * (1 if j == 0 else -1), y0 + (y1 - y0) * i / 24) for j in (0, 1) for i in (range(25) if j == 0 else range(24, -1, -1))], fill=255)
    if key == "gp":
        for y in (40, 150): d.polygon([(c, y), (c + 118, y + 128), (c + 118, y + 196), (c, y + 68), (c - 118, y + 196), (c - 118, y + 128)], fill=255)
        dp.polygon([(c - 26, 330), (c + 26, 330), (c + 18, 480), (c - 18, 480)], fill=255)
    elif key == "tailored":
        d.polygon([(c, 20), (c + 24, 300), (c + 30, 430), (c, 492), (c - 30, 430), (c - 24, 300)], fill=255); d.ellipse((c - 11, 380, c + 11, 450), fill=0)
        dp.line([(c + 6, 415), (c + 90, 380), (c + 120, 300), (c + 70, 250), (c + 110, 190)], fill=255, width=14, joint="curve")
    elif key == "spring":
        lens(d, c, 24, 300, 92); d.polygon([(c - 10, 24), (c + 10, 24), (c, 70)], fill=0); lens(dp, c, 300, 486, 54)
    elif key == "summer":
        d.polygon([(c, 470)] + [(c + 150 * math.cos(t) * (1 if abs(math.sin(t)) < 2 else 1), 200 - 150 * math.sin(t)) for t in np.linspace(-0.62, math.pi + 0.62, 60)], fill=255); d.ellipse((c - 58, 142, c + 58, 258), fill=0)
    elif key == "autumn":
        lens(d, c, 20, 360, 112); d.line((c, 90, c, 480), fill=0, width=12)
        for y, k in ((170, 1), (240, 1), (170, -1), (240, -1)): d.line((c, y + 50, c + k * 70, y), fill=0, width=9)
        dp.line((c, 350, c, 486), fill=255, width=20)
    elif key == "winter":
        d.polygon([(c, 14), (c + 34, 230), (c + 120, 256), (c + 34, 282), (c, 498), (c - 34, 282), (c - 120, 256), (c - 34, 230)], fill=255)
        dp.polygon([(c, 14), (c + 34, 230), (c, 256), (c - 34, 230)], fill=255)
    else:
        for i in range(160):
            u = i / 159.0; y = 30 + 450 * u; x = c + 46 * math.sin(u * math.pi * 2.2) * u; r = 6 + 44 * math.sin(min(1.0, u * 1.25) * math.pi) ** 0.8; d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        d.polygon([(c, 6), (c + 74, 120), (c - 74, 120)], fill=255)
    turn = lambda im: np.array(im.rotate(38, resample=Image.BICUBIC, center=(256, 256)), np.float32) / 255
    strong, soft = turn(m), turn(pale)
    return strong, (soft if soft.max() > 0.5 else None)
def nav(key, fn):
    """the navigation card's picture at 512"""
    strong, soft = _needle(key); both = np.maximum(strong, soft) if soft is not None else strong
    globe = _globe(key) * (1 - np.clip(ndi.maximum_filter(both, size=41), 0, 1)); im = fn(dict(a0=globe), False); k, dy, skew = NAVK[key]
    def put(a):
        a = shrink(a, k * 1.16, dy)                                          # the needle reaches a little past the globe
        if skew: a = np.clip(ndi.affine_transform(a, [[1, 0], [skew, 1]], offset=[0, -skew * Cc], order=1), 0, 1)
        return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    if soft is not None: im = over(im, put(soft), (255, 255, 255))
    return over(im, put(strong), CURSOR[key])
def bigs(src, key, fn, items):
    base = os.path.join(src, "..", "Baukasten", "MainMenu"); op = lambda rel: Image.open(os.path.join(base, rel)); out = {}
    out[BIG + "Widget_Baidu_Apple/global_widget_carplay.png"] = fn(items["Apple_Carplay"]["t"], True).resize((152, 152), Image.LANCZOS)
    globe = fn(items["ConnectedDrive"]["t"], False)
    for rel in ("widget_connecteddrive_center.png", "widget_connecteddrive_small.png", "gokart_widget_connecteddrive_center.png", "gokart_widget_connecteddrive_small.png"):
        rel = "Pads/Widget_ConnectedDrive/" + rel; out[BIG + rel] = _placed(globe, op(rel), 0.80)
    for rel in ("coverart_playerimages_hm_global_connecteddrive.png", "coverart_playerimages_hm_gokart_connecteddrive.png"):
        rel = "Pads/Widget_ConnectedDrive/" + rel; out[BIG + rel] = Image.new("RGBA", op(rel).size, (0, 0, 0, 0))     # 1/1 20:52, owner: nothing there at all (the faint badge, in colour and then in grey, was in the way)
    art = nav(key, fn)
    for n in (175, 206):
        plain = op("Pads/Widget_Navigation/globe_naviloading_%d.png" % n).convert("RGBA"); new = art.resize((n, n), Image.LANCZOS); out[BIG + "Pads/Widget_Navigation/globe_naviloading_%d.png" % n] = new
        if n == 206: out[NAV_START] = new                                    # the copy the main menu's map card really shows
        for tag in ("carplay", "carlife"):                                   # the car's small mark stays exactly as it is, on the new picture
            rel = "Widget_Baidu_Apple_Navi/globe_naviloading_%d_%s.png.png" % (n, tag); v = op(rel).convert("RGBA")
            diff = np.abs(np.array(v).astype(np.int16) - np.array(plain).astype(np.int16)).max(axis=2) > 24
            keep = ndi.binary_dilation(ndi.binary_opening(diff, iterations=2), iterations=3); px = np.array(new); px[keep] = np.array(v)[keep]
            out[BIG + rel] = Image.fromarray(px, "RGBA")
    return out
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
        made[key].update(cursors(key)); made[key].update(bigs(src, key, fn, items))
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
