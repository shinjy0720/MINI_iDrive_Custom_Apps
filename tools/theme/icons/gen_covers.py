"""The media default covers of the main menu, per theme (owner 1/1 02:01: "draw them anew in each theme's mood").
   python3 tools/theme/icons/gen_covers.py <the car's mini/id6l/assetDB/Entertainment/DefaultCover folder>
        -> adds 12 pictures (6 sources x normal / sport) to tools/theme/derived/<theme>.zip
The car shows such a picture when a source has no album cover: a disc, a ring (pale in normal, red in sport) and the
source's symbol - one picture a mode, so the ring had two colours whatever the theme's colour table said.
Drawn here: the plate, the ring (the theme's frame colour of that mode) and the symbols of the plain sources - note, AUX
plug, built-in music store. NOT drawn anew: the Bluetooth, CarPlay and USB marks (registered marks) - their shape is taken
from the car's own picture and only coloured, as the other derived icons are (README.md here). So this needs the car's
files and cannot run in CI; its result is kept in the derived zips."""
import sys, os, io, glob, math, zipfile, colorsys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw, ImageFilter
import theme_frames as FR
R = None    # the car's own DefaultCover folder (for the three brand marks' shapes): set by main()
K = 4; S = 360 * K; C = S / 2; U = 66 * K                       # supersampling; the symbol's unit
NAME = {"gp": "GP", "tailored": "테일러드", "spring": "핑크", "summer": "아쿠아", "autumn": "오렌지", "winter": "아이스 블루", "coral": "코랄"}
DISC = {"gp": (215, 0.10, 0.34), "tailored": (222, 0.50, 0.36), "spring": (335, 0.55, 0.40), "summer": (178, 0.75, 0.44), "autumn": (26, 0.70, 0.44), "winter": (210, 0.55, 0.42), "coral": (8, 0.50, 0.42)}
def hsv(h, s, v): return tuple(int(255 * c) for c in colorsys.hsv_to_rgb((h % 360) / 360, s, v))
def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
# ---- the three generic symbols as lines and shapes, in units (x right, y down)
def ell(cx, cy, rx, ry, rot=0, n=40): return [(cx + rx * math.cos(t) * math.cos(rot) - ry * math.sin(t) * math.sin(rot), cy + rx * math.cos(t) * math.sin(rot) + ry * math.sin(t) * math.cos(rot)) for t in [2 * math.pi * i / n for i in range(n)]]
NOTE = dict(fill=[ell(-0.50, 0.62, 0.30, 0.21, -0.35), ell(0.48, 0.44, 0.30, 0.21, -0.35), [(-0.24, -0.62), (0.74, -0.86), (0.74, -0.58), (-0.24, -0.34)]],
            line=[[(-0.24, 0.58), (-0.24, -0.60)], [(0.74, 0.40), (0.74, -0.84)]])
AUX = dict(fill=[], line=[[(0, -1.12), (0, -0.84)], [(-0.15, -0.84), (0.15, -0.84), (0.15, -0.14), (-0.15, -0.14), (-0.15, -0.84)], [(-0.15, -0.50), (0.15, -0.50)],
                          [(-0.36, -0.14), (0.36, -0.14), (0.36, 0.46), (0.18, 0.64), (-0.18, 0.64), (-0.36, 0.46), (-0.36, -0.14)], [(0, 0.64), (0, 1.12)]])
STORE = dict(fill=[ell(-0.24, -0.10, 0.21, 0.15, -0.35), ell(0.34, -0.22, 0.21, 0.15, -0.35), [(-0.05, -0.98), (0.53, -1.12), (0.53, -0.90), (-0.05, -0.76)], ell(0.62, 0.62, 0.09, 0.09)],
             line=[[(-0.05, -0.12), (-0.05, -0.94)], [(0.53, -0.24), (0.53, -1.08)], [(-0.98, 0.30), (-0.98, 0.94), (0.98, 0.94), (0.98, 0.30), (0.66, 0.30)], [(-0.98, 0.30), (-0.58, 0.30)]])
def dense(p, step=0.03):
    out = []
    for a, b in zip(p, p[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step)); out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out + [p[-1]]
