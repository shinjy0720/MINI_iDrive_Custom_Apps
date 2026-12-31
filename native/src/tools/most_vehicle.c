/* mini-most-vehicle-qnx — tyre pressures and temperatures for the full-screen MINI APPS (2026-12-30), read only.
 *
 * The head unit's own vehicle function block on MOST (FBlock 0x05, instance 0x00) carries what the car's tyre-pressure
 * monitor reports. This program registers as one more reader of that block and asks (operation Get, 0x1) once a second:
 *     0xC02  pressures      0xC09  temperatures      0xC01  status
 * The answers (operation Status, 0xC) are taken as four 16-bit values, front left, front right, rear left, rear right:
 * pressure in 0.1 bar, temperature in degrees + 40; FFFF = no new value, FFFE = not valid. They go to the picture as one
 * struct fs_tyres (UDP, fs_state.h) — the same raw numbers.
 *
 * NOT yet seen on a car by us: the function numbers and the layout are facts collected from others' notes on this head
 * unit. Every answer's raw bytes are written to the log, so the first test shows what the car really sends:
 *     /var/opt/hmi/data/ID5/MINIApps.vehicle.log
 * Only cars whose monitor measures each wheel (sensors in the wheels) have these values.
 *
 * Ends when the plugin (its parent) is gone or on SIGTERM. Nothing is ever set on the car: only Get.
 */
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <time.h>
#include <unistd.h>
#include <sys/socket.h>
#include "dsi_abi.h"
#include "dsi_client.h"
#include "../fullscreen/fs_state.h"

#ifndef GAUGE_TAG
#define GAUGE_TAG "gauge-dev"
#endif
#define LOG_FILE "/var/opt/hmi/data/ID5/MINIApps.vehicle.log"
enum { VEH_FBLOCK = 0x05, VEH_INST = 0x00, F_STATUS = 0xC01, F_PRESS = 0xC02, F_TEMP = 0xC09, F_KM = 0xCA0, F_GEAR = 0x228, OP_GET = 0x1, OP_STATUS = 0xC, OP_ERROR = 0xF };
static int g_gear_mode;            /* --gear (12/31 23:33, a car whose iDrive tells no gear): Get of 05/00 0x228 twice a second, the value into GEAR228_FILE */
#define GEAR228_FILE "/dev/shmem/miniapps-most-gear"
static int g_km_mode, g_km_done;   /* --km: one Get of the odometer (0xCA0: bytes 1-3 big-endian = km; seen on cars by others, 12/08), then end */

static volatile sig_atomic_t g_running = 1, g_up = 0;
static struct fs_tyres g_t;
static int g_sock = -1, g_lines;
static struct sockaddr_in g_to;

static void on_term(int s) { (void)s; g_running = 0; dsi_client_stop(); }
static void sleep_ms(unsigned ms) { struct timespec t = { (time_t)(ms / 1000), (long)(ms % 1000) * 1000000L }; nanosleep(&t, 0); }
/* Lines are added (the tyre reader starts again each time its screen opens; --km runs beside it): this run writes at most
 * 300 lines, and a log past LOG_MAX is started over. */
enum { LOG_MAX = 60000 };
static void logf_(const char *fmt, ...) {
  char b[400]; va_list ap; FILE *f;
  if (g_lines++ > 300) return;
  va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  f = fopen(LOG_FILE, "a");
  if (f) { fseek(f, 0, SEEK_END); if (ftell(f) > LOG_MAX) { fclose(f); f = fopen(LOG_FILE, "w"); } }
  if (f) { fprintf(f, "%ld %s%s\n", (long)time(0), g_km_mode ? "km " : g_gear_mode ? "gear " : "", b); fclose(f); }
}

