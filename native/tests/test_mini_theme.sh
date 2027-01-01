#!/bin/sh
# mini-theme-qnx on this computer: apply, refuse, undo on a failed write, restore, the probation. sh native/tests/test_mini_theme.sh
set -e
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
HERE=$(cd "$(dirname "$0")/.." && pwd)
cc -Wall -Wextra -Wno-format-truncation -O1 -DMINITHEME_HOST_TEST -o "$D/mt" "$HERE/src/tools/mini_theme.c"
python3 - "$D" <<'PY'
import sys, os, struct, zlib
d = sys.argv[1]
def png(w, h, shade, ctype=6):
    px = 4 if ctype == 6 else 3
    raw = b"".join(b"\x00" + bytes([shade]) * (w * px) for _ in range(h))
    def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
rels = ["mini/id6l/widgetasset/deliveries/Background/a/bitmaps/bg_global.png", "mini/id6l/widgetasset/deliveries/Background/a/bitmaps/bg_gokart.png", "mini/id6l/assetDB/Main/x/icon.png"]
sizes = [(64, 24), (64, 24), (12, 12)]
for i, (r, (w, h)) in enumerate(zip(rels, sizes)):
    for base, shade in (("live", 10 + i), ("theme1", 100 + i), ("theme2", 200 + i)):
        p = os.path.join(d, base, r); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(png(w, h, shade))
