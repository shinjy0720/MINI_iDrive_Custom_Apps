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
os.makedirs(os.path.join(d, "outside"), exist_ok=True); open(os.path.join(d, "outside", "files.txt"), "w").write("bmw/id6l/x/y.png\n")
os.makedirs(os.path.join(d, "dots"), exist_ok=True); open(os.path.join(d, "dots", "files.txt"), "w").write("mini/../../etc/x.png\n")
PY
export MINITHEME_TEST_ROOT="$D"
run() { set +e; "$D/mt" "$@" 2>/dev/null; RC=$?; set -e; }
same() { cmp -s "$1" "$2"; }
A=mini/id6l/widgetasset/deliveries/Background/a/bitmaps/bg_global.png
C=mini/id6l/assetDB/Main/x/icon.png
cp -r "$D/live" "$D/orig"

run --check "$D/theme1";    [ $RC = 0 ] && same "$D/live/$A" "$D/orig/$A" || { echo "check changed something or failed ($RC)"; exit 1; }
run --apply "$D/wrongsize"; [ $RC = 30 ] && same "$D/live/$A" "$D/orig/$A" || { echo "another size was not refused ($RC)"; exit 1; }
run --apply "$D/wrongkind"; [ $RC = 30 ] || { echo "another colour type was not refused ($RC)"; exit 1; }
run --apply "$D/outside";   [ $RC = 12 ] || { echo "a path outside mini/ was not refused ($RC)"; exit 1; }
run --apply "$D/dots";      [ $RC = 12 ] || { echo "a path with .. was not refused ($RC)"; exit 1; }
[ ! -e "$D/var/factory" ] || [ -z "$(find "$D/var/factory" -type f)" ] || { echo "a refused theme saved files"; exit 1; }

run --apply "$D/theme1";    [ $RC = 0 ] || { echo "apply failed ($RC)"; exit 1; }
same "$D/live/$A" "$D/theme1/$A" && same "$D/live/$C" "$D/theme1/$C" || { echo "the theme's pictures are not in place"; exit 1; }
same "$D/var/factory/$A" "$D/orig/$A" && [ -f "$D/var/probation" ] && grep -q theme1 "$D/var/applied" || { echo "no factory copy, probation or applied note"; exit 1; }

# a second theme over the first: the saved copy stays the factory file
run --apply "$D/theme2";    [ $RC = 0 ] && same "$D/live/$A" "$D/theme2/$A" && same "$D/var/factory/$A" "$D/orig/$A" || { echo "second theme: wrong live file or the factory copy changed ($RC)"; exit 1; }
[ "$(wc -l < "$D/var/files.txt")" = 3 ] || { echo "the list of replaced files has doubles"; exit 1; }

# a write that fails in the middle: everything back to factory, no probation left
run --restore; [ $RC = 0 ] || { echo "restore failed ($RC)"; exit 1; }
MINITHEME_TEST_FAIL_WRITE=2 "$D/mt" --apply "$D/theme1" 2>/dev/null && { echo "a failed write was not reported"; exit 1; } || RC=$?
[ $RC = 15 ] && same "$D/live/$A" "$D/orig/$A" && same "$D/live/$C" "$D/orig/$C" && [ ! -f "$D/var/probation" ] || { echo "failed write: not all back to factory ($RC)"; exit 1; }
MINITHEME_TEST_BAD_READBACK=1 "$D/mt" --apply "$D/theme1" 2>/dev/null && { echo "a bad read-back was not reported"; exit 1; } || RC=$?
[ $RC = 16 ] && same "$D/live/$A" "$D/orig/$A" || { echo "bad read-back: not back to factory ($RC)"; exit 1; }
MINITHEME_TEST_FAIL_MOUNT=1 "$D/mt" --apply "$D/theme1" 2>/dev/null && { echo "a partition that stays read-only was not reported"; exit 1; } || RC=$?
[ $RC = 14 ] && same "$D/live/$A" "$D/orig/$A" && [ ! -f "$D/var/probation" ] || { echo "read-only partition: something changed ($RC)"; exit 1; }

# the probation: three starts that do not last -> the fourth puts the factory pictures back by itself
run --apply "$D/theme1"; [ $RC = 0 ] || { echo "apply failed ($RC)"; exit 1; }
for n in 1 2 3; do run --started; [ $RC = 0 ] && same "$D/live/$A" "$D/theme1/$A" || { echo "start $n: restored too early ($RC)"; exit 1; }; done
run --started; [ $RC = 20 ] && same "$D/live/$A" "$D/orig/$A" && same "$D/live/$C" "$D/orig/$C" && [ ! -f "$D/var/probation" ] || { echo "the automatic restore did not happen ($RC)"; exit 1; }
# starts that last: after three the probation ends and the theme stays
run --apply "$D/theme1"; run --started; run --started
for n in 1 2 3; do run --started; run --healthy; done
[ ! -f "$D/var/probation" ] && same "$D/live/$A" "$D/theme1/$A" || { echo "healthy starts did not end the probation"; exit 1; }
run --started; [ $RC = 0 ] && same "$D/live/$A" "$D/theme1/$A" || { echo "a start after the probation changed something"; exit 1; }
run --restore; [ $RC = 0 ] && same "$D/live/$A" "$D/orig/$A" && grep -q factory "$D/var/applied" || { echo "final restore failed ($RC)"; exit 1; }
[ -z "$(find "$D/live" -name '*.minitheme-new')" ] || { echo "a temporary file was left"; exit 1; }
echo "mini theme tool: ok"