/* four 16-bit values out of a Status answer; some senders put two address bytes first (as the diagnostic tunnel does) */
int four_values(const uint8_t *p, size_t n, uint16_t out[4]) {
  const uint8_t *d; int k;
  if (n == 8) d = p; else if (n == 10) d = p + 2; else return 0;
  for (k = 0; k < 4; k++) out[k] = (uint16_t)((d[2 * k] << 8) | d[2 * k + 1]);
  return 1;
}
static void publish(void) {
  g_t.magic = FS_MAGIC; g_t.type = FS_TYRES;
  if (g_sock >= 0) sendto(g_sock, &g_t, sizeof g_t, 0, (const struct sockaddr *)&g_to, sizeof g_to);
}
static void h_none(void *u) { (void)u; }
static void h_down(void *u) { (void)u; g_up = 0; }
static void h_client(void *u, uint32_t c, uint16_t d) { (void)u; (void)c; (void)d; logf_("MOST client up"); dsi_register_target(); }
static void h_registry(void *u, const uint16_t *pairs, int n) {
  int i, have = 0; (void)u;
  for (i = 0; i < n; i++) have |= pairs[2 * i + 1] == ((VEH_FBLOCK << 8) | VEH_INST);
  logf_("registry: %d entries, vehicle block %s", n, have ? "there" : "NOT there");
}
static void h_up(void *u, uint16_t device) { (void)u; logf_("vehicle block up at %04x", (unsigned)device); g_up = 1; }
static void h_report(void *u, uint16_t fkt, uint8_t op, const uint8_t *p, size_t n) {
  char hex[200]; size_t i, o = 0; uint16_t v[4]; int k; (void)u;
  if (fkt == F_GEAR) {                                                   /* 1 N, 2 R, 3 P, 4 + n = forward gear n (a fact from the owner's CarPlay HUD work) */
    static int last = -2, said = 0; static unsigned seq = 0; int now_ = -1; char b[40]; int fd;
    if (op == OP_STATUS && n == 1) now_ = p[0];                          /* only the one-byte form is used; anything else is logged, not used */
    if ((now_ != last || op != OP_STATUS || n != 1) && said < 60) { said++; hex[0] = 0;
      for (i = 0; i < n && o + 4 < sizeof hex; i++) o += (size_t)snprintf(hex + o, sizeof hex - o, "%02x ", p[i]);
      logf_("fkt 228 op %x: %u bytes: %s", (unsigned)op, (unsigned)n, hex); }
    last = now_;
    if (now_ >= 0) { snprintf(b, sizeof b, "mg228 %u %d\n", ++seq, now_);
      fd = open(GEAR228_FILE, O_WRONLY | O_CREAT | O_TRUNC, 0644); if (fd >= 0) { write(fd, b, strlen(b)); close(fd); } }
    return;
  }
  if (fkt != F_STATUS && fkt != F_PRESS && fkt != F_TEMP && fkt != F_KM) {
    /* 0.9.9: the scan answers (see asker): every answer in C00..C1F into the log, a bounded number */
    static unsigned scanned = 0;
    /* 12/31 22:54 (a second car: C02 and C09 answer ff fe for 25 minutes, the car has sensors): the wider look C20..CFF logs
       only real answers (op c), the errors (op f) of that range would only fill the log */
    if (fkt < 0xC00u || fkt > 0xCFFu || scanned >= 330u || (fkt > 0xC1Fu && op != 0xC)) return;
    scanned++; hex[0] = 0;
    for (i = 0; i < n && o + 4 < sizeof hex; i++) o += (size_t)snprintf(hex + o, sizeof hex - o, "%02x ", p[i]);
    logf_("scan fkt %03x op %x: %u bytes: %s", (unsigned)fkt, (unsigned)op, (unsigned)n, hex);
    return;
  }
  hex[0] = 0;
  for (i = 0; i < n && o + 4 < sizeof hex; i++) o += (size_t)snprintf(hex + o, sizeof hex - o, "%02x ", p[i]);
  logf_("fkt %03x op %x: %u bytes: %s", (unsigned)fkt, (unsigned)op, (unsigned)n, hex);
  if (op != OP_STATUS) return;
  if (fkt == F_KM) {
    if (n >= 4) { struct fs_odo o; memset(&o, 0, sizeof o); o.magic = FS_MAGIC; o.type = FS_ODO; o.km = (int32_t)(((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3]);
      if (o.km > 0 && o.km < 2000000 && g_sock >= 0) { for (k = 0; k < 3; k++) sendto(g_sock, &o, sizeof o, 0, (const struct sockaddr *)&g_to, sizeof g_to); g_km_done = 1; } }
    return;
  }
  if (fkt == F_PRESS && four_values(p, n, v)) {
    /* bar x 10 (up to 6.0 bar) or, on a car whose screen is set to psi, psi x 10 (15.0 .. 70.0 psi): all four in one range */
    int bar = 1, psi = 1;
    for (k = 0; k < 4; k++) { bar &= v[k] >= 5 && v[k] <= 60; psi &= v[k] >= 150 && v[k] <= 700; }
    if (bar) { memcpy(g_t.press, v, sizeof v); memcpy(g_t.raw, v, sizeof v); g_t.pad[0] = 0; g_t.have |= 1; }
    else if (psi) { for (k = 0; k < 4; k++) g_t.press[k] = (uint16_t)(((unsigned)v[k] * 689u + 5000u) / 10000u);   /* 1 psi = 0.0689 bar */
      memcpy(g_t.raw, v, sizeof v); g_t.pad[0] = 1; g_t.have |= 1; }
    else g_t.have &= (uint8_t)~1u;
  } else if (fkt == F_TEMP && four_values(p, n, v)) {
    int ok = 1;
    for (k = 0; k < 4; k++) ok &= v[k] < 0xFFFEu && v[k] <= 190;        /* -40 .. 150 degrees */
    if (ok) { memcpy(g_t.temp, v, sizeof v); g_t.have |= 2; } else g_t.have &= (uint8_t)~2u;
  }
  publish();
}
static void *asker(void *arg) {
  const pid_t parent = getppid(); (void)arg;
  int tries = 0;
  while (g_running && getppid() == parent) {
    if (g_gear_mode) { if (g_up) dsi_send_fn(VEH_FBLOCK, VEH_INST, F_GEAR, OP_GET, 0, 0); sleep_ms(500); continue; }
    if (g_km_mode) { if (g_km_done || ++tries > 8) break; if (g_up) dsi_send_fn(VEH_FBLOCK, VEH_INST, F_KM, OP_GET, 0, 0); sleep_ms(500); continue; }
    if (g_up) { dsi_send_fn(VEH_FBLOCK, VEH_INST, F_PRESS, OP_GET, 0, 0); sleep_ms(60); dsi_send_fn(VEH_FBLOCK, VEH_INST, F_TEMP, OP_GET, 0, 0); sleep_ms(60); dsi_send_fn(VEH_FBLOCK, VEH_INST, F_STATUS, OP_GET, 0, 0); }
    /* 0.9.9 (car 12/30: the factory screen shows 35/36/35/35 psi standing still, C02 and C09 answer ff fe for all four): where does
       this car keep them? One read (Get, nothing is set) of each function C00..C1F, twice a run, the answers into the log. */
    if (g_up && tries < 2) { unsigned f; tries++;
      for (f = 0xC00u; f <= 0xC1Fu && g_running; f++) { if (f == F_STATUS || f == F_PRESS || f == F_TEMP) continue; dsi_send_fn(VEH_FBLOCK, VEH_INST, (uint16_t)f, OP_GET, 0, 0); sleep_ms(40); }
      /* once a run, and only while the four pressures are still "no value": the rest of the block (Get only, nothing is set) */
      if (tries == 2 && !(g_t.have & 1)) { logf_("no pressure yet: one look at c20..cff");
        for (f = 0xC20u; f <= 0xCFFu && g_running; f++) { if (f == F_KM) continue; dsi_send_fn(VEH_FBLOCK, VEH_INST, (uint16_t)f, OP_GET, 0, 0); sleep_ms(40); } } }
    publish();                                                           /* "no values" too, so the picture never keeps old ones */
    sleep_ms(1000);
  }
  g_running = 0;
  alarm(5);                                                              /* the unregisters have no timeout of their own */
  if (g_up) dsi_unregister_target();
  dsi_unregister_client(); dsi_client_stop();
  return 0;
}

#ifndef MOST_VEHICLE_TEST
int main(int argc, char **argv) {
  const dsi_handlers_t h = {h_none, h_down, h_client, h_registry, h_up, h_down, h_report};
  pthread_t th;
  signal(SIGTERM, on_term); signal(SIGINT, on_term);
  g_km_mode = argc > 1 && !strcmp(argv[1], "--km");
  g_gear_mode = argc > 1 && !strcmp(argv[1], "--gear");
  logf_("mini-most-vehicle " GAUGE_TAG "%s", g_km_mode ? " km" : g_gear_mode ? " gear" : "");
  if (most_dsi_bind() != 0) { logf_("no MOST library"); return 1; }
  g_sock = socket(AF_INET, SOCK_DGRAM, 0);
  memset(&g_to, 0, sizeof g_to);
#ifdef __QNX__
  g_to.sin_len = sizeof g_to;
#endif
  g_to.sin_family = AF_INET; g_to.sin_port = htons(FS_PORT); g_to.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  dsi_client_set_name("minivehicle");
  dsi_client_set_target((uint16_t)((VEH_FBLOCK << 8) | VEH_INST), VEH_FBLOCK, VEH_INST);
  if (pthread_create(&th, 0, asker, 0) != 0) return 1;
  dsi_client_run("MOSTSubSystem", &h, 0);                                /* until stopped */
  g_running = 0;
  if (g_gear_mode) unlink(GEAR228_FILE);
  else if (!g_km_mode) { memset(&g_t, 0, sizeof g_t); publish(); }
  return 0;
}
#endif
