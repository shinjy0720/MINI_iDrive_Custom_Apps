/* The full-screen program's drawing: a 1280x480 picture (0xAARRGGBB) put together from fs_pack.bin (tools/fullscreen/pack.py).
 * No libc beyond memcpy/malloc; the unpacker (zlib's uncompress) is given by the caller, so the same code runs in the host test. */
#ifndef FS_DRAW_H
#define FS_DRAW_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
enum { FS_W = 1280, FS_H = 480, FS_K_RGB = 0, FS_K_RGBA, FS_K_MASK, FS_K_SHADE };
typedef struct { uint16_t kind, w, h; int16_t ox, oy; uint16_t pad; uint32_t off, zlen, rawlen; } fs_ent;
typedef struct { uint16_t px, lh, asc, face; uint32_t sprite, n, goff; } fs_font;
typedef struct { uint32_t cp; uint16_t x, w; int16_t adv; uint16_t pad; } fs_glyph;
typedef int (*fs_unpack)(unsigned char *dst, unsigned long *dstlen, const unsigned char *src, unsigned long srclen);
static struct { const unsigned char *file, *blob; const fs_ent *ent; const fs_font *font; const fs_glyph *glyph; uint32_t n, nf;
                unsigned char **raw; fs_unpack unpack; uint32_t *fb; } F;