def symbol(spec, key, ink):
    im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im); w = int(0.15 * U)
    def tr(x, y):
        if key == "gp": x = x - 0.20 * y                                           # leaning forward, hard corners
        if key == "summer": x += 0.035 * math.sin(y * 9.0); y += 0.035 * math.sin(x * 8.0 + 1.0)      # as seen through water
        if key == "autumn": x += 0.018 * math.sin(y * 23.0 + x * 7); y += 0.018 * math.sin(x * 19.0)   # a hand-drawn twig line
        if key == "coral": x += 0.03 * math.sin(y * 5.0)
        return C + x * U, C + y * U
    for poly in spec["fill"]:
        pts = poly if key != "winter" or len(poly) < 20 else poly[::len(poly) // 6][:6]     # cut like a crystal: six-sided heads
        d.polygon([tr(*p) for p in dense(pts + [pts[0]])], fill=255)
    for ln in spec["line"]:
        pts = [tr(*p) for p in dense(ln)]
        if True:
            d.line(pts, fill=255, width=w, joint=None if key in ("gp", "winter") else "curve")
            if key not in ("gp", "winter"):
                for p in (pts[0], pts[-1]): d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=255)
    return im
def brand(src):                                                                      # the factory glyph itself: white, inside the disc
    a = np.array(Image.open(glob.glob(R + "DefaultCover_%s/*_cp_global_*.png" % src)[0]).convert("RGBA")).astype(np.float32)
    rgb = a[..., :3]; mn = rgb.min(-1); yy, xx = np.mgrid[0:360, 0:360]; rad = np.hypot(xx - 179.5, yy - 179.5)
    cov = np.clip((mn - 150) / 80.0, 0, 1) * (rad < 100) * (a[..., 3] / 255)
    return Image.fromarray((cov * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS)
def accents(d, key, col):
    if key == "gp": d.polygon([(C + 0.55 * U, C + 1.02 * U), (C + 1.05 * U, C + 1.02 * U), (C + 1.10 * U, C + 0.90 * U), (C + 0.60 * U, C + 0.90 * U)], fill=col + (255,))
    if key == "spring":
        for ang, r_, s_ in ((205, 1.30, 0.20), (330, 1.36, 0.16), (60, 1.32, 0.14)):
            cx, cy = C + r_ * U * math.cos(math.radians(ang)), C + r_ * U * math.sin(math.radians(ang))
            d.polygon([(cx + s_ * U * math.cos(t) * (1 + 0.5 * math.cos(t)), cy + s_ * U * 0.6 * math.sin(t)) for t in [2 * math.pi * i / 24 for i in range(24)]], fill=col + (210,))
    if key == "summer":
        for ang, r_, s_ in ((215, 1.34, 0.07), (238, 1.42, 0.045), (35, 1.36, 0.06)):
            cx, cy = C + r_ * U * math.cos(math.radians(ang)), C + r_ * U * math.sin(math.radians(ang)); d.ellipse((cx - s_ * U, cy - s_ * U, cx + s_ * U, cy + s_ * U), outline=col + (230,), width=int(0.03 * U))
    if key == "autumn":
        for ang, rot in ((200, 0.6), (340, -0.5)):
            cx, cy = C + 1.34 * U * math.cos(math.radians(ang)), C + 1.34 * U * math.sin(math.radians(ang))
            d.polygon([(cx + 0.24 * U * math.cos(t) * math.cos(rot) - 0.09 * U * math.sin(t) * abs(math.sin(t)) ** 0.3 * math.sin(rot), cy + 0.24 * U * math.cos(t) * math.sin(rot) + 0.09 * U * math.sin(t) * math.cos(rot)) for t in [2 * math.pi * i / 24 for i in range(24)]], fill=col + (220,))
    if key == "winter":
        for ang, r_, s_ in ((225, 1.36, 0.17), (45, 1.40, 0.12)):
            cx, cy = C + r_ * U * math.cos(math.radians(ang)), C + r_ * U * math.sin(math.radians(ang))
            d.polygon([(cx, cy - s_ * U), (cx + s_ * U * 0.2, cy - s_ * U * 0.2), (cx + s_ * U, cy), (cx + s_ * U * 0.2, cy + s_ * U * 0.2), (cx, cy + s_ * U), (cx - s_ * U * 0.2, cy + s_ * U * 0.2), (cx - s_ * U, cy), (cx - s_ * U * 0.2, cy - s_ * U * 0.2)], fill=col + (235,))
def plate(key, ring, sport):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA"); h, s_, v_ = DISC[key]
    def shape(r, n=0, rot=0.0, wob=0.0):
        if n: return [(C + r * math.cos(rot + 2 * math.pi * i / n), C + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]
        return [(C + r * (1 + wob * math.sin(6 * t)) * math.cos(t), C + r * (1 + wob * math.sin(6 * t)) * math.sin(t)) for t in [2 * math.pi * i / 180 for i in range(180)]]
    n, rot, wob = {"gp": (8, math.pi / 8, 0), "winter": (6, math.pi / 2, 0)}.get(key, (0, 0, 0.035 if key in ("summer", "coral") else 0))
    d.polygon(shape(166 * K, n, rot, wob), fill=hsv(h, s_, v_ * (0.36 if sport else 0.55)) + (225 if sport else 200,))   # the outer plate: darker in sport
    for i in range(24):                                                                   # the inner disc: lighter toward the upper left
        t = i / 23; r = (122 - 1.2 * i) * K; off = -0.25 * i * K
        d.polygon([(x + off, y + off) for x, y in shape(r, n, rot, wob)], fill=hsv(h, s_ * (1 - 0.25 * t), v_ * (0.85 + 0.75 * t)) + (255,))
    pts = shape(175 * K, n, rot, wob) ; pts.append(pts[0]); w = int((4.2 if sport else 2.4) * K)
    if key == "tailored":
        for i in range(0, len(pts) - 4, 6): d.line(pts[i:i + 4], fill=ring + (255,), width=w)     # a stitched ring
    elif key == "autumn":
        d.line(pts, fill=ring + (255,), width=w); p2 = shape(170 * K, 0, 0, 0.012); p2.append(p2[0]); d.line(p2, fill=ring + (150,), width=int(1.4 * K))   # two twigs
    else: d.line(pts, fill=ring + (255,), width=w, joint="curve")
    return im
def cover(key, src, sport):
    ring = FR.SHOWN[key][1 if sport else 0][3]
    if sport and key in ("winter", "spring"): ring = {"winter": (86, 160, 255), "spring": (255, 84, 150)}[key]   # their sport colour a step deeper here
    ink = mix((255, 255, 255), FR.SHOWN[key][0][3], 0.28)
    im = plate(key, ring, sport)
    m = brand(src) if src in ("BT", "Carplay", "USB") else symbol({"Musicalnote": NOTE, "AUX": AUX, "Musikfestplatte": STORE}[src], key, ink)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(5 * K)).point(lambda v: int(v * 0.45)))
    im.alpha_composite(sh, (int(2.5 * K), int(3.5 * K)))
    lay = Image.new("RGBA", (S, S), ink + (0,)); lay.putalpha(m); im.alpha_composite(lay)
    accents(ImageDraw.Draw(im, "RGBA"), key, FR.SHOWN[key][1 if sport else 0][3])
    return im.resize((360, 360), Image.LANCZOS)
