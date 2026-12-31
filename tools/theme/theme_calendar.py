"""The communication card's calendar pad, per theme (owner 1/1 02:17: "make the calendar pretty for each theme").
The car builds the pad from 66x66 pieces of mini/id6l/widgetasset/calendarPadBg: the two upper corners (each with a pin, in the
mode's colour and in white), the upper middle, the middle, the two lower corners - for normal (2nd_lci_) and sport
(2nd_lci_gokart_). The middle pieces are repeated to the pad's size, so only the corners, the header band and the pins can
carry a shape; the sides and the lower edge are the plain middle. Drawn here: all 16, nothing from the car's pictures."""
import math, colorsys
from PIL import Image, ImageDraw
import theme_frames as FR
FOLDER = "mini/id6l/widgetasset/calendarPadBg/"
K = 6; P = 66; W = 3 * P
DISC = {"gp": (215, 0.10, 0.34), "tailored": (222, 0.50, 0.36), "spring": (335, 0.55, 0.40), "summer": (178, 0.75, 0.44), "autumn": (26, 0.70, 0.44), "winter": (210, 0.55, 0.42), "coral": (8, 0.50, 0.42)}
CORNER = {"gp": ("cut", 13), "winter": ("cut", 18), "tailored": ("round", 9), "spring": ("round", 22), "summer": ("round", 18), "autumn": ("round", 14), "coral": ("round", 18)}
TOP, BAND = 12, 46                                    # the factory pad: top edge at y 12, the header band down to y 46
def hsv(h, s, v): return tuple(int(255 * c) for c in colorsys.hsv_to_rgb((h % 360) / 360, s, v))
def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
def accent(key, sport):
    c = FR.SHOWN[key][1 if sport else 0][3]
    if sport and key in ("winter", "spring"): c = {"winter": (86, 160, 255), "spring": (255, 84, 150)}[key]
    return c
def outline(key):
    kind, r = CORNER[key]; x0, y0, x1, y1 = 0, TOP, W, W
    if kind == "cut": return [(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)]
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += [(cx + r * math.cos(math.radians(a0 + i * 6)), cy + r * math.sin(math.radians(a0 + i * 6))) for i in range(16)]
    return pts
def pin(d, key, cx, col):
    s = lambda pts: [(x * K, y * K) for x, y in pts]; c = col + (255,)
    if key == "gp": d.polygon(s([(cx - 2, 0), (cx + 6, 0), (cx + 2, 24), (cx - 6, 24)]), fill=c)
    elif key == "winter": d.polygon(s([(cx, 0), (cx + 5, 12), (cx, 24), (cx - 5, 12)]), fill=c)
    elif key == "summer": d.polygon(s([(cx, 0)] + [(cx + 5.2 * math.cos(math.radians(a)), 17.5 + 5.6 * math.sin(math.radians(a))) for a in range(-50, 231, 10)]), fill=c)
    elif key == "spring": d.polygon(s([(cx + 5.4 * math.sin(t) * (0.55 + 0.45 * math.sin(t / 2)), 12 - 12 * math.cos(t)) for t in [2 * math.pi * i / 40 for i in range(40)]]), fill=c)
    elif key == "autumn":
        d.polygon(s([(cx + 5.2 * math.sin(t) * abs(math.sin(t)) ** 0.25 + 1.2 * math.sin(t / 2) ** 2, 12 - 12 * math.cos(t)) for t in [2 * math.pi * i / 40 for i in range(40)]]), fill=c)
        d.line(s([(cx + 0.6, 4), (cx + 0.6, 21)]), fill=mix(col, (0, 0, 0), 0.30) + (255,), width=int(0.9 * K))
    elif key == "coral":
        d.rounded_rectangle((int((cx - 2.5) * K), 5 * K, int((cx + 2.5) * K), 24 * K), radius=int(2.5 * K), fill=c); d.ellipse(((cx - 5) * K, 0, (cx + 5) * K, 10 * K), fill=c)
    else:
        d.rounded_rectangle(((cx - 4) * K, 0, (cx + 4) * K, 24 * K), radius=4 * K, fill=c)
        if key == "tailored":
            for y in (5, 10, 15, 20): d.line(s([(cx - 2.2, y - 1), (cx + 2.2, y + 1)]), fill=mix(col, (0, 0, 0), 0.40) + (255,), width=int(0.9 * K))