static int fs_open(const unsigned char *file, unsigned long size, fs_unpack unpack, uint32_t *fb) {
  uint32_t h[5];
  if (size < 20) return 0;
  memcpy(h, file, 20);
  if (h[0] != 0x5053464Du || h[1] != 1) return 0;   /* "MFSP" */
  F.file = file, F.n = h[2], F.nf = h[3], F.ent = (const fs_ent *)(file + 20), F.font = (const fs_font *)(file + 20 + 24 * F.n);
  F.glyph = (const fs_glyph *)((const unsigned char *)F.font + 20 * F.nf), F.blob = (const unsigned char *)F.glyph + h[4];
  F.raw = (unsigned char **)malloc((F.n ? F.n : 1) * sizeof *F.raw), F.unpack = unpack, F.fb = fb;   /* no calloc: see miniapps_screen.c */
  if (F.raw) memset(F.raw, 0, (F.n ? F.n : 1) * sizeof *F.raw);
  return F.raw != 0;
}
static const unsigned char *fs_raw(unsigned id) {
  if (id >= F.n) return 0;
  if (!F.raw[id]) {
    unsigned long n = F.ent[id].rawlen;
    unsigned char *p = (unsigned char *)malloc(n ? n : 1);
    if (!p || F.unpack(p, &n, F.blob + F.ent[id].off, F.ent[id].zlen) != 0 || n != F.ent[id].rawlen) { free(p); return 0; }
    F.raw[id] = p;
  }
  return F.raw[id];
}
static inline uint32_t fs_mix(uint32_t d, unsigned r, unsigned g, unsigned b, unsigned a) {   /* a 0..255 over an opaque pixel */
  unsigned ia = 255 - a, dr = d >> 16 & 255, dg = d >> 8 & 255, db = d & 255;
  return 0xFF000000u | ((r * a + dr * ia + 127) / 255) << 16 | ((g * a + dg * ia + 127) / 255) << 8 | ((b * a + db * ia + 127) / 255);
}
static void fs_bg(unsigned id) {
  const unsigned char *p = fs_raw(id);
  if (p && F.ent[id].w == FS_W && F.ent[id].h == FS_H) memcpy(F.fb, p, (size_t)FS_W * FS_H * 4);
}
/* a picture at its own place moved by (dx, dy); masks and shades take a colour (0xRRGGBB), strength 0..255 */
static void fs_put(unsigned id, int dx, int dy, uint32_t rgb, unsigned strength) {
  const unsigned char *p = fs_raw(id);
  if (!p) return;
  const fs_ent *e = &F.ent[id];
  const int x0 = e->ox + dx, y0 = e->oy + dy, bpp = e->kind == FS_K_MASK ? 1 : e->kind == FS_K_SHADE ? 2 : 4;
  unsigned cr = rgb >> 16 & 255, cg = rgb >> 8 & 255, cb = rgb & 255;
  if (e->kind == FS_K_SHADE) { cr = cr * 6 / 5 > 255 ? 255 : cr * 6 / 5, cg = cg * 6 / 5 > 255 ? 255 : cg * 6 / 5, cb = cb * 6 / 5 > 255 ? 255 : cb * 6 / 5; }
  for (int y = 0; y < e->h; y++) {
    const int fy = y0 + y;
    if (fy < 0 || fy >= FS_H) continue;
    const unsigned char *s = p + (size_t)y * e->w * bpp;
    uint32_t *d = F.fb + (size_t)fy * FS_W + x0;
    for (int x = 0; x < e->w; x++, s += bpp) {
      if (x0 + x < 0 || x0 + x >= FS_W) continue;
      unsigned a, r, g, b;
      if (bpp == 4) a = s[3], r = s[2], g = s[1], b = s[0];
      else if (bpp == 1) a = s[0], r = cr, g = cg, b = cb;
      else a = s[1], r = cr * s[0] / 255, g = cg * s[0] / 255, b = cb * s[0] / 255;
      a = a * strength / 255;
      if (a) d[x] = fs_mix(d[x], r, g, b, a);
    }
  }
}
static void fs_fill(int x, int y, int w, int h, uint32_t rgb, unsigned a) {
  for (int yy = y < 0 ? 0 : y; yy < y + h && yy < FS_H; yy++)
    for (int xx = x < 0 ? 0 : x; xx < x + w && xx < FS_W; xx++) F.fb[yy * FS_W + xx] = fs_mix(F.fb[yy * FS_W + xx], rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, a);
}
static void fs_dot(int cx16, int cy16, int r16, uint32_t rgb) {   /* a soft disc; 1/16 pixels */
  const int x0 = (cx16 - r16) >> 4, x1 = (cx16 + r16) >> 4, y0 = (cy16 - r16) >> 4, y1 = (cy16 + r16) >> 4;
  for (int y = y0; y <= y1; y++)
    for (int x = x0; x <= x1; x++) {
      if (x < 0 || y < 0 || x >= FS_W || y >= FS_H) continue;
      const long ddx = x * 16 + 8 - cx16, ddy = y * 16 + 8 - cy16, d2 = ddx * ddx + ddy * ddy, r2 = (long)r16 * r16, o2 = (long)(r16 + 16) * (r16 + 16);
      const unsigned a = d2 <= r2 ? 255 : d2 >= o2 ? 0 : (unsigned)(255 * (o2 - d2) / (o2 - r2));
      if (a) F.fb[y * FS_W + x] = fs_mix(F.fb[y * FS_W + x], rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, a);
    }
}
/* text: face 0 numbers / latin (Chakra Petch), 1 Korean (Pretendard); align 0 left 1 centre 2 right; valign 0 top 1 middle 2 baseline */
static const fs_font *fs_pick(int face, int size) {
  const fs_font *best = 0;
  for (unsigned i = 0; i < F.nf; i++) {
    const fs_font *f = &F.font[i];
    if (f->face != face) continue;
    if (!best || (f->px >= size && (best->px < size || f->px < best->px)) || (best->px < size && f->px > best->px)) best = f;
  }
  return best;
}
static const fs_glyph *fs_find(const fs_font *f, uint32_t cp) {
  const fs_glyph *g = F.glyph + f->goff / 12;
  unsigned lo = 0, hi = f->n;
  while (lo < hi) { unsigned m = (lo + hi) / 2; if (g[m].cp < cp) lo = m + 1; else hi = m; }
  return lo < f->n && g[lo].cp == cp ? &g[lo] : 0;
}
static uint32_t fs_utf8(const char **s) {
  const unsigned char *p = (const unsigned char *)*s;
  uint32_t c = *p++;
  const int more = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC0 ? 1 : 0;   /* a cut-off sequence ends the text, never reads past its end */
  if (more) c &= 0x3F >> more;
  for (int i = 0; i < more; i++) { if ((*p & 0xC0) != 0x80) { c = 0xFFFD; break; } c = c << 6 | (*p++ & 63); }
  *s = (const char *)p;
  return c;
}
static int fs_text_w(int face, int size, const char *t) {   /* pixels */
  const fs_font *f = fs_pick(face, size);
  long w = 0;
  if (!f) return 0;
  while (*t) { const fs_glyph *g = fs_find(f, fs_utf8(&t)); if (g) w += g->adv; }
  return (int)(w * size / f->px / 16);
}
static int fs_text(int face, int size, int x, int y, const char *t, uint32_t rgb, int align, int valign) {
  const fs_font *f = fs_pick(face, size);
  if (!f) return x;
  const unsigned char *atlas = fs_raw(f->sprite);
  if (!atlas) return x;
  const int aw = F.ent[f->sprite].w, lh = f->lh, tw = fs_text_w(face, size, t);
  const long sc = ((long)f->px << 16) / size;   /* source pixels per pixel, 16.16 */
  if (align == 1) x -= tw / 2; else if (align == 2) x -= tw;
  if (valign == 1) y -= lh * size / f->px / 2; else if (valign == 2) y -= f->asc * size / f->px;
  long pen = (long)x << 4;   /* 1/16 pixel */
  const int dh = lh * size / f->px;
  while (*t) {
    const fs_glyph *g = fs_find(f, fs_utf8(&t));
    if (!g) continue;
    const int dw = g->w * size / f->px + 1, px0 = (int)(pen >> 4) - 2 * size / f->px;
    for (int yy = 0; yy < dh; yy++) {
      const int fy = y + yy;
      if (fy < 0 || fy >= FS_H) continue;
      const long sy = yy * sc + (sc >> 1) - 32768;
      int iy = (int)(sy >> 16); const unsigned wy = (unsigned)(sy >> 8) & 255;
      if (iy < 0) iy = 0;
      const int iy1 = iy + 1 < lh ? iy + 1 : iy;
      for (int xx = 0; xx < dw; xx++) {
        const int fx = px0 + xx;
        if (fx < 0 || fx >= FS_W) continue;
        const long sx = xx * sc + (sc >> 1) - 32768;
        int ix = (int)(sx >> 16); const unsigned wx = (unsigned)(sx >> 8) & 255;
        if (ix < 0) ix = 0;
        if (ix >= g->w) continue;
        const int ix1 = ix + 1 < g->w ? ix + 1 : ix;
        const unsigned char *r0 = atlas + (size_t)iy * aw + g->x, *r1 = atlas + (size_t)iy1 * aw + g->x;
        const unsigned a = ((r0[ix] * (256 - wx) + r0[ix1] * wx) * (256 - wy) + (r1[ix] * (256 - wx) + r1[ix1] * wx) * wy) >> 16;
        if (a) F.fb[fy * FS_W + fx] = fs_mix(F.fb[fy * FS_W + fx], rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, a > 255 ? 255 : a);
      }
    }
    pen += (long)g->adv * size / f->px;
  }
  return (int)(pen >> 4);
}
#endif
