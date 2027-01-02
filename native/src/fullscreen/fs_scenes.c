/* The start screen and the seven screens of the full-screen MINI APPS (실시간 · 변속 · 런치 · 고장 코드 · 타이어 · 정비 · 테마), drawn from what the plugin last sent.
 * The same numbers as tools/fullscreen/pack.py (which draws the fixed parts) and the simulator (tools/fullscreen/sim). */
#include <stdio.h>
#include <time.h>
#include "fs_draw.h"
#include "fs_assets.h"
#include "fs_state.h"
#define FS_PAINT_NAMES
#include "fs_paints.h"
#include "../common/ko_names.h"

#define RED 0xE81228u
#define INK 0xFFFFFFu
#define SUB 0xB0B5BDu
#define DIM 0x70757Eu
#define OFFC 0x32353Cu
#define DARK 0x26292Fu
#define OKC 0x40D680u
#define AMB 0xFFA824u
#define BLUE 0x60B0FFu
#define SKY 0x6EC8FFu
#define GOLD 0xFFC83Cu

struct fs_car { int model; uint32_t body, stripe, under; int has_stripe, has_under, punit, tunit, unit_chosen, paint, stripe_n, under_n; };   /* only the body takes a colour */
static struct fs_all { struct fs_boost boost; struct fs_shift shift; struct fs_launch launch; struct fs_codes codes; struct fs_tyres tyres; struct fs_service svc; struct fs_theme theme; struct fs_side side; struct fs_opt opt; struct fs_car car; int odo_km; int host_gear; } A;

static void bar(unsigned seg, int x, int y, int w, int n, int on, uint32_t col, const uint32_t *cols) {
  for (int i = 0; i < n; i++) {
    const int x0 = x + w * i / n;
    if (i < on) fs_put(seg, x0, y, cols ? cols[i] : col, 255); else fs_put(seg + 1, x0, y, OFFC, 255);
  }
}
static void ring(unsigned base, int i, int lit, uint32_t col) { if (lit) fs_put(base + 2 * i, 0, 0, col, 255); else fs_put(base + 2 * i + 1, 0, 0, DARK, 255); }
static uint32_t rpm_col(int i, int n, int shift_at) { const int f = i * 100 / (n - 1); return f < 42 ? SKY : f < 70 ? BLUE : f < shift_at ? AMB : RED; }
static int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

static void scene_boost(void) {
  const struct fs_boost *b = &A.boost;
  const int cx = 708, cy = 238;
  static const int xs[4] = {150, 344, 885, 1079}, ys[2] = {44, 240};
  fs_bg(S_BG_BOOST);
  const struct fs_cellv *hero = &b->c[8];
  const int lit = (hero->flags & 1) ? N_RING_BOOST * hero->frac / 100 : 0;
  for (int i = 0; i < N_RING_BOOST; i++) ring(S_RING_BOOST, i, i < lit, rpm_col(i, N_RING_BOOST, 86));
  fs_text(1, 14, cx, cy - 112, kKoGaugeNames[hero->signal < 32 ? hero->signal : 11][0], DIM, 1, 1);
  fs_text(0, 84, cx, cy - 52, (hero->flags & 1) ? hero->val : "--", INK, 1, 1);
  { char g[8]; const int c = A.host_gear;                 /* 0.9.13: the gear from iDrive itself, the speed from this screen's own reader */
    if (c == 1) snprintf(g, sizeof g, "N"); else if (c == 2) snprintf(g, sizeof g, "R"); else if (c == 3) snprintf(g, sizeof g, "P");
    else if (c >= 5 && c <= 14) snprintf(g, sizeof g, "%d", c - 4); else snprintf(g, sizeof g, "--");
    fs_text(0, 46, cx - 70, cy + 70, g, RED, 1, 1); }
  { char t[12]; const int have = b->pad[2] != 0;
    if (have) snprintf(t, sizeof t, "%d", (int)b->pad[2] - 1); fs_text(0, 46, cx + 62, cy + 66, have ? t : "--", INK, 1, 1); }
  int alert = 0;
  for (int i = 0; i < 8; i++) {
    const struct fs_cellv *c = &b->c[i];
    const int x = xs[(i % 2) + (i < 4 ? 0 : 2)], y = ys[(i / 2) % 2], ok = c->flags & 1;
    alert |= c->flags & 2;
    fs_text(1, 15, x + 14, y + 16, kKoGaugeNames[c->signal < 32 ? c->signal : 0][0], SUB, 0, 0);
    fs_text(0, 54, x + 14, y + 62, ok ? c->val : "--", (c->flags & 2) ? RED : INK, 0, 0);
    if (c->unit[0]) fs_text(1, 15, x + 172, y + 136, c->unit, DIM, 2, 2);
    bar(S_SEG_BOOST_ON, x + 14, y + 150, 158, 10, ok ? (c->frac + 5) / 10 : 0, RED, 0);
  }
  { /* 1.0.5: the way to the settings drawn by us (tools/gauge/fs_xml.py SET_RECT, kInner below); OPTION still opens iDrive's own lists */
    fs_fill(1072, 440, 184, 32, 0x3A3D45u, 255); fs_fill(1073, 441, 182, 30, 0x17191Du, 255); fs_fill(1072, 440, 4, 32, RED, 255);
    fs_text(1, 15, 1164, 456, "게이지 설정", INK, 1, 1);
  }
  { /* the status line as the page itself decides it: warnings off / which warning / all normal */
    const unsigned m = b->pad[1];
    if (m) fs_text(1, 14, cx, cy + 142, (m & 1) ? "● 냉각수 온도 높음" : (m & 2) ? "● 엔진 오일 온도 높음" : "● 유압 낮음", RED, 1, 1);
    else if (b->pad[0]) fs_text(1, 14, cx, cy + 142, "● 경고 꺼짐", DIM, 1, 1);
    else fs_text(1, 14, cx, cy + 142, "● 모든 값 정상", OKC, 1, 1);
    (void)alert;
  }
}