def pad(key, sport, pins):
    """the whole 3x3 pad at 198x198: sliced into the six pieces below"""
    h, s_, v_ = DISC[key]; ac = accent(key, sport)
    body = hsv(h, s_ * 0.9, v_ * (0.50 if sport else 0.72)); head = mix(ac, hsv(h, s_, v_ * 0.5), 0.50 if not sport else 0.40)
    im = Image.new("RGBA", (W * K, W * K), (0, 0, 0, 0))
    m = Image.new("L", (W * K, W * K), 0); ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in outline(key)], fill=255)
    lay = Image.new("RGBA", im.size, body + (150,)); dl = ImageDraw.Draw(lay, "RGBA")
    dl.rectangle((0, 0, W * K, BAND * K), fill=head + (215,))
    dl.rectangle((0, TOP * K, W * K, (TOP + 1.4) * K), fill=mix(ac, (255, 255, 255), 0.45) + (235,))               # a bright top edge
    if key == "tailored":                                                                                          # a stitched seam under the header: period 11 px, so it tiles
        for x in range(-1, W, 11): dl.line(((x + 3) * K, (BAND - 4) * K, (x + 9) * K, (BAND - 4) * K), fill=mix(ac, (255, 255, 255), 0.25) + (235,), width=int(1.3 * K))
    else: dl.rectangle((0, (BAND - 1.6) * K, W * K, BAND * K), fill=ac + (235,))                                   # the header's lower line, the theme's colour
    # a small mark of the theme in the lower right corner (the car writes the day over the pad: kept faint, out of the middle)
    cx, cy = (W - 24) * K, (W - 22) * K; f = mix(ac, (255, 255, 255), 0.2) + (70,)
    if key == "gp": dl.polygon([(cx - 14 * K, cy + 12 * K), (cx + 10 * K, cy + 12 * K), (cx + 14 * K, cy + 5 * K), (cx - 10 * K, cy + 5 * K)], fill=ac + (170,))
    if key == "spring":
        for i in range(5):
            a = math.radians(i * 72 - 90); dl.ellipse((cx + 8 * K * math.cos(a) - 6 * K, cy + 8 * K * math.sin(a) - 6 * K, cx + 8 * K * math.cos(a) + 6 * K, cy + 8 * K * math.sin(a) + 6 * K), fill=f)
    if key in ("summer", "coral"):
        for dx, dy, r in ((0, 4, 8), (-15, 10, 4.5), (9, -10, 3.5)): dl.ellipse((cx + (dx - r) * K, cy + (dy - r) * K, cx + (dx + r) * K, cy + (dy + r) * K), outline=f[:3] + (110,), width=int(1.4 * K))
    if key == "autumn":
        dl.polygon([(cx + 15 * K * math.cos(t) * 0.8 - 7 * K * math.sin(t) * abs(math.sin(t)) ** 0.3 * 0.6, cy + 15 * K * math.cos(t) * 0.6 + 7 * K * math.sin(t) * abs(math.sin(t)) ** 0.3 * 0.8) for t in [2 * math.pi * i / 40 for i in range(40)]], fill=f[:3] + (85,))
    if key == "winter":
        for a in range(0, 180, 60): dl.line((cx - 12 * K * math.cos(math.radians(a)), cy - 12 * K * math.sin(math.radians(a)), cx + 12 * K * math.cos(math.radians(a)), cy + 12 * K * math.sin(math.radians(a))), fill=f[:3] + (120,), width=int(1.5 * K))
    if key == "tailored":
        for x in range(W - 44, W - 8, 11): dl.line((x * K, (W - 12) * K, (x + 6) * K, (W - 12) * K), fill=f[:3] + (130,), width=int(1.3 * K))
    im.paste(lay, (0, 0), m)
    for cx_ in (58, W - 58): pin(ImageDraw.Draw(im, "RGBA"), key, cx_, pins)
    return im.resize((W, W), Image.LANCZOS)
def pieces(key):
    """{head-unit path: picture}: the 16 pieces of a theme"""
    out = {}
    for sport, pre, colname in ((False, "2nd_lci_", "yellow"), (True, "2nd_lci_gokart_", "red")):
        for cn, col in ((colname, accent(key, sport)), ("white", (255, 255, 255))):
            p = pad(key, sport, col); n = FOLDER + pre + "widget_kommunikation_center_calender_"
            out[n + "lt_" + cn + ".png"] = p.crop((0, 0, P, P)); out[n + "rt_" + cn + ".png"] = p.crop((W - P, 0, W, P))
            out[n + "mt.png"] = p.crop((P, 0, 2 * P, P)); out[n + "m.png"] = p.crop((P, P, 2 * P, 2 * P))
            out[n + "lb.png"] = p.crop((0, W - P, P, W)); out[n + "rb.png"] = p.crop((W - P, W - P, W, W))
    return out
