"""Each theme's own middle frame ("lens") of the main screen, and GP's background (owner 12/31 14:30-15:23).
   The car draws the frame from four mask pictures on plain rectangles; which channel means what, and the sizes, were measured
   on the factory files (HMI NBTEvo_ID5_2403) (LENS_FILES below). The frame's middle is the middle of each picture.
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
import colorsys
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
LENS = "mini/id6l/widgetasset/deliveries/Lens/id6light_lens/bitmaps/"
LENS_FILES = {"cursor": LENS + "9c734ac84b71fc61tex_cursor_bitmap.png", "lens": LENS + "28d88510e67aeb7ftex_lens_bitmap.png",
              "inner": LENS + "127b8027dd8c4ab9tex_lensinnershadow_bitmap.png", "shadow": LENS + "38ac93ea0dcae12ftex_lensshadow_bitmap.png"}

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art")
K = 3                                                                       # drawn larger, then shrunk: smooth edges

def rgba(r=None, g=None, b=None):
    z = np.zeros_like(np.array(next(c for c in (r, g, b) if c is not None), dtype=np.float32))
    ch = [np.clip(np.array(c, dtype=np.float32) if c is not None else z, 0, 255) for c in (r, g, b)]
    return Image.fromarray(np.dstack(ch + [np.full_like(ch[0], 255)]).astype(np.uint8), "RGBA")
def _named(cursor, lens, inner, shadow): return {LENS_FILES["cursor"]: cursor, LENS_FILES["lens"]: lens, LENS_FILES["inner"]: inner, LENS_FILES["shadow"]: shadow}
def centred(m, w, h): o = Image.new("L", (w, h), 0); o.paste(m, ((w - m.width) // 2, (h - m.height) // 2)); return o
def grow(m, px): return m.filter(ImageFilter.GaussianBlur(px * 0.45)).point(lambda v: 255 if v > 12 else 0).filter(ImageFilter.GaussianBlur(1.2))
def _lobe():                                                                # the band's shade: full toward the lower right, none toward the upper left
    yy, xx = np.mgrid[0:540, 0:608].astype(np.float32)
    return np.clip((np.cos(np.arctan2(yy - 269.5, xx - 303.5) - np.radians(38.0)) + 0.05) / 0.7, 0, 1)


# ---- gp
def gp_background(sport=False):
    """the owner's picture, widened to 1440 and cut to 540 high; the cut sits a little above the middle so the small mark
       at the picture's lower right stays out. Sport: his sport picture (1/1)."""
    if sport: return _sport_background("gp")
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
# ---- a frame taken from the owner's frame-only picture (1/1 13:12: the frame alone, nothing inside it). 1/1 13:20 the owner:
# "not a whole picture laid over - apply it the way a theme is changed": so it goes into the frame's four pictures like the
# others, one shape for normal and sport, painted in each mode's one colour. GP, orange and ice blue have such a frame.
def _from_ring(name, lo, hi, gamma=1.0, size=498):
    """art/<name>: a closed frame on nothing. How bright a pixel is (lo..hi) is how much of the line's colour it gets, so the
    picture's own light and shade stay as light and shade of one colour. What the frame encloses is the dark patch. The
    shape is kept as drawn (not stretched): fitted into size x size in the middle. A small mark apart from the frame at the
    picture's lower right is left out."""
    from scipy import ndimage
    px = np.array(Image.open(os.path.join(ART, name)).convert("RGBA"), np.float32); al = np.clip((px[..., 3] - 10) / 245.0, 0, 1)
    lab, n = ndimage.label(al > 0.15)
    if n > 1:
        one = np.ones_like(lab); sizes = ndimage.sum(one, lab, range(1, n + 1)); main = 1 + int(np.argmax(sizes)); H, W = al.shape
        for i, (my, mx) in enumerate(ndimage.center_of_mass(one, lab, range(1, n + 1)), 1):
            if i != main and my > 0.78 * H and mx > 0.78 * W: al = al * (1 - ndimage.binary_dilation(lab == i, iterations=14))
    keep = al > 0.45; whole = _closed(keep); hole = whole & ~ndimage.binary_dilation(keep, iterations=2)
    ys, xs = np.nonzero(keep); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    k = size / float(max(x1 - x0, y1 - y0)); w, h = int(round((x1 - x0) * k)), int(round((y1 - y0) * k))
    fit = lambda src: Image.fromarray(np.clip(src, 0, 255).astype(np.uint8)).crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)
    v = px[..., :3].max(axis=2); line = np.clip((v - lo) / float(hi - lo), 0, 1) ** gamma * al
    cur = np.array(centred(fit(line * 255), 502, 502), np.float32)
    shape = fit(whole * 255.0); m6 = centred(shape, 608, 540)
    band = np.clip(np.array(m6.filter(ImageFilter.GaussianBlur(16)), np.float32) * (np.array(m6, np.float32) < 128) * 1.6, 0, 255)
    mw = centred(shape, 1440, 540); out = np.array(mw, np.float32) / 255
    ins = np.array(centred(fit(whole * 255.0).filter(ImageFilter.MinFilter(5)), 1440, 540), np.float32) / 255     # the patch stays inside the frame's outer edge
    soft = np.array(mw.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255 * (1 - out)
    bw = np.zeros((540, 1440), np.float32); bw[:, 416:1024] = band / 255
    d = _named(rgba(g=cur), rgba(g=band), rgba(r=band * _lobe()), rgba(r=128 * ins, g=13 * ins + 26 * bw, b=90 * soft))
    _HOLE[id(d[LENS_FILES["shadow"]])] = np.array(centred(fit(hole * 255.0), 498, 498), np.float32) / 255
    return d
_HOLE = {}
def gp():      # 1/1: the owner's squared frame with cut corners and a bar above and below
    return _from_ring("gp_sport_frame.png", 38, 215, 0.85)
def winter():  # 1/1: the owner's ice hexagon
    return _from_ring("winter_sport_frame.png", 50, 240, 1.1)
def autumn():  # 1/1: the owner's ring of woven strands
    return _from_ring("autumn_sport_frame.png", 45, 235, 0.9)
def coral():   # the wavy plaque: its coral parts are the line, the grey plate is not
    return _from_picture("coral_frame.png", lambda r, g, b, a: np.clip((r - b - 12) / 95.0, 0, 1) * np.clip(r / 235.0, 0, 1) ** 0.8)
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
# 1/1 13:27: every theme has its own sport background, the owner's picture <theme>_sport_background.png (his second set, made
# so the frame stands in the exact middle; no mark on it - only its white margin was cut away). As it is: the full width to
# 1440, the 540 rows from the exact middle.
def _sport_background(key):
    im = Image.open(os.path.join(ART, key + "_sport_background.png")).convert("RGB")
    h = round(im.height * 1440 / im.width); top = (h - 540) // 2
    return im.resize((1440, h), Image.LANCZOS).crop((0, top, 1440, top + 540))
def coral_background(sport=False): return _sport_background("coral") if sport else _owner_background("coral_background.png")
def winter_background(sport=False): return _sport_background("winter") if sport else _owner_background("winter_background.png", True)
def autumn_background(sport=False): return _sport_background("autumn") if sport else _owner_background("autumn_background.png", True)
def spring_background(sport=False): return _sport_background("spring") if sport else _owner_background("spring_background.png", True)
def summer_background(sport=False): return _sport_background("summer") if sport else _owner_background("summer_background.png", True)
def tailored_background(sport=False): return _sport_background("tailored") if sport else _owner_background("tailored_background.png", True)

# ---- the car's own round plates of the main menu, made see-through (car photos 12/31 21:20, owner: "all of them")
# They are plain pictures outside the frame's four (mini-theme-mainmenu bundle 12/31 21:14):
#   mainmenumask_overlay   1440x540: one grey disc (#2C323A, half see-through, 490 across) in the middle - the round plate that
#                          stayed behind every theme's frame whatever its shape
#   main_menu_mask_background_lounge/_gokart, mask_mainmenu_lupe_lounge/_gokart  360x360: the round ground and the round
#                          cover of the small preview at the frame's upper right (the next widget's icon, the album cover)
# All five see-through (0.9.28; 0.9.36 put the preview's four back for one release - the owner: keep them see-through).
# The preview's cut-out (COVER_MASK below) is not one of them: without it the album cover would not show at all.
ROUND = {"mini/id6l/widgetasset/mainmenu_lens_background/mainmenumask_overlay.png": (1440, 540),
         "mini/id6l/widgetasset/mainmenupreviewbg/main_menu_mask_background_lounge.png": (360, 360),
         "mini/id6l/widgetasset/mainmenupreviewbg/main_menu_mask_background_gokart.png": (360, 360),
         "mini/id6l/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_lounge.png": (360, 360),
         "mini/id6l/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_gokart.png": (360, 360)}

# ---- the album cover inside the frame (1/1, owner: "cut it to each theme's frame and shade it so the text stands out").
# What the car does, from its photos of 1/1:
#   - it cuts the cover with mainmenupreviewmask/main_menu_mask_alpha.png (360x360), stretched to the layout's size; the
#     picture's alpha is how much of the cover shows (the factory one fades from the upper right to the lower left)
#   - text and the frame's line are drawn above the cover
#   - it does NOT enlarge a cover: most come about 320..335 across and stand at that size on a grey plate, only a large one
#     fills a larger box. So the box is COVER_BOX for every theme: a window of the frame's own shape that nearly all fill.
#   - the layout's place is that of the box's lower left corner, a larger second number is higher up; the factory box
#     (360 at 2, -1) stands 75 right of and 175 above the frame's middle -> the middle is COVER_CENTRE.
COVER_MASK = "mini/id6l/widgetasset/mainmenupreviewmask/main_menu_mask_alpha.png"
COVER_BOX, COVER_CENTRE = 330, (106, 12)
COVER_SHOWS, COVER_BAND = 0.45, 0.22          # how much of the cover shows; across the band of the title and the artist
def _shade(inside):
    """inside: 498x498 (0..1), the frame's shape -> the 360x360 mask picture. The car stretches it to COVER_BOX, so the shape
    stands COVER_BOX across in the frame's middle."""
    yy = (np.arange(498, dtype=np.float32) - 249)[:, None] * (COVER_BOX / 498.0)    # rows in screen units
    m = inside * (COVER_SHOWS - (COVER_SHOWS - COVER_BAND) * np.exp(-((yy - 14) / 70.0) ** 2))
    a = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((360, 360), Image.LANCZOS)
    out = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); out.putalpha(a); return out
