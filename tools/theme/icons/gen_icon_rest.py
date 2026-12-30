"""The icons that were left as they are, now with the theme's colour on them too - shape untouched.
   Drafts only.   python3 gen_icon_rest.py <out dir> <factory icons zip>
   - white / grey symbols of the check-control and warning groups: one pale tint of the theme (never a red, orange or yellow
     run: on these symbols those colours read as a fault's severity)
   - the other white / grey ones that were left (letters, the ones with the wireless-audio rune, large ones): the theme's full colours
   - symbols with colour of their own (red, yellow, green, blue markers and marks): not touched - their colour is their meaning"""
import sys, os, io, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import gen_icon_all as G
import gen_icon_colour as C
OUT, ICONS = sys.argv[1], sys.argv[2]
WARN = ("CCM_rueko", "/MyV_VehicleStatus/", "ccm", "warn", "achtung", "Parkingadvice", "stolenvehicle")
PALE = {"gp": (255, 255, 255), "fan": (232, 240, 255), "spring": (255, 232, 240), "summer": (220, 248, 252), "autumn": (250, 240, 226), "winter": (226, 238, 255)}

def pale(tint):
    def f(h, w, box): return np.ones((h, w, 3), np.float32) * np.array(tint, np.float32)
    return f

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    z = zipfile.ZipFile(ICONS); warn, other, own = [], [], 0
    for n in z.namelist():
        if not n.endswith(".png") or "08_Content" in n: continue
        im = Image.open(io.BytesIO(z.read(n))).convert("RGBA"); a = np.array(im).astype(np.float32); vis = a[..., 3] > 40
        if vis.sum() == 0: continue
        skipped = any(s.lower() in n.lower() for s in G.SKIP) or max(im.size) > 110
        if not skipped: continue                                  # those are in the main set already
        if ((a[vis][:, :3].max(1) - a[vis][:, :3].min(1)) > 60).mean() > 0.15: own += 1; continue
        (warn if any(s.lower() in n.lower() for s in WARN) else other).append((n, im, a))
    for key, title, fn in C.THEMES:
        for group, f in ((warn, pale(PALE[key])), (other, fn)):
            for n, im, a in group:
                p = os.path.join(OUT, key, n.split("assetDB/")[1]); os.makedirs(os.path.dirname(p), exist_ok=True); C.paint(a, f).save(p)
    lab = ImageFont.truetype("/tmp/wvcur/fonts/Pretendard-Bold.otf", 30)
    cols, cell = 24, 78
    show_w = [t for t in warn if max(t[1].size) <= 74][::max(1, len(warn) // 60)][:60]; show_o = [t for t in other if max(t[1].size) <= 74][:12]
    show = show_w + show_o; rows = (len(show) + cols - 1) // cols; blk = 46 + rows * cell + 18
    sheet = Image.new("RGB", (40 + cols * cell, 20 + blk * (len(C.THEMES) + 1)), (12, 12, 14)); d = ImageDraw.Draw(sheet)
    def block(y, title, key, fn):
        d.text((20, y), title, font=lab, fill=(235, 235, 235))
        for i, (n, im, a) in enumerate(show):
            ic = im if key is None else C.paint(a, pale(PALE[key]) if i < len(show_w) else fn)
            bg = Image.new("RGBA", (cell - 4, cell - 4), (26, 26, 30, 255)); bg.alpha_composite(ic, ((cell - 4 - ic.size[0]) // 2, (cell - 4 - ic.size[1]) // 2))
            sheet.paste(bg.convert("RGB"), (20 + (i % cols) * cell, y + 46 + (i // cols) * cell))
    block(20, "순정", None, None)
    for i, (key, title, fn) in enumerate(C.THEMES): block(20 + blk * (i + 1), title.split(" — ")[0], key, fn)
    sheet.save(os.path.join(OUT, "theme_icon_rest.png"))
    print("check/warning symbols tinted:", len(warn), "other left ones coloured:", len(other), "own colour, untouched:", own)