static void scene_shift(void) {
  const struct fs_shift *s = &A.shift;
  const int lim = s->limit > 0 ? s->limit : 6500, have_rpm = s->magic && s->rpm >= 0, have_kmh = s->magic && s->speed >= 0;
  const int over = have_rpm && s->rpm >= lim, n = 15, N = 42;
  char t[96];
  uint32_t cols[42];
  fs_bg(S_BG_SHIFT);
  const int on = have_rpm ? clampi(n - (lim - s->rpm) * 12 / 2000, 0, n) : 0;
  for (int i = 0; i < n; i++) { const int f = i * 100 / (n - 1); ring(S_LIGHTS, i, i < on, over ? RED : f < 40 ? 0xF0F0F0u : f < 74 ? AMB : RED); }
  for (int i = 0; i < N; i++) cols[i] = rpm_col(i, N, lim / 70);
  bar(S_SEG_TACH_ON, 168, 96, 1080, N, have_rpm ? clampi(N * s->rpm / 7000, 0, N) : 0, RED, cols);
  for (int k = 0; k < 8; k++) { t[0] = (char)('0' + k), t[1] = 0; fs_text(0, 15, 168 + 1080 * k / 7, 158, t, k * 1000 < lim ? DIM : RED, 1, 1); }
  fs_put(S_TACH_MARK, 168 + 1080 * lim / 7000, 96, INK, 255);
  fs_put(over ? S_GEAR_BOX_OVER : S_GEAR_BOX, 0, 0, 0, 255);
  { /* the gear: P R N as they are; D / S / M with the number large and the mode named under it; a bare number when the mode is not known */
    const char *g = s->gear, m = g[0];
    if ((m == 'D' || m == 'S' || m == 'M') && g[1]) {
      fs_text(0, 150, 708, 322, g + 1, INK, 1, 1);
      fs_text(0, 15, 708, 408, m == 'D' ? "DRIVE" : m == 'S' ? "SPORT" : "MANUAL", m == 'D' ? SUB : RED, 1, 1);
    } else fs_text(0, 150, 708, 322, g[0] ? g : "-", INK, 1, 1);
  }
  if (have_kmh) snprintf(t, sizeof t, "%d", (int)s->speed); else snprintf(t, sizeof t, "--");
  { const int e = fs_text(0, 118, 168, 250, t, have_kmh ? INK : DIM, 0, 0); fs_text(1, 20, e + 12, 358, s->kmh ? "km/h" : "mph", DIM, 0, 2); }
  bar(S_SEG_SPEED_ON, 168, 398, 394, 16, have_kmh ? clampi(16 * s->speed / 250, 0, 16) : 0, RED, 0);
  if (have_rpm) snprintf(t, sizeof t, "%d", (int)s->rpm); else snprintf(t, sizeof t, "--");
  fs_text(0, 104, 854, 250, t, over ? RED : have_rpm ? INK : DIM, 0, 0);
  for (int i = 0; i < 5; i++) {
    const int v = 5000 + i * 500;
    fs_put(v == lim ? S_BTN60_ON : S_BTN60, 930 + i * 66, 366, 0, 255);
    snprintf(t, sizeof t, "%d", v); fs_text(0, 15, 960 + i * 66, 383, t, v == lim ? INK : SUB, 1, 1);
  }
  if (over) fs_text(1, 13, 1248, 418, "변속!", RED, 2, 2);
  else if (have_rpm) { snprintf(t, sizeof t, "%d rpm 남음", lim - (int)s->rpm); fs_text(1, 13, 1248, 418, t, AMB, 2, 2); }
}

static void scene_launch(void) {
  const struct fs_launch *l = &A.launch;
  const int cx = 708, cy = 250, hi = l->mode ? 200 : 100, lo = l->mode ? 100 : 0;
  const uint32_t col = l->state == 0 ? OKC : l->state == 1 ? AMB : l->state == 3 ? GOLD : RED;
  static const char *const msg[4] = {"● 준비됨 — 정지 상태에서 출발하세요", "● 측정 중", "● 완료", "★ 신기록!"};
  char t[96];
  fs_bg(S_BG_LAUNCH);
  if (l->mode) { fs_put(S_BTN_MODE1_OFF, 150, 40, 0, 255); fs_put(S_BTN_MODE2_ON, 310, 40, 0, 255); }
  fs_text(1, 18, cx, 62, msg[l->state & 3], col, 1, 1);
  const int frac = clampi((l->speed10 / 10 - lo) * 100 / (hi - lo), 0, 100), onN = 14 * frac / 100;
  for (int i = 0; i < 14; i++) { ring(S_RING_LAUNCH, i, l->state && i < onN, col); ring(S_RING_LAUNCH, 14 + i, l->state && i < onN, col); }
  snprintf(t, sizeof t, "%d.%02d", (int)(l->ms / 1000), (int)(l->ms % 1000 / 10));
  fs_text(0, 150, cx - 20, cy - 8, t, l->state >= 2 ? col : INK, 1, 1);
  if (l->best_ms > 0 && l->state) {
    const int d = l->ms - l->best_ms, ad = d < 0 ? -d : d;
    if (l->state == 1) snprintf(t, sizeof t, "최고 기록까지  %s%d.%02d 초", d < 0 ? "−" : "+", ad / 1000, ad % 1000 / 10);
    else snprintf(t, sizeof t, "최고 기록 %d.%02d 초", (int)(l->best_ms / 1000), (int)(l->best_ms % 1000 / 10));
    fs_text(1, 15, cx, cy + 92, t, d <= 0 ? OKC : AMB, 1, 1);
  }
  snprintf(t, sizeof t, "%d", (int)(l->speed10 / 10));
  { const int e = fs_text(0, 96, 168, 150, t, INK, 0, 0); fs_text(1, 18, e + 10, 236, "km/h", DIM, 0, 2); }
  if (l->best_ms > 0) { snprintf(t, sizeof t, "%d.%02d", (int)(l->best_ms / 1000), (int)(l->best_ms % 1000 / 10)); fs_text(0, 44, 1248, 184, t, GOLD, 2, 2); }
  else fs_text(0, 44, 1248, 184, "--", GOLD, 2, 2);
  for (int i = 0; i < 3; i++) {
    if (l->rec_ms[i] > 0) snprintf(t, sizeof t, "%d.%02d", (int)(l->rec_ms[i] / 1000), (int)(l->rec_ms[i] % 1000 / 10)); else snprintf(t, sizeof t, "--");
    fs_text(0, 30, 1248, 248 + i * 56, t, INK, 2, 2);
  }
  { uint32_t cols[40]; for (int i = 0; i < 40; i++) cols[i] = col; bar(S_SEG_LAUNCH_ON, 150, 416, 1116, 40, l->state ? 40 * frac / 100 : 0, col, cols); }
  snprintf(t, sizeof t, "%d km/h", hi); fs_text(0, 14, 1266, 452, t, DIM, 2, 0);
}

static void scene_codes(void) {
  const struct fs_codes *c = &A.codes;
  char t[96];
  int now = 0, pend = 0, stored = 0;
  fs_bg(S_BG_CODES);
  for (int i = 0; i < c->nrows && i < 4; i++) now += c->row[i].st == 1, pend += c->row[i].st == 2, stored += c->row[i].st == 3;
  /* c->pad (12/31): 0 not read yet, 1 reading, 2 read, 3 failed - "0" stands there only after a read that gave no code */
  const int st = c->magic ? c->pad : 0;
  if (st == 2) { snprintf(t, sizeof t, "%d", (int)c->count); const int e = fs_text(0, 110, 168, 96, t, c->count ? RED : OKC, 0, 0); fs_text(1, 24, e + 12, 186, "건", SUB, 0, 2); }
  else fs_text(0, 110, 168, 96, st == 1 ? "…" : "–", st == 3 ? RED : st == 1 ? AMB : DIM, 0, 0);
  { const int v[3] = {now, pend, stored}; for (int i = 0; i < 3; i++) { snprintf(t, sizeof t, "%d", v[i]); fs_text(0, 22, 368, 258 + i * 40, t, INK, 2, 2); } }
  fs_text(1, 12, 168, 380, st == 2 ? c->status : "", DIM, 0, 0);
  for (int i = 0; i < 4; i++) {
    const int y = 44 + i * 80, x = 398, w = 868;
    if (i >= c->nrows) { if (i == 0 && st != 2) fs_text(1, 18, x + w / 2, y + 35, c->status[0] ? c->status : "'엔진 코드 읽기'를 누르세요", st == 3 ? RED : st == 1 ? AMB : SUB, 1, 1);
      else fs_text(1, 18, x + w / 2, y + 35, i == 0 && !c->count ? "저장된 고장 코드 없음" : "—", 0x3C4048u, 1, 1);
      continue; }
    const struct fs_coderow *r = &c->row[i];
    if (r->st == 1) fs_put(S_ROW_HOT, x, y, 0, 255);
    fs_put(S_ROW_TAB, x, y, 0, 255);
    fs_text(0, 30, x + 18, y + 35, r->code, INK, 0, 1);
    fs_text(1, 18, x + 170, y + 35, r->desc, INK, 0, 1);
    fs_put(r->st == 1 ? S_CHIP_NOW : r->st == 2 ? S_CHIP_PEND : S_CHIP_STORED, x + w - 16, y + 20, 0, 255);
  }
}

