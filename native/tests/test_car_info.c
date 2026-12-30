/* host test of mini-car-info's pure parts: the service list and the D / S / M decision */
#define CAR_INFO_TEST
#include <assert.h>
#include <stdarg.h>
#include <netinet/in.h>
#include <arpa/inet.h>
enum most_rc { MOST_REPLY = 0, MOST_TIMEOUT = -1, MOST_CLOSED = -2, MOST_NOROUTE = -3 };
enum most_open_rc { MOST_UP = 0 };
#define MOST_LINK_H
#include <stddef.h>
#include <stdint.h>
#include <signal.h>
static enum most_open_rc most_open(int t) { (void)t; return MOST_UP; }
static int most_close(void) { return 0; }
static int most_refusal_code(void) { return -1; }
static void most_set_running(const volatile sig_atomic_t *r) { (void)r; }
static enum most_rc most_request_wait(uint8_t e, const uint8_t *u, size_t ul, uint8_t *r, size_t rc, size_t *rl, unsigned t) { (void)e; (void)u; (void)ul; (void)r; (void)rc; (void)rl; (void)t; return MOST_TIMEOUT; }
#include "../src/tools/car_info.c"
int main(void) {
  /* 62 10 01 + engine oil: 4,200 km (420 x10), unit 1, 28 % left, due 5/2027; front pads 21,000 km, 62 %; brake fluid by date 11/2027; an empty slot */
  const uint8_t a[] = {0x62, 0x10, 0x01,
    0x01, 0x01, 0xA4, 0x01, 0x03, 28, 0xFF, 0x05, 27, 0xFF, 0, 0,
    0x02, 0x08, 0x34, 0x01, 0x01, 62, 0xFF, 0x0F, 0x3F, 0xFF, 0, 0,
    0x03, 0xFF, 0xFF, 0x0F, 0x02, 55, 0xFF, 0x0B, 27, 0xFF, 0, 0,
    0x11, 0xFF, 0xFF, 0x0F, 0x00, 0xFF, 0xFF, 0x0F, 0x3F, 0xFF, 0, 0};
  const uint8_t b[] = {0x62, 0x10, 0x01, 0x01, 0x00, 0x10, 0x01, 0x00, 5, 0xFF, 0x0F, 0x3F, 0xFF, 0, 0, 0x06, 0x0D, 0x48, 0x01, 0x00, 80, 0xFF, 0x0F, 0x3F, 0xFF, 0, 0};
  struct fs_service v; struct gear_mode g = {0, 0};
  memset(&v, 0, sizeof v);
  assert(svc_parse(a, sizeof a, &v) == 3 && v.count == 3);
  assert(v.it[0].id == 1 && v.it[0].km == 4200 && v.it[0].month == 5 && v.it[0].year == 2027 && v.it[0].frac == 3 && !v.it[0].soon);
  assert(v.it[1].id == 2 && v.it[1].km == 21000 && v.it[1].year == 0 && v.it[1].frac == 6);
  assert(v.it[2].id == 3 && v.it[2].km == -1 && v.it[2].month == 11 && v.it[2].year == 2027);
  assert(svc_parse(b, sizeof b, &v) == 1 && v.count == 4 && v.it[3].id == 6 && v.it[3].km == 34000);   /* oil again from the engine: not twice */
  assert(svc_parse((const uint8_t *)"\x7f\x22\x31", 3, &v) == 0 && v.count == 4);
  /* D -> S gate -> push (M) -> stays M in the gate -> back to D; paddle manual by the gearbox's own value */
  assert(gear_step(&g, 1, -1) == 0);
  assert(gear_step(&g, 2, 0x80) == 1);
  assert(gear_step(&g, 7, -1) == 2 && gear_step(&g, 2, 0x80) == 2);
  assert(gear_step(&g, 1, -1) == 0 && gear_step(&g, 2, -1) == 1);
  assert(gear_step(&g, 2, 0xC0) == 2);
  assert(gear_step(&g, -1, -1) == 2);                                   /* no answer: what it was */
  { /* the answers of the test car (F60, 2026-12-30): 8000 = no distance, 7FFF = no value; 0.9.8 showed them as 327,680 / 327,670 km */
    static const uint8_t k[] = {0x62,0x10,0x01, 0x03,0x80,0x00,0x01,0xe5,0x38,0x00,0x32,0xdc,0x18,0x00,0xff, 0x64,0x10,0x66,0x01,0xe5,0x48,0x30,0x32,0xdd,0x24,0x00,0xff,
                                0x20,0x80,0x00,0x01,0xe7,0x4e,0x00,0x31,0xde,0xff,0x00,0xff, 0x21,0x80,0x00,0x01,0xe5,0x53,0x00,0x31,0xdf,0xff,0x00,0xff};
    static const uint8_t d[] = {0x62,0x10,0x01, 0x02,0x7f,0xff,0x01,0x03,0xfd,0x36,0x00,0x00,0x00,0x00,0x00, 0x06,0x7f,0xff,0x01,0x0b,0xfd,0x06,0x00,0x00,0x00,0x00,0x00};
    struct fs_service c; memset(&c, 0, sizeof c);
    assert(svc_parse(k, sizeof k, &c) == 4 && svc_parse(d, sizeof d, &c) == 2 && c.count == 6);
    assert(c.it[0].id == 0x03 && c.it[0].km == -1 && c.it[0].year == 2028 && c.it[0].month == 2);
    assert(c.it[1].id == 0x64 && c.it[1].km == 41980 && c.it[1].year == 2029);
    assert(c.it[2].km == -1 && c.it[3].km == -1);
    assert(c.it[4].id == 0x02 && c.it[4].km == -1 && c.it[4].year == 0 && c.it[4].frac == 0xFF && !c.it[4].soon);
    assert(c.it[5].id == 0x06 && c.it[5].km == -1 && c.it[5].frac == 0xFF);
  }
  puts("car_info: ok");
  return 0;
}
