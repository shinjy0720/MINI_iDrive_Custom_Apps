"""Each theme's own middle frame ("lens") of the main screen, and GP's background (owner 12/31 14:30-15:23).
   The car draws the frame from four mask pictures on plain rectangles; which channel means what, and the sizes, were measured
   on the factory files (HMI NBTEvo_ID5_2403) - see theme_gp.py. The frame's middle is the middle of each picture.
     gp        a card: small cut corners, a fine line, a lit bar let into the top and bottom edge
               (car, 12/31 16:39: the outline sat in tex_lens, which iDrive draws very faintly, and only the bars showed;
                the outline is in tex_cursor now, as the other themes' is)
     tailored  the owner's own stitched plate with a striped edge (art/tailored_frame.png: its outline and its lines)
     spring    the owner's own disc with ribbons and petals (art/spring_frame.png: its outline and its lines, as they are)
     summer    the owner's own disc in a ring of water with ripples (art/summer_frame.png: its outline and its lines, as they are)
     autumn    the owner's own disc inside rings of thin twigs (art/autumn_frame.png: its outline and its lines, as they are)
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

# ---- gp: the card
_K, _HW, _HH, _CUT, _BAR, _DIP = 4, 249, 249, 24, 126, 17   # owner 12/31 20:04: as wide as the factory ring (was 222)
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

# ---- a frame taken from the owner's own see-through picture (12/31 19:52 coral, 19:59 ice blue, 20:04 orange)
def _parts(mask, least=1500):
    """the connected pieces of a mask that are at least 'least' pixels (a small mark at a corner is not), and of those the
       one the picture's middle lies in (the plate)"""
    m = Image.fromarray((mask * 255).astype(np.uint8)).copy(); keep = np.zeros(mask.shape, bool); plate = None
    cy, cx = mask.shape[0] // 2, mask.shape[1] // 2
    while True:
        a = np.array(m); left = np.argwhere(a == 255)
        if not len(left): break
        y, x = left[0]; ImageDraw.floodfill(m, (int(x), int(y)), 128); piece = np.array(m) == 128
        if piece.sum() >= least:
            keep |= piece
            if piece[cy, cx]: plate = piece
        m = Image.fromarray(np.where(piece, 0, np.array(m)).astype(np.uint8)).copy()
    return keep, plate
def _closed(mask):                                                          # a mask with all it encloses
    m = Image.fromarray(np.pad(mask, 1).astype(np.uint8) * 255).copy(); ImageDraw.floodfill(m, (0, 0), 128)
    return (np.array(m) != 128)[1:-1, 1:-1]