/* tyre values in the unit chosen in the tyre screen's options. The car gives bar x 10 and degC; limits and colours stay in bar. */
static const char *const kPressUnit[3] = {"bar", "psi", "kPa"};
static void press_text(char *t, size_t n, int bar10, int unit) {
  if (unit == 1) snprintf(t, n, "%d", (bar10 * 145038 + 50000) / 100000);       /* 1 bar = 14.5038 psi */
  else if (unit == 2) snprintf(t, n, "%d", bar10 * 10);
  else snprintf(t, n, "%d.%d", bar10 / 10, bar10 % 10);
}
static void temp_text(char *t, size_t n, int c, int f) { if (f) snprintf(t, n, "%d°F", (c * 9 + (c < 0 ? -2 : 2)) / 5 + 32); else snprintf(t, n, "%d°C", c); }
/* the car seen from above: light under it, wheels (clear of the body: they are what the tyre screen is about), body and stripes in
   the chosen colours, cabin, lamps. rim: the four wheels' colours, 0 = plain */
static void car_picture(int cx, int cy, const uint32_t *rim) {
  const struct fs_car *car = &A.car;
  const int m = car->model >= 0 && car->model < 5 ? car->model : 0, base = kCars[m].body;
  const int cw = kCars[m].wid, ch = kCars[m].len, top = cy - ch / 2 + 4, dx = cx - cw / 2 - kCars[m].pad, dy = top - kCars[m].pad;
  if (car->has_under) fs_put(base + 4, dx, dy, car->under, 255);
  for (int k = 0; k < 4; k++) {
    const int tx = cx + ((k & 1) ? 1 : -1) * (kCars[m].bw / 2 - 1), tyy = top + ch * (k < 2 ? 19 : 80) / 100;
    fs_put(S_WHEEL, tx, tyy, 0, 255); fs_put(S_WHEEL_RIM, tx, tyy, rim ? rim[k] : DIM, 255);
  }
  fs_put(base, dx, dy, car->body, 255);
  if (car->has_stripe) fs_put(base + 1, dx, dy, car->stripe, 255);
  fs_put(base + 2, dx, dy, 0, 255); fs_put(base + 3, dx, dy, 0, 255);
}
static void scene_tyres(void) {
  const struct fs_tyres *ty = &A.tyres;
  const struct fs_car *car = &A.car;
  static const int cellx[4] = {150, 790, 150, 790}, celly[4] = {44, 44, 250, 250};
  static const unsigned rings[4] = {S_RING_FL, S_RING_FR, S_RING_RL, S_RING_RR};
  static const int rn[4] = {N_RING_FL, N_RING_FR, N_RING_RL, N_RING_RR};
  static const char *const nm[4] = {"앞 왼쪽", "앞 오른쪽", "뒤 왼쪽", "뒤 오른쪽"};
  const int cx = 600, cy = 236, have = ty->have & 1, pu = (!car->unit_chosen && have && ty->pad[0] == 1) ? 1   /* nothing chosen yet: the unit the car itself is set to */
      : car->punit >= 0 && car->punit < 3 ? car->punit : 0, tu = car->tunit ? 1 : 0;
  int low[4], nlow = 0, first = -1, mn = 9999, tsum = 0;
  uint32_t col[4];
  char t[96];
  fs_bg(S_BG_TYRES);
  for (int k = 0; k < 4; k++) {
    low[k] = have && ty->press[k] < 20; col[k] = !have ? DIM : low[k] ? RED : OKC;
    if (low[k]) { nlow++; if (first < 0) first = k; }
    if (have && ty->press[k] < mn) mn = ty->press[k];
    tsum += (int)ty->temp[k] - 40;
    for (int i = 0; i < rn[k]; i++) ring(rings[k], i, have, col[k]);
  }
  car_picture(cx, cy, col);
  { /* 1.0.4: the way to the settings drawn by us (tools/gauge/fs_xml.py SET_RECT, kInner below); OPTION still opens iDrive's own list */
    fs_fill(1072, 440, 184, 32, 0x3A3D45u, 255); fs_fill(1073, 441, 182, 30, 0x17191Du, 255); fs_fill(1072, 440, 4, 32, RED, 255);
    fs_text(1, 15, 1164, 456, "타이어 설정", INK, 1, 1);
  }
  for (int k = 0; k < 4; k++) {
    const int x = cellx[k], y = celly[k], w = 262;
    if (low[k]) { fs_put(S_TYRE_LOW, x, y, 0, 255); fs_text(1, 17, x + 16, y + 16, nm[k], SUB, 0, 0); fs_text(1, 17, x + w - 16, y + 16, "낮음", RED, 2, 0); }
    if (!have) snprintf(t, sizeof t, "--");
    else if (pu == 1 && ty->pad[0] == 1) snprintf(t, sizeof t, "%d", (int)ty->raw[k] / 10);   /* the car's own psi, cut as its screen cuts it (355 -> 35) */
    else press_text(t, sizeof t, ty->press[k], pu);
    { const int big = pu == 2 ? 62 : 78;   /* kPa is three digits: a smaller size keeps the unit clear of the temperature */
      const int e = fs_text(0, big, x + 16, y + 44 + (78 - big) * 4 / 5, t, INK, 0, 0); fs_text(1, 19, e + 6, y + 118, kPressUnit[pu], SUB, 0, 2); }
    if (have && (ty->have & 2)) temp_text(t, sizeof t, (int)ty->temp[k] - 40, tu); else snprintf(t, sizeof t, "--%s", tu ? "°F" : "°C");
    fs_text(0, 24, x + w - 16, y + 120, t, INK, 2, 2);
    bar(S_SEG_TYRE_ON, x + 16, y + 142, 230, 12, have ? clampi(12 * ((int)ty->press[k] - 15) / 20, 0, 12) : 0, col[k], 0);
  }
  const int sx = 1072;
  if (!have) fs_text(1, 18, sx + 16, 100, "값 없음", DIM, 0, 0);
  else if (nlow) { fs_text(1, 20, sx + 16, 92, nlow > 1 ? "여러 바퀴" : nm[first], RED, 0, 0); fs_text(1, 20, sx + 16, 120, "공기압 낮음", RED, 0, 0); }
  else fs_text(1, 22, sx + 16, 100, "모두 정상", OKC, 0, 0);
  if (have) {
    const int fr = ((int)ty->press[0] + ty->press[1] - ty->press[2] - ty->press[3]) / 2, l1 = (int)ty->press[0] - ty->press[1], l2 = (int)ty->press[2] - ty->press[3];
    const int afr = fr < 0 ? -fr : fr, a1 = l1 < 0 ? -l1 : l1, a2 = l2 < 0 ? -l2 : l2, lr = a1 > a2 ? a1 : a2;
    press_text(t, sizeof t, mn, pu); fs_text(0, 26, sx + 178, 202, t, mn < 20 ? RED : INK, 2, 2);
    press_text(t, sizeof t, afr, pu); fs_text(0, 26, sx + 178, 258, t, afr > 3 ? AMB : INK, 2, 2);
    press_text(t, sizeof t, lr, pu); fs_text(0, 26, sx + 178, 314, t, lr > 3 ? AMB : INK, 2, 2);
    if (ty->have & 2) { temp_text(t, sizeof t, tsum / 4, tu); fs_text(0, 26, sx + 178, 370, t, INK, 2, 2); }
  }
  fs_text(1, 13, sx + 16, 402, pu == 1 ? "기준 32–41 psi" : pu == 2 ? "기준 220–280 kPa" : "기준 2.2–2.8 bar", SUB, 0, 0);
}

