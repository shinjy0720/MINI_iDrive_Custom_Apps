#!/bin/sh
# The car's drawing code on this computer: screens with example values -> PNG files in the folder given (default /tmp/mini-screens).
set -eu
cd "$(dirname "$0")/../.."
O=${1:-/tmp/mini-screens}; mkdir -p "$O"
cc -O1 -w -Inative/src/fullscreen -Inative/src/common native/tests/host_screens.c -lz -o "$O/host"
"$O/host" tools/fullscreen/pack/fs_pack.bin "$O"
python3 -c "
import sys,glob
from PIL import Image
for p in glob.glob(sys.argv[1]+'/*.ppm'): Image.open(p).save(p[:-4]+'.png')" "$O"
echo "screens in $O"