for th in ("theme1", "theme2"): open(os.path.join(d, th, "files.txt"), "w").write("# a theme\n" + "\n".join(rels) + "\n")
# a theme with a picture of another size, one of another colour type, one naming a path outside mini/
for name, (w, h, ct), rel in (("wrongsize", (65, 24, 6), rels[0]), ("wrongkind", (64, 24, 2), rels[0])):
    p = os.path.join(d, name, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(png(w, h, 50, ct))
    open(os.path.join(d, name, "files.txt"), "w").write(rel + "\n")
# the icon as the factory has most of them: 8-bit grey + alpha. A theme may bring it as RGBA (colour), not as RGB, not 16-bit.
def png_any(w, h, depth, ctype):
    px = {0: 1, 2: 3, 4: 2, 6: 4}[ctype] * depth // 8
    raw = b"".join(b"\x00" + bytes([90]) * (w * px) for _ in range(h))
    def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
# 1/1: the two preview pictures of the main menu may be a square of another size (the frame as whole pictures); not a
# rectangle, not another colour type, and no other picture gets that freedom
f = "mini/id6l/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_gokart.png"
for base, (w, h, ct) in (("live", (36, 36, 6)), ("free-ok", (80, 80, 6)), ("free-rect", (80, 70, 6)), ("free-kind", (80, 80, 2)), ("free-huge", (1100, 1100, 6))):
    p = os.path.join(d, base, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(png(w, h, 77, ct))
    if base != "live": open(os.path.join(d, base, "files.txt"), "w").write(f + "\n")
g = "mini/id6l/assetDB/Main/x/grey.png"
for base, (depth, ct) in (("live", (8, 4)), ("colour", (8, 6)), ("greyagain", (8, 4)), ("rgb", (8, 2)), ("deep", (16, 6))):
    p = os.path.join(d, base, g); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(png_any(12, 12, depth, ct))
    if base != "live": open(os.path.join(d, base, "files.txt"), "w").write(g + "\n")
os.makedirs(os.path.join(d, "outside"), exist_ok=True); open(os.path.join(d, "outside", "files.txt"), "w").write("bmw/id6l/x/y.png\n")
os.makedirs(os.path.join(d, "dots"), exist_ok=True); open(os.path.join(d, "dots", "files.txt"), "w").write("mini/../../etc/x.png\n")
# a colour table (.pbc, 12/31): entries of a name and one or two 4-byte colours (alpha, blue, green, red), as iDrive's are.
# A theme's table may differ from the car's only in blue, green, red.
def vi(n):
    o = b""
    while True:
        b = n & 0x7f; n >>= 7; o += bytes([b | (0x80 if n else 0)])
        if not n: return o
def fld(no, wire, body): return vi(no << 3 | wire) + (vi(len(body)) + body if wire == 2 else body)
def table(cols):
    out = b""
    for k, (name, cs) in enumerate(cols):
        inner = fld(1, 2, fld(1, 0, vi(k + 1)) + fld(2, 2, name.encode())) + b"".join(fld(2, 2, fld(1, 5, bytes(c))) for c in cs)
        out += fld(1, 2, inner)
    return out
T = "mini/id6l/widget/CID_colorregistry.pbc"
base = [("CID_MINI_GLOBAL_MAIN_CURSOR", [(255, 255, 247, 115)]), ("CID_MINI_GOKART_MAIN_CURSOR", [(255, 17, 5, 204)]), ("Domain1_Active", [(255, 0, 212, 255), (255, 19, 6, 227)])]
def recol(f): return [(n, [f(c) for c in cs]) for n, cs in base]
L = "mini/id6l/widget/MainMenuGraphicSlot.pbw"
def lay(nums, named):                       # a layout file: numbers as 4-byte fields, its parts named (another iDrive version) or numbered
    import struct
    part = lambda k: fld(1, 2, fld(2, 2, ("Graphic%d" % k).encode())) if named else fld(1, 2, fld(1, 0, vi(20000 + k)))
    return fld(1, 2, b"".join(fld(5, 2, part(k) + fld(2, 2, fld(5, 2, b"".join(fld(j + 1, 5, struct.pack("<f", v)) for j, v in enumerate(n3))))) for k, n3 in enumerate(nums)))
FACT, MOVED = [(360.0, 0.0, 360.0), (2.0, 0.0, -1.0)], [(330.0, 0.0, 330.0), (-59.0, 0.0, -153.0)]
layouts = {"live": lay(FACT, True), "lay-ok": lay(MOVED, False), "want-lay": lay(MOVED, True), "lay-count": lay(MOVED[:1], False),
           "lay-wild": lay([(330.0, 0.0, 330.0), (9000.0, 0.0, -153.0)], False), "lay-nan": lay([(330.0, 0.0, 330.0), (float("nan"), 0.0, 1.0)], False)}
for th, data in layouts.items():
    q = os.path.join(d, th, L); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "wb").write(data)
for th in layouts:
    if th not in ("live", "want-lay"): open(os.path.join(d, th + ".mth"), "wb").write(b"MINITHEME1\n" + L.encode() + b"\n" + str(len(layouts[th])).encode() + b"\n" + layouts[th] + b"\n")
tables = {"live": table(base), "tbl-ok": table(recol(lambda c: (c[0], 10, 20, 30))), "tbl-ok2": table(recol(lambda c: (c[0], 90, 80, 70))),
          "tbl-alpha": table(recol(lambda c: (128, c[1], c[2], c[3]))), "tbl-junk": bytes(len(table(base))),
          "tbl-strange": table([("A_" + n, cs) for n, cs in base]),
          # a table from another iDrive version: one more entry in the middle, one name this car has not - colours go over by name
          "tbl-other": table([(n, [(c[0], 10, 20, 30) for c in cs]) for n, cs in base[:1] + [("CID_MINI_GOKART_PANEL_WAITING", [(255, 1, 2, 3)])] + base[1:]]),
          "tbl-name": table(recol(lambda c: (c[0], 10, 20, 30))).replace(b"GLOBAL_MAIN_CURSOR", b"GLOBAL_MAIN_CURSOX", 1),
          "want-name": table([base[0]] + recol(lambda c: (c[0], 10, 20, 30))[1:])}
for th, data in tables.items():
    q = os.path.join(d, th, T); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "wb").write(data)
    if th != "live": open(os.path.join(d, th, "files.txt"), "w").write(T + "\n")
# each theme folder -> one theme file (<name>.mth), the form the tool takes
for th in os.listdir(d):
    lst = os.path.join(d, th, "files.txt")
    if not os.path.isfile(lst): continue
    out = b"MINITHEME1\n"
    for rel in open(lst).read().split("\n"):
        if not rel or rel.startswith("#"): continue
        pic = os.path.join(d, th, rel); data = open(pic, "rb").read() if os.path.isfile(pic) else png(4, 4, 1)
        out += rel.encode() + b"\n" + str(len(data)).encode() + b"\n" + data + b"\n"
    open(os.path.join(d, th + ".mth"), "wb").write(out)
