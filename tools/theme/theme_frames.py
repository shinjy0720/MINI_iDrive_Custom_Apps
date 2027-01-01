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
    if sport: return _sport_background("gp")                                # 1/1: the owner's sport picture, as it is, in the middle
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
# 1/1 12:58 (owner: sport mode exactly as his pictures - "do not edit them as you please"): every theme has its own sport
# background now, <theme>_sport_background.png, taken as it is.
# 13:10 (owner: "my backgrounds are made so the frame stands exactly in the middle - why push them aside?"; 13:11: "take the AI
# mark away, do not make it see-through"): the picture is NOT moved or cut from one side any more. The full width to 1440, the
# 540 rows from the exact middle. The small mark at the lower right (the same four-pointed shape at the same place in all
# seven, laid over the picture at about a third) is taken away where it stands: its overlay undone with its own shape
# (art/mark_alpha.npy, measured on the two plainest pictures), then the thin outline left of it painted over from beside it.
MARK_AT, MARK_R = (1373, 518), 44                  # in the 1493 x 640 picture
def _without_mark(im):
    import cv2
    a = np.array(im.convert("RGB"), np.float32); A = np.load(os.path.join(ART, "mark_alpha.npy"))
    if im.size != (1493, 640): raise SystemExit("sport background: %dx%d, the mark's place is known for 1493x640 only" % im.size)
    (cx, cy), r = MARK_AT, MARK_R; p = a[cy - r:cy + r, cx - r:cx + r]
    q = np.clip((p - 255 * A[..., None]) / (1 - A[..., None]), 0, 255).astype(np.uint8)
    shape = (A > 0.17).astype(np.uint8); line = cv2.dilate(cv2.morphologyEx(shape, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8)) * 255
    a[cy - r:cy + r, cx - r:cx + r] = cv2.inpaint(q, line, 2, cv2.INPAINT_TELEA)
    return Image.fromarray(a.astype(np.uint8))
def _sport_background(key):
    im = _without_mark(Image.open(os.path.join(ART, key + "_sport_background.png")))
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
# ---- the frame as pictures, one pair for each mode (1/1 12:58, owner: the sport frames exactly as his pictures)
# The car paints the frame's four pictures (LENS_FILES) in ONE colour each, the same four for normal and sport; a table colour's
# alpha changes nothing (car 12/31, make_colours.py CLEAR). A frame of several colours and textures, and another frame in sport,
# cannot be had that way. But the round preview in the frame has a picture under the album cover and one over it, and each of
# the two exists for normal and for sport (ROUND's four). So: the four line pictures are left empty, and a mode's whole frame
# is two pictures - what lies under the cover (the shadow and the plate) and what lies over it (the glow and the frame itself).
# The preview's box (the layout file) is FRAME_BOX across in the frame's middle, and the pictures are FRAME_BOX x FRAME_BOX,
# so they come out right whether the car stretches a preview picture to the box or draws it as it is (the cover's mask is
# known to be stretched, the two others have always been 360 in a 360 box). mini-theme lets these four be another size.
# Normal: the frame as it looked until now, drawn into the pair with the colours the car used. Sport: the owner's picture.
# NOT KNOWN before a car shows it: whether the two pictures follow the layout's box, and whether they are drawn on every card.
FRAME_BOX = 600
_R = list(ROUND)
UNDER = {False: _R[1], True: _R[2]}; OVER = {False: _R[3], True: _R[4]}
SPORT_FRAME_ACROSS = 510            # how wide the owner's sport frame stands on the screen (the normal frames' line is 502)
def _fade(a):                       # nothing at the box's edge: the last 26 px fade out (no square outline from a soft glow)
    n = a.shape[0]; i = np.arange(n, dtype=np.float32); e = np.clip(np.minimum(i, n - 1 - i) / 26.0, 0, 1)
    return a * e[:, None] * e[None, :]
