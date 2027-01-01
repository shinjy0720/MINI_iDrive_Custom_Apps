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
   Seven themes (owner 12/30, coral 12/31): GP, tailored, spring, summer, autumn, winter, coral.
   Each theme's first file also carries: its two colour tables (tools/theme/colours/<theme>/, see make_colours.py there),
   its middle frame, the see-through round pictures, the album cover's mask (theme_frames.py: FRAMES) and the layout file
   that places the album cover (layout() below). The backgrounds are the owner's own pictures (tools/theme/art/)."""
import sys, os, zipfile, struct, shutil
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import theme_frames as FR
import theme_calendar as CAL

BG = "mini/id6l/widgetasset/deliveries/Background/id6light_background/bitmaps/"
SB = "mini/id6l/widgetasset/deliveries/Statusbar/id6light_statusbar/bitmaps/"
# the factory file names of HMI NBTEvo_ID5_2403 (a test car, 12/30). On an iDrive whose files are named otherwise the tool
# finds no such file and changes nothing.
PATHS = {"global": BG + "1d8b4c501eec13a2tex_backgroundglobal_bitmap.png", "gokart": BG + "8c5802ca3764dfc3tex_backgroundgokart_bitmap.png",
         "bar_global": SB + "dc2ace3b5fbf64f2tex_statusbar_global_bitmap.png", "bar_gokart": SB + "bd3c42267c593113tex_statusbar_gokart_bitmap.png"}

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

# more drawn pictures of a theme, {head-unit path: picture}: its middle frame and its calendar pad
EXTRA = {k: (lambda k=k, f=f: {**f(), **CAL.pieces(k)}) for k, f in FR.FRAMES.items()}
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
def _fixed32(b, lo, hi, out):
    """offsets of the 4-byte numbers of a protobuf message, in order (the same walk as mini_theme.c fixed_offsets)"""
    i = lo
    while i < hi:
        key = shift = 0
        while True:
            c = b[i]; i += 1; key |= (c & 0x7f) << shift; shift += 7
            if not c & 0x80: break
        wire = key & 7
        if wire == 0:
            while b[i] & 0x80: i += 1
            i += 1
        elif wire == 1: i += 8
        elif wire == 5: out.append(i); i += 4
        elif wire == 2:
            n = shift = 0
            while True:
                c = b[i]; i += 1; n |= (c & 0x7f) << shift; shift += 7
                if not c & 0x80: break
            inner = []
            try:
                if n > 1 and not all(32 <= c < 127 for c in b[i:i + n]) and _fixed32(b, i, i + n, inner) == i + n: out.extend(inner)
            except (IndexError, ValueError): pass
            i += n
        else: raise ValueError("not a message")
    return i
def layout():
    """mini/id6l/widget/MainMenuGraphicSlot.pbw for every theme: the factory file's 13 numbers with the big graphic's size and
    place set (theme_frames.py COVER_BOX, COVER_CENTRE) and the small graphic moved by the same step. mini-theme writes it only
    as numbers into the car's own file (layout_refit), so the template here is just a carrier of the 13 numbers, in order:
    opacity 1 | big size w 0 h | big place x 0 z | small size w 0 h | small place x 0 z."""
    b = bytearray(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout", os.path.basename(LAYOUTS[0])), "rb").read())
    at = []; _fixed32(bytes(b), 0, len(b), at)
    if len(at) != 13: raise SystemExit("layout template: %d numbers, 13 expected" % len(at))
    box, (cx, cz) = FR.COVER_BOX, FR.COVER_CENTRE
    x, z = cx - box / 2, cz - box / 2                                       # the place is the box's lower left corner
    dx, dz = x + box / 2 - (2 + 180), z + box / 2 - (-1 + 180)              # the step from the factory box (360 at 2, -1)
    for k, v in zip(range(13), (1, box, 0, box, x, 0, z, 200, 0, 200, 152 + dx, 0, 59 + dz)): struct.pack_into("<f", b, at[k], v)
    return bytes(b)
def check_shown(here):
    """theme_frames.SHOWN (the frame's colours in the small pictures, the calendar, the simulator) is written by hand:
    it must say what the theme's colour table says, or the previews show a frame the car does not."""
    sys.path.insert(0, os.path.join(here, "colours")); import make_colours as MC
    for key in FR.SHOWN:
        table = {n.replace("CID_MINI_", ""): c for n, c in MC.entries(open(os.path.join(here, "colours", key, "CID_colorregistry.pbc"), "rb").read()) if len(c) == 1}
        data = open(os.path.join(here, "colours", key, "CID_colorregistry.pbc"), "rb").read()
        for mode, pre in enumerate(("GLOBAL_", "GOKART_")):
            got = MC.get(data, table[pre + "MAIN_CURSOR"][0])
            if tuple(got) != tuple(FR.SHOWN[key][mode][3]): raise SystemExit("theme_frames.SHOWN[%s] %s line %s, the colour table says %s" % (key, pre, FR.SHOWN[key][mode][3], got))
def main(out, icons=True, redraw=False):
    check_shown(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(out, exist_ok=True); total = 0
    here = os.path.dirname(os.path.abspath(__file__))
    for key, name, normal, sport, cols in THEMES:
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
        for rel in LAYOUTS:                                                 # where the album cover stands (see layout())
            p = os.path.join(folder, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(layout()); rels.append(rel)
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
