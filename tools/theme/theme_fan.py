"""'Tailored' background, fourth draft: the four-colour fan over the whole screen. An own design.
   python3 gen_fan.py <out dir>"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import theme_bg as B
W, H, xx, yy = B.W, B.H, B.xx, B.yy
BLUE, LIME, PINK, YEL = (20, 110, 226), (176, 214, 40), (232, 70, 130), (244, 196, 48)

def fan(cols, origin, angles, depth=1.0, weave=True, navy_first=False):
    """panels between the given angles (degrees, 0 = to the right, 90 = straight up) seen from origin"""
    ox, oy = origin
    ang = np.degrees(np.arctan2(oy - yy, xx - ox))
    img = np.zeros((H, W, 3), np.float32)
    for (a0, a1), c in zip(zip(angles[:-1], angles[1:]), cols):
        m = (ang >= a0) & (ang < a1)
        img[m] = np.array(c, np.float32) * depth
    # light from the upper right, shade toward the folds' meeting point
    dist = np.hypot(xx - ox, yy - oy) / math.hypot(W, H)
    img = img * (0.62 + 0.5 * np.clip(dist, 0, 1))[..., None]
    if weave:                                             # the cloth's fine diagonal, kept from the earlier drafts
        img = img + (((xx + yy) % 7) < 1).astype(np.float32)[..., None] * 5.0
    im = B.to_img(B.grain(img, 1.4)).convert("RGBA")
    d = ImageDraw.Draw(im)
    far = 3000
    for a in angles[1:-1]:                                # the folds: a dark seam and a thin light edge beside it
        x1, y1 = ox + math.cos(math.radians(a)) * far, oy - math.sin(math.radians(a)) * far
        d.line((ox, oy, x1, y1), fill=(0, 0, 0, 110), width=5)
        d.line((ox + 3, oy - 3, x1 + 3, y1 - 3), fill=(255, 255, 255, 60), width=1)
    return im.convert("RGB")

def deep(c, k=0.42):   # the same hue, much darker: white text stays readable on it
    return tuple(int(v * k) for v in c)
