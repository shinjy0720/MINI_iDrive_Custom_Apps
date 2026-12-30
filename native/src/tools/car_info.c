/* mini-car-info-qnx — two read-only helpers of the full-screen MINI APPS (2026-12-30), over the head unit's MOST diagnostic
 * tunnel (src/most). Nothing is written to the car: only UDS service 22 (read data by identifier).
 *
 *   --service   once: the service intervals (BMW's CBS list) from the instrument cluster 0x60, the engine 0x12 and the
 *               DSC 0x29 with 22 10 01 -> 62 10 01 + 12 bytes an item: 0 item number | 1-2 remaining (big-endian) |
 *               3 low nibble unit (0 %, 1 x10 km, 2 days, F none), high nibble status | 5 availability % (FF none) |
 *               7 due month (low nibble, F none) | 8 due year (low 6 bits after 2000, 3F none). (Numbers and layout: facts
 *               from BMW's own diagnostic jobs as others documented them; not yet seen on a car by us.)
 *               The result goes to the picture as one struct fs_service (UDP, fs_state.h); raw bytes to the log.
 *   --gear      while the plugin lives: is the gearbox in D, S or M — the selector lever GWS 0x5E 22 D5AD (01 automatic gate,
 *               02 the S/M gate, 07 M+, 08 M-) and, in the S/M gate, the gearbox EGS 0x18 22 401D (C0 = manual by paddle).
 *               (Seen on cars with CarPlay HUD Wide View, 12/18; cars whose gearbox refuses 401D use the lever alone.)
 *               -> /dev/shmem/miniapps-gear  "mg1 <seq> <0 D | 1 S | 2 M> <lever>"
 */
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/socket.h>
#include "most_link.h"
#include "../fullscreen/fs_state.h"

#ifndef GAUGE_TAG
#define GAUGE_TAG "gauge-dev"
#endif
#define LOG_FILE "/var/opt/hmi/data/ID5/MINIApps.carinfo.log"
#define GEAR_FILE "/dev/shmem/miniapps-gear"

static volatile sig_atomic_t g_running = 1;
static void on_term(int s) { (void)s; g_running = 0; }
static void sleep_ms(unsigned ms) { struct timespec t = { (time_t)(ms / 1000), (long)(ms % 1000) * 1000000L }; nanosleep(&t, 0); }

/* --service and --gear share the log (the service read runs while the gear reader may be alive), so neither starts it
 * again: lines are added, each with the mode that wrote it, and a log that has grown past LOG_MAX is started over. */
enum { LOG_MAX = 48000 };
static const char *g_mode = "";
static void logf_(const char *fmt, ...) {
  char b[700]; va_list ap; FILE *f; long size = 0;
  va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  f = fopen(LOG_FILE, "a");
  if (f) { fseek(f, 0, SEEK_END); size = ftell(f); if (size > LOG_MAX) { fclose(f); f = fopen(LOG_FILE, "w"); } }
  if (f) { fprintf(f, "%ld %s %s\n", (long)time(0), g_mode, b); fclose(f); }
}
static void hex(char *out, size_t cap, const uint8_t *p, size_t n) {
  size_t i, u = 0; out[0] = 0;
  for (i = 0; i < n && u + 4 < cap; i++) u += (size_t)snprintf(out + u, cap - u, "%02x ", p[i]);
}

static void send_fs(const void *p, size_t n) {
  struct sockaddr_in a; int s = socket(AF_INET, SOCK_DGRAM, 0), i;
  if (s < 0) return;
  memset(&a, 0, sizeof a);
#ifdef __QNX__
  a.sin_len = sizeof a;
#endif
  a.sin_family = AF_INET; a.sin_port = htons(FS_PORT); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  for (i = 0; i < 3; i++) sendto(s, p, n, 0, (const struct sockaddr *)&a, sizeof a);   /* local and small: three times is plenty */
  close(s);
}

