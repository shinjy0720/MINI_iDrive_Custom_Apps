#!/usr/bin/env python3
"""The on-car full-screen app's picture pack: static screen backgrounds, tintable masks (bar segments, ring segments), small
state pictures, the car layers and font atlases -> fs_pack.bin + fs_assets.h (sprite numbers for the C scenes).

    FS_THEMES=<theme folders of tools/theme/make_themes.py> python3 pack.py <out dir> [native/src]      fonts: /tmp/ci/wv/fonts (as tools/gauge/gp2.py)
"""
import sys, os, re, struct, zlib, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import gp, cars
from gp import *
S = gp.S
OUT = sys.argv[1]; SRC = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', '..', 'native', 'src')
os.makedirs(OUT, exist_ok=True)
sprites, names, fonts = [], [], []
K_RGB, K_RGBA, K_MASK, K_SHADE = 0, 1, 2, 3


class Lay(gp.Scr):  # the same drawing helpers on a see-through layer
    def __init__(s, mode="RGBA"):
        s.im = Image.new(mode, (W * S, H * S), 0); s.d = ImageDraw.Draw(s.im)


def bloom(im):
    r, g, b = im.split(); mx = ImageChops.lighter(ImageChops.lighter(r, g), b); mn = ImageChops.darker(ImageChops.darker(r, g), b)
    sat = ImageChops.subtract(mx, mn).point(lambda v: 255 if v > 90 else 0)
    gl = Image.composite(im, Image.new("RGB", im.size, (0, 0, 0)), sat).filter(ImageFilter.GaussianBlur(7 * S)).point(lambda v: int(v * 0.55))
    return ImageChops.screen(im, gl)


def add(name, kind, ox, oy, arr):
    h, w = arr.shape[:2]; names.append(name); sprites.append((kind, w, h, ox, oy, arr.tobytes())); return len(sprites) - 1


def add_bg(name, s):
    im = bloom(s.im).resize((W, H), Image.LANCZOS); a = np.asarray(im)[..., ::-1]
    return add(name, K_RGB, 0, 0, np.dstack([a, np.full((H, W), 255, np.uint8)]).astype(np.uint8))


def crop(a, alpha, pad=0):
    ys, xs = np.nonzero(alpha > 2)
    if not len(ys): return 0, 0, a[:1, :1]
    y0, y1, x0, x1 = max(0, ys.min() - pad), ys.max() + 1 + pad, max(0, xs.min() - pad), xs.max() + 1 + pad
    return int(x0), int(y0), a[y0:y1, x0:x1]


def add_rgba(name, lay, rel=None):
    """a coloured picture with its own glow; rel = (x, y): stored relative to that point (drawn anywhere)"""
    im = lay.im; gl = im.filter(ImageFilter.GaussianBlur(6 * S)); gl.putalpha(gl.split()[3].point(lambda v: int(v * 0.5)))
    im = Image.alpha_composite(gl, im).resize((W, H), Image.LANCZOS); a = np.asarray(im)
    x, y, c = crop(a, a[..., 3]); c = c[..., [2, 1, 0, 3]]
    if rel: x, y = x - rel[0], y - rel[1]
    return add(name, K_RGBA, x, y, np.ascontiguousarray(c))


def add_mask(name, lay, glow=True, rel=None):
    core = lay.im if lay.im.mode == "L" else lay.im.split()[3]
    m = np.asarray(core.resize((W, H), Image.LANCZOS)).astype(np.float32)
    if glow:
        halo = np.asarray(core.filter(ImageFilter.GaussianBlur(5 * S)).resize((W, H), Image.LANCZOS)).astype(np.float32) * 0.6
        m = np.maximum(m, halo)
    x, y, c = crop(m.astype(np.uint8), m)
    if rel: x, y = x - rel[0], y - rel[1]
    return add(name, K_MASK, x, y, np.ascontiguousarray(c))


def seg_pair(name, w, h, n):
    """one bar segment (drawn n times by the scene), lit with glow and unlit"""
    g = w / n; k = min(h * 0.35, g * 0.3)
    for suf, glow in (("_ON", True), ("_OFF", False)):
        l = Lay("L"); l.poly([(100 + k, 100), (100 + g - 2, 100), (100 + g - 2 - k, 100 + h), (100, 100 + h)], fill=255)
        add_mask(name + suf, l, glow, rel=(100, 100))


def ring(name, segs):
    """segs: list of 4-point polygons (absolute); two masks each"""
    first = len(sprites)
    for i, p in enumerate(segs):
        for suf, glow in (("N", True), ("F", False)):
            l = Lay("L"); l.poly(p, fill=255); add_mask("%s_%d%s" % (name, i, suf), l, glow)
    return first


