"""Each theme's own middle frame ("lens") of the main screen, and GP's background (owner 12/31 14:30-15:23).
   The car draws the frame from four mask pictures on plain rectangles; which channel means what, and the sizes, were measured
   on the factory files (HMI NBTEvo_ID5_2403) - see theme_gp.py. The frame's middle is the middle of each picture.
     gp        a card: small cut corners, a fine line, a lit bar let into the top and bottom edge
               (car, 12/31 16:39: the outline sat in tex_lens, which iDrive draws very faintly, and only the bars showed;
                the outline is in tex_cursor now, as the other themes' is)
     tailored  a rounded square with a row of stitches inside its edge
     spring    a cherry blossom, one petal at the top, loose petals around it
     summer    the ring, and three thin rings spreading out from it
     autumn    a ring of three twined twigs with one fine line around it, three faint leaves adrift
     winter    the owner's own ice hexagon with crystals (art/winter_frame.png: its outline and its lines, as they are)
     coral     the owner's own wavy plaque (art/coral_frame.png: its outline and its lines, as they are)
   GP's background is the owner's own picture (art/gp_background.png), only cut to the screen's shape.
   Not yet seen on a car: whether iDrive takes the frame's shape from these pictures, and how bright the fine lines come out."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from theme_gp import LENS_FILES

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art")
K = 3                                                                       # drawn larger, then shrunk: smooth edges

def rgba(r=None, g=None, b=None):
    z = np.zeros_like(np.array(next(c for c in (r, g, b) if c is not None), dtype=np.float32))
    ch = [np.clip(np.array(c, dtype=np.float32) if c is not None else z, 0, 255) for c in (r, g, b)]
    return Image.fromarray(np.dstack(ch + [np.full_like(ch[0], 255)]).astype(np.uint8), "RGBA")
def _named(cursor, lens, inner, shadow): return {LENS_FILES["cursor"]: cursor, LENS_FILES["lens"]: lens, LENS_FILES["inner"]: inner, LENS_FILES["shadow"]: shadow}
def centred(m, w, h): o = Image.new("L", (w, h), 0); o.paste(m, ((w - m.width) // 2, (h - m.height) // 2)); return o
def grow(m, px): return m.filter(ImageFilter.GaussianBlur(px * 0.45)).point(lambda v: 255 if v > 12 else 0).filter(ImageFilter.GaussianBlur(1.2))
def turned(pts, px, py, size, deg):
    c_, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return [(px + (x * c_ - y * s_) * size, py + (x * s_ + y * c_) * size) for x, y in pts]
def _lobe():                                                                # the band's shade: full toward the lower right, none toward the upper left
    yy, xx = np.mgrid[0:540, 0:608].astype(np.float32)
    return np.clip((np.cos(np.arctan2(yy - 269.5, xx - 303.5) - np.radians(38.0)) + 0.05) / 0.7, 0, 1)

# ---- spring, summer, tailored: a filled shape, its edge as the line
def _shape(kind):
    im = Image.new("L", (502 * K, 502 * K), 0); d = ImageDraw.Draw(im); m = 251 * K; R = 251 * K
    if kind == "sakura":
        def rad(t):
            u = ((t + math.pi / 2 + math.pi / 5) % (2 * math.pi / 5)) - math.pi / 5      # a petal at the top (owner 15:11)
            return 0.72 + 0.28 * max(0.0, math.cos(u * 2.5)) ** 0.85 - 0.075 * math.exp(-(u / 0.055) ** 2)
        d.polygon([(m + R * rad(math.radians(a / 2)) * math.cos(math.radians(a / 2)), m + R * rad(math.radians(a / 2)) * math.sin(math.radians(a / 2))) for a in range(720)], fill=255)
    elif kind == "stitch": d.rounded_rectangle((2 * K, 2 * K, 500 * K - 1, 500 * K - 1), 63 * K, fill=255)
    else: d.ellipse((2 * K, 2 * K, 500 * K - 1, 500 * K - 1), fill=255)
    return im.resize((502, 502), Image.LANCZOS)
def _built(kind):
    m = _shape(kind); line = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(13)))
    if kind == "stitch":                                                    # a row of stitches inside the edge
        d = ImageDraw.Draw(line); q = (22, 22, 479, 479); rr = 44; per = []
        per += [(q[0] + rr + i, q[1]) for i in range(0, q[2] - q[0] - 2 * rr, 2)] + [(q[2], q[1] + rr + i) for i in range(0, q[3] - q[1] - 2 * rr, 2)]
        per += [(q[2] - rr - i, q[3]) for i in range(0, q[2] - q[0] - 2 * rr, 2)] + [(q[0], q[3] - rr - i) for i in range(0, q[3] - q[1] - 2 * rr, 2)]
        side = len(per) // 4
        for s_ in range(4):
            seg = per[s_ * side:(s_ + 1) * side]
            for i in range(0, len(seg) - 8, 14): d.line([seg[i], seg[i + 8]], fill=255, width=3)
    m6 = centred(m, 608, 540); mw = centred(m, 1440, 540)
    if kind == "ripple":                                                    # no band: three thin rings spreading out, each fainter
        yy, xx = np.mgrid[0:540, 0:608].astype(np.float32); r = np.hypot(xx - 303.5, yy - 269.5)
        band = sum(v * np.clip(1.6 - np.abs(r - rad_), 0, 1) for rad_, v in ((268, 255), (283, 170), (297, 100)))
        band = Image.fromarray(np.clip(band, 0, 255).astype(np.uint8))
    else:
        band = ImageChops.subtract(grow(m6, 44), m6)
        if kind == "sakura":                                                # loose petals drifting around it
            d = ImageDraw.Draw(band); petal = [(0, -1), (0.16, -0.86), (0.5, -0.5), (0.62, 0.0), (0.42, 0.6), (0, 1), (-0.42, 0.6), (-0.62, 0.0), (-0.5, -0.5), (-0.16, -0.86), (0, -0.7)]
            for ang, off, size, rot in ((200, 288, 14, 30), (318, 286, 13, -40), (20, 290, 15, 70), (140, 289, 12, 10)):
                d.polygon(turned(petal, 303.5 + off * math.cos(math.radians(ang)), 269.5 + off * math.sin(math.radians(ang)), size, rot), fill=255)
    bandw = Image.new("L", (1440, 540), 0); bandw.paste(band, (416, 0))
    g44 = grow(mw, 44); soft = np.array(g44.filter(ImageFilter.GaussianBlur(60)), np.float32) / 255 * 67 * (np.array(g44, np.float32) < 128)
    return _named(rgba(g=line), rgba(g=band), rgba(r=np.array(band, np.float32) * _lobe()),
                  rgba(r=np.array(mw, np.float32) * 128 / 255, g=np.array(mw, np.float32) * 13 / 255 + np.array(bandw, np.float32) * 26 / 255, b=soft))
def spring(): return _built("sakura")
def summer(): return _built("ripple")
def tailored(): return _built("stitch")

# ---- autumn: the twig ring
def autumn():
    im = Image.new("L", (502 * K, 502 * K), 0); d = ImageDraw.Draw(im); mx = my = 251 * K; Rr = 251 * K * 0.93
    for n, ph, amp in ((5, 0.3, 0.018), (7, 2.1, 0.016), (6, 4.0, 0.020)):
        pts = [(mx + Rr * (1 + amp * math.sin(n * math.radians(a) + ph)) * math.cos(math.radians(a)), my + Rr * (1 + amp * math.sin(n * math.radians(a) + ph)) * math.sin(math.radians(a))) for a in range(0, 361)]
        d.line(pts, fill=255, width=3 * K, joint="curve")
    r2 = 251 * K - 2 * K; d.ellipse((mx - r2, my - r2, mx + r2, my + r2), outline=200, width=2 * K)                 # the one fine line around it
    cur = im.resize((502, 502), Image.LANCZOS)
    ginkgo = [(0.0, 0.2)] + [(math.sin(math.radians(a)), -math.cos(math.radians(a))) for a in range(-64, -5, 6)] + [(0.0, -0.58)] + [(math.sin(math.radians(a)), -math.cos(math.radians(a))) for a in range(6, 65, 6)]
    plain = [(0, -1), (0.34, -0.5), (0.46, 0.0), (0.3, 0.6), (0, 1), (-0.3, 0.6), (-0.46, 0.0), (-0.34, -0.5)]
    im = Image.new("L", (608 * K, 540 * K), 0); d = ImageDraw.Draw(im); mx, my = 304 * K, 270 * K                      # no band: three leaves adrift, faint
    for ang, off, shp, size, rot in ((200, 278, ginkgo, 15, 40), (292, 268, ginkgo, 12, -30), (62, 282, plain, 12, 120)):
        px, py = mx + off * K * math.cos(math.radians(ang)), my + off * K * math.sin(math.radians(ang)); d.polygon(turned(shp, px, py, size * K, rot), fill=200)
        if shp is ginkgo: d.line(turned([(0, 0.2), (0.16, 1.05)], px, py, size * K, rot), fill=200, width=2 * K)
    band = im.resize((608, 540), Image.LANCZOS)
    yy, xx = np.mgrid[0:540, 0:1440].astype(np.float32); rr = np.hypot(xx - 719.5, yy - 269.5)
    disc = np.clip(0.5 - (rr - 233), 0, 1); out = rr - 251
    return _named(rgba(g=cur), rgba(g=band), rgba(r=np.zeros((540, 608), np.float32)),
                  rgba(r=128 * disc, g=13 * disc, b=67 * np.clip(1 - out / 190.0, 0, 1) ** 1.35 * (out > 0)))

# ---- gp: the card
_K, _HW, _HH, _CUT, _BAR, _DIP = 4, 222, 249, 24, 112, 17
_OUT = [(-_HW + _CUT, -_HH), (_HW - _CUT, -_HH), (_HW, -_HH + _CUT), (_HW, _HH - _CUT), (_HW - _CUT, _HH), (-_HW + _CUT, _HH), (-_HW, _HH - _CUT), (-_HW, -_HH + _CUT)]
def _pts(w, h, p): return [((w / 2 + x) * _K, (h / 2 + y) * _K) for x, y in p]
def _small(im, w, h): return np.array(im.resize((w, h), Image.LANCZOS), np.float32)
def _fill(w, h): im = Image.new("L", (w * _K, h * _K), 0); ImageDraw.Draw(im).polygon(_pts(w, h, _OUT), fill=255); return _small(im, w, h)
def _lines(w, h):
    im = Image.new("L", (w * _K, h * _K), 0); d = ImageDraw.Draw(im); lw = int(2.4 * _K)
    d.line(_pts(w, h, _OUT + _OUT[:2]), fill=255, width=lw, joint="curve")
    for s in (-1, 1):                                                       # the recess the bar sits in, top and bottom
        d.line(_pts(w, h, [(-_BAR - 26, s * _HH), (-_BAR - 8, s * (_HH - _DIP)), (_BAR + 8, s * (_HH - _DIP)), (_BAR + 26, s * _HH)]), fill=255, width=lw, joint="curve")
    # no line under the title (car, 12/31 18:29): the widgets lay their content out differently - it ran through the top of
    # the CarPlay widget's large icon
    return _small(im, w, h)
def _bars(w, h):                                                            # drawn in the cursor's colour: silver in normal, red in sport
    im = Image.new("L", (w * _K, h * _K), 0); d = ImageDraw.Draw(im)
    for s in (-1, 1): d.rounded_rectangle(_pts(w, h, [(-_BAR, s * (_HH - 8) - 3), (_BAR, s * (_HH - 8) + 3)]), 3 * _K, fill=255)
    a = _small(im, w, h); g = np.array(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)), np.float32)
    return np.clip(a + g * 1.5 * (_fill(w, h) > 128), 0, 255)               # the glow stays inside the frame
def gp():
    ins = _fill(1440, 540) / 255; bb = _lines(1440, 540) / 255
    soft = np.array(Image.fromarray((ins * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(34)), np.float32) / 255 * (1 - ins)
    cur = np.maximum(_bars(502, 502), _lines(502, 502))                     # the outline with the bars: what iDrive draws clearly
    return _named(rgba(g=cur), rgba(g=np.zeros((540, 608), np.float32)), rgba(r=np.zeros((540, 608), np.float32)), rgba(r=128 * ins, g=13 * ins + 26 * bb, b=100 * soft))
def gp_background(sport=False):
    """the owner's picture, widened to 1440 and cut to 540 high; the cut sits a little above the middle so the small mark
       at the picture's lower right stays out. The same picture for normal and sport (owner: use it as it is)."""
    im = Image.open(os.path.join(ART, "gp_background.png")).convert("RGB")
    h = round(im.height * 1440 / im.width); top = (h - 540) // 2 - 30
    return im.resize((1440, h), Image.LANCZOS).crop((0, top, 1440, top + 540))

