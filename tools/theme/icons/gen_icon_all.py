"""All restylable factory icons redrawn with each theme's own pen: the factory symbol's lines are traced (centre lines + filled
   parts) and drawn again in the theme's stroke, colours and additions - the drawing language of gen_icon_new.py, over the whole set.
   Drafts only.   python3 gen_icon_all.py <out dir> <factory icons zip>
   Left exactly as they are: icons with colour of their own, the check-control symbols, warning marks, and icons whose name says
   they carry the wireless-audio rune (a registered mark)."""
import sys, os, io, zipfile, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, disk
OUT, ICONS = sys.argv[1], sys.argv[2]
S = 4
BLUE, LIME, PINK, YEL = (40, 126, 240), (176, 214, 40), (232, 70, 130), (244, 196, 48)
SKIP = ("CCM_rueko", "/MyV_VehicleStatus/", "ccm", "warn", "stolenvehicle", "bluetooth", "/bt", "bt_", "08_Content", "MLogo", "Surround_L7", "SpellerBasics", "achtung", "Parkingadvice")   # SpellerBasics: letter and character glyphs - a heavier pen closes their strokes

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

def gp(t):
    # symbols the factory already draws heavy (chevrons, solid arrows): the round factory-weight pen - the square pen made blobs of them
    heavy = t["hw"] / (0.034 * t["shape"][0]) > 1.12
    a = redraw(t, 1.0 if heavy else 1.28); h, w = a.shape; x0, y0, x1, y1 = bbox(a); k = 0.18   # round pen: the square one thickened every diagonal
    a = shrink(a, 0.90, -0.05); x0, y0, x1, y1 = bbox(a); cy = (y0 + y1) / 2
    a = np.clip(ndi.affine_transform(a, [[1, 0], [k, 1]], offset=[0, -k * cy], order=1), 0, 1)
    im = colour(a, [(255, 255, 255), (212, 216, 224)]); d = ImageDraw.Draw(im)
    u = h / 72.0
    for i, (dy, ln) in enumerate(((3.0, 0.42), (7.2, 0.26))):
        yy = min(h - 3.2 * u, y1 + dy * u); xa = x0 - 2 * u + i * 4 * u; xb = xa + (x1 - x0) * ln
        d.polygon([(xa, yy), (xb, yy), (xb - 1.2 * u, yy + 2.6 * u), (xa - 1.2 * u, yy + 2.6 * u)], fill=(226, 24, 40, 255))
    return finish(im, t["shape"])

def tailored(t):
    """the symbol itself in the four colours, fanning from its lower left corner as the background does; no button (the
    button made the symbols too small - sheet of 12/30)"""
    a = redraw(t, 1.25); h, w = a.shape; x0, y0, x1, y1 = bbox(a); u = h / 72.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.degrees(np.arctan2((y1 + 3 * u) - yy, xx - (x0 - 3 * u)))
    col = np.zeros((h, w, 3), np.float32)
    for (a0, a1), c in zip(((-30, 24), (24, 45), (45, 66), (66, 220)), (LIME, YEL, PINK, (70, 150, 255))): col[(ang >= a0) & (ang < a1)] = c
    out = np.zeros((h, w, 4), np.float32); out[..., :3] = col; out[..., 3] = a * 255
    return finish(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"), t["shape"])

def spring(t):
    a = redraw(t, 1.35); im = colour(a, [(255, 255, 255), (255, 206, 224), (242, 138, 178)]); d = ImageDraw.Draw(im)
    h, w = a.shape; u = h / 72.0
    pts = t["ends"] or [(bbox(a)[2], bbox(a)[1])]
    x, y = min(pts, key=lambda e: e[1] - 0.2 * e[0])
    x, y = min(max(x, 6 * u), w - 6 * u), min(max(y, 6 * u), h - 6 * u)
    for i in range(5):
        an = math.radians(i * 72 - 90); d.ellipse((x + 3.2 * u * math.cos(an) - 2.2 * u, y + 3.2 * u * math.sin(an) - 2.2 * u, x + 3.2 * u * math.cos(an) + 2.2 * u, y + 3.2 * u * math.sin(an) + 2.2 * u), fill=(246, 130, 176, 255))
    d.ellipse((x - 1.5 * u, y - 1.5 * u, x + 1.5 * u, y + 1.5 * u), fill=(255, 236, 150, 255))
    return finish(im, t["shape"])

def summer(t):
    a = shrink(redraw(t, 1.12), 0.86, -0.07); h, w = a.shape; u = h / 72.0
    im = colour(a, [(255, 250, 214), (120, 232, 240), (30, 150, 224)])
    wave = Image.new("L", (w, h), 0); d = ImageDraw.Draw(wave); x0, y0, x1, y1 = bbox(a)
    yb = min(h - 4.5 * u, y1 + 6 * u)
    mid, half = (x0 + x1) / 2, max(7 * u, (x1 - x0) * 0.30)                 # a short, light wave: one as wide as the symbol was too busy in a row of icons
    d.line([(x, yb + 1.8 * u * math.sin((x - mid) / (3.6 * u))) for x in np.arange(max(2 * u, mid - half), min(w - 2 * u, mid + half), 2.0)], fill=200, width=max(2, int(2.2 * u)), joint="curve")
    return finish(Image.alpha_composite(im, colour(np.array(wave).astype(np.float32) / 255, [(60, 190, 236), (60, 190, 236)])), t["shape"])

def autumn(t):
    a = shrink(redraw(t, 1.45), 0.90, -0.02); h, w = a.shape; u = h / 72.0
    im = colour(a, [(255, 226, 120), (246, 150, 54), (198, 78, 40)])
    lay = Image.new("L", (w, h), 0); d = ImageDraw.Draw(lay); x0, y0, x1, y1 = bbox(a)
    cx, cy, r = min(w - 7 * u, x1 + 2 * u), min(h - 5 * u, y1 + 3 * u), 6.0 * u
    d.polygon([(cx - r, cy), (cx, cy - r * 0.55), (cx + r, cy), (cx, cy + r * 0.55)], fill=255)
    lay = lay.rotate(-35, center=(cx, cy), resample=Image.BICUBIC)
    leaf = np.array(lay).astype(np.float32) / 255 * (1 - np.clip(ndi.maximum_filter(a, size=int(2 * u) | 1), 0, 1))
    return finish(Image.alpha_composite(im, colour(leaf, [(236, 126, 44), (214, 96, 40)])), t["shape"])

def winter(t):
    a = redraw(t, 0.80); h, w = a.shape; u = h / 72.0
    star = Image.new("L", (w, h), 0); d = ImageDraw.Draw(star)
    for x, y in sorted(t["ends"], key=lambda e: e[1])[:2]:                  # a small six-armed crystal on the two highest line ends
        for i in range(3):
            an = math.radians(i * 60 + 30); d.line((x - 3.6 * u * math.cos(an), y - 3.6 * u * math.sin(an), x + 3.6 * u * math.cos(an), y + 3.6 * u * math.sin(an)), fill=255, width=max(2, int(1.3 * u)))
    a = np.clip(a + np.array(star).astype(np.float32) / 255, 0, 1)
    im = colour(a, [(255, 255, 255), (190, 222, 255), (130, 184, 246)])
    glow = Image.new("RGBA", im.size, (150, 200, 255, 0)); glow.putalpha(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6 * u)).point(lambda v: int(v * 0.45)))
    return finish(Image.alpha_composite(glow, im), t["shape"])