open(os.path.join(d, "cut.mth"), "wb").write(open(os.path.join(d, "theme1.mth"), "rb").read()[:-40])      # a theme file cut short
open(os.path.join(d, "other.mth"), "wb").write(b"something else\n")
# a theme in two files (backgrounds / icon), and the same picture named by both files
def mth(pairs): return b"MINITHEME1\n" + b"".join(r.encode() + b"\n" + str(len(x)).encode() + b"\n" + x + b"\n" for r, x in pairs)
def pic(th, rel): return open(os.path.join(d, th, rel), "rb").read()
bgs = [l for l in open(os.path.join(d, "theme2", "files.txt")).read().split("\n") if l and not l.startswith("#") and os.path.isfile(os.path.join(d, "theme2", l))]
open(os.path.join(d, "two-a.mth"), "wb").write(mth([(r, pic("theme2", r)) for r in bgs]))
open(os.path.join(d, "two-b.mth"), "wb").write(mth([(g, pic("colour", g))]))
open(os.path.join(d, "two-dup.mth"), "wb").write(mth([(bgs[0], pic("theme1", bgs[0]))]))
# 12/31: a theme of which one picture fits, one is another size on this car, one is not on this car at all
open(os.path.join(d, "mixed.mth"), "wb").write(mth([(rels[0], pic("theme1", rels[0])), (rels[2], png(65, 24, 50, 6)), ("mini/id6l/none/x.png", png(4, 4, 1))]))
PY
export MINITHEME_TEST_ROOT="$D"
run() { set +e; "$D/mt" "$@" 2>/dev/null; RC=$?; set -e; }
same() { cmp -s "$1" "$2"; }
A=mini/id6l/widgetasset/deliveries/Background/a/bitmaps/bg_global.png
C=mini/id6l/assetDB/Main/x/icon.png
cp -r "$D/live" "$D/orig"

run --check "$D/theme1.mth";    [ $RC = 0 ] && same "$D/live/$A" "$D/orig/$A" || { echo "check changed something or failed ($RC)"; exit 1; }
run --apply "$D/wrongsize.mth"; [ $RC = 30 ] && same "$D/live/$A" "$D/orig/$A" || { echo "another size was not refused ($RC)"; exit 1; }
run --apply "$D/wrongkind.mth"; [ $RC = 30 ] || { echo "another colour type was not refused ($RC)"; exit 1; }
run --apply "$D/outside.mth";   [ $RC = 12 ] || { echo "a path outside mini/ was not refused ($RC)"; exit 1; }
run --apply "$D/dots.mth";      [ $RC = 12 ] || { echo "a path with .. was not refused ($RC)"; exit 1; }
run --apply "$D/cut.mth";     [ $RC = 12 ] && same "$D/live/$A" "$D/orig/$A" || { echo "a theme file cut short was not refused ($RC)"; exit 1; }
run --apply "$D/other.mth";   [ $RC = 12 ] || { echo "a file that is not a theme was not refused ($RC)"; exit 1; }
run --apply "$D/theme1";      [ $RC = 12 ] || { echo "a folder was taken as a theme ($RC)"; exit 1; }
[ ! -e "$D/var/factory" ] || [ -z "$(find "$D/var/factory" -type f)" ] || { echo "a refused theme saved files"; exit 1; }

run --apply "$D/theme1.mth";    [ $RC = 0 ] || { echo "apply failed ($RC)"; exit 1; }
same "$D/live/$A" "$D/theme1/$A" && same "$D/live/$C" "$D/theme1/$C" || { echo "the theme's pictures are not in place"; exit 1; }
same "$D/var/factory/$A" "$D/orig/$A" && [ -f "$D/var/probation" ] && grep -q theme1 "$D/var/applied" || { echo "no factory copy, probation or applied note"; exit 1; }