def _clip(poly, px, py, mx, my, g):
    """Keep the part of a convex polygon where (p - (px,py)) . (mx,my) >= g."""
    out = []; n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        dp = (p[0] - px) * mx + (p[1] - py) * my - g; dq = (q[0] - px) * mx + (q[1] - py) * my - g
        if dp >= 0: out.append(p)
        if (dp < 0) != (dq < 0):
            t = dp / (dp - dq); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def edge(a, b, cx, cy, n, inset=6, depth=10, ca=True, cb=True):
    """n slanted segments along one side of an octagon, set inside it. ca / cb: that end is a corner of the octagon — the
    segments run right into the corner and the last one is cut along the corner's bisector (a mitre), 3 px back from it, so
    two sides meet with the same gap as two neighbours and never overlap; no empty corner (the user, 12/30). An end that
    only meets the next piece in a straight line keeps the plain gap."""
    (ax, ay), (bx, by) = a, b; L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; nx, ny = -uy, ux
    if (cx - ax) * nx + (cy - ay) * ny < 0: nx, ny = -nx, -ny
    S5, C5 = 0.92388, 0.38268                          # sin / cos 67.5 deg: half of the octagon's 135-degree corner
    out = []
    for i in range(n):
        s0 = L * i / n + 3; s1 = L * (i + 1) / n - 3
        q = [(ax + ux * s0 + nx * inset, ay + uy * s0 + ny * inset), (ax + ux * s1 + nx * inset, ay + uy * s1 + ny * inset),
             (ax + ux * (s1 - 4) + nx * (inset + depth), ay + uy * (s1 - 4) + ny * (inset + depth)),
             (ax + ux * (s0 - 4) + nx * (inset + depth), ay + uy * (s0 - 4) + ny * (inset + depth))]
        if ca: q = _clip(q, ax, ay, ux * S5 - nx * C5, uy * S5 - ny * C5, 3)
        if cb: q = _clip(q, bx, by, -ux * S5 - nx * C5, -uy * S5 - ny * C5, 3)
        if len(q) >= 3: out.append(q)
    return out