SOURCES = [("Musicalnote", "music"), ("AUX", "aux"), ("Musikfestplatte", "musikfestplatte"), ("Carplay", "carplay"), ("BT", "bluetooth"), ("USB", "usb")]
def main(folder):
    global R
    R = folder.rstrip("/") + "/"
    here = os.path.dirname(os.path.abspath(__file__))
    for key in NAME:
        z = os.path.join(here, "..", "derived", key + ".zip"); zi = zipfile.ZipFile(z); items = {i.filename: zi.read(i.filename) for i in zi.infolist()}; zi.close()
        for src, name in SOURCES:
            for sport in (0, 1):
                rel = "mini/id6l/assetDB/Entertainment/DefaultCover/DefaultCover_%s/coverart_playerimages_cp_%s_%s.png" % (src, "gokart" if sport else "global", name)
                if not os.path.isfile(R + rel.split("DefaultCover/", 1)[1]): raise SystemExit("not in the car's folder: " + rel)
                b = io.BytesIO(); cover(key, src, sport).save(b, "PNG"); items[rel] = b.getvalue()
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as o:
            for n in sorted(items):
                i = zipfile.ZipInfo(n, (2026, 12, 31, 0, 0, 0)); i.external_attr = 0o644 << 16; o.writestr(i, items[n])
        print(key, len(items), "files")
if __name__ == "__main__":
    main(sys.argv[1])
