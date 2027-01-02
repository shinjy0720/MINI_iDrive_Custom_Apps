"""The factory icons with their shape exactly as it is and only the theme's colours put on (no retracing, no additions).
   Drafts only.   python3 gen_icon_colour.py <out dir> <factory icons zip>
   Every pixel keeps its factory alpha and its factory brightness; only the hue comes from the theme."""
import sys, os, io, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import gen_icon_all as G                      # the same list of icons that are left alone
OUT, ICONS = sys.argv[1], sys.argv[2]
BLUE, LIME, PINK, YEL = (70, 150, 255), (190, 226, 60), (244, 96, 150), (250, 206, 70)

def vertical(stops):
    def f(h, w, box):
        x0, y0, x1, y1 = box
        t = np.clip((np.arange(h)[:, None].repeat(w, 1) - y0) / max(1, y1 - y0), 0, 1) * (len(stops) - 1)   # over the symbol's own height
        i = np.clip(np.floor(t).astype(int), 0, len(stops) - 2); fr = (t - i)[..., None]; c = np.array(stops, np.float32)
        return c[i] * (1 - fr) + c[i + 1] * fr
    return f

def fan(h, w, box):
    x0, y0, x1, y1 = box; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.degrees(np.arctan2((y1 + 1) - yy, xx - (x0 - 1)))
    col = np.zeros((h, w, 3), np.float32)
    for (a0, a1), c in zip(((-30, 24), (24, 45), (45, 66), (66, 220)), (LIME, YEL, PINK, BLUE)): col[(ang >= a0) & (ang < a1)] = c
    return col

THEMES = [("gp", "GP — 흰색에서 아래로 빨강", vertical([(255, 255, 255), (255, 255, 255), (240, 60, 72)])),
          ("fan", "테일러드 — 네 색 부채꼴", fan),
          ("spring", "봄 — 흰색에서 분홍", vertical([(255, 255, 255), (255, 200, 220), (240, 128, 172)])),
          ("summer", "여름 — 햇빛색에서 바다색", vertical([(255, 248, 206), (110, 230, 240), (36, 150, 226)])),
          ("autumn", "가을 — 노랑에서 붉은 갈색", vertical([(255, 226, 120), (246, 150, 54), (204, 84, 42)])),
          ("winter", "겨울 — 흰색에서 얼음색", vertical([(255, 255, 255), (196, 224, 255), (120, 178, 246)]))]

def paint(a, fn):
    h, w = a.shape[:2]; vis = a[..., 3] > 40
    ys, xs = np.where(vis); box = (xs.min(), ys.min(), xs.max(), ys.max())
    lum = (a[..., :3].max(-1, keepdims=True) / 255.0)
    out = a.copy(); out[..., :3] = fn(h, w, box) * lum
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    z = zipfile.ZipFile(ICONS); todo = []; kept = 0
    for n in z.namelist():
        if not n.endswith(".png"): continue
        im = Image.open(io.BytesIO(z.read(n))).convert("RGBA"); a = np.array(im).astype(np.float32); vis = a[..., 3] > 40
        own = vis.sum() > 0 and ((a[vis][:, :3].max(1) - a[vis][:, :3].min(1)) > 60).mean() > 0.15
        if own or vis.sum() == 0 or any(s.lower() in n.lower() for s in G.SKIP) or max(im.size) > 110: kept += 1; continue
        todo.append((n, im, a))
    for key, title, fn in THEMES:
        for n, im, a in todo:
            p = os.path.join(OUT, key, n.split("assetDB/")[1]); os.makedirs(os.path.dirname(p), exist_ok=True); paint(a, fn).save(p)
    lab = ImageFont.truetype("/tmp/wvcur/fonts/Pretendard-Bold.otf", 30)
    cols, cell = 24, 78
    show = todo[::max(1, len(todo) // 96)][:96]; rows = (len(show) + cols - 1) // cols; blk = 46 + rows * cell + 18
    sheet = Image.new("RGB", (40 + cols * cell, 20 + blk * (len(THEMES) + 1)), (12, 12, 14)); d = ImageDraw.Draw(sheet)
    def block(y, title, fn):
        d.text((20, y), title, font=lab, fill=(235, 235, 235))
        for i, (n, im, a) in enumerate(show):
            ic = im if fn is None else paint(a, fn)
            bg = Image.new("RGBA", (cell - 4, cell - 4), (26, 26, 30, 255)); bg.alpha_composite(ic, ((cell - 4 - ic.size[0]) // 2, (cell - 4 - ic.size[1]) // 2))
            sheet.paste(bg.convert("RGB"), (20 + (i % cols) * cell, y + 46 + (i // cols) * cell))
    block(20, "순정", None)
    for i, (key, title, fn) in enumerate(THEMES): block(20 + blk * (i + 1), title, fn)
    sheet.save(os.path.join(OUT, "theme_icon_colour.png"))
    print("coloured per theme:", len(todo), "left as they are:", kept)
