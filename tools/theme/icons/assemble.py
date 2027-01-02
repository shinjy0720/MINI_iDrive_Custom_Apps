"""Put the approved icon and preview drafts into theme folders, each picture saved to fit its factory file.
   python3 -I th_icons.py <out dir>
   in: the factory icons zip (their sizes and kinds), the drafts under /home/claude/theme, the factory previews.
   A factory file that is 8-bit grey + alpha gets an 8-bit grey + alpha picture when the draft has no colour, else 8-bit RGBA
   (the one change of kind there is: grey cannot hold a colour). 16-bit factory files are left alone."""
import sys, os, io, zipfile, struct, collections
import numpy as np
from PIL import Image
OUT = sys.argv[1]
T = "/home/claude/theme/"
ZIP = "/mnt/user-data/uploads/6f5b28d0-mini-theme-icons-20261230-173713.zip"
FACT = "/tmp/minitheme-kEfi/"
KEYS = [("gp", "gp"), ("tailored", "fan"), ("spring", "spring"), ("summer", "summer"), ("autumn", "autumn"), ("winter", "winter")]

def ihdr(d): return struct.unpack(">IIBBBBB", d[16:29])
def save(img, p, kind):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.convert(kind).save(p, "PNG", optimize=True)

z = zipfile.ZipFile(ZIP)
icons = [n for n in z.namelist() if n.endswith(".png")]
prev = []
for root, _, files in os.walk(FACT + "mini/id6l/assetDB/2D/08_Content_Previews"):
    prev += [os.path.join(root, f) for f in files if f.endswith(".png")]
for key, draft in KEYS:
    stat = collections.Counter(); rels = []; size = 0
    for n in icons:
        d = z.read(n); w, h, depth, ct, _, _, il = ihdr(d); rel = n.split("assetDB/")[1]
        src = next((p for p in (T + "icons_all/%s/%s" % (draft, rel), T + "icons_rest/%s/%s" % (draft, rel)) if os.path.exists(p)), None)
        if not src: stat["no draft (own colour)"] += 1; continue
        if depth != 8 or ct not in (4, 6) or il: stat["left: factory file is %d-bit kind %d" % (depth, ct)] += 1; continue
        new = Image.open(src).convert("RGBA"); old = Image.open(io.BytesIO(d)).convert("RGBA")
        if new.size != (w, h): raise SystemExit("size differs: " + rel)
        a, b = np.asarray(new).astype(int), np.asarray(old).astype(int)
        vis = (a[..., 3] > 0) | (b[..., 3] > 0)
        if not vis.any() or np.abs(a - b)[vis].max() <= 2: stat["same as factory"] += 1; continue
        grey = np.abs(a[..., :3] - a[..., :1])[a[..., 3] > 0].max() <= 2 if (a[..., 3] > 0).any() else True
        kind = "LA" if (ct == 4 and grey) else "RGBA"
        out = os.path.join(OUT, key, n); save(new, out, kind)
        w2, h2, d2, c2, _, _, i2 = ihdr(open(out, "rb").read())
        assert (w2, h2, d2, i2) == (w, h, 8, 0) and c2 in (ct, 6), rel
        stat["kept kind %d" % ct if c2 == ct else "grey -> RGBA"] += 1; rels.append(n); size += os.path.getsize(out)
    for p in prev:
        rel = p[len(FACT):]; d = open(p, "rb").read(); w, h, depth, ct, _, _, il = ihdr(d)
        src = T + "sets/%s/%s" % (draft, os.path.basename(p))
        if not os.path.exists(src): stat["preview: no draft"] += 1; continue
        new = Image.open(src)
        if new.size != (w, h) or depth != 8 or ct not in (2, 6) or il: raise SystemExit("preview does not fit: %s %s %s" % (rel, new.size, (w, h, depth, ct)))
        out = os.path.join(OUT, key, rel); save(new, out, "RGB" if ct == 2 else "RGBA")
        assert ihdr(open(out, "rb").read())[:4] == (w, h, 8, ct), rel
        stat["preview"] += 1; rels.append(rel); size += os.path.getsize(out)
    open(os.path.join(OUT, key, "icons.txt"), "w").write("\n".join(sorted(rels)) + "\n")
    print(key, len(rels), "files", "%.2f MB" % (size / 1e6), dict(stat))