# a second theme over the first: the saved copy stays the factory file
run --apply "$D/theme2.mth";    [ $RC = 0 ] && same "$D/live/$A" "$D/theme2/$A" && same "$D/var/factory/$A" "$D/orig/$A" || { echo "second theme: wrong live file or the factory copy changed ($RC)"; exit 1; }
[ "$(wc -l < "$D/var/files.txt")" = 3 ] || { echo "the list of replaced files has doubles"; exit 1; }

# a grey + alpha factory icon: a colour (RGBA) picture is taken, RGB and 16-bit are refused; with the colour one in place the
# kind to fit is still the factory file's (a grey one is taken again, RGB still refused); and a theme that does not name the
# icon puts its factory copy back
G=mini/id6l/assetDB/Main/x/grey.png
run --apply "$D/rgb.mth";       [ $RC = 30 ] && same "$D/live/$G" "$D/orig/$G" || { echo "grey icon: an RGB picture was not refused ($RC)"; exit 1; }
run --apply "$D/deep.mth";      [ $RC = 30 ] || { echo "grey icon: a 16-bit picture was not refused ($RC)"; exit 1; }
run --apply "$D/colour.mth";    [ $RC = 0 ] && same "$D/live/$G" "$D/colour/$G" && same "$D/var/factory/$G" "$D/orig/$G" || { echo "grey icon: the colour picture was not taken ($RC)"; exit 1; }
same "$D/live/$A" "$D/orig/$A" || { echo "a theme that does not name the background left the earlier theme's background"; exit 1; }
run --apply "$D/rgb.mth";       [ $RC = 30 ] && same "$D/live/$G" "$D/colour/$G" || { echo "grey icon under a colour one: RGB was not refused ($RC)"; exit 1; }
run --apply "$D/greyagain.mth"; [ $RC = 0 ] && same "$D/live/$G" "$D/greyagain/$G" || { echo "grey icon under a colour one: a grey picture was not taken ($RC)"; exit 1; }
run --apply "$D/theme1.mth";    [ $RC = 0 ] && same "$D/live/$G" "$D/orig/$G" && same "$D/live/$A" "$D/theme1/$A" || { echo "a theme without the icon did not put its factory copy back ($RC)"; exit 1; }

# a theme in two files is one theme: both parts land, the second part alone would have put the first part's pictures back;
# the same picture in two parts is refused, and so are more than four files
run --apply "$D/two-a.mth" "$D/two-b.mth"; [ $RC = 0 ] && same "$D/live/$A" "$D/theme2/$A" && same "$D/live/$G" "$D/colour/$G" || { echo "a theme in two files was not applied whole ($RC)"; exit 1; }
run --apply "$D/two-b.mth" "$D/two-a.mth"; [ $RC = 0 ] && same "$D/live/$A" "$D/theme2/$A" && same "$D/live/$G" "$D/colour/$G" || { echo "the two files the other way round ($RC)"; exit 1; }
run --apply "$D/two-a.mth" "$D/two-dup.mth"; [ $RC = 12 ] && same "$D/live/$A" "$D/theme2/$A" || { echo "a picture named by two files was not refused ($RC)"; exit 1; }
run --apply "$D/two-a.mth" "$D/two-b.mth" "$D/two-a.mth" "$D/two-b.mth" "$D/two-a.mth"; [ $RC = 2 ] || { echo "five files were not refused ($RC)"; exit 1; }
run --apply "$D/two-a.mth" "$D/nothere.mth"; [ $RC = 12 ] || { echo "a missing second file was not refused ($RC)"; exit 1; }
run --apply "$D/two-a.mth"; [ $RC = 0 ] && same "$D/live/$G" "$D/orig/$G" || { echo "the backgrounds alone did not put the icon back ($RC)"; exit 1; }

