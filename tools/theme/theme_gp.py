"""(12/31 15:23: no longer in the theme - GP now uses theme_frames.py; kept for the frame files' names and the measured
   channel notes below.)  The GP theme's first own pictures (owner 12/31 14:00-14:07): the background of brushed silver and graphite bands, carbon weave and
   thin red lines, and the middle frame of the main screen as a square with two cut corners instead of the ring.
   All of it is our own drawing; nothing is taken from a factory picture but the sizes and which colour channel means what."""
import numpy as np
from PIL import Image, ImageFilter

W, H, K = 1440, 540, 0.58

def background(sport):
    rng = np.random.default_rng(20261231)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = xx + K * yy; s = yy - K * xx                                        # t: across the bands, s: along them
    def carbon(lo, hi):
        a = ((xx // 3 + yy // 3) % 4 < 2); b = ((xx // 3 - yy // 3) % 4 < 2)
        return np.where(a, hi, lo) * np.where(b, 1.0, 0.82) * (0.9 + 0.1 * np.sin(yy * 2.1))
    line = np.array(Image.fromarray((rng.random((1, 6000)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32)[0] / 255
    def brushed(base, grain=0.30): return base * (1 - grain / 2 + grain * line[np.clip(((t * 3.0) % 6000).astype(int), 0, 5999)])
    sheen = 1.0 + 1.5 * np.exp(-((s - 10) / 230.0) ** 2)                    # the light falling across the silver bands
    f = 0.62 if sport else 1.0                                              # sport: the greys darker, two more red lines
    img = np.zeros((H, W, 3), np.float32)
    def band(a, b, v, soft=1.5):
        m = np.clip((t - a) / soft, 0, 1) * np.clip((b - t) / soft, 0, 1)
        for k in range(3): img[..., k] = img[..., k] * (1 - m) + (v + (0, 0, 3)[k]) * m
    g0 = brushed(27.0, 0.18) * f; cen = np.exp(-((t - 1130) / 420.0) ** 2) * 15 * f
    for k in range(3): img[..., k] = g0 + cen + (0, 1, 4)[k]
    cb = carbon(13, 33) * f
    band(-50, 250, cb * 0.9); band(250, 352, brushed(50.0) * f); band(352, 384, 8.0)
    band(384, 462, brushed(58.0) * sheen * f); band(462, 484, 8.0); band(484, 628, brushed(64.0) * sheen * f); band(628, 652, 8.0)
    band(652, 748, brushed(44.0) * (0.8 + 0.2 * sheen) * f); band(748, 900, cb)
    band(1400, 1530, brushed(48.0) * f, 3); band(1530, 1568, cb); band(1568, 1606, brushed(38.0) * f); band(1606, 1800, cb * 0.95)
    glow = np.zeros((H, W), np.float32)
    lines = [(118, 1.3, 0.9, 420), (640, 1.4, 1.0, 40), (903, 1.2, 0.85, 520), (1396, 1.2, 0.8, -560), (1642, 1.3, 1.0, -260)]
    if sport: lines += [(372, 1.2, 0.9, 120), (1548, 1.1, 0.8, -420)]
    for c, w, a, s0 in lines:
        fade = np.clip(1.3 - np.abs(s - s0) / 900.0, 0.25, 1) if sport else np.clip(1.15 - np.abs(s - s0) / 520.0, 0.0, 1)
        glow = np.maximum(glow, (np.exp(-((t - c) / w) ** 2) + 0.28 * np.exp(-((t - c) / 9.0) ** 2)) * a * fade)
    img[..., 0] += glow * 240; img[..., 1] += glow * 28; img[..., 2] += glow * 38
    vig = 1.0 - 0.34 * (((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.4)
    return Image.fromarray(np.clip(img * vig[..., None], 0, 255).astype(np.uint8))

# ---- the middle frame ("lens") of the main screen. The car draws it from four mask pictures on plain rectangles; which
# channel means what, and the sizes, were measured on the factory files (HMI NBTEvo_ID5_2403):
#   tex_cursor 502x502        green = the thin outline, 6 px, at the picture's edge
#   tex_lens 608x540          green = the wide pale band around it (from 245.5 to 302 px from the centre; cut off above and below)
#   tex_lensinnershadow 608x540  red = a shade on that band, full at the lower right, none at the upper left
#   tex_lensshadow 1440x540   red 128 = the dark patch inside; green 13 inside / 26 on the band; blue = the soft shadow outside
# Ours: the same channels and sizes, the shape a square with the upper left and lower right corners cut.
LENS = "mini/id6l/widgetasset/deliveries/Lens/id6light_lens/bitmaps/"
LENS_FILES = {"cursor": LENS + "9c734ac84b71fc61tex_cursor_bitmap.png", "lens": LENS + "28d88510e67aeb7ftex_lens_bitmap.png",
              "inner": LENS + "127b8027dd8c4ab9tex_lensinnershadow_bitmap.png", "shadow": LENS + "38ac93ea0dcae12ftex_lensshadow_bitmap.png"}
CUT = 56.0
def _dist(w, h, half, cut):
    """how far outside the cut square each pixel is (negative inside), and the pixel's angle from the centre"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x -= (w - 1) / 2.0; y -= (h - 1) / 2.0
    r2 = np.float32(np.sqrt(2.0)); lim = 2 * half - cut
    f = np.maximum(np.maximum(np.abs(x) - half, np.abs(y) - half), np.maximum((-x - y - lim) / r2, (x + y - lim) / r2))
    return f, np.arctan2(y, x)
def _edge(v): return np.clip(0.5 - v, 0, 1)                                 # 1 inside, 0 outside, one pixel of blend
def _rgba(r, g, b):
    z = np.zeros_like(r) if r is not None else np.zeros_like(g if g is not None else b)
    ch = [np.clip((c if c is not None else z), 0, 255) for c in (r, g, b)]
    return Image.fromarray(np.dstack(ch + [np.full_like(ch[0], 255)]).astype(np.uint8), "RGBA")
def lens_pictures():
    f, _ = _dist(502, 502, 251.0, CUT + 2)
    cursor = _rgba(None, 255 * _edge(f) * _edge(-6 - f), None)
    f, ang = _dist(608, 540, 245.5, CUT)
    band = _edge(f - 56.5) * _edge(-f)
    lens = _rgba(None, 255 * band, None)
    lobe = np.clip((np.cos(ang - np.radians(38.0)) + 0.05) / 0.7, 0, 1)        # full toward the lower right, none toward the upper left
    inner = _rgba(255 * band * lobe, None, None)
    f, _ = _dist(1440, 540, 245.0, CUT)
    inside = _edge(f); onband = _edge(f - 57.0) * _edge(-f); out = f - 57.0
    soft = 67.0 * np.clip(1 - out / 190.0, 0, 1) ** 1.35 * (out > 0)
    shadow = _rgba(128 * inside, 13 * inside + 26 * onband, soft)
    return {LENS_FILES["cursor"]: cursor, LENS_FILES["lens"]: lens, LENS_FILES["inner"]: inner, LENS_FILES["shadow"]: shadow}
