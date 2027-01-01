"""Theme colour tables (12/31): the car's two colour registries with only colour values changed - the same names, the same
   size, every other byte the same (mini-theme-qnx refuses anything else: table_fits in native/src/tools/mini_theme.c).
       python3 tools/theme/colours/make_colours.py <the car's mini/id6l/widget folder> [out = this folder]
           -> <out>/<theme>/CID_colorregistry.pbc   cursor, panels, controller, menu bar ... (122 names; GLOBAL = normal, GOKART = sport)
              <out>/<theme>/colorregistry.pbc       text colours (195 names, each normal and sport)
   The made tables are kept in this folder (the factory tables are not in the repo, so a build cannot make them); they are for
   HMI NBTEvo_ID5_2403, the test car the factory tables were read from (installer: 'theme files' fetch).
   A colour is 4 bytes A, B, G, R. Normal colours: the teal family goes to the theme's hue, the yellow accent to the theme's
   accent. Sport colours: the red family goes to the theme's sport hue. Then each theme's own choices by name (cursor, panels,
   menu bar, titles). Warnings, drive-type colours, efficiency, parking, on-board computer, route and status colours stay."""
import sys, os, re, colorsys, json

THEMES = {   # lh/ls: lounge hue and saturation factor; acc: lounge accent; sh/ss: sport hue and saturation factor
    "gp":       dict(name="GP",          lh=215, ls=0.22, ll=1.00, acc=(232, 18, 40),   sh=356, ss=1.00),
    "tailored": dict(name="테일러드",     lh=222, ls=0.50, ll=1.00, acc=(236, 128, 84),  sh=14,  ss=0.78),
    "spring":   dict(name="핑크",        lh=338, ls=0.85, ll=1.00, acc=(200, 240, 140), sh=318, ss=0.90),
    "summer":   dict(name="아쿠아",      lh=172, ls=1.00, ll=1.00, acc=(255, 154, 60),  sh=202, ss=1.00),
    "autumn":   dict(name="오렌지",      lh=30,  ls=0.95, ll=1.00, acc=(255, 233, 168), sh=14,  ss=1.00),
    "winter":   dict(name="아이스 블루",  lh=204, ls=0.55, ll=1.05, acc=(191, 233, 255), sh=212, ss=0.55),
    "coral":    dict(name="코랄",        lh=8,   ls=0.80, ll=1.00, acc=(255, 168, 148), sh=4,   ss=0.80),   # owner 12/31 19:48
}
# GP, second take (owner 12/31 13:44: too plain, too close to the factory sport world). The two modes mirror each other:
# normal = racing grey with a silver cursor and red titles; sport = an all-red world (deep red panels, red cursor), silver titles.
RED, SILVER, DARK = (232, 18, 40), (226, 231, 238), (14, 14, 14)
_FOC = r"^(\(Round\)Speller Focused\?_Active|Active Focused\?_Active|SeeAll Focused_(Active|Inactive))$"
_ACC = r"^(Domain\d_Active|Highlighted_Active|EditText_Domain\d_Active)$"
# GP, fourth take (owner 12/31 14:00: the silver-and-graphite background with thin red lines). The background is grey now,
# so red can sit on it again: normal = silver cursor, red titles and trim; sport = red cursor, silver titles. Panels black.
WHITE, INK2, RED2 = (255, 255, 255), (176, 182, 191), (255, 42, 60)
_PANELS = lambda m, k: {
    m + "PANEL_POPUP": (22 * k // 10, 23 * k // 10, 27 * k // 10), m + "PANEL_POPUPFB_DARK": (18 * k // 10, 19 * k // 10, 22 * k // 10),
    m + "PANEL_POPUPFB_LIGHT": (52, 55, 62), m + "PANEL_POPUPBORDER": RED, m + "PANEL_FUNCTIONBAR_DARK": (16 * k // 10, 17 * k // 10, 20 * k // 10),
    m + "PANEL_FUNCTIONBAR_LIGHT": (26, 28, 32), m + "PANEL_SPLITSCREEN_DARK": (16 * k // 10, 17 * k // 10, 20 * k // 10),
    m + "PANEL_SPLITSCREEN_LIGHT": (44, 47, 54), m + "ARROW_BACKPLATE": (34, 36, 42), m + "MAIN_DOTS": (124, 128, 136),
    m + "CALENDAR_BACKGROUND": (34, 36, 42), m + "CONTROLLER_OUTLINE": (120, 126, 136)}
THEMES["gp"]["cid"] = dict(_PANELS("GLOBAL_", 10), **_PANELS("GOKART_", 5))
THEMES["gp"]["cid"].update({
    "GLOBAL_MAIN_CURSOR": SILVER, "GLOBAL_PANEL_PREVIEW": SILVER, "GLOBAL_CURSOR_SECOND": RED, "GLOBAL_CONTROLLER_BLUE": RED,
    "GLOBAL_BACKGROUND_HIGHLIGHT": (214, 220, 228), "GLOBAL_CALENDAR_UNFOCUSEDDARK": (196, 24, 34), "GLOBAL_SARAHRING_COMPLETE": SILVER,
    "GLOBAL_SPLITSCREEN_LIGHT": SILVER,
    "GOKART_MAIN_CURSOR": RED, "GOKART_PANEL_PREVIEW": RED, "GOKART_CONTROLLER_BLUE": RED, "GOKART_CONTROLLER_OUTLINE": SILVER,
    "GOKART_BACKGROUND_HIGHLIGHT": (200, 206, 214), "GOKART_CALENDAR_UNFOCUSEDDARK": RED, "GOKART_SARAHRING_COMPLETE": RED})
THEMES["gp"]["txt"] = [(_ACC, (RED2, SILVER))]
THEMES["gp"]["txtmap"] = ({(0x83, 0xB8, 0xC2): INK2, (0x94, 0xAD, 0xB2): INK2, (0xAD, 0xE5, 0xF5): (232, 236, 242)},
                          {(0x72, 0x85, 0x93): INK2, (0x77, 0x85, 0x8A): INK2, (0xBE, 0xD9, 0xEC): (232, 236, 242)})
# the other themes, fitted to their own backgrounds (12/31 14:02): what the first sheets showed as hard to read
THEMES["tailored"]["txt"] = [(_ACC, ((236, 128, 84), (226, 190, 140)))]
THEMES["tailored"]["cid"] = {"GLOBAL_MAIN_CURSOR": (226, 190, 140), "GLOBAL_PANEL_PREVIEW": (226, 190, 140), "GLOBAL_CONTROLLER_BLUE": (70, 170, 160),
    "GLOBAL_CURSOR_SECOND": (214, 104, 70), "GLOBAL_PANEL_POPUPBORDER": (196, 160, 112), "GOKART_PANEL_POPUPBORDER": (150, 70, 52), "GOKART_CONTROLLER_OUTLINE": (196, 160, 112)}
THEMES["tailored"]["txtmap"] = ({(0x83, 0xB8, 0xC2): (168, 178, 200), (0x94, 0xAD, 0xB2): (168, 178, 200)}, {})
THEMES["tailored"]["cid"] = {"GLOBAL_MAIN_CURSOR": (226, 190, 140), "GLOBAL_PANEL_PREVIEW": (226, 190, 140), "GLOBAL_CONTROLLER_BLUE": (70, 170, 160),
    "GLOBAL_CURSOR_SECOND": (214, 104, 70), "GLOBAL_PANEL_POPUPBORDER": (196, 160, 112), "GOKART_PANEL_POPUPBORDER": (150, 70, 52), "GOKART_CONTROLLER_OUTLINE": (196, 160, 112)}
THEMES["tailored"]["txtmap"] = ({(0x83, 0xB8, 0xC2): (168, 178, 200), (0x94, 0xAD, 0xB2): (168, 178, 200)}, {})
THEMES["spring"]["txtmap"] = ({(0x83, 0xB8, 0xC2): (240, 210, 222), (0x94, 0xAD, 0xB2): (240, 210, 222)}, {})   # faint text sank into the pink
THEMES["winter"]["acc"] = (255, 224, 140)                                                                # the title was as pale as plain text
# the menu bar at the left (owner 12/31 14:04): PANEL_FUNCTIONBAR_DARK / _LIGHT, the dark tone of each theme's own background.
# GP: graphite in normal, deep red in sport (the one large red surface of the theme).
_BAR = {"gp": ((26, 28, 32), (128, 12, 22)), "tailored": ((24, 30, 54), (14, 16, 28)), "spring": ((86, 34, 58), (58, 14, 52)),
        "summer": ((10, 62, 70), (8, 34, 64)), "autumn": ((74, 40, 18), (64, 22, 10)), "winter": ((40, 58, 86), (18, 30, 56)),
        "coral": ((92, 44, 48), (60, 22, 30))}
for _k, (_l, _s) in _BAR.items():
    _lt = lambda c: tuple(min(255, v + 10) for v in c)
    THEMES[_k].setdefault("cid", {}).update({"GLOBAL_PANEL_FUNCTIONBAR_DARK": _l, "GLOBAL_PANEL_FUNCTIONBAR_LIGHT": _lt(_l),
                                             "GOKART_PANEL_FUNCTIONBAR_DARK": _s, "GOKART_PANEL_FUNCTIONBAR_LIGHT": _lt(_s)})
# each theme's own choices (12/31 14:19, as for tailored): the cursor, the title in a colour that stands against it, the
# controller, the popup's border - taken from the theme's own background instead of only turning the factory hues.
def _own(k, cid, title):
    THEMES[k].setdefault("cid", {}).update(cid); THEMES[k]["txt"] = [(_ACC, title)] + [x for x in THEMES[k].get("txt", []) if x[0] != _ACC]
_own("spring", {"GLOBAL_MAIN_CURSOR": (255, 214, 226), "GLOBAL_PANEL_PREVIEW": (255, 214, 226), "GLOBAL_CONTROLLER_BLUE": (240, 128, 168),
                "GLOBAL_PANEL_POPUPBORDER": (232, 170, 176), "GOKART_PANEL_POPUPBORDER": (150, 50, 110), "GOKART_CONTROLLER_OUTLINE": (232, 170, 190)},
     ((200, 240, 140), (255, 196, 218)))
_own("summer", {"GLOBAL_PANEL_POPUPBORDER": (236, 206, 150), "GLOBAL_CURSOR_SECOND": (255, 154, 60), "GOKART_PANEL_POPUPBORDER": (20, 110, 170),
                "GOKART_CONTROLLER_OUTLINE": (236, 206, 150)}, ((255, 154, 60), (255, 176, 96)))
_own("autumn", {"GLOBAL_CONTROLLER_BLUE": (226, 92, 52), "GLOBAL_PANEL_POPUPBORDER": (224, 170, 90), "GOKART_PANEL_POPUPBORDER": (160, 60, 24),
                "GOKART_CONTROLLER_OUTLINE": (224, 170, 90)}, ((255, 233, 168), (255, 226, 170)))
_own("winter", {"GLOBAL_MAIN_CURSOR": (214, 236, 252), "GLOBAL_PANEL_PREVIEW": (214, 236, 252), "GLOBAL_CONTROLLER_BLUE": (150, 194, 236),
                "GLOBAL_PANEL_POPUPBORDER": (170, 200, 230), "GOKART_PANEL_POPUPBORDER": (60, 96, 160), "GOKART_CONTROLLER_OUTLINE": (190, 214, 240)},
     ((255, 224, 140), (255, 224, 140)))
_own("coral", {"GLOBAL_MAIN_CURSOR": (255, 170, 150), "GLOBAL_PANEL_PREVIEW": (255, 170, 150), "GLOBAL_CONTROLLER_BLUE": (240, 120, 104),
               "GLOBAL_PANEL_POPUPBORDER": (232, 150, 136), "GOKART_PANEL_POPUPBORDER": (150, 52, 52), "GOKART_CONTROLLER_OUTLINE": (240, 170, 156)},
     ((255, 168, 148), (255, 196, 180)))
THEMES["coral"]["txtmap"] = ({(0x83, 0xB8, 0xC2): (236, 206, 200), (0x94, 0xAD, 0xB2): (236, 206, 200)}, {})   # faint text, warm instead of teal
# sport mode's middle frame (owner 12/31 20:38: prettier for pink, aqua, ice blue): the factory red only turned to the theme's
# hue came out as a hard magenta / a flat mid blue. Lighter, clearer tones that sit on the owner's dark backgrounds.
for _k, _c in (("spring", (255, 132, 178)), ("summer", (84, 206, 255)), ("winter", (142, 196, 255))):
    THEMES[_k]["cid"].update({"GOKART_MAIN_CURSOR": _c, "GOKART_PANEL_PREVIEW": _c})
# 1/1 13:20 (owner, with his sport pictures): the middle frame's colour of each mode, so that sport stands apart from normal.
#   tailored, pink, aqua, coral: the frame as it was; its sport colour in the tone of his sport picture of that theme
#   orange: normal a pale gold, sport a strong orange;   ice blue: normal a white tone, sport a clear ice blue
#   GP: silver / red as before
# These tables were changed by name in the kept files (the factory tables are not at hand): only these entries differ.
FRAME = {"tailored": (None, (224, 104, 66)), "spring": (None, (244, 76, 160)), "summer": (None, (58, 172, 232)),
         "autumn": ((255, 204, 132), (255, 104, 22)), "winter": ((242, 248, 255), (104, 172, 255)), "coral": (None, (255, 64, 62))}
for _k, (_n, _s) in FRAME.items():
    if _n: THEMES[_k]["cid"].update({"GLOBAL_MAIN_CURSOR": _n, "GLOBAL_PANEL_PREVIEW": _n})
    THEMES[_k]["cid"].update({"GOKART_MAIN_CURSOR": _s, "GOKART_PANEL_PREVIEW": _s})
KEEP_CID =re.compile(r"PURE_|WARNING_|VEHICLE_|ECO_|CLIMATE|PDC_|PMA_|BOARDCOMPUTER_|QUIBLA")
KEEP_TEXT = re.compile(r"^(Alternative|Bypass|Current_|Green_|Highway_|Normal_|Short_|Recom_|Warn|Accept|Decline|PHEV|Status_|Functionbar)")

def hls(c): h, l, s = colorsys.rgb_to_hls(c[0] / 255, c[1] / 255, c[2] / 255); return h * 360, l, s
def rgb(h, l, s): return tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb((h % 360) / 360, max(0, min(1, l)), max(0, min(1, s))))
def lounge(c, t):
    h, l, s = hls(c)
    if s >= 0.6 and 35 <= h <= 62 and l > 0.3:                      # the yellow accent
        a = t["acc"]; ah, al, as_ = hls(a); return rgb(ah, al * (l / 0.5) if l < 0.5 else al, as_)
    if s >= 0.12 and 150 <= h <= 235: return rgb(t["lh"], l * t["ll"], s * t["ls"])
    return c
def sport(c, t):
    h, l, s = hls(c)
    if s >= 0.3 and (h >= 340 or h <= 25): return rgb(t["sh"], l, s * t["ss"])
    return c

def varint(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 0x7f) << s; s += 7
        if not c & 0x80: return v, i
def walk(b, lo, hi):
    """fields of b[lo:hi] as (field, wire, value offset, value end); None if it is not a message"""
    out = []; i = lo
    try:
        while i < hi:
            key, i = varint(b, i); f, w = key >> 3, key & 7
            if f == 0: return None
            if w == 0: _, j = varint(b, i); out.append((f, w, i, j)); i = j
            elif w == 2:
                n, i = varint(b, i)
                if i + n > hi: return None
                out.append((f, w, i, i + n)); i += n
            elif w == 5: out.append((f, w, i, i + 4)); i += 4
            elif w == 1: out.append((f, w, i, i + 8)); i += 8
            else: return None
        return out if i == hi else None
    except IndexError: return None
def is_text(v): return len(v) >= 3 and all(32 <= c < 127 for c in v)
def entry(b, lo, hi, name, cols):
    fs = walk(b, lo, hi)
    if fs is None: return
    for f, w, a, e in fs:
        if w == 5: cols.append(a)
        elif w == 2:
            if is_text(b[a:e]): name.append(b[a:e].decode("ascii"))
            elif e - a > 1: entry(b, a, e, name, cols)
def entries(b):
    out = []
    for f, w, a, e in walk(b, 0, len(b)):
        if w != 2: continue
        name, cols = [], []; entry(b, a, e, name, cols)
        out.append((name[0] if name else "?", cols))
    return out
def get(b, o): return (b[o + 3], b[o + 2], b[o + 1])
def put(b, o, c): b[o + 1], b[o + 2], b[o + 3] = c[2], c[1], c[0]

# 12/31 17:20 (owner, after the first car photos: a grey round disc shows behind every theme's middle frame - not one of our
# four frame pictures - "can it be made see-through?"). A try: the alpha of one candidate colour set to 0, both modes, a
# different candidate in each of two themes so that one install answers two questions. Not known: whether iDrive uses the
# table's alpha at all, and which name the disc takes its colour from.
CLEAR = {}   # 12/31 21:20 car: the see-through test of 0.9.22 (gp MAIN_LENS, tailored MAIN_SHADOW) changed nothing - the disc is a picture (theme_frames.ROUND)

def make(src, t):
    cid = bytearray(open(os.path.join(src, "CID_colorregistry.pbc"), "rb").read())
    txt = bytearray(open(os.path.join(src, "colorregistry.pbc"), "rb").read())
    n = 0
    for name, cols in entries(bytes(cid)):
        if KEEP_CID.search(name) or len(cols) != 1: continue
        f = lounge if "_GLOBAL_" in name else sport if "_GOKART_" in name else None
        if not f: continue
        c = get(cid, cols[0]); d = f(c, t)
        d = t.get("cid", {}).get(name.replace("CID_MINI_", ""), d)
        if d != c: put(cid, cols[0], d); n += 1
        if name.replace("CID_MINI_GLOBAL_", "").replace("CID_MINI_GOKART_", "") in t.get("clear", []): cid[cols[0]] = 0
    m = 0
    for name, cols in entries(bytes(txt)):
        over = next((v for k, v in t.get("txt", []) if re.search(k, name)), None)
        if len(cols) != 2 or (KEEP_TEXT.search(name) and not over): continue
        over = over or (None, None)
        for o, f, ov in zip(cols, (lounge, sport), over):
            c = get(txt, o); d = ov or f(c, t)
            if not ov and "txtmap" in t: d = t["txtmap"][0 if f is lounge else 1].get(c, d)
            if d != c: put(txt, o, d); m += 1
    return bytes(cid), bytes(txt), n, m

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
    f0 = open(os.path.join(src, "CID_colorregistry.pbc"), "rb").read(); f1 = open(os.path.join(src, "colorregistry.pbc"), "rb").read()
    e0, e1 = entries(f0), entries(f1); assert len(e0) == 122 and len(e1) == 195, (len(e0), len(e1))
    for k, t in THEMES.items():
        t = dict(t, clear=CLEAR.get(k, []))
        cid, txt, n, m = make(src, t)
        assert len(cid) == len(f0) and len(txt) == len(f1)
        assert [x[0] for x in entries(cid)] == [x[0] for x in e0] and [x[0] for x in entries(txt)] == [x[0] for x in e1]
        diff = lambda a, b: {i for i in range(len(a)) if a[i] != b[i]}
        ok0 = {o + j for _, cs in e0 for o in cs for j in (1, 2, 3)} | {cs[0] for nm, cs in e0 if nm.split("_", 3)[-1] in t["clear"]}; ok1 = {o + j for _, cs in e1 for o in cs for j in (1, 2, 3)}
        assert diff(cid, f0) <= ok0 and diff(txt, f1) <= ok1          # only colour bytes differ; alpha only where CLEAR names it
        assert sum(1 for i in diff(cid, f0) if cid[i] == 0 and f0[i] == 255 and any(i == cs[0] for _, cs in e0)) == 2 * len(t["clear"])
        os.makedirs(os.path.join(out, k), exist_ok=True)
        open(os.path.join(out, k, "CID_colorregistry.pbc"), "wb").write(cid); open(os.path.join(out, k, "colorregistry.pbc"), "wb").write(txt)
        print("%-9s 부품 색 %d개, 글자 색 %d개 바뀜" % (k, n, m))