# a write that fails in the middle: everything back to factory, no probation left
run --restore; [ $RC = 0 ] || { echo "restore failed ($RC)"; exit 1; }
MINITHEME_TEST_FAIL_WRITE=2 "$D/mt" --apply "$D/theme1.mth" 2>/dev/null && { echo "a failed write was not reported"; exit 1; } || RC=$?
[ $RC = 15 ] && same "$D/live/$A" "$D/orig/$A" && same "$D/live/$C" "$D/orig/$C" && [ ! -f "$D/var/probation" ] || { echo "failed write: not all back to factory ($RC)"; exit 1; }
MINITHEME_TEST_BAD_READBACK=1 "$D/mt" --apply "$D/theme1.mth" 2>/dev/null && { echo "a bad read-back was not reported"; exit 1; } || RC=$?
[ $RC = 16 ] && same "$D/live/$A" "$D/orig/$A" || { echo "bad read-back: not back to factory ($RC)"; exit 1; }
MINITHEME_TEST_FAIL_MOUNT=1 "$D/mt" --apply "$D/theme1.mth" 2>/dev/null && { echo "a partition that stays read-only was not reported"; exit 1; } || RC=$?
[ $RC = 14 ] && same "$D/live/$A" "$D/orig/$A" && [ ! -f "$D/var/probation" ] || { echo "read-only partition: something changed ($RC)"; exit 1; }

# the probation: three starts that do not last -> the fourth puts the factory pictures back by itself
run --apply "$D/theme1.mth"; [ $RC = 0 ] || { echo "apply failed ($RC)"; exit 1; }
for n in 1 2 3; do run --started; [ $RC = 0 ] && same "$D/live/$A" "$D/theme1/$A" || { echo "start $n: restored too early ($RC)"; exit 1; }; done
run --started; [ $RC = 20 ] && same "$D/live/$A" "$D/orig/$A" && same "$D/live/$C" "$D/orig/$C" && [ ! -f "$D/var/probation" ] || { echo "the automatic restore did not happen ($RC)"; exit 1; }
# starts that last: after three the probation ends and the theme stays
run --apply "$D/theme1.mth"; run --started; run --started
for n in 1 2 3; do run --started; run --healthy; done
[ ! -f "$D/var/probation" ] && same "$D/live/$A" "$D/theme1/$A" || { echo "healthy starts did not end the probation"; exit 1; }
run --started; [ $RC = 0 ] && same "$D/live/$A" "$D/theme1/$A" || { echo "a start after the probation changed something"; exit 1; }
run --restore; [ $RC = 0 ] && same "$D/live/$A" "$D/orig/$A" && grep -q factory "$D/var/applied" || { echo "final restore failed ($RC)"; exit 1; }
[ -z "$(find "$D/live" -name '*.minitheme-new')" ] || { echo "a temporary file was left"; exit 1; }
# colour tables: only colour values may differ from the car's table
T=mini/id6l/widget/CID_colorregistry.pbc
for bad in tbl-strange tbl-junk; do
  run --apply "$D/$bad.mth"; [ $RC = 30 ] && same "$D/live/$T" "$D/orig/$T" || { echo "$bad was not refused ($RC)"; exit 1; }
done
# a table of another iDrive version (another length, another set of names): this car's own table with the theme's colours by name
run --apply "$D/tbl-other.mth"; [ $RC = 0 ] && same "$D/live/$T" "$D/tbl-ok/$T" && same "$D/var/factory/$T" "$D/orig/$T" || { echo "a table of another version was not fitted by name ($RC)"; exit 1; }
run --apply "$D/tbl-name.mth"; [ $RC = 0 ] && same "$D/live/$T" "$D/want-name/$T" || { echo "an entry the theme does not know did not keep its colour ($RC)"; exit 1; }
run --restore; [ $RC = 0 ] && same "$D/live/$T" "$D/orig/$T" || { echo "restore after a fitted table failed ($RC)"; exit 1; }
# the layout file: only its numbers go over, in order, into this car's own file (which here names its parts: another length)
L=mini/id6l/widget/MainMenuGraphicSlot.pbw
for bad in lay-count lay-wild lay-nan; do
  run --apply "$D/$bad.mth"; [ $RC = 30 ] && same "$D/live/$L" "$D/orig/$L" || { echo "$bad was not refused ($RC)"; exit 1; }
