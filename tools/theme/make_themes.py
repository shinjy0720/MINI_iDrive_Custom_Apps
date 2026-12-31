"""The MINI APPS iDrive themes as files mini-theme-qnx can apply (native/src/tools/mini_theme.c).
   python3 tools/theme/make_themes.py <out dir> [--no-icons] [--redraw]
        -> <out>/<theme>.mth                 the theme's backgrounds and status strips, as the tool takes them
           <out>/<theme>.icons.mth           its icons and colour-world previews (a second file of the same theme)
           Two files, and the same bytes from one release to the next (12/31): the installer sends the car only a file
           that changed. So the drawn pictures are kept in tools/theme/drawn/<theme>.zip and taken from there; a build on
           another machine would draw them a few bytes different. --redraw draws them again and rewrites those zips.
           <out>/<theme>/files.txt + the pictures at their head-unit paths, <out>/<theme>/name.txt (to look at, and for the
           small pictures of the app's theme screen: tools/fullscreen/pack.py), <out>/themes.txt (the order of the screen)
   The icons and colour-world previews come from tools/theme/derived/<theme>.zip (see tools/theme/icons/README.md).
   Every picture here is our own drawing (no factory picture is copied or recoloured): the two backgrounds and the two
   status-bar strips of each theme. They are saved in the factory files' own format - 8-bit RGBA, not interlaced - because the
   tool refuses a picture whose header differs from the one on the car.
   Seven themes (owner 12/30, coral 12/31): GP, tailored (four-colour fan), spring, summer, autumn, winter, coral.
   12/31: each theme's first file also carries its two colour tables (tools/theme/colours/<theme>/, see make_colours.py there),
   and GP has its own background and the main screen's middle frame as a cut square (theme_gp.py); tailored is navy cloth with a
   striped lining (theme_tailored.py) instead of the four-colour fan.
   12/31 15:23: every theme has its own middle frame, and GP's background is the owner's own picture (theme_frames.py, art/)."""
import sys, os, math, zipfile, struct, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import theme_bg as B, theme_fan as F, theme_gp as G, theme_tailored as TL, theme_frames as FR

W, H, xx, yy = B.W, B.H, B.xx, B.yy
BG = "mini/id6l/widgetasset/deliveries/Background/id6light_background/bitmaps/"
SB = "mini/id6l/widgetasset/deliveries/Statusbar/id6light_statusbar/bitmaps/"
# the factory file names of HMI NBTEvo_ID5_2403 (a test car, 12/30). On an iDrive whose files are named otherwise the tool
# finds no such file and changes nothing.
PATHS = {"global": BG + "1d8b4c501eec13a2tex_backgroundglobal_bitmap.png", "gokart": BG + "8c5802ca3764dfc3tex_backgroundgokart_bitmap.png",
         "bar_global": SB + "dc2ace3b5fbf64f2tex_statusbar_global_bitmap.png", "bar_gokart": SB + "bd3c42267c593113tex_statusbar_gokart_bitmap.png"}
BLUE, LIME, PINK, YEL = F.BLUE, F.LIME, F.PINK, F.YEL
ORIGIN, ANG = (-120, H + 60), [-5, 16, 34, 56, 95]

def night(img, keep=0.30, tint=(16, 18, 22), accent=None):
    """a theme's sport-mode picture: the normal one at night - darkened, light in the middle, dark sides (the build of the
    factory sport picture), and one thin lit line along the bottom in the theme's colour"""
    a = np.array(img.convert("RGB")).astype(np.float32) * keep
    centre = np.exp(-(((xx - W * 0.52) / (W * 0.30)) ** 2 + ((yy - H * 0.30) / (H * 0.75)) ** 2))
    a = a * (0.55 + 1.2 * centre)[..., None] + centre[..., None] * np.array(tint, np.float32)
    edge = np.clip(1.25 - np.abs(xx - W / 2) / (W / 2) * 1.05, 0.10, 1)
    im = B.to_img(B.grain(a * edge[..., None], 1.1))
    if accent:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
        g.line((0, H - 3, W, H - 3), fill=tuple(accent) + (170,), width=16)
        im = B.over(im, glow.filter(ImageFilter.GaussianBlur(16)))
        ImageDraw.Draw(im).line((0, H - 2, W, H - 2), fill=tuple(accent), width=3)
    return im

def gp_sport():
    base = night(B.gp(), keep=0.55, tint=(20, 14, 14))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((-420, 300, 420, 860), fill=(226, 24, 40, 150)); g.ellipse((W - 420, 300, W + 420, 860), fill=(226, 24, 40, 150))
    im = B.over(base, glow.filter(ImageFilter.GaussianBlur(110)))
    ImageDraw.Draw(im).line((0, H - 2, W, H - 2), fill=(226, 24, 40), width=3)
    return im