def _picture(layers):
    """[(alpha 0..1, colour or HxWx3)] laid one over the other -> RGBA of what they add up to"""
    n = layers[0][0].shape; pm = np.zeros(n + (3,), np.float32); al = np.zeros(n, np.float32)
    for a, c in layers:
        a = a[..., None]; c = np.asarray(c, np.float32) + np.zeros(n + (3,), np.float32)
        pm = pm * (1 - a) + c * a; al = al + a[..., 0] * (1 - al)
    rgb = pm / np.maximum(al[..., None], 1e-4)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), _fade(np.clip(al, 0, 1)) * 255]).astype(np.uint8), "RGBA")
def _boxed(a, x0, y0):
    """a: a picture's channel standing on the 1440x540 screen at x0, y0 -> the same inside the frame's box"""
    B = FRAME_BOX; out = np.zeros((B, B), np.float32); bx, by = 720 - B // 2, 270 - B // 2
    h, w = a.shape; sx0, sy0 = max(x0, bx), max(y0, by); sx1, sy1 = min(x0 + w, bx + B), min(y0 + h, by + B)
    if sx1 > sx0 and sy1 > sy0: out[sy0 - by:sy1 - by, sx0 - bx:sx1 - bx] = a[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
    return out
def normal_frame(key, lens):
    """the normal frame as the car drew it from its four pictures and four colours -> (under the cover, over the cover)"""
    shadow, patch, band, cursor = SHOWN[key][0]; g = lambda k: np.array(lens[LENS_FILES[k]].convert("RGBA"), np.float32)
    sh = g("shadow")
    under = _picture([(_boxed(sh[..., 2] / 255 * 0.5, 0, 0), shadow), (_boxed(sh[..., 0] / 255, 0, 0), patch)])
    over = _picture([(_boxed(g("lens")[..., 1] / 255 * 0.30, 416, 0), band), (_boxed(g("cursor")[..., 1] / 255, 469, 19), cursor)])
    return under, over
def sport_frame(key):
    """the owner's sport frame picture (13:12: the frame alone, see-through inside), as it is, SPORT_FRAME_ACROSS wide in the
    box's middle -> (nothing under the cover, the frame over it). Only the faint leftovers of its cut-out ground and a small
    mark beside it, if there is one, are left out."""
    from scipy import ndimage
    a = np.array(Image.open(os.path.join(ART, key + "_sport_frame.png")).convert("RGBA"), np.float32)
    al = np.clip((a[..., 3] - 10) / 245.0, 0, 1)                            # under 4 %: leftovers of the cut-out
    lab, n = ndimage.label(al > 0.15)
    if n > 1:                                                               # a piece apart from the frame whose middle lies in the lower right corner: the mark
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); main = 1 + int(np.argmax(sizes)); H, W = al.shape
        for i, (my, mx) in enumerate(ndimage.center_of_mass(np.ones_like(lab), lab, range(1, n + 1)), 1):
            if i != main and my > 0.78 * H and mx > 0.78 * W:
                al = al * (1 - ndimage.binary_dilation(lab == i, iterations=14))
    ys, xs = np.nonzero(al > 0.5); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    k = SPORT_FRAME_ACROSS / float(x1 - x0); B = FRAME_BOX
    im = Image.fromarray(np.dstack([a[..., :3], al * 255]).astype(np.uint8), "RGBA")
    im = im.resize((int(round(im.width * k)), int(round(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (B, B), (0, 0, 0, 0)); out.paste(im, (int(round(B / 2 - (x0 + x1) / 2.0 * k)), int(round(B / 2 - (y0 + y1) / 2.0 * k))))
    q = np.array(out, np.float32); q[..., 3] = _fade(q[..., 3] / 255) * 255
    return Image.new("RGBA", (B, B), (0, 0, 0, 0)), Image.fromarray(q.astype(np.uint8), "RGBA")

COVER_MASK = "mini/id6l/widgetasset/mainmenupreviewmask/main_menu_mask_alpha.png"
COVER_BOX, COVER_CENTRE = 330, (106, 12)
COVER_SHOWS, COVER_BAND = 0.45, 0.22          # how much of the cover shows; across the band of the title and the artist
def _shade(inside):
    """inside: 498x498 (0..1), the frame's shape -> the 360x360 mask picture. The car stretches it to the preview's box, so the
    shape stands COVER_BOX across in the frame's middle."""
    yy = (np.arange(498, dtype=np.float32) - 249)[:, None] * (COVER_BOX / 498.0)    # rows in screen units
    m = inside * (COVER_SHOWS - (COVER_SHOWS - COVER_BAND) * np.exp(-((yy - 14) / 70.0) ** 2))
    w = int(round(360.0 * COVER_BOX / FRAME_BOX))                           # the car stretches the mask to the box (FRAME_BOX): the window stays COVER_BOX across
    a = Image.new("L", (360, 360), 0); a.paste(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((w, w), Image.LANCZOS), ((360 - w) // 2, (360 - w) // 2))
    out = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); out.putalpha(a); return out
def _card_inside(pictures):                                                 # GP: the card itself, 6 inside its line
    return np.array(Image.fromarray(np.clip(_fill(498, 498), 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(13)), np.float32) / 255
def _plate_inside(pictures):                                                # the dark plate of the theme's shadow picture (red), a little inside its edge
    plate = pictures[LENS_FILES["shadow"]].convert("RGBA").getchannel("R").crop((471, 21, 969, 519)).point(lambda v: 255 if v > 60 else 0)
    return np.array(plate.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
def _complete(key, frame, inside):
    """a theme's drawn pictures beside its backgrounds: the frame's four (empty since 1/1), the round plate (see-through), each
    mode's frame as the pair under and over the cover, the cover's mask"""
    def f():
        lens = dict(frame()); d = {rel: Image.new("RGBA", im.size, (0, 0, 0, 0)) for rel, im in lens.items()}
        d.update({rel: Image.new("RGBA", size, (0, 0, 0, 0)) for rel, size in ROUND.items()})
        d[UNDER[False]], d[OVER[False]] = normal_frame(key, lens)
        d[UNDER[True]], d[OVER[True]] = sport_frame(key)
        d[COVER_MASK] = _shade(inside(lens)); return d
    return f
FRAMES = {k: _complete(k, f, _card_inside if k == "gp" else _plate_inside)
          for k, f in {"gp": gp, "tailored": tailored, "spring": spring, "summer": summer, "autumn": autumn, "winter": winter, "coral": coral}.items()}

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
# the colours a theme's own small pictures are drawn in (the media default covers, the calendar pad): the dark plate as hue,
# saturation, value; the accent = the frame's line colour of the mode, pink's and ice blue's sport colour a step deeper there
PLATE = {"gp": (215, 0.10, 0.34), "tailored": (222, 0.50, 0.36), "spring": (335, 0.55, 0.40), "summer": (178, 0.75, 0.44),
         "autumn": (26, 0.70, 0.44), "winter": (210, 0.55, 0.42), "coral": (8, 0.50, 0.42)}
_DEEPER = {"winter": (86, 160, 255), "spring": (255, 84, 150)}
def hsv(h, s, v): return tuple(int(255 * c) for c in colorsys.hsv_to_rgb((h % 360) / 360, s, v))
def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
def accent(key, sport): return _DEEPER[key] if sport and key in _DEEPER else SHOWN[key][1 if sport else 0][3]
def shown(key, sport, background, pictures):
    """background: the theme's 1440x540 picture of the mode; pictures: FRAMES[key]() or the saved files -> the main screen
    as the car lays it: the mode's picture under the cover, then the one over it, in the preview's box in the middle"""
    im = background.convert("RGBA").resize((1440, 540)); at = (720 - FRAME_BOX // 2, 270 - FRAME_BOX // 2)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for rel in (UNDER[bool(sport)], OVER[bool(sport)]):
        layer.paste(pictures[rel].convert("RGBA"), at); im = Image.alpha_composite(im, layer); layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    return im.convert("RGB")