done
run --apply "$D/lay-ok.mth"; [ $RC = 0 ] && same "$D/live/$L" "$D/want-lay/$L" && same "$D/var/factory/$L" "$D/orig/$L" || { echo "the layout's numbers were not set in the car's own file ($RC)"; exit 1; }
run --restore; [ $RC = 0 ] && same "$D/live/$L" "$D/orig/$L" || { echo "restore after a layout failed ($RC)"; exit 1; }
run --check "$D/tbl-ok.mth"; [ $RC = 0 ] || { echo "a fitting colour table was refused ($RC)"; exit 1; }
run --apply "$D/tbl-ok.mth"; [ $RC = 0 ] && same "$D/live/$T" "$D/tbl-ok/$T" && same "$D/var/factory/$T" "$D/orig/$T" || { echo "the colour table was not applied ($RC)"; exit 1; }
# 0.9.22: a colour's alpha may change too (to try making the round disc behind the middle frame see-through)
run --apply "$D/tbl-alpha.mth"; [ $RC = 0 ] && same "$D/live/$T" "$D/tbl-alpha/$T" && same "$D/var/factory/$T" "$D/orig/$T" || { echo "a table with another alpha was not applied ($RC)"; exit 1; }
run --apply "$D/tbl-ok2.mth"; [ $RC = 0 ] && same "$D/live/$T" "$D/tbl-ok2/$T" && same "$D/var/factory/$T" "$D/orig/$T" || { echo "the second colour table was not applied ($RC)"; exit 1; }
run --apply "$D/theme1.mth"; [ $RC = 0 ] && same "$D/live/$T" "$D/orig/$T" || { echo "a theme without a table left the old theme's table ($RC)"; exit 1; }
run --restore; [ $RC = 0 ] && same "$D/live/$T" "$D/orig/$T" && same "$D/live/$A" "$D/orig/$A" || { echo "restore after the tables failed ($RC)"; exit 1; }
# --sum: the same two numbers as cksum, for an empty file, a small one and a theme file; nothing is created for it
: > "$D/sum0"; printf 'abc\n' > "$D/sum1"
for f in "$D/sum0" "$D/sum1" "$D/theme1.mth"; do
  [ "$("$D/mt" --sum "$f")" = "$(cksum < "$f" | awk '{print $1" "$2}')" ] || { echo "--sum differs from cksum: $f"; exit 1; }
done
[ "$("$D/mt" --sum "$D/sum1")" = "1112837078 4" ] || { echo "--sum of abc"; exit 1; }
"$D/mt" --sum "$D/none" >/dev/null 2>&1 && { echo "--sum of a missing file did not fail"; exit 1; }
# a file that does not fit this car is left out, the rest of the theme goes on; nothing of it is written or saved
run --restore
run --check "$D/mixed.mth";     [ $RC = 0 ] && same "$D/live/$A" "$D/orig/$A" || { echo "mixed theme: check failed or changed something ($RC)"; exit 1; }
run --apply "$D/mixed.mth";     [ $RC = 0 ] && same "$D/live/$A" "$D/theme1/$A" && same "$D/live/$C" "$D/orig/$C" || { echo "mixed theme: the fitting picture is not in place or the other one changed ($RC)"; exit 1; }
[ ! -e "$D/live/mini/id6l/none/x.png" ] && [ ! -e "$D/var/factory/mini/id6l/none/x.png" ] || { echo "mixed theme: a file the car does not have was written"; exit 1; }
run --restore;                  [ $RC = 0 ] && same "$D/live/$A" "$D/orig/$A" && same "$D/live/$C" "$D/orig/$C" || { echo "mixed theme: restore ($RC)"; exit 1; }
F=mini/id6l/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_gokart.png
run --apply "$D/free-ok.mth";   [ $RC = 0 ] && same "$D/live/$F" "$D/free-ok/$F" || { echo "a preview picture of another square size was not taken ($RC)"; exit 1; }
run --restore;                  [ $RC = 0 ] && same "$D/live/$F" "$D/orig/$F" || { echo "preview picture: restore ($RC)"; exit 1; }
for t in free-rect free-kind free-huge; do
  run --apply "$D/$t.mth";      [ $RC = 30 ] && same "$D/live/$F" "$D/orig/$F" || { echo "$t was not refused ($RC)"; exit 1; }
done
echo "mini theme tool: ok"