def fan_sport():
    """the four-colour fan at night: each panel nearly black in its own colour, the folds lit in the panel colours"""
    ox, oy = ORIGIN; cols = [LIME, YEL, PINK, BLUE]
    ang = np.degrees(np.arctan2(oy - yy, xx - ox)); img = np.zeros((H, W, 3), np.float32)
    for (a0, a1), c in zip(zip(ANG[:-1], ANG[1:]), cols): img[(ang >= a0) & (ang < a1)] = np.array(c, np.float32) * 0.13 + 6
    centre = np.exp(-(((xx - W * 0.52) / (W * 0.30)) ** 2 + ((yy - H * 0.30) / (H * 0.75)) ** 2))
    img = img * (0.55 + 1.25 * centre)[..., None] + centre[..., None] * np.array([16, 18, 22], np.float32)
    edge = np.clip(1.25 - np.abs(xx - W / 2) / (W / 2) * 1.05, 0.12, 1)
    im = B.to_img(B.grain(img * edge[..., None] + (((xx + yy) % 7) < 1).astype(np.float32)[..., None] * 2.5, 1.2)).convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow); line = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(line)
    for a, c in zip(ANG[1:-1], [YEL, PINK, BLUE]):
        x1, y1 = ox + math.cos(math.radians(a)) * 3000, oy - math.sin(math.radians(a)) * 3000
        g.line((ox, oy, x1, y1), fill=tuple(c) + (150,), width=14); d.line((ox, oy, x1, y1), fill=tuple(c) + (255,), width=3)
    g.line((0, H - 3, W, H - 3), fill=LIME + (150,), width=14); d.line((0, H - 2, W, H - 2), fill=LIME + (255,), width=3)
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(14)))
    return Image.alpha_composite(im, line.filter(ImageFilter.GaussianBlur(0.6))).convert("RGB")

def bar(cols, sport):
    """a status-bar strip, 1440x132: near-black, a glow that grows toward the right and fades downward, in the theme's colour(s)
    (several colours follow one another along the glow). The sport strip is the same light at a low alpha, as the factory's is."""
    bw, bh = 1440, 132
    by, bx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    along = np.clip((bx / bw - 0.22) / 0.78, 0, 1) ** 1.7
    shape = along * np.clip(1 - by / (bh * 0.86), 0, 1) ** 1.25
    if len(cols) == 1: col = np.ones((bh, bw, 3), np.float32) * np.array(cols[0], np.float32)
    else:
        t = np.clip((bx / bw - 0.30) / 0.70, 0, 1) * (len(cols) - 1)
        i = np.clip(np.floor(t).astype(int), 0, len(cols) - 2); f = (t - i)[..., None]; c = np.array(cols, np.float32)
        col = c[i] * (1 - f) + c[i + 1] * f
    base = np.ones((bh, bw, 3), np.float32) * np.array((6, 6, 8), np.float32) * np.clip(1 - by / bh, 0, 1)[..., None]
    rgb = base * (1 - shape[..., None]) + col * shape[..., None]
    alpha = np.clip(shape * 25 + 2, 0, 25) if sport else np.full((bh, bw), 255, np.float32)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), "RGBA")

EXTRA = dict(FR.FRAMES)                 # more drawn pictures of a theme, {head-unit path: picture}: its middle frame
TABLES = ["mini/id6l/widget/CID_colorregistry.pbc", "mini/id6l/widget/colorregistry.pbc"]

THEMES = [  # folder, name on the screen, normal(), sport(), status-bar glow colours
    ("gp", "GP", lambda: FR.gp_background(False), lambda: FR.gp_background(True), [(226, 24, 40)]),
    ("tailored", "테일러드", lambda: FR.tailored_background(False), lambda: FR.tailored_background(True), [(52, 142, 136), (196, 96, 66), (206, 162, 104)]),   # owner 12/31 20:16: his background, his frame
    ("spring", "핑크", lambda: FR.spring_background(False), lambda: FR.spring_background(True), [(236, 130, 168)]),   # owner 12/31 20:10: his background, his frame
    ("summer", "아쿠아", lambda: FR.summer_background(False), lambda: FR.summer_background(True), [(40, 200, 214)]),   # owner 12/31 20:11: his background, his frame
    ("autumn", "오렌지", lambda: FR.autumn_background(False), lambda: FR.autumn_background(True), [(236, 140, 44)]),   # owner 12/31 20:04: his background, his frame
    ("winter", "아이스 블루", lambda: FR.winter_background(False), lambda: FR.winter_background(True), [(170, 206, 246)]),   # owner 12/31 19:59: his background, his frame
    ("coral", "코랄", lambda: FR.coral_background(False), lambda: FR.coral_background(True), [(240, 140, 124)]),   # owner 12/31: his background, his frame
]