# ------------------------------------------------------------------ 0 실시간
s = gp.Scr(0); cx, cy = 708, 238; O = s.octo(cx, cy, 330, 404, 74); s.poly(O, fill=(13, 14, 17), outline=LINE, width=S)
s.d.line(s.P(cx - 92, cy + 6, cx + 92, cy + 6), fill=(48, 51, 58), width=S)
s.text(cx - 70, cy + 30, "기어", ko(13), DIM, "mm"); s.text(cx + 62, cy + 30, "속도", ko(13), DIM, "mm"); s.text(cx + 62, cy + 100, "km/h", ko(12), DIM, "mm")
for i in range(8): s.cell([150, 344, 885, 1079][(i % 2) + (0 if i < 4 else 2)], [44, 240][(i // 2) % 2], 186, 186, 16)
s.text(150, 452, "OPTION  게이지 구성 · 단위 · 경고 기준", ko(13), DIM); add_bg("BG_BOOST", s)
ne = [8, 5, 8, 5, 8, 5, 8, 5]; segs = []
for e in [5, 6, 7, 0, 1, 2, 3, 4]: segs += edge(O[e], O[(e + 1) % 8], cx, cy, ne[e], 6, 12)
ring("RING_BOOST", segs); seg_pair("SEG_BOOST", 158, 16, 10)
# ------------------------------------------------------------------ 1 변속
s = gp.Scr(1); s.cell(150, 74, 1116, 104, 18); s.text(1250, 92, "×1000 rpm", ko(11), DIM, "rs")
s.cell(150, 200, 430, 232, 18); s.text(168, 216, "속도", ko(16), SUB); s.cell(836, 200, 430, 232, 18); s.text(854, 216, "RPM", num(17), SUB)
s.text(854, 378, "변속 알림", ko(14), DIM, "lm"); add_bg("BG_SHIFT", s)
g = 1116 / 15; ring("LIGHTS", [[(150 + i * g + 10, 34), (150 + (i + 1) * g - 4, 34), (150 + (i + 1) * g - 12, 56), (150 + i * g + 2, 56)] for i in range(15)])
seg_pair("SEG_TACH", 1080, 44, 42); seg_pair("SEG_SPEED", 394, 16, 16)
l = Lay("L"); l.poly([(93, 100), (107, 100), (100, 112)], fill=255); add_mask("TACH_MARK", l, False, rel=(100, 112))
for nm, fill, gl in (("GEAR_BOX", (40, 9, 14), 6), ("GEAR_BOX_OVER", (90, 12, 22), 14)):
    l = Lay(); l.poly(l.octo(708, 316, 210, 232, 48), fill=fill + (255,), outline=RED + (255,), width=2 * S)
    l.text(708, 316 - 86, "기어", ko(14), SUB, "mm"); add_rgba(nm, l)
for nm, on in (("BTN60", False), ("BTN60_ON", True)):
    l = Lay(); l.cell(100, 100, 60, 34, 10, fill=((52, 10, 16) if on else (27, 29, 33)) + (255,), outline=(RED if on else LINE) + (255,), wd=2 if on else 1, tab=False, hl=False); add_rgba(nm, l, rel=(100, 100))
# ------------------------------------------------------------------ 2 런치
s = gp.Scr(2); s.button(150, 40, 150, 44, "0 – 100 km/h", on=True); s.button(310, 40, 150, 44, "100 – 200 km/h"); s.button(1116, 40, 150, 44, "기록 초기화")
cx, cy = 708, 250; O2 = s.octo(cx, cy, 470, 292, 60); s.poly(O2, fill=(13, 14, 17), outline=LINE, width=S); s.text(cx + 196, cy + 34, "초", ko(30, True), SUB, "mm")
s.cell(150, 104, 290, 292, 18); s.text(168, 120, "지금 속도", ko(16), SUB); s.d.rectangle(s.P(168, 286, 422, 378), outline=(44, 47, 54), width=S)
for k in (0.25, .5, .75): s.d.line(s.P(168, 286 + 92 * k, 422, 286 + 92 * k), fill=(30, 32, 38), width=S)
s.cell(976, 104, 290, 292, 18); s.text(994, 120, "기록", ko(16), SUB); s.text(994, 150, "최고", ko(14), (255, 200, 60))
for i in range(3): s.d.line(s.P(994, 206 + i * 56, 1248, 206 + i * 56), fill=(44, 47, 54), width=S); s.text(994, 220 + i * 56, "기록 %d" % (i + 1), ko(15), SUB)
s.text(150, 452, "0", num(14), DIM); s.text(708, 452, "평평하고 안전한 곳에서만 사용하세요", ko(12), DIM, "ma"); add_bg("BG_LAUNCH", s)
ring("RING_LAUNCH", edge(O2[0], O2[1], cx, cy, 14, 7, 12) + edge(O2[4], O2[5], cx, cy, 14, 7, 12)); seg_pair("SEG_LAUNCH", 1116, 24, 40)
l = Lay(); l.button(100, 100, 150, 44, "100 – 200 km/h", on=True); add_rgba("BTN_MODE2_ON", l, rel=(100, 100))
l = Lay(); l.button(100, 100, 150, 44, "0 – 100 km/h", on=False); add_rgba("BTN_MODE1_OFF", l, rel=(100, 100))
# ------------------------------------------------------------------ 3 고장 코드
s = gp.Scr(3); s.cell(150, 44, 236, 386, 18); s.text(168, 60, "엔진 고장 코드", ko(17), SUB)
for i, (a, c) in enumerate([("현재", RED), ("대기", AMB), ("저장됨", SUB)]):
    y = 236 + i * 40; s.d.line(s.P(168, y - 8, 368, y - 8), fill=(44, 47, 54), width=S); s.d.ellipse(s.P(168, y + 4, 180, y + 16), fill=c); s.text(190, y, a, ko(15), SUB)
for i in range(4): s.cell(398, 44 + i * 80, 868, 70, 14, tab=False)
s.button(398, 378, 210, 52, "엔진 코드 읽기", on=True); s.button(618, 378, 150, 52, "다음 쪽"); s.button(1086, 378, 180, 52, "코드 지우기"); add_bg("BG_CODES", s)
l = Lay(); l.cell(100, 100, 868, 70, 14, fill=(46, 10, 15, 255), outline=RED + (255,), wd=2, hl=False); add_rgba("ROW_HOT", l, rel=(100, 100))
l = Lay(); l.poly([(110, 97), (162, 97), (156, 104), (104, 104)], fill=RED + (255,)); add_rgba("ROW_TAB", l, rel=(100, 100))
for nm, t, c in (("CHIP_NOW", "현재", RED), ("CHIP_PEND", "대기", AMB), ("CHIP_STORED", "저장됨", SUB)):
    l = Lay(); bw = l.tw(t, ko(14, True)) + 28; l.poly([(300 - bw, 100), (300, 100), (300, 124), (294, 130), (300 - bw, 130)], fill=(30, 32, 37, 255), outline=c + (255,), width=2 * S)
    l.text(300 - bw / 2, 115, t, ko(14, True), c, "mm"); add_rgba(nm, l, rel=(300, 100))        # stored relative to its right-top
# ------------------------------------------------------------------ 4 타이어
s = gp.Scr(4); cx, cy = 600, 236; O4 = s.octo(cx, cy, 330, 404, 74); s.poly(O4, fill=(13, 14, 17), outline=LINE, width=S)
TY = [(150, 44, "앞 왼쪽"), (790, 44, "앞 오른쪽"), (150, 250, "뒤 왼쪽"), (790, 250, "뒤 오른쪽")]
for x, y, nm in TY:
    s.cell(x, y, 262, 180, 18); s.text(x + 16, y + 16, nm, ko(17), SUB); s.d.rectangle(s.P(x + 16 + 230 * .35, y + 162, x + 16 + 230 * .65, y + 165), fill=(40, 120, 78))
s.cell(1072, 44, 194, 386, 18); s.text(1088, 62, "상태", ko(17), SUB)
for i, a in enumerate(["가장 낮음", "앞뒤 차이", "좌우 차이", "평균 온도"]):
    y = 170 + i * 56; s.d.line(s.P(1088, y - 8, 1250, y - 8), fill=(44, 47, 54), width=S); s.text(1088, y, a, ko(14), SUB)
s.text(150, 452, "OPTION  타이어 설정 — 단위 · 차 그림", ko(13), DIM); add_bg("BG_TYRES", s)   # the reference line is drawn live: it follows the unit
# ------------------------------------------------------------------ 5 정비 (read only)
s = gp.Scr(5); s.cell(150, 44, 300, 386, 18); s.text(168, 60, "다음 정비", ko(17), SUB)
s.d.line(s.P(168, 292, 432, 292), fill=(44, 47, 54), width=S); s.text(168, 306, "주행 거리", ko(14), DIM); s.text(168, 346, "읽은 시각", ko(14), DIM)
s.text(168, 396, "정비 후 리셋은 서비스센터에서", ko(12), DIM)
for i in range(6): s.cell(462, 44 + i * 58, 804, 50, 12, tab=False)
s.button(462, 396, 180, 40, "다시 읽기", on=True); s.text(660, 416, "계기판·엔진·DSC에서 읽은 값입니다 (읽기 전용)", ko(13), DIM, "lm"); add_bg("BG_SERVICE", s)
l = Lay(); l.cell(100, 100, 804, 50, 12, fill=(42, 28, 8, 255), outline=AMB + (255,), wd=2, tab=False, hl=False); add_rgba("SVC_SOON", l, rel=(100, 100))
seg_pair("SEG_SVC", 200, 14, 10)
# ------------------------------------------------------------------ the start screen: six tiles
s = gp.Scr(-1); s.poly([(40, 26), (58, 26), (46, 58), (28, 58)], fill=RED); s.poly([(64, 26), (74, 26), (62, 58), (52, 58)], fill=(120, 10, 24))
s.text(92, 42, "MINI APPS", num(30), INK, "lm"); s.text(1240, 42, "돌려서 고르고 눌러서 엽니다", ko(14), DIM, "rm")
# 12/31 (the owner: the theme at the right, two tiles high): six tiles 3 x 2, narrower, and one tall theme tile
for i in range(6): s.cell(40 + (i % 3) * 304, 88 + (i // 3) * 184, 292, 164, 20, fill=(22, 24, 28), tab=False)
s.cell(952, 88, 288, 348, 20, fill=(22, 24, 28), tab=False)
s.text(972, 174, "일반", ko(12), DIM, "ld"); s.text(972, 291, "스포츠", ko(12), DIM, "ld")
s.d.rectangle(s.P(971, 177, 1221, 272), outline=(44, 47, 54), width=S); s.d.rectangle(s.P(971, 294, 1221, 389), outline=(44, 47, 54), width=S)
add_bg("BG_HOME", s)
l = Lay(); l.cell(100, 100, 292, 164, 20, fill=(52, 10, 16, 255), outline=RED + (255,), wd=2, hl=False); l.text(100 + 292 - 18, 100 + 164 - 22, "열기 ▶", ko(13, True), RED, "rm"); add_rgba("TILE_ON", l, rel=(100, 100))
l = Lay(); l.cell(100, 100, 288, 348, 20, fill=(52, 10, 16, 255), outline=RED + (255,), wd=2, hl=False); l.text(100 + 288 - 18, 100 + 22, "열기 ▶", ko(13, True), RED, "rm")
l.d.rectangle(l.P(119, 189, 369, 284), outline=(120, 30, 40, 255), width=S); l.d.rectangle(l.P(119, 306, 369, 401), outline=(120, 30, 40, 255), width=S)
l.text(120, 186, "일반", ko(12), SUB + (255,), "ld"); l.text(120, 303, "스포츠", ko(12), SUB + (255,), "ld"); add_rgba("TILE_THEME_ON", l, rel=(100, 100))
# ------------------------------------------------------------------ 6 테마 (12/31): the iDrive screen themes mini-theme-qnx applies
THEME_DIR = os.environ.get("FS_THEMES") or (sys.argv[3] if len(sys.argv) > 3 else "")
if not os.path.isfile(os.path.join(THEME_DIR, "themes.txt")):
    raise SystemExit("pack.py: the theme folders are needed for the theme screen's small pictures: python3 tools/theme/make_themes.py <dir>, then FS_THEMES=<dir>")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "theme"))
import make_themes as MT
THEMES = [("", "순정")] + [tuple(x.split("\t")) for x in open(os.path.join(THEME_DIR, "themes.txt"), encoding="utf-8").read().split("\n") if x]
assert [k for k, _ in THEMES] == ["", "gp", "tailored", "spring", "summer", "autumn", "winter", "coral"], THEMES   # the order fs_scenes.c and mini_apps.cpp name them in


def thumb(key, which, w, h):
    """a theme's main screen, small: its background with its middle frame. The factory theme has no picture of ours to show (the car's own pictures are not copied
    into this package): a plain dark card."""
    if key:
        pics = {rel: Image.open(os.path.join(THEME_DIR, key, rel)) for rel in MT.FR.LENS_FILES.values()}       # with its middle frame on it
        return MT.FR.shown(key, which == "gokart", Image.open(os.path.join(THEME_DIR, key, MT.PATHS[which])), pics).resize((w, h), Image.LANCZOS)
    im = Image.new("RGB", (w, h), (30, 32, 37) if which == "global" else (16, 17, 20)); d = ImageDraw.Draw(im)
    for i in range(-h, w, 9): d.line((i, h, i + h, 0), fill=(36, 38, 44) if which == "global" else (21, 22, 26), width=1)
    f = ImageFont.truetype(gp.F + "Pretendard-Bold.otf", max(11, h // 5)); d.text((w / 2, h / 2), "차의 원래 그림", font=f, fill=(150, 155, 164), anchor="mm")
    return im


def add_bg_with(name, s, pastes):
    """a background with small pictures set into it after the glow (the glow would wash them out)"""
    im = bloom(s.im).resize((W, H), Image.LANCZOS)
    for pic, x, y in pastes: im.paste(pic, (x, y))
    a = np.asarray(im)[..., ::-1]
    return add(name, K_RGB, 0, 0, np.dstack([a, np.full((H, W), 255, np.uint8)]).astype(np.uint8))


s = gp.Scr(6); s.text(150, 30, "iDrive 화면 테마", ko(22), INK, "lm"); s.text(150, 60, "차의 iDrive 화면 바탕 · 상태 줄 · 아이콘 · 색을 바꿉니다. 다시 시동하면 보입니다.", ko(14), DIM, "lm")
# 12/31 (the owner: only the installed themes show on the car): the cards are drawn by the program, one for each theme
# whose file is there, side by side from the left; the background has none
s.cell(150, 300, 1116, 100, 14)
s.button(150, 414, 200, 44, "이 테마 적용", on=True); s.button(362, 414, 200, 44, "순정으로 되돌리기"); s.button(574, 414, 200, 44, "iDrive 다시 시작")
s.text(794, 428, "순정 그림은 처음 한 번 따로 보관합니다", ko(13), DIM, "lm"); s.text(794, 446, "문제가 생기면 스스로 순정으로 돌아갑니다 · 다시 시작은 P 에서만", ko(13), DIM, "lm")
add_bg_with("BG_THEME", s, [])
l = Lay(); l.cell(100, 100, 130, 196, 14, tab=False, hl=False); add_rgba("CARD", l, rel=(100, 100))
for i, (key, nm) in enumerate(THEMES):          # a card's two small pictures: TCARD_N_<theme>, TCARD_S_<theme>
    for which, suf in (("global", "N"), ("gokart", "S")):
        a = np.asarray(thumb(key, which, 114, 43))[..., ::-1]
        add("TCARD_%s_%d" % (suf, i), K_RGB, 0, 0, np.ascontiguousarray(np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]).astype(np.uint8)))
l = Lay(); l.cell(100, 100, 130, 196, 14, fill=(0, 0, 0, 0), outline=RED + (255,), wd=2, tab=True, hl=False); add_rgba("CARD_ON", l, rel=(100, 100))
for i, (key, nm) in enumerate(THEMES):          # the start screen's theme tile shows the applied theme's two backgrounds
    for which, suf in (("global", "N"), ("gokart", "S")):
        a = np.asarray(thumb(key, which, 248, 93))[..., ::-1]
        add("THUMB_%s_%d" % (suf, i), K_RGB, 0, 0, np.ascontiguousarray(np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]).astype(np.uint8)))


def icon(k):
    l = Lay("L"); d = l.d; P = l.P; X, Y = 200, 200; w = 4 * S
    if k == 0: d.arc(P(X - 30, Y - 22, X + 30, Y + 38), 153, 387, fill=255, width=w); d.line(P(X, Y + 8, X + 17, Y - 12), fill=255, width=w); d.ellipse(P(X - 5, Y + 3, X + 5, Y + 13), fill=255)
    if k == 1:
        for i in range(5): h = 10 + i * 9; d.rectangle(P(X - 32 + i * 14, Y + 30 - h, X - 23 + i * 14, Y + 30), fill=255)
    if k == 2: d.ellipse(P(X - 26, Y - 20, X + 26, Y + 32), outline=255, width=w); d.line(P(X, Y + 6, X, Y - 10), fill=255, width=w); d.line(P(X, Y + 6, X + 11, Y + 12), fill=255, width=w); d.line(P(X - 7, Y - 28, X + 7, Y - 28), fill=255, width=w); d.line(P(X, Y - 28, X, Y - 20), fill=255, width=w)
    if k == 3: d.polygon(P(X, Y - 26, X + 31, Y + 28, X - 31, Y + 28), outline=255, width=w); d.line(P(X, Y - 6, X, Y + 10), fill=255, width=w); d.ellipse(P(X - 3, Y + 16, X + 3, Y + 22), fill=255)
    if k == 4:
        d.rounded_rectangle(P(X - 15, Y - 32, X + 15, Y + 32), radius=9 * S, outline=255, width=w)
        for q in range(-20, 21, 10): d.line(P(X - 9, Y + q, X + 9, Y + q), fill=255, width=2 * S)
    if k == 6:      # a painter's palette
        d.ellipse(P(X - 30, Y - 24, X + 30, Y + 26), outline=255, width=w)
        for px, py in ((-14, -8), (2, -12), (15, -2)): d.ellipse(P(X + px - 5, Y + py - 5, X + px + 5, Y + py + 5), fill=255)
        d.ellipse(P(X - 2, Y + 4, X + 14, Y + 18), outline=255, width=w)
    if k == 5: d.arc(P(X - 27, Y - 27, X - 1, Y - 1), 18, 252, fill=255, width=w); d.line(P(X - 6, Y - 6, X + 26, Y + 26), fill=255, width=w); d.ellipse(P(X + 22, Y + 22, X + 30, Y + 30), fill=255)
    add_mask("ICON_%d" % k, l, False, rel=(200, 200))


for k in range(7): icon(k)
# where the controller's cursor stands among the side tabs (a white frame over the tab) and on the home label
l = Lay(); l.cell(100, 100, 112, 48, 12, fill=(0, 0, 0, 0), outline=INK + (255,), wd=2, tab=False, hl=False); add_rgba("TAB_FOCUS", l, rel=(100, 100))
l = Lay(); l.cell(100, 100, 112, 40, 10, fill=(0, 0, 0, 0), outline=INK + (255,), wd=2, tab=False, hl=False); add_rgba("HOME_FOCUS", l, rel=(100, 100))
mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
T_, R_, B_, L_ = mid(O4[0], O4[1]), mid(O4[2], O4[3]), mid(O4[4], O4[5]), mid(O4[6], O4[7]); tyre_counts = []
for nm, path in (("RING_FL", [L_, O4[7], O4[0], T_]), ("RING_FR", [T_, O4[1], O4[2], R_]), ("RING_RL", [B_, O4[5], O4[6], L_]), ("RING_RR", [R_, O4[3], O4[4], B_])):
    sg = []
    for j, (a, b) in enumerate(zip(path, path[1:])): sg += edge(a, b, cx, cy, max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 22)), 6, 10, ca=j > 0, cb=j < len(path) - 2)   # the path's own ends are mid-side: straight joins
    ring(nm, sg); tyre_counts.append(len(sg))