/* BMW's service item numbers (the numbers are the car's; the wording is ours) */
static const char *svc_name(unsigned id) {
  switch (id) {
  case 0x01: return "엔진 오일"; case 0x02: return "앞 브레이크 패드"; case 0x03: return "브레이크액"; case 0x06: return "뒤 브레이크 패드";
  case 0x07: return "매연 필터"; case 0x0A: return "점화 플러그"; case 0x0D: return "요소수"; case 0x11: return "차량 점검"; case 0x64: return "차량 점검";
  case 0x20: return "법정 검사"; case 0x21: return "배출가스 검사"; case 0x23: return "변속기 오일"; case 0x05: return "서비스 패키지";
  }
  return "기타 항목";
}
static void km_text(char *t, size_t n, int km) { if (km >= 1000) snprintf(t, n, "%d,%03d km", km / 1000, km % 1000); else snprintf(t, n, "%d km", km); }
/* How far away an item is, in months: by its date, by its distance (1,500 km taken as a month), the nearer of the two.
   9999 = the car gave neither (0.9.8 chose such an item, a brake pad with no value, as "next"). */
static int svc_months(const struct fs_svcitem *it) {
  int m = 9999;
  if (it->year) { const time_t now = time(0) + 9 * 3600; const int nowm = (int)(1970 + now / 31556952) * 12 + (int)(now % 31556952 / 2629746);
    m = (int)it->year * 12 + (int)it->month - 1 - nowm; }
  if (it->km >= 0 && it->km / 1500 < m) m = it->km / 1500;
  return m;
}
static const struct fs_svcitem *svc_next(void) {   /* the item that comes due first: flagged ones, then the nearest */
  const struct fs_service *v = &A.svc; const struct fs_svcitem *b = 0;
  for (int i = 0; i < v->count && i < 8; i++) {
    const struct fs_svcitem *it = &v->it[i];
    if (svc_months(it) == 9999 && !it->soon) continue;
    if (!b || it->soon > b->soon || (it->soon == b->soon && svc_months(it) < svc_months(b))) b = it;
  }
  return b;
}
static void scene_service(void) {
  const struct fs_service *v = &A.svc; char t[96];
  fs_bg(S_BG_SERVICE);
  const struct fs_svcitem *nx = v->state == 2 ? svc_next() : 0;
  if (nx) {
    fs_text(1, 30, 168, 96, svc_name(nx->id), nx->soon ? AMB : INK, 0, 0);
    if (nx->km >= 0) { if (nx->km >= 1000) snprintf(t, sizeof t, "%d,%03d", nx->km / 1000, nx->km % 1000); else snprintf(t, sizeof t, "%d", (int)nx->km); int big = 84;   /* car 12/31 22:36: "15,830" at 84 ran past the cell (its km stood on the list) - the largest size at which the number and its km stay inside */
      /* owner: sized for a five-digit number - the same size for every number up to "88,888", smaller only for a longer one */
      while (big > 40 && 168 + fs_text_w(0, big, "88,888") + 10 + fs_text_w(1, 22, "km") > 434) big -= 2;
      while (big > 40 && 168 + fs_text_w(0, big, t) + 10 + fs_text_w(1, 22, "km") > 434) big -= 2;
      const int e = fs_text(0, big, 168, 150 + (84 - big) * 3 / 4, t, INK, 0, 0); fs_text(1, 22, e + 10, 222, "km", SUB, 0, 2); }
    if (nx->year) { snprintf(t, sizeof t, nx->km >= 0 ? "또는 %d년 %d월" : "%d년 %d월", (int)nx->year, (int)nx->month); fs_text(1, nx->km >= 0 ? 17 : 30, 168, nx->km >= 0 ? 250 : 160, t, nx->km >= 0 ? SUB : INK, 0, 0); }
  } else fs_text(1, 20, 168, 110, v->state == 1 ? "읽는 중…" : v->state == 3 ? "차가 답하지 않음" : "아직 읽지 않음", v->state == 3 ? RED : DIM, 0, 0);
  if (A.odo_km > 0) { km_text(t, sizeof t, A.odo_km); fs_text(0, 22, 432, 330, t, INK, 2, 2); }
  if (v->when[0]) fs_text(0, 22, 432, 370, v->when, INK, 2, 2);
  for (int i = 0; i < 6; i++) {
    const int x = 462, y = 44 + i * 58, w = 804;
    if (v->state != 2 || i >= v->count) { fs_text(1, 18, x + w / 2, y + 25, "—", 0x3C4048u, 1, 1); continue; }
    const struct fs_svcitem *it = &v->it[i]; const uint32_t c = it->soon ? AMB : it->frac == 0xFF ? 0x4A4E56u : OKC;
    if (it->soon) fs_put(S_SVC_SOON, x, y, 0, 255);
    fs_dot((x + 22) * 16, (y + 25) * 16, 6 * 16, c); fs_text(1, 18, x + 42, y + 25, svc_name(it->id), INK, 0, 1);
    bar(S_SEG_SVC_ON, x + 270, y + 18, 200, 10, it->frac == 0xFF ? 0 : clampi(it->frac, 0, 10), c, 0);   /* 0xFF: the car gave nothing for it */
    if (it->km >= 0) { km_text(t, sizeof t, it->km); fs_text(0, 22, x + 620, y + 25, t, INK, 2, 1); } else fs_text(0, 22, x + 620, y + 25, "–", DIM, 2, 1);
    if (it->year) { snprintf(t, sizeof t, "%d년 %d월", (int)it->year, (int)it->month); fs_text(1, 16, x + w - 18, y + 25, t, SUB, 2, 1); } else fs_text(1, 16, x + w - 18, y + 25, "—", DIM, 2, 1);
  }
}

/* the iDrive screen themes (12/31): 0 the car's own pictures, then the seven of tools/theme/make_themes.py, in that order */
/* the four season pictures are named by their colour (owner 12/31); their files are still spring, summer, autumn, winter */
static const char *const kThemeName[FS_THEME_COUNT] = {"순정", "GP", "테일러드", "핑크", "아쿠아", "오렌지", "아이스 블루", "코랄"};
static int theme_applied(void) { return A.theme.magic && A.theme.applied < FS_THEME_COUNT ? A.theme.applied : 0; }
/* the themes that get a card: the factory one, the ones whose file is on the car, and the applied one (bit k = theme k) */
static int theme_shown(void) { return (A.theme.magic ? A.theme.avail : 0xff) | 1 | 1 << theme_applied(); }
/* where theme k's card stands: the cards are side by side from the left, without gaps for the themes that are not there */
static int theme_card_x(int k) { int slot = 0; const int m = theme_shown(); for (int i = 0; i < k; i++) slot += m >> i & 1; return 150 + slot * 140; }   /* eight cards of 130 (12/31: coral) */

/* the start screen: six tiles, each with its picture, name and one live line, and at the right the tall theme tile (sel 6) */
/* the factory card's two small pictures (12/31 19:35): the car's own background, read and shrunk on the car by the screen
   program (fs_png.h) - not in our package. [0] normal, [1] sport; the card 114x43, the start screen's theme tile 248x93.
   Without them (another iDrive version's file names, a picture that does not read) the card keeps its text. */
