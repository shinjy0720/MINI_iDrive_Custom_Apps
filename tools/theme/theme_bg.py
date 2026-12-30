"""Background drafts for the MINI iDrive theme (1440x540, the factory picture's size). Drafts only: nothing here is put on a car.
   python3 gen_bg.py <out dir>"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1440, 540
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def band(c0, c1, c2, angle=-0.42, centre=0.52, width=0.36):
    """the factory picture's build: dark corners, one soft diagonal band of light"""
    t = (xx / W + (yy / H - 0.5) * angle)
    g = np.exp(-((t - centre) / width) ** 2)
    edge = np.clip((xx / W) * 0.9 + (yy / H) * 0.25, 0, 1)
    base = np.array(c0, np.float32) * (1 - edge[..., None]) + np.array(c2, np.float32) * edge[..., None]
    return base * (1 - g[..., None]) + np.array(c1, np.float32) * g[..., None]

def grain(img, amount=2.0):
    return img + rng.normal(0, amount, (H, W, 1)).astype(np.float32)

def to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")

def soft_dots(n, rmin, rmax, colour, alpha, blur, region=None):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = rng.uniform(0, W); y = rng.uniform(0, H)
        if region and not region(x, y): continue
        r = rng.uniform(rmin, rmax); a = int(alpha * rng.uniform(0.35, 1.0))
        d.ellipse((x - r, y - r, x + r, y + r), fill=tuple(colour) + (a,))
    return layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer

def over(img, layer):
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")

def gp():
    a = band((14, 15, 18), (58, 60, 66), (20, 21, 25), centre=0.56, width=0.30)
    # a fine woven texture, very low contrast
    weave = (((xx // 6 + yy // 6) % 2) * 2 - 1) * 1.6 + np.sin((xx + yy) * 0.9) * 0.6
    a = a + weave[..., None]
    img = to_img(grain(a, 1.6))
    # red light coming up from the lower left, and one thin red line along the band
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(glow)
    d.ellipse((-520, 250, 520, 900), fill=(200, 16, 30, 120))
    img = over(img, glow.filter(ImageFilter.GaussianBlur(120)))
    line = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(line)
    d.line((0, 505, W, 392), fill=(226, 24, 40, 230), width=3)
    d.line((0, 517, W, 404), fill=(226, 24, 40, 70), width=1)
    return over(img, line.filter(ImageFilter.GaussianBlur(0.6)))

def tailored():
    # an own design in the spirit of a tailored special edition: ink-dark cloth with a fine pinstripe and one warm accent
    a = band((10, 18, 22), (34, 58, 60), (12, 20, 30), centre=0.50, width=0.34)
    pin = (np.abs(((xx - yy * 0.35) % 46) - 23) < 0.7).astype(np.float32) * 7.0
    a = a + pin[..., None]
    img = to_img(grain(a, 1.4))
    acc = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(acc)
    d.rectangle((0, H - 10, W, H - 7), fill=(214, 168, 76, 235))      # one line of warm brass along the bottom
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((900, -420, 1700, 200), fill=(120, 170, 150, 70))
    img = over(img, glow.filter(ImageFilter.GaussianBlur(140)))
    return over(img, acc)

def spring():
    a = band((58, 44, 66), (196, 142, 160), (70, 96, 84), centre=0.50, width=0.38)
    img = to_img(grain(a, 1.5))
    img = over(img, soft_dots(46, 18, 70, (255, 214, 226), 46, 22))
    img = over(img, soft_dots(60, 3, 8, (255, 236, 242), 150, 1.2, lambda x, y: x > 620 or y < 200))
    return img

def summer():
    a = band((4, 38, 78), (28, 150, 168), (6, 60, 110), centre=0.52, width=0.36)
    wave = (np.sin(xx * 0.012 + np.sin(yy * 0.021) * 2.2) + np.sin(xx * 0.027 - yy * 0.035)) * 5.0
    a = a + wave[..., None] * np.array([0.5, 1.0, 1.0], np.float32)
    img = to_img(grain(a, 1.4))
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sun)
    d.ellipse((980, -380, 1640, 180), fill=(255, 236, 170, 95))
    img = over(img, sun.filter(ImageFilter.GaussianBlur(130)))
    return over(img, soft_dots(40, 2, 6, (230, 255, 255), 120, 1.0, lambda x, y: y > 300))

def autumn():
    a = band((44, 20, 12), (186, 104, 44), (70, 34, 20), centre=0.50, width=0.36)
    img = to_img(grain(a, 1.6))
    img = over(img, soft_dots(34, 24, 80, (255, 176, 80), 44, 26))
    leaves = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(leaves)
    for _ in range(26):
        x = rng.uniform(0, W); y = rng.uniform(0, H)
        if 420 < x < 1020 and 140 < y < 400: continue           # the middle stays calm: the menu text is there
        s = rng.uniform(8, 20); ang = rng.uniform(0, math.pi)
        pts = [(x + math.cos(ang) * s, y + math.sin(ang) * s), (x + math.cos(ang + 1.57) * s * 0.42, y + math.sin(ang + 1.57) * s * 0.42),
               (x - math.cos(ang) * s, y - math.sin(ang) * s), (x - math.cos(ang + 1.57) * s * 0.42, y - math.sin(ang + 1.57) * s * 0.42)]
        c = [(236, 150, 50), (214, 96, 36), (246, 196, 90)][int(rng.integers(0, 3))]
        d.polygon(pts, fill=c + (int(rng.uniform(70, 150)),))
    return over(img, leaves.filter(ImageFilter.GaussianBlur(1.6)))

def winter():
    a = band((16, 28, 48), (130, 160, 190), (30, 46, 74), centre=0.52, width=0.36)
    img = to_img(grain(a, 1.3))
    img = over(img, soft_dots(30, 16, 60, (236, 246, 255), 40, 20))
    img = over(img, soft_dots(170, 1.5, 4.5, (255, 255, 255), 190, 0.9))
    frost = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(frost)
    d.ellipse((-300, 360, 1740, 900), fill=(240, 248, 255, 70))
    return over(img, frost.filter(ImageFilter.GaussianBlur(90)))

THEMES = [("gp", "GP", gp), ("tailored", "테일러드 (폴 스미스 에디션 분위기의 자체 디자인)", tailored), ("spring", "봄", spring),
          ("summer", "여름", summer), ("autumn", "가을", autumn), ("winter", "겨울", winter)]