seg_pair("SEG_TYRE", 230, 16, 12)
for x, y, nm in TY[:1]:
    l = Lay(); l.cell(100, 100, 262, 180, 18, fill=(46, 10, 15, 255), outline=RED + (255,), wd=2, hl=False); add_rgba("TYRE_LOW", l, rel=(100, 100))
l = Lay(); l.d.rounded_rectangle(l.P(100 - 12, 100 - 27, 100 + 12, 100 + 27), radius=7 * S, fill=(10, 11, 13, 255))
for q in range(-18, 20, 9): l.d.line(l.P(92, 100 + q, 108, 100 + q), fill=(58, 62, 70, 255), width=S)
add_rgba("WHEEL", l, rel=(100, 100))
l = Lay("L"); l.d.rounded_rectangle(l.P(100 - 12, 100 - 27, 100 + 12, 100 + 27), radius=7 * S, outline=255, width=3 * S); add_mask("WHEEL_RIM", l, True, rel=(100, 100))
# the car layers (1x: 300 px for the 3-door's length); drawn at (x - pad, y - pad)
KC = 300 / 1400.0; PADC = 150; carmeta = {}
for m in cars.bands:
    hi, lo, R0 = (200, 200, 200), (100, 100, 100), (90, 90, 90)
    A = np.asarray(cars.paint(m, hi, roof=R0)).astype(np.float32); B = np.asarray(cars.paint(m, lo, roof=R0)).astype(np.float32); alpha = A[..., 3]
    bs = (A[..., 0] - B[..., 0]) / 100.0
    ss = (np.asarray(cars.paint(m, lo, roof=R0, stripe=(220, 220, 220))).astype(np.float32)[..., 0] - np.asarray(cars.paint(m, lo, roof=R0, stripe=(120, 120, 120))).astype(np.float32)[..., 0]) / 100.0
    fixed = B[..., :3] - 100 * bs[..., None]; fcov = np.clip(1 - np.clip(bs * 4, 0, 1), 0, 1) * alpha / 255.0     # only the body takes colour; the cabin is fixed
    under, top = cars.lit(m, lo, roof=R0, under=(255, 255, 255), glow_only=True)
    Wc, Hc = A.shape[1], A.shape[0]

    def fit(im):
        c = Image.new(im.mode, (Wc + 2 * PADC, Hc + 2 * PADC), 0); c.paste(im, (PADC, PADC)); c = cars.upright(c)
        return c.resize((round(c.width * KC), round(c.height * KC)), Image.LANCZOS)
    for nm, sh in (("BODY", bs), ("STRIPE", ss)):
        ga = fit(Image.fromarray(np.dstack([np.clip(sh / 1.2 * 255, 0, 255), np.clip(sh * 4, 0, 1) * alpha]).astype(np.uint8), "LA"))
        add("CAR_%s_%s" % (m.upper(), nm), K_SHADE, 0, 0, np.ascontiguousarray(np.asarray(ga)))
    fx = np.asarray(fit(Image.fromarray(np.dstack([np.clip(fixed, 0, 255), fcov * 255]).astype(np.uint8), "RGBA")))
    add("CAR_%s_FIXED" % m.upper(), K_RGBA, 0, 0, np.ascontiguousarray(fx[..., [2, 1, 0, 3]]))
    tp = cars.upright(top); tp = np.asarray(tp.resize((round(tp.width * KC), round(tp.height * KC)), Image.LANCZOS))
    add("CAR_%s_TOP" % m.upper(), K_RGBA, 0, 0, np.ascontiguousarray(tp[..., [2, 1, 0, 3]]))
    un = cars.upright(under); un = np.asarray(un.resize((round(un.width * KC), round(un.height * KC)), Image.LANCZOS))
    add("CAR_%s_UNDER" % m.upper(), K_MASK, 0, 0, np.ascontiguousarray(un[..., 3]))
    carmeta[m] = (round(PADC * KC), round(Wc * KC), round(Hc * KC), round(Hc * (cars.BODY[m][1] - cars.BODY[m][0]) * KC))   # pad, length, width with mirrors, body width