static uint32_t g_fact_card[2][114 * 43], g_fact_tile[2][248 * 93];
static int g_fact_have;
static void fs_blit(const uint32_t *px, int w, int h, int dx, int dy) {
  for (int y = 0; y < h; y++) {
    if (dy + y < 0 || dy + y >= FS_H) continue;
    for (int x = 0; x < w; x++) if (dx + x >= 0 && dx + x < FS_W) F.fb[(dy + y) * FS_W + dx + x] = px[y * w + x] & 0xFFFFFFu;
  }
}

/* the start screen's top line, between the title and the hint (1.0.3, owner 1/2: "the start screen should keep reading too"):
   the car's live values from iDrive's own car data - the same ones as a screen's left column, nothing is asked of the engine.
   6 = the gear, 0..5 = fs_side.v. The words are ones the font already has (tools/fullscreen/pack.py charset). */
static void home_live(void) {
  static const char *const nm[5] = {"기어", "속도", "RPM", "냉각수", "오일"}, *const un[5] = {"", "km/h", "", "°C", "°C"};
  static const signed char what[5] = {6, 1, 0, 2, 3};
  for (int i = 0; i < 5; i++) {
    const int k = what[i], x = 292 + i * 152; char t[12]; uint32_t col = INK; int e;
    snprintf(t, sizeof t, "--");
    if (k == 6) {
      const int c = A.host_gear; col = RED;
      if (c == 1) snprintf(t, sizeof t, "N"); else if (c == 2) snprintf(t, sizeof t, "R"); else if (c == 3) snprintf(t, sizeof t, "P");
      else if (c >= 5 && c <= 14) snprintf(t, sizeof t, "%d", c - 4);
    } else if (A.side.magic && (A.side.have >> k & 1)) snprintf(t, sizeof t, "%d", (int)A.side.v[k]);
    const int none = t[0] == '-' && t[1] == '-';
    e = x + fs_text_w(1, 13, nm[i]) + 8; fs_text(1, 13, x, 42, nm[i], DIM, 0, 1);
    fs_text(0, 24, e, 42, t, none ? DIM : col, 0, 1); e += fs_text_w(0, 24, t) + 5;
    if (un[i][0] && !none) fs_text(1, 12, e, 45, un[i], DIM, 0, 1);
  }
}

static void scene_home(int sel) {
  static const char *nm[6] = {"실시간", "변속", "런치", "고장 코드", "타이어", "정비"};
  static const char *wheel[4] = {"앞 왼쪽", "앞 오른쪽", "뒤 왼쪽", "뒤 오른쪽"};
  char t[96];
  fs_bg(S_BG_HOME);
  home_live();
  for (int i = 0; i < 6; i++) {
    const int x = 40 + (i % 3) * 304, y = 88 + (i / 3) * 184, on = i == sel; uint32_t c = SUB;
    if (on) fs_put(S_TILE_ON, x, y, 0, 255);
    fs_put(S_ICON_0 + i, x + 50, y + 80, on ? INK : SUB, 255);
    fs_text(1, 24, x + 100, y + 60, nm[i], on ? INK : 0xD8DBE0u, 0, 1);
    t[0] = 0;
    switch (i) {
    case 0: if (A.boost.magic && (A.boost.c[0].flags & 1)) snprintf(t, sizeof t, "%s %s", A.boost.c[0].val, A.boost.c[0].unit); break;
    case 1: if (A.shift.magic) snprintf(t, sizeof t, "기어 %s · 알림 %d", A.shift.gear[0] ? A.shift.gear : "--", (int)A.shift.limit); break;
    case 2: if (A.launch.magic && A.launch.best_ms > 0) snprintf(t, sizeof t, "최고 %d.%02d 초", (int)A.launch.best_ms / 1000, (int)A.launch.best_ms % 1000 / 10); break;
    case 3: if (A.codes.magic && A.codes.pad == 2) {   /* only after a read (12/31) */ if (A.codes.count) { snprintf(t, sizeof t, "%d건 저장됨", (int)A.codes.count); c = RED; } else { snprintf(t, sizeof t, "없음"); c = OKC; } } break;
    case 4: if (A.tyres.magic && (A.tyres.have & 1)) { int n = 0, f = -1; for (int k = 0; k < 4; k++) if (A.tyres.press[k] < 20) { n++; if (f < 0) f = k; }
        if (n > 1) { snprintf(t, sizeof t, "%d개 바퀴 낮음", n); c = RED; } else if (n) { snprintf(t, sizeof t, "%s 낮음", wheel[f]); c = RED; } else { snprintf(t, sizeof t, "모두 정상"); c = OKC; } } break;
    default: if (A.svc.magic && A.svc.state == 2) { const struct fs_svcitem *nx = svc_next(); if (nx) { char k[24]; if (nx->km >= 0) { km_text(k, sizeof k, nx->km); snprintf(t, sizeof t, "%s %s", svc_name(nx->id), k); } else snprintf(t, sizeof t, "%s %d년 %d월", svc_name(nx->id), (int)nx->year, (int)nx->month); c = nx->soon ? AMB : SUB; } } break;
    }
    fs_text(1, 15, x + 100, y + 98, t[0] ? t : "—", t[0] ? c : DIM, 0, 1);
  }
  { const int x = 952, y = 88, on = sel == 6, ap = theme_applied();
    if (on) fs_put(S_TILE_THEME_ON, x, y, 0, 255);
    fs_put(S_ICON_6, x + 46, y + 42, on ? INK : SUB, 255);
    fs_text(1, 24, x + 92, y + 32, "테마", on ? INK : 0xD8DBE0u, 0, 1);
    fs_text(1, 13, x + 92, y + 58, "iDrive 화면 테마", SUB, 0, 1);
    if (ap == 0 && g_fact_have) { fs_blit(g_fact_tile[0], 248, 93, x + 20, y + 90); fs_blit(g_fact_tile[1], 248, 93, x + 20, y + 207); }
    else { fs_put(S_THUMB_N_0 + 2 * ap, x + 20, y + 90, 0, 255); fs_put(S_THUMB_N_0 + 2 * ap + 1, x + 20, y + 207, 0, 255); }
    fs_dot((x + 27) * 16, (y + 324) * 16, 6 * 16, OKC); fs_text(1, 20, x + 44, y + 324, kThemeName[ap], INK, 0, 1);
    fs_text(1, 13, x + 268, y + 324, "적용됨", OKC, 2, 1);
  }
}