def _from_picture(name, line_of, size=498, least=1500, halo=0.0):
    """art/<name>: the plate with its border and ornaments, on nothing (see-through).
       - all of it, with what it encloses, is the shape (for the shadow and the glow round it); the plate is the dark patch
       - line_of(r, g, b, alpha) says how much of a pixel is line (border, ornament, thin sheet) and not the dark plate; the car
         paints the line in one colour, the cursor's
       - owner 12/31 20:04: fitted to the factory frame's proportions - the picture's outline is laid on the factory ring's
         square (size x size of the 502), stretched sideways where the picture is narrower."""
    px = np.array(Image.open(os.path.join(ART, name)).convert("RGBA"), np.float32)
    keep, plate = _parts(px[..., 3] > 120, least); whole = _closed(keep)
    ys, xs = np.nonzero(whole); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    soften = lambda m: np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)
    line = np.clip(line_of(px[..., 0], px[..., 1], px[..., 2], px[..., 3]), 0, 1) * soften(keep)
    fit = lambda src: Image.fromarray(np.clip(src, 0, 255).astype(np.uint8)).crop((x0, y0, x1 + 1, y1 + 1)).resize((size, size), Image.LANCZOS)
    cur = np.clip(np.array(centred(fit(line), 502, 502), np.float32) * 1.15, 0, 255)
    shape = fit(soften(whole)); m6 = centred(shape, 608, 540)
    band = np.clip(np.array(m6.filter(ImageFilter.GaussianBlur(16)), np.float32) * (np.array(m6, np.float32) < 128) * 1.6, 0, 255)   # a soft glow outside it
    if halo:                                                                # the picture's own faint rings outside the shape, as the band (fading to the band picture's edge)
        kx, ky = size / float(x1 - x0 + 1), size / float(y1 - y0 + 1)
        far = Image.fromarray(np.clip(px[..., 3] * halo, 0, 255).astype(np.uint8)).resize((int(round(px.shape[1] * kx)), int(round(px.shape[0] * ky))), Image.LANCZOS)
        b6 = Image.new("L", (608, 540), 0); b6.paste(far, (int(round(304 - (x0 + x1 + 1) / 2.0 * kx)), int(round(270 - (y0 + y1 + 1) / 2.0 * ky))))
        yy, xx = np.mgrid[0:540, 0:608].astype(np.float32); edge = np.clip(np.minimum(np.minimum(xx, 607 - xx), np.minimum(yy, 539 - yy)) / 18.0, 0, 1)
        band = np.array(b6, np.float32) * (np.array(m6, np.float32) < 128) * edge
    mw = centred(shape, 1440, 540); out = np.array(mw, np.float32) / 255
    ins = np.array(centred(fit(soften(_closed(plate))), 1440, 540), np.float32) / 255
    soft = np.array(mw.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255 * (1 - out)
    bw = np.zeros((540, 1440), np.float32); bw[:, 416:1024] = band / 255
    return _named(rgba(g=cur), rgba(g=band), rgba(r=band * _lobe()), rgba(r=128 * ins, g=13 * ins + 26 * bw, b=90 * soft))
def coral():   # the wavy plaque: its coral parts are the line, the grey plate is not
    return _from_picture("coral_frame.png", lambda r, g, b, a: np.clip((r - b - 12) / 95.0, 0, 1) * np.clip(r / 235.0, 0, 1) ** 0.8)
def winter():  # the ice hexagon with crystals at its corners: its pale parts are the line
    return _from_picture("winter_frame.png", lambda r, g, b, a: (g - 72) / 135.0)
def autumn():  # the disc inside rings of thin twigs with a few leaves: its orange parts are the line
    return _from_picture("autumn_frame.png", lambda r, g, b, a: (r - b - 72) / 70.0)
def spring():  # the disc with two see-through ribbons wound round it and petals adrift: the ribbons faint, their edges and the petals clear
    return _from_picture("spring_frame.png", lambda r, g, b, a: np.clip((r - 95) / 110.0, 0, 1) * np.clip((a - 105) / 140.0, 0.0, 1) ** 1.3, least=250)
def summer():  # the disc in a ring of water, faint ripples spreading round it: the water's lights and the thin circle are the line
    return _from_picture("summer_frame.png", lambda r, g, b, a: np.clip((g - 112) / 115.0, 0, 1) ** 1.25, least=250, halo=4.0)
def tailored():  # the stitched cloth plate with a striped edge: the edge (one colour on the car) and the row of stitches are the line
    return _from_picture("tailored_frame.png", lambda r, g, b, a: (np.maximum(np.maximum(r, g), b) - 78) / 95.0)
def _owner_background(name, mark_at_right=False):
    """the owner's picture as it is, to 1440 x 540. A picture with a small mark at its lower right that any cut of the full
       width would hold is made a little larger (x 1.068) and cut from its left edge, the mark just past the right edge;
       otherwise the full width, the cut a little above the middle (the mark stays under it)."""
    im = Image.open(os.path.join(ART, name)).convert("RGB")
    if mark_at_right:
        k = 1440 / 1348.0; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); top = (im.height - 540) // 2
        return im.crop((0, top, 1440, top + 540))
    h = round(im.height * 1440 / im.width); top = (h - 540) // 2 - 30
    return im.resize((1440, h), Image.LANCZOS).crop((0, top, 1440, top + 540))
# the same picture for normal and sport (as with GP)
def coral_background(sport=False): return _owner_background("coral_background.png")
def winter_background(sport=False): return _owner_background("winter_background.png", True)
def autumn_background(sport=False): return _owner_background("autumn_background.png", True)
def spring_background(sport=False): return _owner_background("spring_background.png", True)
def summer_background(sport=False): return _owner_background("summer_background.png", True)
def tailored_background(sport=False): return _owner_background("tailored_background.png", True)

# ---- the car's own round plates of the main menu, made see-through (car photos 12/31 21:20, owner: "all of them")
# They are plain pictures outside the frame's four (mini-theme-mainmenu bundle 12/31 21:14):
#   mainmenumask_overlay   1440x540: one grey disc (#2C323A, half see-through, 490 across) in the middle - the round plate that
#                          stayed behind every theme's frame whatever its shape
#   main_menu_mask_background_lounge/_gokart, mask_mainmenu_lupe_lounge/_gokart  360x360: the round ground and the round
#                          cover of the small preview at the frame's upper right (the next widget's icon, the album cover)
# 1/1 00:08: 0.9.36 put the preview's four back to the car's own (the owner had said the album cover was gone); the owner:
# it shows fine, keep them see-through. All five see-through again, as in 0.9.28.
# The preview's cut-out (main_menu_mask_alpha) is left: without it the album cover would not show at all.
ROUND = {"mini/id6l/widgetasset/mainmenu_lens_background/mainmenumask_overlay.png": (1440, 540),
         "mini/id6l/widgetasset/mainmenupreviewbg/main_menu_mask_background_lounge.png": (360, 360),
         "mini/id6l/widgetasset/mainmenupreviewbg/main_menu_mask_background_gokart.png": (360, 360),
         "mini/id6l/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_lounge.png": (360, 360),
         "mini/id6l/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_gokart.png": (360, 360)}