# ------------------------------------------------------------------ fonts
def charset():
    t = "".join(chr(c) for c in range(32, 127)) + "°×−–·★●…—"
    for f in ("common/ko_names.h", "common/ko_text.h", "common/dme_descriptions_ko.h", "fullscreen/fs_scenes.c", "plugins/boost_deck.cpp"):   # boost_deck.cpp: the setting values the realtime settings screen writes
        p = os.path.join(SRC, f)
        if not os.path.exists(p):       # 0.9.51 went out without Korean letters: the second argument was another folder and this was passed over in silence
            raise SystemExit("pack.py: %s is not there - the second argument must be native/src (or leave it out)" % p)
        t += open(p, encoding="utf-8").read()
    t += "".join(p["ko"] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "all_paints.json"), encoding="utf-8")))   # the settings screen writes the colour's name
    return sorted(set(c for c in t if ord(c) >= 32))


def font(name, path, px, chars):
    f = ImageFont.truetype(path, px); asc, desc = f.getmetrics(); lh = asc + desc; gl = []; x = 0; cells = []
    for ch in chars:
        adv = f.getlength(ch); w = int(math.ceil(adv)) + 4
        im = Image.new("L", (w, lh), 0); ImageDraw.Draw(im).text((2, 0), ch, font=f, fill=255); cells.append(np.asarray(im)); gl.append((ord(ch), x, w, int(round(adv * 16)))); x += w
    sid = add("FONT_%s_%d" % (name, px), K_MASK, 0, 0, np.ascontiguousarray(np.hstack(cells))); fonts.append((name, px, lh, asc, sid, gl))