/* the theme screen: eight cards (the pictures are in the background), which is applied, which is picked, and what the last press did */
static void scene_theme(void) {
  static const char *const about[FS_THEME_COUNT] = {
    "차가 처음부터 가지고 있던 그림으로 되돌립니다.",
    "포지드 카본과 빨간 띠의 각진 바탕. 메인 화면 가운데 틀은 위아래에 막대가 든 카드 모양.",
    "남색 헤링본 원단에 양옆 줄무늬 띠. 가운데 틀은 스티치를 두른 둥근 네모.",
    "짙은 자줏빛 바탕에 분홍 빛줄기와 꽃잎. 가운데 틀은 리본이 감긴 원. 상태 줄, 아이콘, 색도 맞춥니다.",
    "물속 같은 청록빛 바탕. 가운데 틀은 물이 두른 원과 퍼지는 물결. 상태 줄, 아이콘, 색도 맞춥니다.",
    "짙은 주황빛 바탕에 금빛 빛줄기. 가운데 틀은 잔가지를 두른 원. 상태 줄, 아이콘, 색도 맞춥니다.",
    "짙은 남색 바탕에 오로라 빛과 서리. 가운데 틀은 얼음 결정을 두른 육각. 상태 줄, 아이콘, 색도 맞춥니다.",
    "어두운 바탕에 코랄빛 리본. 가운데 틀은 물결치는 판 모양. 상태 줄, 아이콘, 색도 코랄빛으로 맞춥니다.",
  };
  const struct fs_theme *th = &A.theme;
  const int ap = theme_applied(), pk0 = th->magic && th->picked < FS_THEME_COUNT ? th->picked : ap, pk = (theme_shown() >> pk0 & 1) ? pk0 : ap, st = th->magic ? th->state : 0;
  const int shown = theme_shown(), avail = th->magic ? (th->avail | 1) : 0xff;
  const char *l1 = "", *l2 = ""; uint32_t col = INK; char t[160];
  fs_bg(S_BG_THEME);
  for (int i = 0; i < FS_THEME_COUNT; i++) {
    const int x = theme_card_x(i);
    if (!(shown >> i & 1)) continue;
    fs_put(S_CARD, x, 86, 0, 255);
    if (i == 0 && g_fact_have) { fs_blit(g_fact_card[0], 114, 43, x + 8, 99); fs_blit(g_fact_card[1], 114, 43, x + 8, 152); }
    else { fs_put(S_TCARD_N_0 + 2 * i, x + 8, 99, 0, 255); fs_put(S_TCARD_N_0 + 2 * i + 1, x + 8, 152, 0, 255); }
    fs_text(1, 18, x + 65, 226, kThemeName[i], INK, 1, 1);
    if (i == pk) fs_put(S_CARD_ON, x, 86, 0, 255);
    if (i == ap) { fs_dot((x + 36) * 16, 258 * 16, 5 * 16, OKC); fs_text(1, 13, x + 48, 258, "적용됨", OKC, 0, 1); }
    else if (i == pk) fs_text(1, 13, x + 65, 258, "고름", RED, 1, 1);
  }
  if (shown == 1) fs_text(1, 15, 330, 184, "설치된 테마가 없습니다. 설치 앱에서 게이지를 설치할 때 테마를 골라 주세요.", DIM, 0, 1);
  if (st == 1) { snprintf(t, sizeof t, "바꾸는 중…"); l1 = "그림을 바꾸고 있습니다. 끝날 때까지 시동을 끄지 마세요."; col = AMB; }
  else if (st == 2) { snprintf(t, sizeof t, "%s 테마를 적용했습니다", kThemeName[ap]); l1 = "'iDrive 다시 시작'을 누르거나 시동을 껐다 켜면 새 그림이 보입니다."; l2 = "차의 원래 그림은 보관해 두었습니다. 화면이 제대로 켜지지 않으면 스스로 순정으로 돌아갑니다."; col = OKC; }
  else if (st == 3) { snprintf(t, sizeof t, "순정으로 되돌렸습니다"); l1 = "'iDrive 다시 시작'을 누르거나 시동을 껐다 켜면 차의 원래 그림이 보입니다."; col = OKC; }
  /* the restart button (owner 12/31 19:12): iDrive's screen program only, standing still in P, a second press to do it */
  else if (st == 5) { snprintf(t, sizeof t, "iDrive 화면을 다시 시작할까요?"); l1 = "한 번 더 누르면 화면이 잠깐 꺼졌다 켜집니다. 그동안 음악과 CarPlay · 안드로이드 오토가 끊길 수 있습니다."; l2 = "그만두려면 다이얼을 돌리거나 다른 버튼을 누르세요."; col = AMB; }
  else if (st == 6) { snprintf(t, sizeof t, "iDrive 화면을 다시 시작합니다…"); l1 = "화면이 잠깐 꺼졌다 켜집니다."; col = AMB; }
  else if (st == 7) {      /* code = the gear value x 1000 + the speed (999 = the car has not told it): which value kept it from starting */
    static char why[96]; const int g = (int)th->code / 1000, v = (int)th->code % 1000;
    snprintf(t, sizeof t, "지금은 다시 시작할 수 없습니다"); l1 = "차를 세우고 기어를 P(수동은 중립)에 둔 뒤 다시 눌러 주세요.";
    if (v == 999) snprintf(why, sizeof why, "차가 알려 준 값: 기어 %d · 속도 없음 (P 는 3, 중립은 1, 0 은 값 없음)", g); else snprintf(why, sizeof why, "차가 알려 준 값: 기어 %d · 속도 %d km/h (P 는 3, 중립은 1, 0 은 값 없음)", g, v);
    l2 = why; col = RED; }
  else if (st == 4) {
    col = RED;
    if (th->code == 30) { snprintf(t, sizeof t, "이 차의 iDrive 버전에는 맞지 않습니다"); l1 = "그림 파일이 이 테마와 달라서 아무것도 바꾸지 않았습니다."; }
    else if (th->code == 19) { snprintf(t, sizeof t, "일부 그림을 되돌리지 못했습니다 (코드 19)"); l1 = "'순정으로 되돌리기'를 한 번 더 눌러 주세요."; }
    else if (th->code == 18) { snprintf(t, sizeof t, "보관해 둔 순정 그림 일부가 없습니다 (코드 18)"); l1 = "남아 있는 그림만 되돌렸습니다."; }
    else if (th->code == 12) { snprintf(t, sizeof t, "%s 테마는 설치되어 있지 않습니다", kThemeName[pk]); l1 = "설치 앱에서 이 테마를 골라 다시 설치해 주세요."; col = AMB; }
    else if (th->code == 90) { snprintf(t, sizeof t, "다시 시작 명령을 보내지 못했습니다"); l1 = "시동을 껐다 켜면 새 그림이 보입니다."; }
    else if (th->code == 14) { snprintf(t, sizeof t, "차의 저장 공간에 쓸 수 없습니다 (코드 14)"); l1 = "아무것도 바꾸지 않았습니다."; }
    else { snprintf(t, sizeof t, "바꾸지 못했습니다 (코드 %d)", (int)th->code); l1 = "차의 그림은 그대로입니다."; }
  } else {
    snprintf(t, sizeof t, "%s", kThemeName[pk]); l1 = about[pk];
    l2 = pk == ap ? "지금 적용되어 있습니다." : !(avail >> pk & 1) ? "설치되어 있지 않습니다. 설치 앱에서 이 테마를 골라 다시 설치해 주세요." : pk ? "'이 테마 적용'을 누르면 바꿉니다. 다시 시동하면 보입니다." : "'순정으로 되돌리기'를 누르면 되돌립니다. 다시 시동하면 보입니다.";
  }
  fs_text(1, 20, 168, 328, t, col, 0, 1); fs_text(1, 15, 168, 358, l1, SUB, 0, 1); fs_text(1, 14, 168, 381, l2, DIM, 0, 1);
}

/* the left column under the home button: the car's live values this screen does not already show large.
   The cells and their names are in the background (tools/fullscreen/gp.py SIDE, the same order): 0..5 = fs_side.v, 6 = the gear. */