/* ---------------------------------------------------------------- service intervals */
int svc_parse(const uint8_t *r, size_t n, struct fs_service *v) {     /* one module's answer into the list; items added */
  size_t o; int added = 0;
  if (n < 3 || r[0] != 0x62 || r[1] != 0x10 || r[2] != 0x01) return 0;
  for (o = 3; o + 12 <= n && v->count < 8; o += 12) {
    const uint8_t *p = r + o; const unsigned id = p[0], val = ((unsigned)p[1] << 8) | p[2], unit = p[3] & 0x0F, avail = p[5];
    const unsigned month = p[7] & 0x0F, year = p[8] & 0x3F; struct fs_svcitem *it; int k, dup = 0;
    if (id == 0 || id == 0xFF) continue;                                /* empty slot / delivery state */
    if (unit == 0x0F && (month == 0x0F || month == 0) && year == 0x3F) continue;   /* the car keeps no value for it */
    for (k = 0; k < v->count; k++) dup |= v->it[k].id == id;            /* the same item from a second module */
    if (dup) continue;
    it = &v->it[v->count++]; memset(it, 0, sizeof *it);
    it->id = (uint8_t)id; it->km = (unit == 1 && val < 0x7FFFu) ? (int32_t)val * 10 : -1;   /* 0.9.9: 8000 = no distance (a date only), 7FFF = no value;
                                                                 the car (12/30) showed them as 327,680 km and 327,670 km */
    if (month >= 1 && month <= 12 && year != 0x3F) { it->month = (uint8_t)month; it->year = (uint16_t)(2000 + year); }
    it->frac = avail <= 100 ? (uint8_t)((avail + 5) / 10) : 5;         /* how much is left, in tenths; not given: half */
    it->soon = (avail <= 100 && avail <= 15) || (it->km >= 0 && it->km <= 1500);
    if (it->km < 0 && !it->year && avail > 100) it->frac = 0xFF;      /* nothing known about it: the bar is not drawn, it is never "next" */
    added++;
  }
  return added;
}
static int run_service(void) {
  static const uint8_t ecus[3] = {0x60, 0x12, 0x29}, req[3] = {0x22, 0x10, 0x01};
  struct fs_service v; uint8_t resp[3 + 40 * 12]; char line[700]; int i, answered = 0; time_t t;
  g_mode = "service";
  memset(&v, 0, sizeof v); v.magic = FS_MAGIC; v.type = FS_SERVICE; v.state = 1; send_fs(&v, sizeof v);   /* "reading" */
  logf_("mini-car-info " GAUGE_TAG " service");
  if (most_open(3000) != MOST_UP) { logf_("MOST tunnel not up"); v.state = 3; send_fs(&v, sizeof v); most_close(); return 1; }
  for (i = 0; i < 3 && g_running; i++) {
    size_t n = 0; const enum most_rc rc = most_request_wait(ecus[i], req, sizeof req, resp, sizeof resp, &n, 3000);
    if (rc == MOST_REPLY) { hex(line, sizeof line, resp, n > 200 ? 200 : n); logf_("ecu %02x: %u bytes: %s", ecus[i], (unsigned)n, line); answered += svc_parse(resp, n, &v) >= 0 && n >= 3 && resp[0] == 0x62; }
    else logf_("ecu %02x: no answer (%d%s, tunnel code %x)", ecus[i], (int)rc, rc == MOST_NOROUTE ? " = the tunnel refused" : rc == MOST_TIMEOUT ? " = silence" : "", (unsigned)most_refusal_code());
    if (rc == MOST_CLOSED) break;
  }
  /* 0.9.11 (car 12/30, engine running: the tunnel refuses every request to the engine (12) within 40 ms, the instrument cluster
     and DSC answer): which modules does this car's tunnel pass? One read of the standard identification (22 F1 50) from each,
     once a run of the plugin, into the log. Read only. */
  { static const uint8_t who[] = {0x12, 0x18, 0x5E, 0x10, 0x40, 0x60, 0x29, 0x63, 0x07, 0x13, 0x30, 0x56}, id[3] = {0x22, 0xF1, 0x50};
    const int fd = open("/dev/shmem/miniapps-probe2-done", O_WRONLY | O_CREAT | O_EXCL, 0644);
    if (fd >= 0) { unsigned k; close(fd);
      for (k = 0; k < sizeof who && g_running; k++) {
        size_t n = 0; const enum most_rc rc = most_request_wait(who[k], id, sizeof id, resp, 32, &n, 1500);
        if (rc == MOST_REPLY) { hex(line, sizeof line, resp, n > 16 ? 16 : n); logf_("probe %02x: %s", who[k], line); }
        else logf_("probe %02x: %s (tunnel code %x)", who[k], rc == MOST_NOROUTE ? "refused by the tunnel" : rc == MOST_TIMEOUT ? "silence" : "closed", (unsigned)most_refusal_code());
      } } }
  alarm(5); most_close(); alarm(0);
  v.state = answered ? 2 : 3;
  t = time(0) + 9 * 3600;                                               /* the head unit's clock runs in UTC; Korean time */
  snprintf(v.when, sizeof v.when, "%02d:%02d", (int)(t / 3600 % 24), (int)(t / 60 % 60));
  logf_("items %d, state %d", (int)v.count, (int)v.state);
  send_fs(&v, sizeof v);
  return 0;
}