F = "/tmp/ci/wv/fonts/"; CS = charset()
for px in (150, 84, 46, 24): font("NUM", F + "chakra-petch-latin-700-normal.woff", px, [c for c in CS if ord(c) < 256 or c in "×−–"])
for px in (30, 18): font("KO", F + "Pretendard-Bold.otf", px, CS)
# ------------------------------------------------------------------ write
blob = b""; table = b""
for kind, w, h, ox, oy, raw in sprites:
    z = zlib.compress(raw, 9); table += struct.pack("<HHHhhHIII", kind, w, h, ox, oy, 0, len(blob), len(z), len(raw)); blob += z
ftab = b""; gblob = b""
for name, px, lh, asc, sid, gl in fonts:
    ftab += struct.pack("<HHHHIII", px, lh, asc, 0 if name == "NUM" else 1, sid, len(gl), len(gblob)); gblob += b"".join(struct.pack("<IHHhH", cp, x, w, adv, 0) for cp, x, w, adv in gl)
head = struct.pack("<4sIIII", b"MFSP", 1, len(sprites), len(fonts), len(gblob))
open(os.path.join(OUT, "fs_pack.bin"), "wb").write(head + table + ftab + gblob + blob)
with open(os.path.join(SRC, "fullscreen", "fs_assets.h"), "w", encoding="utf-8") as f:
    f.write("/* made by tools/fullscreen/pack.py: the pictures' numbers in fs_pack.bin */\n#ifndef FS_ASSETS_H\n#define FS_ASSETS_H\nenum {\n")
    for i, n in enumerate(names):
        if not re.search(r"_\d+[NF]$", n) or n.endswith("_0N"): f.write("  S_%s = %d,\n" % (re.sub(r"_0N$", "", n), i))
    f.write("  S_COUNT = %d\n};\n" % len(names))
    f.write("enum { N_RING_BOOST = 52, N_RING_LAUNCH = 28, N_RING_FL = %d, N_RING_FR = %d, N_RING_RL = %d, N_RING_RR = %d };\n" % tuple(tyre_counts))
    f.write("/* a car's pictures follow its BODY: +1 stripe, +2 fixed parts and cabin, +3 lamps, +4 light under the car */\nstatic const struct { const char *id; int pad, len, wid, bw, body; } kCars[] = {\n")
    for m, (p, ln, wd, bw) in carmeta.items(): f.write('  {"%s", %d, %d, %d, %d, S_CAR_%s_BODY},\n' % (m, p, ln, wd, bw, m.upper()))
    f.write("};\n#endif\n")
