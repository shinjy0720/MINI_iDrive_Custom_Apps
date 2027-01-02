#!/usr/bin/env python3
"""The Korean letter pictures of an fs_pack.bin made again, with the letters the sources use now (pack.py's charset).

pack.py makes the whole pack and needs the theme folders and its own fonts; a new text in fs_scenes.c or a new colour name
only needs new letters. This rewrites the two Korean fonts in place and leaves every picture and number as it is.

    python3 refont.py <fs_pack.bin> [native/src]          --check: change nothing, say whether letters are missing
"""
import sys, os, struct, zlib, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PACK = args[0]; SRC = args[1] if len(args) > 1 else os.path.join(HERE, "..", "..", "native", "src")
KO_FONT = os.path.join(HERE, "fonts", "Pretendard-Bold.otf")


def charset():        # the same as pack.py's
    t = "".join(chr(c) for c in range(32, 127)) + "°×−–·★●…—"
    for f in ("common/ko_names.h", "common/ko_text.h", "common/dme_descriptions_ko.h", "fullscreen/fs_scenes.c", "plugins/boost_deck.cpp"):   # boost_deck.cpp: the setting values the realtime settings screen writes
        t += open(os.path.join(SRC, f), encoding="utf-8").read()
    t += "".join(p["ko"] for p in json.load(open(os.path.join(HERE, "all_paints.json"), encoding="utf-8")))
    return sorted(set(c for c in t if ord(c) >= 32))


def atlas(px, chars):  # pack.py's font()
    f = ImageFont.truetype(KO_FONT, px); asc, desc = f.getmetrics(); lh = asc + desc; gl = []; x = 0; cells = []
    for ch in chars:
        adv = f.getlength(ch); w = int(math.ceil(adv)) + 4
        im = Image.new("L", (w, lh), 0); ImageDraw.Draw(im).text((2, 0), ch, font=f, fill=255); cells.append(np.asarray(im)); gl.append((ord(ch), x, w, int(round(adv * 16)))); x += w
    return lh, asc, np.ascontiguousarray(np.hstack(cells)), gl


b = open(PACK, "rb").read()
magic, ver, ns, nf, glen = struct.unpack_from("<4sIIII", b, 0)
ents = [list(struct.unpack_from("<HHHhhHIII", b, 20 + i * 24)) for i in range(ns)]
fo = 20 + ns * 24; go = fo + nf * 20; bo = go + glen
fonts = [list(struct.unpack_from("<HHHHIII", b, fo + i * 20)) for i in range(nf)]
glyphs = [[struct.unpack_from("<IHHhH", b, go + f[6] + k * 12) for k in range(f[5])] for f in fonts]
blobs = [b[bo + e[6]: bo + e[6] + e[7]] for e in ents]
CS = charset()
have = set(g[0] for f, gl in zip(fonts, glyphs) if f[3] == 1 for g in gl)
missing = "".join(c for c in CS if ord(c) not in have)
if "--check" in sys.argv:
    if missing: raise SystemExit("refont: the pack has no picture for these letters: %s - run tools/fullscreen/refont.py" % missing)
    print("refont: every letter is in the pack"); sys.exit(0)
for i, f in enumerate(fonts):
    if f[3] != 1: continue
    lh, asc, im, gl = atlas(f[0], CS)
    if "--same" in sys.argv:      # does this font file draw the letters the pack already has the same way?
        old = np.frombuffer(zlib.decompress(blobs[f[4]]), np.uint8).reshape(ents[f[4]][2], ents[f[4]][1]); og = {g[0]: g for g in glyphs[i]}; diff = 0; n = 0
        for cp, x, w, adv in gl:
            if cp in og:
                o = og[cp]; n += 1
                if o[2] != w or o[3] != adv or not np.array_equal(old[:, o[1]:o[1] + o[2]], im[:, x:x + w]): diff += 1
        print("font %d px: %d letters compared, %d differ (line %d/%d, ascent %d/%d)" % (f[0], n, diff, lh, f[1], asc, f[2])); continue
    f[1], f[2], f[5] = lh, asc, len(gl); glyphs[i] = [(cp, x, w, adv, 0) for cp, x, w, adv in gl]
    raw = im.tobytes(); e = ents[f[4]]; e[1], e[2], e[8] = im.shape[1], im.shape[0], len(raw); blobs[f[4]] = zlib.compress(raw, 9)
if "--same" in sys.argv: sys.exit(0)
table = b""; blob = b""
for e, z in zip(ents, blobs):
    e[6], e[7] = len(blob), len(z); table += struct.pack("<HHHhhHIII", *e); blob += z
ftab = b""; gblob = b""
for f, gl in zip(fonts, glyphs):
    f[6] = len(gblob); ftab += struct.pack("<HHHHIII", *f); gblob += b"".join(struct.pack("<IHHhH", *g) for g in gl)
open(PACK, "wb").write(struct.pack("<4sIIII", magic, ver, ns, nf, len(gblob)) + table + ftab + gblob + blob)
print("refont: %d letters (%d new: %s), %d bytes" % (len(CS), len(missing), missing, os.path.getsize(PACK)))
