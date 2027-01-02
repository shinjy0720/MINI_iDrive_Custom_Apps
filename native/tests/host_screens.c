/* The car's drawing code on this computer: screens with example values -> PPM files (tools/fullscreen/host.sh makes PNGs).
   cc -O1 -Inative/src/fullscreen -Inative/src/common native/tests/host_screens.c -lz -o /tmp/host_screens && /tmp/host_screens tools/fullscreen/pack/fs_pack.bin /tmp/out */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
static uint32_t g_fb[1280 * 480];
#include "fs_scenes.c"
static int unz(unsigned char *d, unsigned long *n, const unsigned char *s, unsigned long m) { uLongf l = *n; int r = uncompress(d, &l, s, m); *n = l; return r; }
static void save(const char *dir, const char *name, int tab, int sel) {
  char p[300]; FILE *f;
  fs_render(tab, sel);
  snprintf(p, sizeof p, "%s/%s.ppm", dir, name); f = fopen(p, "wb"); if (!f) return;
  fprintf(f, "P6\n%d %d\n255\n", FS_W, FS_H);
  for (int i = 0; i < FS_W * FS_H; i++) { unsigned char q[3] = {(unsigned char)(g_fb[i] >> 16), (unsigned char)(g_fb[i] >> 8), (unsigned char)g_fb[i]}; fwrite(q, 1, 3, f); }
  fclose(f);
}
int main(int argc, char **argv) {
  FILE *f; long sz; unsigned char *p;
  if (argc < 3 || !(f = fopen(argv[1], "rb"))) return 2;
  fseek(f, 0, SEEK_END); sz = ftell(f); rewind(f); p = malloc((size_t)sz); if (fread(p, 1, (size_t)sz, f) != (size_t)sz) return 2; fclose(f);
  if (!fs_open(p, (unsigned long)sz, unz, g_fb)) return 2;
  A.host_gear = 8; A.side.magic = FS_MAGIC; A.side.have = 0x3f; A.side.v[0] = 2240; A.side.v[1] = 62; A.side.v[2] = 92; A.side.v[3] = 104; A.side.v[4] = 212; A.side.v[5] = 36;
  A.tyres.magic = FS_MAGIC; A.tyres.have = 3; { static const int pr[4] = {24, 24, 19, 23}, te[4] = {71, 72, 69, 70}; for (int k = 0; k < 4; k++) { A.tyres.press[k] = (uint16_t)pr[k]; A.tyres.temp[k] = (uint16_t)te[k]; } }
  A.car.model = 4; A.car.paint = 8; A.car.body = kFsPaints[8]; A.car.has_under = 1; A.car.under = 0x96BEFFu; A.car.has_stripe = 1; A.car.stripe = 0xF0F0ECu; A.car.stripe_n = 1; A.car.punit = 1;
  A.boost.magic = FS_MAGIC; { static const char *v[9] = {"1.32", "14.7", "12", "38", "86", "182", "4.1", "92", "2240"}, *u[9] = {"bar", "", "°", "°C", "°C", "bar", "bar", "°C", "rpm"};
    for (int i = 0; i < 9; i++) { snprintf(A.boost.c[i].val, 8, "%s", v[i]); snprintf(A.boost.c[i].unit, 6, "%s", u[i]); A.boost.c[i].signal = (uint8_t)(i == 8 ? 11 : i); A.boost.c[i].frac = (uint8_t)(20 + i * 8); A.boost.c[i].flags = 1; } A.boost.pad[2] = 63; }
  save(argv[2], "boost", FS_TAB_BOOST, 7);
  save(argv[2], "home", FS_TAB_HOME, 4); save(argv[2], "tyres", FS_TAB_TYRES, 7);
  A.opt.magic = FS_MAGIC; A.opt.nsig = 32; A.opt.csel = 5; A.opt.eng = 0; for (int i = 0; i < 9; i++) A.opt.cell[i] = (uint8_t)(i == 8 ? 11 : i);
  { static const char *v[7] = {"bar", "km/h", "°C", "화면 + 알림음", "110 °C", "끔", "1.2 bar"}; for (int i = 0; i < 7; i++) snprintf(A.opt.val[i], 20, "%s", v[i]); }
  save(argv[2], "boost-settings-button", FS_TAB_BOOST, 10); save(argv[2], "rtopt-line", FS_TAB_RTOPT, 3); save(argv[2], "rtopt-cell", FS_TAB_RTOPT, 8 + 8); save(argv[2], "rtopt-value", FS_TAB_RTOPT, 17 + 20);
  save(argv[2], "tyres-settings-button", FS_TAB_TYRES, 10); save(argv[2], "tyopt-line", FS_TAB_TYOPT, 2); save(argv[2], "tyopt-colour", FS_TAB_TYOPT, 5 + 25); save(argv[2], "tyopt-last", FS_TAB_TYOPT, 5 + 61);
  return 0;
}