with open(os.path.join(SRC, "fullscreen", "fs_paints.h"), "w", encoding="utf-8") as f:
    paints = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "all_paints.json"), encoding="utf-8"))
    f.write("/* made by tools/fullscreen/pack.py from all_paints.json: the body colours of the tyre screen's car, in the option list's order */\n#ifndef FS_PAINTS_H\n#define FS_PAINTS_H\n")
    f.write("enum { FS_PAINT_COUNT = %d };\nstatic const unsigned kFsPaints[FS_PAINT_COUNT] = {\n" % len(paints))
    for k in range(0, len(paints), 8): f.write("  " + " ".join("0x%02X%02X%02Xu," % tuple(p["rgb"]) for p in paints[k:k + 8]) + "\n")
    f.write("};\n#ifdef FS_PAINT_NAMES   /* the picture program alone: the settings screen writes the name of a colour */\nstatic const char *const kFsPaintName[FS_PAINT_COUNT] = {\n")
    for p in paints: f.write('  "%s",\n' % (p["ko"] + (" (%s)" % p["code"] if p.get("code") else "")))
    f.write("};\n#endif\n#endif\n")
print(len(sprites), "pictures,", len(fonts), "fonts,", os.path.getsize(os.path.join(OUT, "fs_pack.bin")), "bytes")