def save(img, folder, rel):
    p = os.path.join(folder, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    img.convert("RGBA").save(p, "PNG", optimize=True)                       # 8-bit RGBA, not interlaced: the factory files' format
    d = open(p, "rb").read()
    assert d[24] == 8 and d[25] == 6 and d[28] == 0, rel

def _mth(path, folder, rels):
    with open(path, "wb") as f:
        f.write(b"MINITHEME1\n")
        for rel in rels:
            d = open(os.path.join(folder, rel), "rb").read(); assert 0 < len(d) <= 4 * 1024 * 1024, rel
            f.write(rel.encode("ascii") + b"\n" + str(len(d)).encode() + b"\n" + d + b"\n")
    return os.path.getsize(path)


LAYOUTS = ["mini/id6l/widget/MainMenuGraphicSlot.pbw"]
def main(out, icons=True, redraw=False):
    os.makedirs(out, exist_ok=True); total = 0
    here = os.path.dirname(os.path.abspath(__file__))
    for key, name, normal, sport, cols in THEMES:
        B.rng = np.random.default_rng(7)                                    # the same drawing every build
        folder = os.path.join(out, key)
        kinds = ["global", "gokart", "bar_global", "bar_gokart"]
        drawn = os.path.join(here, "drawn", key + ".zip")
        if redraw or not os.path.isfile(drawn):
            pics = {"global": normal(), "gokart": sport(), "bar_global": bar(cols, False), "bar_gokart": bar(cols, True)}
            for k, img in pics.items(): save(img, folder, PATHS[k])
            more = EXTRA[key]() if key in EXTRA else {}
            for rel, img in more.items(): save(img, folder, rel)
            os.makedirs(os.path.dirname(drawn), exist_ok=True)
            with zipfile.ZipFile(drawn, "w", zipfile.ZIP_STORED) as z:
                for rel in [PATHS[k] for k in kinds] + sorted(more):
                    zi = zipfile.ZipInfo(rel, (2026, 12, 31, 0, 0, 0)); zi.external_attr = 0o644 << 16
                    z.writestr(zi, open(os.path.join(folder, rel), "rb").read())
            extra = sorted(more)
        else:
            with zipfile.ZipFile(drawn) as z:
                four = [PATHS[k] for k in kinds]; extra = sorted(n for n in z.namelist() if n not in four)
                if not set(four) <= set(z.namelist()) or any(not (n.startswith("mini/") and n.endswith(".png") and ".." not in n) for n in extra):
                    raise SystemExit("drawn %s: not the four pictures (and a theme's own extra ones)" % key)
                for rel in four + extra:
                    p = os.path.join(folder, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(z.read(rel))
        rels = [PATHS[k] for k in kinds] + extra
        for rel in TABLES:                                                  # the colour tables, as made (make_colours.py)
            t = os.path.join(here, "colours", key, os.path.basename(rel))
            if os.path.isfile(t):
                p = os.path.join(folder, rel); os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copyfile(t, p); rels.append(rel)
        # 1/1: a theme's own layout numbers (only the fixed numbers of the car's file are changed, see mini_theme.c layout_refit):
        # tools/theme/layout/<theme>/MainMenuGraphicSlot.pbw - where the main menu's round preview (the album cover) stands
        for rel in LAYOUTS:
            t = os.path.join(here, "layout", key, os.path.basename(rel))
            if os.path.isfile(t):
                p = os.path.join(folder, rel); os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copyfile(t, p); rels.append(rel)
        base = list(rels)
        derived = os.path.join(here, "derived", key + ".zip")
        if icons and os.path.isfile(derived):
            with zipfile.ZipFile(derived) as z:
                for n in sorted(z.namelist()):
                    d = z.read(n)
                    if not (n.startswith("mini/") and n.endswith(".png") and ".." not in n and "//" not in n and n not in rels): raise SystemExit("derived %s: %s" % (key, n))
                    if d[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">BBBBB", d[24:29])[0] != 8 or d[28] != 0: raise SystemExit("derived %s: not an 8-bit PNG: %s" % (key, n))
                    p = os.path.join(folder, n); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(d); rels.append(n)
        open(os.path.join(folder, "files.txt"), "w", encoding="utf-8").write("\n".join(rels) + "\n")
        size = _mth(os.path.join(out, key + ".mth"), folder, base)             # the theme's two files
        ipath = os.path.join(out, key + ".icons.mth")
        if len(rels) > len(base): size += _mth(ipath, folder, rels[len(base):])
        elif os.path.exists(ipath): os.remove(ipath)
        open(os.path.join(folder, "name.txt"), "w", encoding="utf-8").write(name + "\n")
        total += size
        print("%-9s %s  %d files  %.2f MB" % (key, name, len(rels), size / 1e6))
    open(os.path.join(out, "themes.txt"), "w", encoding="utf-8").write("".join("%s\t%s\n" % (k, n) for k, n, *_ in THEMES))
    print("all themes: %.2f MB" % (total / 1e6))

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(a[0] if a else "out/themes", icons="--no-icons" not in sys.argv, redraw="--redraw" in sys.argv)
