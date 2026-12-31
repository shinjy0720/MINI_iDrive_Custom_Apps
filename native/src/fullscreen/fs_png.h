/* A small picture of the car's own (factory) iDrive background, made on the car from the car's own file (owner 12/31 19:35:
 * "the factory card should show the factory picture"). The factory pictures are not in our package: the screen program reads
 * the PNG that is on this car - the saved factory copy once a theme is applied, the live file before - and shrinks it.
 * Only what those files are: 8 bits a channel, RGB or RGBA, not interlaced. Anything else: no picture, the card keeps its text.
 * The unpacker is zlib's uncompress (the caller's, as fs_draw.h's); memory by the caller's malloc / free. */
#ifndef FS_PNG_H
#define FS_PNG_H
#include <stdint.h>
#include <string.h>

static uint32_t fs_png_be(const unsigned char *p) { return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3]; }

/* decode to rows of bpp bytes (the filter bytes taken out); *w, *h, *bpp set. 0 = not such a picture */
static unsigned char *fs_png_rows(const unsigned char *f, unsigned long n,
                                  int (*unz)(unsigned char *, unsigned long *, const unsigned char *, unsigned long),
                                  void *(*get)(size_t), void (*give)(void *), int *w, int *h, int *bpp) {
  static const unsigned char sig[8] = {0x89, 'P', 'N', 'G', 13, 10, 26, 10};
  unsigned long o = 8, zn = 0, rawn; unsigned char *z, *raw; int W = 0, H = 0, B = 0, y, x, stride;
  if (n < 45 || memcmp(f, sig, 8)) return 0;
  z = (unsigned char *)get(n);
  if (!z) return 0;
  while (o + 12 <= n) {
    const unsigned long len = fs_png_be(f + o); const unsigned char *t = f + o + 4, *d = f + o + 8;
    if (len > n || o + 12 + len > n) break;
    if (!memcmp(t, "IHDR", 4) && len >= 13) {
      W = (int)fs_png_be(d); H = (int)fs_png_be(d + 4);
      if (d[8] != 8 || (d[9] != 2 && d[9] != 6) || d[12] != 0 || W < 16 || H < 16 || W > 4096 || H > 2160) { give(z); return 0; }
      B = d[9] == 6 ? 4 : 3;
    } else if (!memcmp(t, "IDAT", 4)) { memcpy(z + zn, d, len); zn += len; }
    else if (!memcmp(t, "IEND", 4)) break;
    o += 12 + len;
  }
  if (!B || !zn) { give(z); return 0; }
  stride = W * B; rawn = (unsigned long)H * (unsigned long)(stride + 1);
  raw = (unsigned char *)get(rawn);
  if (!raw) { give(z); return 0; }
  { unsigned long got = rawn; const int rc = unz(raw, &got, z, zn); give(z); if (rc != 0 || got != rawn) { give(raw); return 0; } }
  for (y = 0; y < H; y++) {                                  /* undo the row filters, moving each row up over its filter byte */
    unsigned char *src = raw + (unsigned long)y * (unsigned long)(stride + 1), *dst = raw + (unsigned long)y * (unsigned long)stride;
    const unsigned char *up = y ? dst - stride : 0; const int ft = src[0];
    if (ft > 4) { give(raw); return 0; }
    for (x = 0; x < stride; x++) {
      const int a = x >= B ? dst[x - B] : 0, b = up ? up[x] : 0, c = (up && x >= B) ? up[x - B] : 0; int v = src[x + 1], p;
      if (ft == 1) v += a; else if (ft == 2) v += b; else if (ft == 3) v += (a + b) >> 1;
      else if (ft == 4) { const int pa = b > c ? b - c : c - b, pb = a > c ? a - c : c - a, q = a + b - 2 * c, pc = q < 0 ? -q : q;
                          p = (pa <= pb && pa <= pc) ? a : pb <= pc ? b : c; v += p; }
      dst[x] = (unsigned char)v;
    }
  }
  *w = W; *h = H; *bpp = B;
  return raw;
}

/* rows -> tw x th, each pixel the mean of its block, 0x00RRGGBB */
static void fs_png_shrink(const unsigned char *rows, int w, int h, int bpp, uint32_t *out, int tw, int th) {
  int tx, ty, x, y;
  for (ty = 0; ty < th; ty++) {
    const int y0 = ty * h / th, y1 = (ty + 1) * h / th > y0 ? (ty + 1) * h / th : y0 + 1;
    for (tx = 0; tx < tw; tx++) {
      const int x0 = tx * w / tw, x1 = (tx + 1) * w / tw > x0 ? (tx + 1) * w / tw : x0 + 1; unsigned r = 0, g = 0, b = 0, k = 0;
      for (y = y0; y < y1 && y < h; y++) {
        const unsigned char *p = rows + ((unsigned long)y * (unsigned long)w + (unsigned long)x0) * (unsigned long)bpp;
        for (x = x0; x < x1 && x < w; x++, p += bpp) { r += p[0]; g += p[1]; b += p[2]; k++; }
      }
      if (!k) k = 1;
      out[ty * tw + tx] = (r / k) << 16 | (g / k) << 8 | (b / k);
    }
  }
}

/* the factory main screen has a ring in its middle: ours here, drawn, in the colour the factory gives it */
static void fs_png_ring(uint32_t *px, int tw, int th, uint32_t rgb) {
  const int cx2 = tw - 1, cy2 = th - 1, r1 = th * 251 * 2 / 540, r0 = r1 - (th >= 80 ? 4 : 3); int x, y;   /* doubled coordinates */
  for (y = 0; y < th; y++)
    for (x = 0; x < tw; x++) {
      const int dx = 2 * x - cx2, dy = 2 * y - cy2, d2 = dx * dx + dy * dy;
      if (d2 <= r1 * r1 && d2 >= r0 * r0) px[y * tw + x] = rgb;
    }
}
#endif