def _plate_inside(pictures):                                                # the dark plate of the theme's shadow picture (red), a little inside its edge
    hole = _HOLE.get(id(pictures[LENS_FILES["shadow"]]))
    if hole is not None:                                                    # a ring frame: what the ring encloses
        return np.array(Image.fromarray((hole * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    plate = pictures[LENS_FILES["shadow"]].convert("RGBA").getchannel("R").crop((471, 21, 969, 519)).point(lambda v: 255 if v > 60 else 0)
    return np.array(plate.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
def _complete(frame, inside):
    """a theme's drawn pictures beside its backgrounds: the frame's four, the five see-through ones, the cover's mask"""
    def f():
        d = dict(frame()); d.update({rel: Image.new("RGBA", size, (0, 0, 0, 0)) for rel, size in ROUND.items()})
        d[COVER_MASK] = _shade(inside(d)); return d
    return f
FRAMES = {k: _complete(f, _plate_inside)
          for k, f in {"gp": gp, "tailored": tailored, "spring": spring, "summer": summer, "autumn": autumn, "winter": winter, "coral": coral}.items()}

# ---- a theme as the main screen shows it, for the small pictures (the car's theme screen, the installer, the simulator):
# the background with the frame laid over it the way the car does - shadow, dark patch, pale band, line - in the colours
# that theme's colour table gives for [normal, sport]: shadow, patch, band, cursor (read off tools/theme/colours/<theme>/).
SHOWN = {
    "gp": [[(36, 38, 41), (49, 51, 53), (214, 220, 228), (226, 231, 238)], [(26, 45, 51), (44, 50, 58), (200, 206, 214), (232, 18, 40)]],
    "tailored": [[(32, 36, 45), (48, 50, 55), (195, 207, 235), (226, 190, 140)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (224, 104, 66)]],
    "spring": [[(49, 28, 36), (57, 45, 49), (249, 181, 206), (255, 214, 226)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (244, 76, 160)]],
    "summer": [[(26, 51, 48), (44, 58, 56), (175, 255, 244), (115, 255, 236)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (58, 172, 232)]],
    "autumn": [[(50, 39, 27), (58, 51, 44), (253, 215, 177), (255, 204, 132)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (255, 104, 22)]],
    "winter": [[(33, 42, 48), (50, 54, 58), (210, 229, 242), (242, 248, 255)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (104, 172, 255)]],
    "coral": [[(49, 31, 28), (57, 47, 45), (247, 192, 183), (255, 170, 150)], [(26, 45, 51), (44, 50, 58), (120, 142, 155), (255, 64, 62)]],
}
# the colours a theme's own small pictures are drawn in (the media default covers, the calendar pad): the dark plate as hue,
# saturation, value; the accent = the frame's line colour of the mode, pink's and ice blue's sport colour a step deeper there
PLATE = {"gp": (215, 0.10, 0.34), "tailored": (222, 0.50, 0.36), "spring": (335, 0.55, 0.40), "summer": (178, 0.75, 0.44),
         "autumn": (26, 0.70, 0.44), "winter": (210, 0.55, 0.42), "coral": (8, 0.50, 0.42)}
_DEEPER = {}                                  # 1/1: the sport colours are strong themselves now
def hsv(h, s, v): return tuple(int(255 * c) for c in colorsys.hsv_to_rgb((h % 360) / 360, s, v))
def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
def accent(key, sport): return _DEEPER[key] if sport and key in _DEEPER else SHOWN[key][1 if sport else 0][3]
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