THEMES = [("gp", "GP", gp), ("fan", "테일러드", tailored), ("spring", "봄", spring), ("summer", "여름", summer), ("autumn", "가을", autumn), ("winter", "겨울", winter)]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    z = zipfile.ZipFile(ICONS)
    todo, kept, why = [], 0, {}
    for n in z.namelist():
        if not n.endswith(".png"): continue
        im = Image.open(io.BytesIO(z.read(n))).convert("RGBA"); a = np.array(im).astype(np.float32)
        vis = a[..., 3] > 40
        own = vis.sum() > 0 and ((a[vis][:, :3].max(1) - a[vis][:, :3].min(1)) > 60).mean() > 0.15
        low = n.lower()
        if own or any(s.lower() in low for s in SKIP) or max(im.size) > 110 or min(im.size) < 30: kept += 1; continue
        t = trace(a[..., 3] / 255.0, a[..., :3].max(-1) / 255.0)
        if t is None: kept += 1; continue
        todo.append((n, im, t))
    for key, title, fn in THEMES:
        for n, im, t in todo:
            p = os.path.join(OUT, key, n.split("assetDB/")[1]); os.makedirs(os.path.dirname(p), exist_ok=True); fn(t).save(p)
    lab = ImageFont.truetype("/tmp/wvcur/fonts/Pretendard-Bold.otf", 30)
    cols, cell = 24, 78
    show = todo[::max(1, len(todo) // 96)][:96]
    rows = (len(show) + cols - 1) // cols
    blk = 46 + rows * cell + 18
    sheet = Image.new("RGB", (40 + cols * cell, 20 + blk * (len(THEMES) + 1)), (12, 12, 14)); d = ImageDraw.Draw(sheet)
    def block(y, title, fn):
        d.text((20, y), title, font=lab, fill=(235, 235, 235))
        for i, (n, im, t) in enumerate(show):
            ic = im if fn is None else fn(t)
            bg = Image.new("RGBA", (cell - 4, cell - 4), (26, 26, 30, 255)); bg.alpha_composite(ic, ((cell - 4 - ic.size[0]) // 2, (cell - 4 - ic.size[1]) // 2))
            sheet.paste(bg.convert("RGB"), (20 + (i % cols) * cell, y + 46 + (i // cols) * cell))
    block(20, "순정", None)
    for i, (key, title, fn) in enumerate(THEMES): block(20 + blk * (i + 1), title, fn)
    sheet.save(os.path.join(OUT, "theme_icon_all.png"))
    print("redrawn per theme:", len(todo), "left as they are:", kept, "shown:", len(show))