def _with_round(fn):
    def f():
        d = dict(fn()); d.update({rel: Image.new("RGBA", size, (0, 0, 0, 0)) for rel, size in ROUND.items()}); return d
    return f
# ---- the album cover inside the frame (1/1, owner: "cut it to each theme's frame and shade it so the text stands out").
# The car cuts the cover with mainmenupreviewmask/main_menu_mask_alpha.png (360x360, stretched to the layout's size); the
# picture's alpha is how much of the cover shows (the factory one fades from the upper right to the lower left). Text is
# drawn above the cover (car photo 00:35).
COVER_MASK = "mini/id6l/widgetasset/mainmenupreviewmask/main_menu_mask_alpha.png"
def gp_cover_mask():
    """the GP card's inside; the cover shows at 45%, at 22% across the band of the title and the artist (owner: darker)"""
    fill = Image.fromarray(np.clip(_fill(498, 498), 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(13))   # 6 inside the line
    yy = (np.arange(498, dtype=np.float32) - 249)[:, None]
    m = np.array(fill, np.float32) / 255 * (0.45 - 0.23 * np.exp(-((yy - 14) / 70.0) ** 2))
    a = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((360, 360), Image.LANCZOS)
    out = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); out.putalpha(a); return out
COVER_BOX = 744   # the six themes' layout size (1/1 01:07): on the car the cover stood as a square two thirds of the 498 box
def _shade(inside, box=498):
    """inside: 498x498 (0..1), the part of the frame the cover fills -> the 360x360 mask picture (the frame's 498 in the
    middle of a box of `box`)"""
    yy = (np.arange(498, dtype=np.float32) - 249)[:, None]
    m = inside * (0.45 - 0.23 * np.exp(-((yy - 14) / 70.0) ** 2))
    full = np.zeros((box, box), np.float32); o = (box - 498) // 2; full[o:o + 498, o:o + 498] = m
    a = Image.fromarray((np.clip(full, 0, 1) * 255).astype(np.uint8)).resize((360, 360), Image.LANCZOS)
    out = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); out.putalpha(a); return out
def cover_mask(pictures):
    """a theme's own cover mask from its frame pictures: the dark plate of its shadow picture (red), a little inside its edge.
    Car 1/1 00:51 (GP, 0.9.42): the cover fills the card, the frame's line stays above it - "about right"."""
    plate = pictures[LENS_FILES["shadow"]].convert("RGBA").getchannel("R").crop((471, 21, 969, 519)).point(lambda v: 255 if v > 60 else 0)
    plate = plate.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.5))
    return _shade(np.array(plate, np.float32) / 255, COVER_BOX)
def _with_cover(fn):
    def f():
        d = dict(fn()); d[COVER_MASK] = cover_mask(d); return d
    return f
def _gp_all():
    d = dict(_with_round(gp)()); d[COVER_MASK] = gp_cover_mask(); return d
FRAMES = {k: _with_round(f) for k, f in {"gp": gp, "tailored": tailored, "spring": spring, "summer": summer, "autumn": autumn, "winter": winter, "coral": coral}.items()}
FRAMES["gp"] = _gp_all
for _k in ("tailored", "spring", "summer", "autumn", "winter", "coral"): FRAMES[_k] = _with_cover(FRAMES[_k])

# ---- a theme as the main screen shows it, for the small pictures (the car's theme screen, the installer, the simulator):
# the background with the frame laid over it the way the car does - shadow, dark patch, pale band, line - in the colours
# that theme's colour table gives for [normal, sport]: shadow, patch, band, cursor (read off tools/theme/colours/<theme>/).
SHOWN = {
    "gp": [[(36, 38, 41), (49, 51, 53), (214, 220, 228), (226, 231, 238)], [(26, 45, 51), (44, 50, 58), (200, 206, 214), (232, 18, 40)]],
    "tailored": [[(32, 36, 45), (48, 50, 55), (195, 207, 235), (226, 190, 140)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (182, 63, 27)]],
    "spring": [[(49, 28, 36), (57, 45, 49), (249, 181, 206), (255, 214, 226)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (255, 132, 178)]],
    "summer": [[(26, 51, 48), (44, 58, 56), (175, 255, 244), (115, 255, 236)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (84, 206, 255)]],
    "autumn": [[(50, 39, 27), (58, 51, 44), (253, 215, 177), (251, 185, 119)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (204, 51, 5)]],
    "winter": [[(33, 42, 48), (50, 54, 58), (210, 229, 242), (214, 236, 252)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (142, 196, 255)]],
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