static void fs_side_column(int tab) {
  static const signed char kSide[FS_TABS][5] = {{0, 4, 5, 2, 3}, {4, 5, 2, 3, -1}, {6, 1, 0, 2, 3}, {6, 1, 0, 2, 3}, {6, 1, 0, 2, 3}, {6, 1, 0, 2, 3}, {6, 1, 0, 2, 3}};
  for (int i = 0; i < 5; i++) {
    const int k = kSide[tab][i], y = 72 + i * 78; char t[12]; uint32_t col = INK;
    if (k < 0) continue;
    snprintf(t, sizeof t, "--");
    if (k == 6) {
      const int c = A.host_gear; col = RED;
      if (c == 1) snprintf(t, sizeof t, "N"); else if (c == 2) snprintf(t, sizeof t, "R"); else if (c == 3) snprintf(t, sizeof t, "P");
      else if (c >= 5 && c <= 14) snprintf(t, sizeof t, "%d", c - 4);
    } else if (A.side.magic && (A.side.have >> k & 1)) snprintf(t, sizeof t, "%d", (int)A.side.v[k]);
    fs_text(0, t[0] == '-' && t[1] == '-' ? 24 : 30, 70, y + 45, t, t[0] == '-' && t[1] == '-' ? DIM : col, 1, 1);
  }
}

/* 1.0.4: the tyre settings drawn by us (before: iDrive's own lists, which the picture had to step aside for). sel = the place the
   controller's cursor stands on: 0..4 the lines (a press takes the next value), 5.. the body colours (a press takes that one).
   The places are tools/gauge/fs_xml.py's OPT_RECTS. BACK leaves. */
enum { OPT_LINES = 5, OPT_COLS = 11, OPT_X = 372, OPT_Y = 96, OPT_STEP = 50, OPT_SW = 42, OPT_LX = 40, OPT_LY = 74, OPT_LW = 300, OPT_LH = 58, OPT_LSTEP = 68 };
static void frame(int x, int y, int w, int h, int t, uint32_t c) { fs_fill(x, y, w, t, c, 255); fs_fill(x, y + h - t, w, t, c, 255); fs_fill(x, y, t, h, c, 255); fs_fill(x + w - t, y, t, h, c, 255); }
static void scene_tyopt(int sel) {
  static const char *const kLine[OPT_LINES] = {"압력 단위", "온도 단위", "차종", "보닛 줄무늬", "언더라이트"};
  static const char *const kModel[5] = {"3도어 (F56)", "5도어 (F55)", "컨버터블 (F57)", "클럽맨 (F54)", "컨트리맨 (F60)"};
  static const char *const kStripe[4] = {"없음", "흰색", "검정", "빨강"}, *const kUnder[4] = {"푸른빛 흰색", "빨강", "차체색", "끔"};
  const struct fs_car *car = &A.car;
  const int paint = car->paint >= 0 && car->paint < FS_PAINT_COUNT ? car->paint : 0;
  const char *val[OPT_LINES];
  val[0] = kPressUnit[car->punit >= 0 && car->punit < 3 ? car->punit : 0]; val[1] = car->tunit ? "°F" : "°C";
  val[2] = kModel[car->model >= 0 && car->model < 5 ? car->model : 0]; val[3] = kStripe[car->stripe_n & 3]; val[4] = kUnder[car->under_n & 3];
  fs_fill(0, 0, FS_W, FS_H, 0x0B0C0Fu, 255);
  fs_fill(40, 24, 44, 5, RED, 255); fs_text(1, 26, 40, 50, "타이어 설정", INK, 0, 1);
  fs_text(1, 14, FS_W - 40, 50, "다이얼로 고르고 눌러서 바꿉니다 · 뒤로 버튼으로 나갑니다", DIM, 2, 1);
  for (int i = 0; i < OPT_LINES; i++) {
    const int y = OPT_LY + i * OPT_LSTEP;
    fs_fill(OPT_LX, y, OPT_LW, OPT_LH, 0x2A2D33u, 255); fs_fill(OPT_LX + 1, y + 1, OPT_LW - 2, OPT_LH - 2, 0x15171Bu, 255);
    fs_text(1, 15, OPT_LX + 16, y + OPT_LH / 2, kLine[i], SUB, 0, 1); fs_text(1, 19, OPT_LX + OPT_LW - 16, y + OPT_LH / 2, val[i], INK, 2, 1);
    if (sel == i) frame(OPT_LX - 3, y - 3, OPT_LW + 6, OPT_LH + 6, 2, INK);
  }
  fs_text(1, 14, OPT_LX, OPT_LY + OPT_LINES * OPT_LSTEP + 14, "줄을 누를 때마다 다음 값으로 바뀝니다", DIM, 0, 1);
  fs_text(1, 15, OPT_X, OPT_LY + 8, "차체 색", SUB, 0, 1);
  for (int k = 0; k < FS_PAINT_COUNT; k++) {
    const int x = OPT_X + (k % OPT_COLS) * OPT_STEP, y = OPT_Y + (k / OPT_COLS) * OPT_STEP;
    fs_fill(x, y, OPT_SW, OPT_SW, 0x4A4E57u, 255); fs_fill(x + 1, y + 1, OPT_SW - 2, OPT_SW - 2, kFsPaints[k], 255);
    if (k == paint) { frame(x, y, OPT_SW, OPT_SW, 3, RED); frame(x + 3, y + 3, OPT_SW - 6, OPT_SW - 6, 1, 0x0B0C0Fu); }
    if (sel == OPT_LINES + k) frame(x - 4, y - 4, OPT_SW + 8, OPT_SW + 8, 2, INK);
  }
  { /* the name under the colours: the one the cursor stands on, else the one chosen */
    const int on = sel >= OPT_LINES && sel < OPT_LINES + FS_PAINT_COUNT ? sel - OPT_LINES : paint, y = OPT_Y + ((FS_PAINT_COUNT + OPT_COLS - 1) / OPT_COLS) * OPT_STEP + 18;
    fs_fill(OPT_X, y - 11, 22, 22, 0x4A4E57u, 255); fs_fill(OPT_X + 1, y - 10, 20, 20, kFsPaints[on], 255);
    const int e = fs_text(1, 19, OPT_X + 34, y, kFsPaintName[on], INK, 0, 1);
    if (on == paint) fs_text(1, 14, e + 12, y, "선택됨", RED, 0, 1);
  }
  fs_fill(956, OPT_LY, 284, 366, 0x2A2D33u, 255); fs_fill(957, OPT_LY + 1, 282, 364, 0x101216u, 255);
  car_picture(1098, OPT_LY + 183, 0);
}

/* 1.0.5: the realtime settings drawn by us. sel = the place: 0..7 the lines (a press takes the next value), 8..16 the nine cells
   (a press chooses the cell to change; they stand as on the realtime screen, the large one in the middle), 17.. the values (a press
   puts that value into the chosen cell). The places are tools/gauge/fs_xml.py's RT_RECTS. BACK leaves. */
enum { RT_LINES = 8, RT_CELLS = 9, RT_LIST = RT_LINES + RT_CELLS, RT_LX = 40, RT_LY = 74, RT_LW = 280, RT_LH = 40, RT_LSTEP = 46,
       RT_CW = 92, RT_CH = 88, RT_CY = 96, RT_HX = 536, RT_HW = 100, RT_SX = 852, RT_SY = 78, RT_SW = 190, RT_SH = 20, RT_SSTEP = 22, RT_SCOL = 196, RT_SROWS = 16 };