/* ---------------------------------------------------------------- D / S / M */
struct gear_mode { int latched_m, sm; };
int gear_step(struct gear_mode *g, int lever, int egs_401d) {          /* lever -1 = no answer; egs -1 = no answer / refused */
  if (lever < 0) return g->sm;
  if (lever == 7 || lever == 8) g->latched_m = 1;                      /* pushed in the S/M gate: manual until the lever leaves the gate */
  else if (lever != 2) g->latched_m = 0;
  if (lever == 2 || lever == 7 || lever == 8) g->sm = (g->latched_m || egs_401d == 0xC0) ? 2 : 1;
  else g->sm = 0;
  return g->sm;
}
static int read1(uint8_t ecu, unsigned did) {
  uint8_t req[3], resp[16]; size_t n = 0;
  req[0] = 0x22; req[1] = (uint8_t)(did >> 8); req[2] = (uint8_t)did;
  if (most_request_wait(ecu, req, 3, resp, sizeof resp, &n, 800) != MOST_REPLY) return -1;
  return n >= 4 && resp[0] == 0x62 && resp[1] == req[1] && resp[2] == req[2] ? resp[3] : -1;
}
static int run_gear(void) {
  const pid_t parent = getppid(); struct gear_mode g = {0, 0}; unsigned seq = 0; int egs_ok = 1, last = -99, said = 0, silent = 0;
  g_mode = "gear";
  logf_("mini-car-info " GAUGE_TAG " gear");
  while (g_running && getppid() == parent) {
    int i;
    if (most_open(3000) != MOST_UP) { alarm(5); most_close(); alarm(0); for (i = 0; i < 20 && g_running; i++) sleep_ms(100); continue; }
    while (g_running && getppid() == parent) {
      const int lever = read1(0x5E, 0xD5AD); int egs = -1, fd; char b[48];
      if (lever == 2 && egs_ok) { egs = read1(0x18, 0x401D); if (egs < 0 && ++egs_ok > 4) egs_ok = 0; else if (egs >= 0) egs_ok = 1; }   /* a gearbox that refuses it is not asked for ever */
      if (lever >= 0) {
        gear_step(&g, lever, egs);
        snprintf(b, sizeof b, "mg1 %u %d %d\n", ++seq, g.sm, lever);
        fd = open(GEAR_FILE, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        if (fd >= 0) { write(fd, b, strlen(b)); close(fd); }
        if (lever * 16 + g.sm != last && said < 80) { said++; last = lever * 16 + g.sm; logf_("lever %02x egs %d -> %d", lever, egs, g.sm); }   /* each change, a bounded number */
      } else if (silent < 5) { silent++; logf_("lever: no answer"); }
      sleep_ms(lever == 2 || lever == 7 || lever == 8 ? 500 : 1500);    /* seldom: the shift page's own reader shares the tunnel (0.9.13: half as often) */
    }
    alarm(5); most_close(); alarm(0);
  }
  unlink(GEAR_FILE);
  return 0;
}

#ifndef CAR_INFO_TEST
int main(int argc, char **argv) {
  signal(SIGTERM, on_term); signal(SIGINT, on_term);
  most_set_running(&g_running);
  if (argc > 1 && !strcmp(argv[1], "--service")) return run_service();
  if (argc > 1 && !strcmp(argv[1], "--gear")) return run_gear();
  { static const char u[] = "usage: mini-car-info-qnx --service | --gear\n"; write(2, u, sizeof u - 1); }
  return 2;
}
#endif
