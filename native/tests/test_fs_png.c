/* fs_png.h (the factory card's picture, read from the car's own file): a small picture written here with every row filter,
   read back and shrunk.   cc -std=gnu99 -Isrc/fullscreen tests/test_fs_png.c -lz -o /tmp/tpng && /tmp/tpng */
#include <stdio.h>
#include <stdlib.h>
#include <zlib.h>
#include "fs_png.h"
enum { W = 32, H = 20 };
static unsigned char px[H][W * 4], raw[H * (W * 4 + 1)], file[8192];
static int paeth(int a, int b, int c) { int p = a + b - c, pa = abs(p - a), pb = abs(p - b), pc = abs(p - c); return (pa <= pb && pa <= pc) ? a : pb <= pc ? b : c; }
static unsigned long chunk(unsigned char *o, const char *t, const unsigned char *d, unsigned long n) {
  o[0] = n >> 24; o[1] = n >> 16; o[2] = n >> 8; o[3] = n; memcpy(o + 4, t, 4); if (n) memcpy(o + 8, d, n);
  { unsigned long c = crc32(0, o + 4, n + 4); o[8 + n] = c >> 24; o[9 + n] = c >> 16; o[10 + n] = c >> 8; o[11 + n] = c; }
  return n + 12;
}
static int unz(unsigned char *d, unsigned long *n, const unsigned char *s, unsigned long m) { return uncompress(d, n, s, m); }
int main(void) {
  static const unsigned char sig[8] = {0x89, 'P', 'N', 'G', 13, 10, 26, 10};
  unsigned char ihdr[13] = {0, 0, 0, W, 0, 0, 0, H, 8, 6, 0, 0, 0}, z[8192]; unsigned long zn = sizeof z, n = 8; int x, y, fail = 0, w, h, b;
  for (y = 0; y < H; y++) for (x = 0; x < W * 4; x++) px[y][x] = (unsigned char)(x * 7 + y * 13 + (x & 3) * 40 + ((x * y) >> 2));
  for (y = 0; y < H; y++) {                                  /* filters 0..4 in turn */
    unsigned char *r = raw + y * (W * 4 + 1); const int ft = y % 5; r[0] = (unsigned char)ft;
    for (x = 0; x < W * 4; x++) {
      const int a = x >= 4 ? px[y][x - 4] : 0, up = y ? px[y - 1][x] : 0, c = (y && x >= 4) ? px[y - 1][x - 4] : 0;
      const int pred = ft == 1 ? a : ft == 2 ? up : ft == 3 ? (a + up) >> 1 : ft == 4 ? paeth(a, up, c) : 0;
      r[1 + x] = (unsigned char)(px[y][x] - pred);
    }
  }
  compress(z, &zn, raw, sizeof raw);
  memcpy(file, sig, 8); n += chunk(file + n, "IHDR", ihdr, 13);
  n += chunk(file + n, "IDAT", z, zn / 2); n += chunk(file + n, "IDAT", z + zn / 2, zn - zn / 2);   /* in two pieces, as files have it */
  n += chunk(file + n, "IEND", 0, 0);
  { unsigned char *rows = fs_png_rows(file, n, unz, malloc, free, &w, &h, &b);
    if (!rows || w != W || h != H || b != 4) { puts("FAIL read"); return 1; }
    for (y = 0; y < H; y++) if (memcmp(rows + y * W * 4, px[y], W * 4)) { printf("FAIL row %d\n", y); fail = 1; break; }
    { uint32_t t[8 * 5]; unsigned r = 0, g = 0, bl = 0; fs_png_shrink(rows, w, h, b, t, 8, 5);
      for (y = 0; y < 4; y++) for (x = 0; x < 4; x++) { r += px[y][x * 4]; g += px[y][x * 4 + 1]; bl += px[y][x * 4 + 2]; }
      if (t[0] != ((r / 16) << 16 | (g / 16) << 8 | (bl / 16))) { puts("FAIL shrink"); fail = 1; }
      fs_png_ring(t, 8, 5, 0x123456u); }
    free(rows); }
  ihdr[12] = 1; n = 8 + chunk(file + 8, "IHDR", ihdr, 13);  /* an interlaced picture is not read */
  if (fs_png_rows(file, n + 40, unz, malloc, free, &w, &h, &b)) { puts("FAIL interlaced taken"); fail = 1; }
  file[1] = 'X'; if (fs_png_rows(file, n, unz, malloc, free, &w, &h, &b)) { puts("FAIL not a png taken"); fail = 1; }
  puts(fail ? "TEST FAIL" : "fs_png: ok"); return fail;
}