static void rt_cell_rect(int i, int *x, int *y, int *w, int *h) {
  static const int cx[4] = {344, 440, 640, 736};
  if (i == 8) { *x = RT_HX; *y = RT_CY; *w = RT_HW; *h = RT_CH * 2 + 4; return; }
  *x = cx[(i % 2) + (i < 4 ? 0 : 2)]; *y = RT_CY + ((i / 2) % 2) * (RT_CH + 4); *w = RT_CW; *h = RT_CH;
}
static void scene_rtopt(int sel) {
  static const char *const kLine[RT_LINES] = {"압력 단위", "속도 단위", "온도 단위", "경고 방식", "냉각수 경고", "오일 온도 경고", "유압 경고", "엔진"};
  const struct fs_opt *o = &A.opt; const struct fs_boost *b = &A.boost;
  const int have = o->magic != 0, nsig = have ? (o->nsig > 32 ? 32 : o->nsig) : 0, csel = have && o->csel < RT_CELLS ? o->csel : -1;
  char t[64];
  fs_fill(0, 0, FS_W, FS_H, 0x0B0C0Fu, 255);
  fs_fill(40, 24, 44, 5, RED, 255); fs_text(1, 26, 40, 50, "게이지 설정", INK, 0, 1);
  fs_text(1, 14, FS_W - 40, 50, "다이얼로 고르고 눌러서 바꿉니다 · 뒤로 버튼으로 나갑니다", DIM, 2, 1);
  for (int i = 0; i < RT_LINES; i++) {
    const int y = RT_LY + i * RT_LSTEP;
    fs_fill(RT_LX, y, RT_LW, RT_LH, 0x2A2D33u, 255); fs_fill(RT_LX + 1, y + 1, RT_LW - 2, RT_LH - 2, 0x15171Bu, 255);
    fs_text(1, 14, RT_LX + 14, y + RT_LH / 2, kLine[i], SUB, 0, 1);
    fs_text(1, 16, RT_LX + RT_LW - 14, y + RT_LH / 2, !have ? "--" : i < 7 ? o->val[i] : o->eng ? "디젤" : "가솔린", INK, 2, 1);
    if (sel == i) frame(RT_LX - 3, y - 3, RT_LW + 6, RT_LH + 6, 2, INK);
  }
  fs_text(1, 15, 344, RT_LY + 8, "칸", SUB, 0, 1);
  for (int i = 0; i < RT_CELLS; i++) {
    int x, y, w, h; const int sg = have ? o->cell[i] : b->magic ? b->c[i].signal : 255, on = i == csel;
    rt_cell_rect(i, &x, &y, &w, &h);
    fs_fill(x, y, w, h, on ? RED : 0x2A2D33u, 255); fs_fill(x + (on ? 2 : 1), y + (on ? 2 : 1), w - (on ? 4 : 2), h - (on ? 4 : 2), on ? 0x2A1014u : 0x15171Bu, 255);
    fs_text(1, 14, x + w / 2, y + h / 2 - 14, sg < 32 ? kKoGaugeNames[sg][1] : "--", on ? INK : SUB, 1, 1);
    fs_text(0, 24, x + w / 2, y + h / 2 + 14, b->magic && (b->c[i].flags & 1) && b->c[i].signal == sg ? b->c[i].val : "--", INK, 1, 1);
    if (sel == RT_LINES + i) frame(x - 3, y - 3, w + 6, h + 6, 2, INK);
  }
  if (csel < 0) fs_text(1, 15, 344, 304, "바꿀 칸을 골라 누르세요", SUB, 0, 1);
  else {
    snprintf(t, sizeof t, "%s 칸에 넣을 값을", o->cell[csel] < 32 ? kKoGaugeNames[o->cell[csel]][0] : "이");
    fs_text(1, 15, 344, 304, t, INK, 0, 1); fs_text(1, 15, 344, 328, "오른쪽에서 골라 누르세요", SUB, 0, 1);
  }
  fs_text(1, 13, 344, 424, "가운데 큰 칸 = 실시간 화면 가운데의 큰 값", DIM, 0, 1);
  for (int k = 0; k < nsig; k++) {
    const int x = RT_SX + (k / RT_SROWS) * RT_SCOL, y = RT_SY + (k % RT_SROWS) * RT_SSTEP, in = csel >= 0 && o->cell[csel] == k;
    if (in) { fs_fill(x, y, RT_SW, RT_SH, 0x2A1014u, 255); fs_fill(x, y, 3, RT_SH, RED, 255); }
    fs_text(1, 14, x + 10, y + RT_SH / 2, kKoGaugeNames[k][0], in ? INK : csel < 0 ? DIM : SUB, 0, 1);
    if (sel == RT_LIST + k) frame(x - 2, y - 2, RT_SW + 4, RT_SH + 4, 2, INK);
  }
}

static void fs_render(int tab, int sel) {
  switch (tab) {
  case FS_TAB_RTOPT: scene_rtopt(sel); break;
  case FS_TAB_TYOPT: scene_tyopt(sel); break;
  case FS_TAB_HOME: scene_home(sel); break;
  case FS_TAB_SERVICE: scene_service(); break;
  case FS_TAB_THEME: scene_theme(); break;
  case FS_TAB_BOOST: scene_boost(); break;
  case FS_TAB_SHIFT: scene_shift(); break;
  case FS_TAB_LAUNCH: scene_launch(); break;
  case FS_TAB_CODES: scene_codes(); break;
  case FS_TAB_TYRES: scene_tyres(); break;
  default: scene_home(sel); break;
  }
  /* inside a screen, sel is where the controller's cursor stands: 7 the home button (12/31: the only one in the left column,
     the side tabs are gone), 10.. a button of the screen */
  if (tab < FS_TABS) {
    fs_side_column(tab);
    if (sel == FS_TABS) fs_put(S_TAB_FOCUS, 14, 12, 0, 255);
    else if (sel >= 10 && sel < 21) {   /* 10.. = a button inside the screen: a white frame round it (the places are tools/gauge/fs_xml.py's INNER_RECTS) */
      static const short kInner[FS_TABS][11][4] = {
        {{1072, 440, 184, 32}},                                                   /* the realtime screen: its settings (1.0.5) */
        {{930, 366, 60, 34}, {996, 366, 60, 34}, {1062, 366, 60, 34}, {1128, 366, 60, 34}, {1194, 366, 60, 34}},
        {{150, 40, 150, 44}, {310, 40, 150, 44}, {1116, 40, 150, 44}},
        {{398, 378, 210, 52}, {618, 378, 150, 52}, {1086, 378, 180, 52}},
        {{1072, 440, 184, 32}},                                                   /* the tyre screen: its settings (1.0.4) */
        {{462, 396, 180, 40}},
        {{150, 86, 130, 196}, {290, 86, 130, 196}, {430, 86, 130, 196}, {570, 86, 130, 196}, {710, 86, 130, 196}, {850, 86, 130, 196}, {990, 86, 130, 196}, {1130, 86, 130, 196},
         {150, 414, 200, 44}, {362, 414, 200, 44}, {574, 414, 200, 44}},   /* the theme screen: eight cards, apply, back to factory, restart iDrive */
      };
      const short *r = kInner[tab][sel - 10];
      short tr[4];
      if (tab == FS_TAB_THEME && sel - 10 < FS_THEME_COUNT) {      /* a theme card stands where its theme stands now (no card: no frame) */
        tr[0] = (short)theme_card_x(sel - 10); tr[1] = 86; tr[2] = (theme_shown() >> (sel - 10) & 1) ? 130 : 0; tr[3] = 196; r = tr;
      }
      if (r[2]) {
        const int x = r[0] - 3, y = r[1] - 3, w = r[2] + 6, h = r[3] + 6;
        fs_fill(x, y, w, 2, INK, 255); fs_fill(x, y + h - 2, w, 2, INK, 255); fs_fill(x, y, 2, h, INK, 255); fs_fill(x + w - 2, y, 2, h, INK, 255);
      }
    }
  }
}