# ---- a frame taken from the owner's own see-through picture (12/31 19:52 coral, 19:59 ice blue), as it is
def _from_picture(name, line_of, height):
    """art/<name>: the plate with its border. Its outline (the plate and all that touches it - not the soft glow round it,
       not a small mark at a corner) is the shape; line_of(r, g, b) says how much of a pixel is line (the border, the
       ornaments, thin sheets) and not the dark plate. The car paints the line in one colour: the cursor's."""
    px = np.array(Image.open(os.path.join(ART, name)).convert("RGBA"), np.float32)
    al = px[..., 3]
    m = Image.fromarray(((al > 120) * 255).astype(np.uint8)).copy(); ImageDraw.floodfill(m, (m.width // 2, m.height // 2), 128)
    sil = np.array(Image.fromarray(((np.array(m) == 128) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)
    ys, xs = np.nonzero(sil > 127); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    line = np.clip(line_of(px[..., 0], px[..., 1], px[..., 2]), 0, 1) * (sil / 255.0)
    k = height / float(y1 - y0 + 1)
    def fit(src):
        im = Image.fromarray(np.clip(src, 0, 255).astype(np.uint8)).crop((x0, y0, x1 + 1, y1 + 1))
        return im.resize((int(round(im.width * k)), height), Image.LANCZOS)
    cur = np.clip(np.array(centred(fit(line * 255), 502, 502), np.float32) * 1.15, 0, 255)
    shape = fit(sil); m6 = centred(shape, 608, 540)
    band = np.clip(np.array(m6.filter(ImageFilter.GaussianBlur(16)), np.float32) * (np.array(m6, np.float32) < 128) * 1.6, 0, 255)   # a soft glow outside it
    mw = centred(shape, 1440, 540); ins = np.array(mw, np.float32) / 255
    soft = np.array(mw.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255 * (1 - ins)
    bw = np.zeros((540, 1440), np.float32); bw[:, 416:1024] = band / 255
    return _named(rgba(g=cur), rgba(g=band), rgba(r=band * _lobe()), rgba(r=128 * ins, g=13 * ins + 26 * bw, b=90 * soft))
def coral():   # the wavy plaque: its coral parts are the line, the grey plate is not
    return _from_picture("coral_frame.png", lambda r, g, b: np.clip((r - b - 12) / 95.0, 0, 1) * np.clip(r / 235.0, 0, 1) ** 0.8, 488)
def winter():  # the ice hexagon with crystals at its corners (replaces the 12/31 afternoon border): its pale parts are the line
    return _from_picture("winter_frame.png", lambda r, g, b: (g - 72) / 135.0, 498)
def coral_background(sport=False):
    """the owner's picture, widened to 1440 and cut to 540 high, the cut a little above the middle (the small mark at the
       picture's lower right stays out). The same picture for normal and sport, as with GP."""
    im = Image.open(os.path.join(ART, "coral_background.png")).convert("RGB")
    h = round(im.height * 1440 / im.width); top = (h - 540) // 2 - 30
    return im.resize((1440, h), Image.LANCZOS).crop((0, top, 1440, top + 540))
def winter_background(sport=False):
    """the owner's picture (12/31 19:59). It is wider than the screen and has a small mark at its lower right, inside any cut
       of the full width: so it is made a little larger (x 1.068) and cut from its left edge, the mark just past the right
       edge; in height the middle. The same picture for normal and sport."""
    im = Image.open(os.path.join(ART, "winter_background.png")).convert("RGB")
    k = 1440 / 1348.0; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); top = (im.height - 540) // 2
    return im.crop((0, top, 1440, top + 540))

FRAMES = {"gp": gp, "tailored": tailored, "spring": spring, "summer": summer, "autumn": autumn, "winter": winter, "coral": coral}

# ---- a theme as the main screen shows it, for the small pictures (the car's theme screen, the installer, the simulator):
# the background with the frame laid over it the way the car does - shadow, dark patch, pale band, line - in the colours
# that theme's colour table gives for [normal, sport]: shadow, patch, band, cursor (read off tools/theme/colours/<theme>/).
SHOWN = {
    "gp": [[(36, 38, 41), (49, 51, 53), (214, 220, 228), (226, 231, 238)], [(26, 45, 51), (44, 50, 58), (200, 206, 214), (232, 18, 40)]],
    "tailored": [[(32, 36, 45), (48, 50, 55), (195, 207, 235), (226, 190, 140)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (182, 63, 27)]],
    "spring": [[(49, 28, 36), (57, 45, 49), (249, 181, 206), (255, 214, 226)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (194, 15, 140)]],
    "summer": [[(26, 51, 48), (44, 58, 56), (175, 255, 244), (115, 255, 236)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (5, 131, 204)]],
    "autumn": [[(50, 39, 27), (58, 51, 44), (253, 215, 177), (251, 185, 119)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (204, 51, 5)]],
    "winter": [[(33, 42, 48), (50, 54, 58), (210, 229, 242), (214, 236, 252)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (50, 101, 159)]],
    "coral": [[(49, 31, 28), (57, 47, 45), (247, 192, 183), (255, 170, 150)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (184, 36, 25)]],
}
def shown(key, sport, background, pictures):
    """background: the theme's 1440x540 picture; pictures: {head-unit path: frame picture} (FRAMES[key]() or the saved files)"""
    bg = np.array(background.convert("RGB").resize((1440, 540)), np.float32); shadow, patch, band, cursor = SHOWN[key][1 if sport else 0]
    g = lambda k: np.array(pictures[LENS_FILES[k]].convert("RGBA"), np.float32)
    def put(alpha, col):
        nonlocal bg; a = alpha[..., None]; bg = bg * (1 - a) + np.array(col, np.float32) * a
    sh = g("shadow"); put(sh[..., 2] / 255 * 0.5, shadow); put(sh[..., 0] / 255, patch)
    w = np.zeros((540, 1440), np.float32); w[:, 416:1024] = g("lens")[..., 1] / 255; put(w * 0.30, band)
    w = np.zeros((540, 1440), np.float32); w[19:521, 469:971] = g("cursor")[..., 1] / 255; put(w, cursor)
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
