/* mini-apps-screen-qnx — the full-screen picture of MINI APPS (2026-12-30).
 *
 * The plugin (libMINIApps.so, inside the HMI) keeps the values and takes the controller; this program only draws. It owns
 * one QNX Screen window (surface FSW_SURFACE) that lies over the iDrive picture while the plugin says "show":
 *
 *   plugin  --UDP 127.0.0.1:FS_PORT-->  this program          one struct of fs_state.h per packet
 *
 *   fs_show  10 times a second while the app's page is open and nothing else wants the screen.
 *            No fs_show for FSW_SHOW_MS  -> the window goes away by itself (reverse camera, PDC, a call, another menu:
 *            the plugin simply stops sending; nothing here has to know why).
 *            No packet at all for FSW_IDLE_MS -> the program ends (the plugin starts it again when the app is opened).
 *
 * The window and the layer-manager steps follow the original ID6 full-screen apps (inotbarnacle iDriveDeck,
 * source/fullscreen/native/src/fullscreen.c and layer_manager.c, MIT), which run on this head unit. 12/30: our first
 * version did these steps its own way and the first car showed no picture, a flickering screen and a head-unit restart.
 * What that code does and this file now does the same way:
 *   - the window: application window, put on the first display, in a window group of its own, ID string = the surface
 *     number in decimal, usage NATIVE|WRITE, format RGBA8888 (bytes B,G,R,A = our 0xAARRGGBB), position, SOURCE_SIZE,
 *     two buffers. Screen's own VISIBLE and ZORDER are left alone: the layer manager owns composition, and touching both
 *     makes the window fight the iDrive picture for the front.
 *   - a frame is posted first; the layer manager then has a surface for the window ("get surface N" shows a
 *     "native surface:"), and only then is it set up: source region, destination region, opacity, and
 *     "accept 0 input events from devices 7" (the controller and touch stay with iDrive).
 *   - shown = put directly in front of the iDrive picture (256) in the layer's order, the other surfaces (camera, pop-ups,
 *     phone projection) keep their places in front of us; then visibility 1.
 *   - hidden = visibility 0, taken out of the order; 300 ms later the window itself is given up (made again when needed).
 * Numbers for this Screen version: DISPLAY 11, FORMAT 14, ID_STRING 20, POINTER 34, POSITION 35, RENDER_BUFFERS 37,
 * SOURCE_SIZE 40, USAGE 48, STRIDE 58, DISPLAY_COUNT 59, DISPLAYS 60; RGBA8888 = 8.
 * Safety of our own: any step that fails, or more than FSW_MAX_SHOWS shows in FSW_SHOWS_MS, and the program stays out of the
 * way until it ends. The log (FSW_LOG, kept across a head-unit restart) says how far it got.
 *
 *   mini-apps-screen-qnx <fs_pack.bin> [car.cfg]
 *   car.cfg (optional, one line): model body stripe under   e.g. "0 24673F - 96BEFF"   ('-' = none)
 */
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <sys/socket.h>
#include <fcntl.h>
#include <dlfcn.h>
#include "fs_scenes.c"
#include "fs_png.h"

#ifndef GAUGE_TAG
#define GAUGE_TAG "gauge-dev"
#endif
#define FSW_SURFACE 1290u                 /* the number the original full-screen apps use (seen working there); 256 = iDrive */
#define FSW_HMI 256u
#define FSW_LAYER "0x80000000"
#define FSW_GROUP "MINIAppsFullscreen"
#ifndef FSW_LMC
#define FSW_LMC "/opt/sys/bin/LayerManagerControl"
#endif
#ifndef FSW_LOG
#define FSW_LOG "/var/opt/hmi/data/ID5/MINIApps.screen.log"   /* not /dev/shmem: the first car restarted and took the log with it */
#endif
enum { FSW_SHOW_MS = 1000, FSW_IDLE_MS = 15000, FSW_FRAME_MS = 40, FSW_MAX_ORDER = 16, FSW_RELEASE_MS = 300,
       FSW_BIND_TRIES = 16, FSW_MAX_SHOWS = 12, FSW_SHOWS_MS = 20000 };
/* 0.9.49, touch. Event property numbers as in QNX Screen's header: the kind of event (47, next to the 48 = usage this program
   sets on every car), the place on the screen (35, as the window's own position) and the place in the window's picture (41).
   Kinds of event: 100 a finger comes down, 101 moves, 102 goes up (multi-touch); 6 = a pointer, with its buttons in 6. Which
   of these this head unit sends to the window is not known before the first car log: the first FSW_TOUCH_LOG events are
   written to the log with everything read from them. */
enum { P_TYPE = 47, P_SOURCE_POSITION = 41, P_BUTTONS = 6, E_POINTER = 6, E_TOUCH = 100, E_MOVE = 101, E_RELEASE = 102,
       FSW_TOUCH_LOG = 60, FSW_TOUCH_GAP_MS = 350, FSW_TOUCH_MARK_MS = 700 };
enum { P_DISPLAY = 11, P_FORMAT = 14, P_ID_STRING = 20, P_POINTER = 34, P_POSITION = 35, P_RENDER_BUFFERS = 37, P_SOURCE_SIZE = 40,
       P_USAGE = 48, P_STRIDE = 58, P_DISPLAY_COUNT = 59, P_DISPLAYS = 60, F_RGBA8888 = 8 };

static struct {
  int (*create_context)(void **, int);
  int (*destroy_context)(void *);
  int (*create_window_type)(void **, void *, int);
  int (*create_window_group)(void *, const char *);
  int (*destroy_window)(void *);
  int (*create_window_buffers)(void *, int);
  int (*ctx_iv)(void *, int, int *);
  int (*ctx_pv)(void *, int, void **);
  int (*set_iv)(void *, int, const int *);
  int (*set_cv)(void *, int, int, const char *);
  int (*set_pv)(void *, int, void **);
  int (*get_pv)(void *, int, void **);
  int (*buf_pv)(void *, int, void **);
  int (*buf_iv)(void *, int, int *);                            /* may be missing: then the packed stride */
  int (*post)(void *, void *, int, const int *, int);
  int (*create_event)(void **ev); int (*get_event)(void *ctx, void *ev, unsigned long long timeout); int (*event_iv)(void *ev, int prop, int *v);
} S;
static void *g_ctx, *g_win, *g_bufs[2], *g_px[2];
static int g_stride[2], g_index, g_configured, g_attached;
static uint32_t g_fb[FS_W * FS_H];

static long now_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (long)(t.tv_sec * 1000 + t.tv_nsec / 1000000); }

/* Lines are added, never started over by a new run. A log past FSW_LOG_MAX is started over. */
enum { FSW_LOG_MAX = 120000 };
static void logf_(const char *fmt, ...) {
  char b[400]; va_list ap; FILE *f;
  va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  f = fopen(FSW_LOG, "a");
  if (f) { fseek(f, 0, SEEK_END); if (ftell(f) > FSW_LOG_MAX) { fclose(f); f = fopen(FSW_LOG, "w"); } }
  if (f) { fprintf(f, "%ld [%d] %s\n", now_ms(), (int)getpid(), b); fclose(f); }
}

/* 12/30, second car test: every copy wrote its first line and was gone within 2 s without another line, so it did not give up
 * (each way of giving up logs) but was ended by a signal. From 0.9.6 the step being done is kept in g_stage, each step leaves a
 * line, and a fatal signal writes its number and that step before the program ends. */
static const char *volatile g_stage = "start";
static void stage(const char *what) { g_stage = what; logf_("step: %s", what); }
static void on_signal(int n) {
  static volatile int once;
  if (!once) { once = 1; logf_("ended by signal %d during: %s", n, g_stage); }
  exit(128 + n);
}

/* 12/30, the reason found for "ends right after its first line": the original's ready-built program (same head unit family)
 * takes neither popen/pclose nor usleep nor calloc from libc.so.3 — its popen is built in (it imports pipe, spawn, fdopen,
 * pathfind_r, confstr instead), so the head unit's libc.so.3 most likely has no popen to give. Ours asked the loader for popen
 * at its first layer-manager command and was ended there. This program now uses only what that program or our own working
 * tools are known to get from the head unit: system() with the answer in a file, nanosleep, malloc. */
#ifndef FSW_TMP
#define FSW_TMP "/dev/shmem/mini-apps-lmc.out"
#endif
#ifndef FSW_FIT
#define FSW_FIT 94
#endif
#ifndef FSW_FIT_FILE
#define FSW_FIT_FILE "/var/opt/hmi/data/ID5/MINIApps.fit"
#endif
static void sleep_ms(long ms) { struct timespec t; t.tv_sec = ms / 1000; t.tv_nsec = (ms % 1000) * 1000000L; nanosleep(&t, 0); }

/* one layer-manager command: 0 = it worked; what it printed (cut to the buffer) comes back */
static int lmc(char *out, size_t size, const char *fmt, ...) {
  char cmd[760]; va_list ap; size_t n = 0; int k, rc, fd;
  k = snprintf(cmd, sizeof cmd, "%s ", FSW_LMC);
  va_start(ap, fmt); k += vsnprintf(cmd + k, sizeof cmd - (size_t)k - 60, fmt, ap); va_end(ap);
  snprintf(cmd + k, sizeof cmd - (size_t)k, " > %s 2>/dev/null", FSW_TMP);
  if (out && size) out[0] = 0;
  rc = system(cmd);
  if (rc != 0) { logf_("lmc failed (%d): %s", rc, cmd); }
  if (out && size && (fd = open(FSW_TMP, O_RDONLY)) >= 0) {
    ssize_t r; while (n + 1 < size && (r = read(fd, out + n, size - 1 - n)) > 0) n += (size_t)r;
    out[n] = 0; close(fd);
  }
  return rc;
}

/* does the layer manager have a surface for our window yet */
static int lm_bound(void) {
  char out[1024]; const char *k; unsigned long id;
  lmc(out, sizeof out, "get surface %u", FSW_SURFACE);
  k = strstr(out, "native surface:");
  if (!k) return 0;
  id = strtoul(k + strlen("native surface:"), 0, 10);         /* 4294967295 (or more: strtoul stops there) = none */
  return id != 0 && id != 4294967295UL;
}

/* the layer's surfaces as the layer manager prints them; -1 = not readable (then nothing is changed) */
static int order_read(unsigned *ids, int max) {
  char out[2048]; const char *k; int n = 0;
  lmc(out, sizeof out, "get layer " FSW_LAYER);
  k = strstr(out, "surface render order:");
  if (!k) { logf_("render order not readable"); return -1; }
  k += strlen("surface render order:");
  for (;;) {
    char *e; unsigned long v;
    while (*k == ' ' || *k == ',' || *k == '\t' || *k == '\r') k++;
    if (!*k || *k == '\n') break;
    v = strtoul(k, &e, 0);
    if (e == k || v > 65535 || n == max) { logf_("render order not understood"); return -1; }
    ids[n++] = (unsigned)v; k = e;
    if (*k == '(') { while (*k && *k != ')') k++; if (!*k) return -1; k++; }
  }
  return n;
}
static int order_write(const unsigned *ids, int n) {
  char list[220]; size_t u = 0; int i, rc;
  if (n <= 0 || n > FSW_MAX_ORDER) return -1;
  list[0] = 0;
  for (i = 0; i < n; i++) u += (size_t)snprintf(list + u, sizeof list - u, "%s0x%x", i ? "," : "", ids[i]);
  rc = lmc(0, 0, "set layer " FSW_LAYER " render order %s", list);
  logf_("render order = %s (%d)", list, rc);
  return rc;
}

static void lm_hide(void) {
  unsigned ids[FSW_MAX_ORDER]; int n, m = 0, i;
  lmc(0, 0, "set surface %u visibility 0", FSW_SURFACE);
  n = order_read(ids, FSW_MAX_ORDER);
  for (i = 0; i < n; i++) if (ids[i] != FSW_SURFACE) ids[m++] = ids[i];
  if (m > 0 && m < n) order_write(ids, m);
  g_attached = 0;
}

/* 1 = in front of the iDrive picture and visible, 0 = not yet (the surface is not there yet), -1 = cannot */
static int lm_show(void) {
  unsigned ids[FSW_MAX_ORDER + 1]; int n, m = 0, hmi = -1, i;
  if (!g_configured) {
    if (!lm_bound()) return 0;
    if (lmc(0, 0, "set surface %u source region 0 0 %d %d", FSW_SURFACE, FS_W, FS_H) != 0 ||
        lmc(0, 0, "set surface %u destination region 0 0 %d %d", FSW_SURFACE, FS_W, FS_H) != 0 ||
        lmc(0, 0, "set surface %u opacity 1.0", FSW_SURFACE) != 0 ||
        0) return -1;
    /* 0.9.10 ("take the touch out"): the window gives up the keyboard and the pointer (devices 1 + 2) and keeps touch (4) for
       itself, where nothing reads it: a finger on the picture no longer presses the iDrive buttons under it. The controller
       stays with iDrive as before. If the unit refuses this mask, all three are given up as until now (devices 7). */
    if (lmc(0, 0, "set surface %u accept 0 input events from devices 3", FSW_SURFACE) != 0) {
      logf_("input: mask 3 refused, giving up all input");
      if (lmc(0, 0, "set surface %u accept 0 input events from devices 7", FSW_SURFACE) != 0) return -1;
    } else logf_("input: touch stays with the picture");
    g_configured = 1; logf_("surface set up");
  }
  n = order_read(ids, FSW_MAX_ORDER);
  if (n < 0) return -1;
  for (i = 0; i < n; i++) {
    if (ids[i] == FSW_SURFACE) continue;
    if (ids[i] == FSW_HMI) hmi = m;
    ids[m++] = ids[i];
  }
  if (hmi < 0 || m == FSW_MAX_ORDER) return 0;                  /* the iDrive picture is not in the layer just now */
  memmove(ids + hmi + 1, ids + hmi, (size_t)(m - hmi) * sizeof ids[0]);
  ids[hmi] = FSW_SURFACE;                                       /* directly in front of iDrive; everything else as it was */
  if (order_write(ids, m + 1) != 0 || lmc(0, 0, "set surface %u visibility 1", FSW_SURFACE) != 0) { lm_hide(); return -1; }
  g_attached = 1;
  return 1;
}

static int bind_screen(void) {
  static const char *const paths[] = {"libscreen.so.1", "/fs/sda0/lib/libscreen.so.1", "/lib/libscreen.so.1", "/usr/lib/libscreen.so.1", 0};
  void *h = 0; int i;
  stage("screen library");
  for (i = 0; paths[i] && !h; i++) h = dlopen(paths[i], RTLD_LAZY);   /* lazy, as a program linked against it would bind */
  if (!h) { logf_("libscreen not found"); return 0; }
  logf_("screen library: %s", paths[i - 1]);
#define SYM(field, name) do { *(void **)&S.field = dlsym(h, name); if (!S.field) { logf_("no %s", name); return 0; } } while (0)
  SYM(create_context, "screen_create_context"); SYM(destroy_context, "screen_destroy_context");
  SYM(create_window_type, "screen_create_window_type"); SYM(create_window_group, "screen_create_window_group");
  SYM(destroy_window, "screen_destroy_window"); SYM(create_window_buffers, "screen_create_window_buffers");
  SYM(ctx_iv, "screen_get_context_property_iv"); SYM(ctx_pv, "screen_get_context_property_pv");
  SYM(set_iv, "screen_set_window_property_iv"); SYM(set_cv, "screen_set_window_property_cv");
  SYM(set_pv, "screen_set_window_property_pv"); SYM(get_pv, "screen_get_window_property_pv");
  SYM(buf_pv, "screen_get_buffer_property_pv"); SYM(post, "screen_post_window");
  /* touch is an extra: a unit whose library lacks one of these simply has no touch (the controller works as before) */
  *(void **)&S.create_event = dlsym(h, "screen_create_event"); *(void **)&S.get_event = dlsym(h, "screen_get_event");
  *(void **)&S.event_iv = dlsym(h, "screen_get_event_property_iv");
  logf_(S.create_event && S.get_event && S.event_iv ? "touch: the screen library has events" : "touch: no event calls in the screen library, no touch");
#undef SYM
  *(void **)&S.buf_iv = dlsym(h, "screen_get_buffer_property_iv");
  return 1;
}

static void window_destroy(void) {
  if (g_win) S.destroy_window(g_win);
  if (g_ctx) S.destroy_context(g_ctx);
  g_ctx = g_win = 0; g_bufs[0] = g_bufs[1] = g_px[0] = g_px[1] = 0; g_configured = 0; g_index = 0;
}

static int window_make(void) {
  int usage = 1 | 4, format = F_RGBA8888, size[2] = {FS_W, FS_H}, pos[2] = {0, 0}, count = 0, i; char id[16]; const char *step;
  if (g_win) return 1;
  stage("layer manager: is our number free");                   /* asked first, before the screen library is loaded (as the original does) */
  for (i = 0; lm_bound(); i++) {                                /* a surface of this number from an earlier window: give it a moment */
    if (i == 4) { logf_("surface %u is already there", FSW_SURFACE); return 0; }
    sleep_ms(100);
  }
  if (!S.post && !bind_screen()) return 0;
#define STEP(name) do { step = name; stage(name); } while (0)
  STEP("context");
  if (S.create_context(&g_ctx, 0) != 0 || !g_ctx) goto fail;
  STEP("window");
  if (S.create_window_type(&g_win, g_ctx, 0) != 0 || !g_win) goto fail;
  STEP("display count");
  if (S.ctx_iv(g_ctx, P_DISPLAY_COUNT, &count) == 0 && count > 0 && count <= 16) {
    void *displays[16]; memset(displays, 0, sizeof displays);
    STEP("display");
    if (S.ctx_pv(g_ctx, P_DISPLAYS, displays) == 0 && displays[0] && S.set_pv(g_win, P_DISPLAY, displays) != 0) goto fail;
  }
  snprintf(id, sizeof id, "%u", FSW_SURFACE);
  STEP("group"); if (S.create_window_group(g_win, FSW_GROUP) != 0) goto fail;
  STEP("id"); if (S.set_cv(g_win, P_ID_STRING, (int)strlen(id), id) != 0) goto fail;
  STEP("usage"); if (S.set_iv(g_win, P_USAGE, &usage) != 0) goto fail;
  STEP("format"); if (S.set_iv(g_win, P_FORMAT, &format) != 0) goto fail;
  STEP("position"); if (S.set_iv(g_win, P_POSITION, pos) != 0) goto fail;
  STEP("size"); if (S.set_iv(g_win, P_SOURCE_SIZE, size) != 0) goto fail;
  STEP("buffers"); if (S.create_window_buffers(g_win, 2) != 0 || S.get_pv(g_win, P_RENDER_BUFFERS, g_bufs) != 0) goto fail;
  STEP("buffer memory");
#undef STEP
  for (i = 0; i < 2; i++) {
    int measured = 0;
    if (!g_bufs[i] || S.buf_pv(g_bufs[i], P_POINTER, &g_px[i]) != 0 || !g_px[i]) goto fail;
    g_stride[i] = FS_W * 4;                                     /* this Screen may refuse the stride question: then the packed one */
    if (S.buf_iv && S.buf_iv(g_bufs[i], P_STRIDE, &measured) == 0 && measured >= g_stride[i]) g_stride[i] = measured;
  }
  logf_("window made, id %s, displays %d, stride %d", id, count, g_stride[0]);
  return 1;
fail:
  logf_("window: %s failed", step);
  window_destroy();
  return 0;
}

/* the frame into the buffer that is drawn next, and on to the screen */
/* 0.9.9 (car, 12/30: "the layout is cut off a little"): the picture is drawn at FSW_FIT percent of the screen, centred, black
   around it. A file FSW_FIT_FILE with a number 80..100 overrides it. Bilinear, 8-bit weights; 100 = the plain copy. */
static int g_fit = FSW_FIT;
static void fit_load(void) {
  char b[16]; const int fd = open(FSW_FIT_FILE, O_RDONLY); long n;
  if (fd < 0) return;
  n = read(fd, b, sizeof b - 1); close(fd);
  if (n > 0) { int v = 0, i; b[n] = 0; for (i = 0; b[i] >= '0' && b[i] <= '9'; i++) v = v * 10 + (b[i] - '0'); if (v >= 80 && v <= 100) g_fit = v; }
}
static void fit_row(uint32_t *d, const uint32_t *f, int y, int ow, int oh, int ox, int oy) {
  int x;
  if (y < oy || y >= oy + oh) { for (x = 0; x < FS_W; x++) d[x] = 0xFF000000u; return; }
  {
    const unsigned sy = (unsigned)(y - oy) * (unsigned)(FS_H - 1) * 256u / (unsigned)(oh - 1), y0 = sy >> 8, wy = sy & 255u;
    const uint32_t *r0 = f + y0 * FS_W, *r1 = f + (y0 + 1 < FS_H ? y0 + 1 : y0) * FS_W;
    for (x = 0; x < ox; x++) d[x] = 0xFF000000u;
    for (x = 0; x < ow; x++) {
      const unsigned sx = (unsigned)x * (unsigned)(FS_W - 1) * 256u / (unsigned)(ow - 1), x0 = sx >> 8, wx = sx & 255u, x1 = x0 + 1 < FS_W ? x0 + 1 : x0;
      const uint32_t a = r0[x0], b = r0[x1], c = r1[x0], e = r1[x1];
      /* red+blue and green apart: two channels a multiply */
      const uint32_t t_rb = ((a & 0xFF00FFu) * (256u - wx) + (b & 0xFF00FFu) * wx) >> 8 & 0xFF00FFu, t_g = ((a & 0xFF00u) * (256u - wx) + (b & 0xFF00u) * wx) >> 8 & 0xFF00u;
      const uint32_t u_rb = ((c & 0xFF00FFu) * (256u - wx) + (e & 0xFF00FFu) * wx) >> 8 & 0xFF00FFu, u_g = ((c & 0xFF00u) * (256u - wx) + (e & 0xFF00u) * wx) >> 8 & 0xFF00u;
      d[ox + x] = 0xFF000000u | ((t_rb * (256u - wy) + u_rb * wy) >> 8 & 0xFF00FFu) | ((t_g * (256u - wy) + u_g * wy) >> 8 & 0xFF00u);
    }
    for (x = ox + ow; x < FS_W; x++) d[x] = 0xFF000000u;
  }
}
static int window_post(void) {
  const int rect[4] = {0, 0, FS_W, FS_H}; int x, y;
  if (!g_win || !g_px[g_index]) return 0;
  {
    const int ow = FS_W * g_fit / 100 & ~1, oh = FS_H * g_fit / 100 & ~1, ox = (FS_W - ow) / 2, oy = (FS_H - oh) / 2;
    for (y = 0; y < FS_H; y++) {
      uint32_t *d = (uint32_t *)(void *)((unsigned char *)g_px[g_index] + (size_t)y * (size_t)g_stride[g_index]); const uint32_t *f = g_fb + y * FS_W;
      if (g_fit >= 100) for (x = 0; x < FS_W; x++) d[x] = 0xFF000000u | f[x];
      else fit_row(d, g_fb, y, ow, oh, ox, oy);
    }
  }
  if (S.post(g_win, g_bufs[g_index], 1, rect, 0) != 0) { logf_("post failed"); return 0; }
  g_index ^= 1;
  return 1;
}

/* ---- touch (0.9.49). The window has kept touch for itself since 0.9.10 (lm_show: the finger must not press the iDrive buttons
 * under the picture); until now nothing read it. A finger coming down is turned into the picture's own 1280x480 (the picture
 * is drawn at g_fit % in the middle of the screen, so the screen's place is scaled back the same way window_post scales it),
 * matched to a button (fs_hit) and told to the plugin, which makes iDrive do what a press of the controller on that button
 * does. A ring is drawn where the finger was taken to be, for FSW_TOUCH_MARK_MS: the owner sees whether the place is right. */
static void *g_event;
static int g_touch_logged, g_touch_down, g_touch_sent;
static long g_touch_at;
static struct { long at; int x, y, on, hit; } g_mark;
static void touch_to_picture(int sx, int sy, int *px, int *py) {
  const int ow = FS_W * g_fit / 100 & ~1, oh = FS_H * g_fit / 100 & ~1, ox = (FS_W - ow) / 2, oy = (FS_H - oh) / 2;
  if (g_fit >= 100) { *px = sx; *py = sy; return; }
  *px = ((sx - ox) * FS_W + ow / 2) / ow; *py = ((sy - oy) * FS_H + oh / 2) / oh;
}
static void touch_mark_draw(long now) {           /* a white ring with a dark edge (red when no button was there) */
  int dx, dy;
  if (!g_mark.on || now - g_mark.at >= FSW_TOUCH_MARK_MS) return;
  for (dy = -24; dy <= 24; dy++)
    for (dx = -24; dx <= 24; dx++) {
      const int x = g_mark.x + dx, y = g_mark.y + dy, d2 = dx * dx + dy * dy;
      if (x < 0 || y < 0 || x >= FS_W || y >= FS_H || d2 < 15 * 15 || d2 > 24 * 24) continue;
      g_fb[y * FS_W + x] = d2 >= 18 * 18 && d2 <= 21 * 21 ? (g_mark.hit ? 0xFFFFFFu : 0xFF3030u) : 0x101010u;
    }
}
/* reads what the screen has for the window; 1 = the picture must be drawn again */
static int touch_poll(int tab, int shown, int sock, const struct sockaddr_in *peer, int have_peer, long now) {
  int n = 0, dirty = 0;
  if (g_mark.on && now - g_mark.at >= FSW_TOUCH_MARK_MS) { g_mark.on = 0; dirty = 1; }
  if (!g_ctx || !S.get_event || !S.create_event || !S.event_iv) return dirty;
  if (!g_event && (S.create_event(&g_event) != 0 || !g_event)) { S.get_event = 0; logf_("touch: no event object, no touch"); return dirty; }
  while (n++ < 32 && S.get_event(g_ctx, g_event, 0ULL) == 0) {
    int type = 0, pos[2] = {-1, -1}, src[2] = {-1, -1}, btn = 0, have_src, have_pos, press, sx, sy, px, py, kind = 0, index = 0, hit;
    if (S.event_iv(g_event, P_TYPE, &type) != 0 || type == 0) break;       /* 0 = nothing waiting */
    have_src = S.event_iv(g_event, P_SOURCE_POSITION, src) == 0; have_pos = S.event_iv(g_event, P_POSITION, pos) == 0;
    if (type == E_POINTER) S.event_iv(g_event, P_BUTTONS, &btn);
    press = type == E_TOUCH || (type == E_POINTER && btn && !g_touch_down);
    if (type == E_POINTER) g_touch_down = btn != 0;
    if (type == E_RELEASE) g_touch_down = 0;
    if (g_touch_logged < FSW_TOUCH_LOG && type != E_MOVE) {
      g_touch_logged++;
      logf_("touch: event %d, on the screen %d,%d%s, in the window %d,%d%s, buttons %d", type, pos[0], pos[1], have_pos ? "" : " (not given)",
            src[0], src[1], have_src ? "" : " (not given)", btn);
    }
    if (!press || !shown) continue;
    if (have_src && src[0] >= 0 && src[0] < FS_W && src[1] >= 0 && src[1] < FS_H) { sx = src[0]; sy = src[1]; }
    else if (have_pos && pos[0] >= 0 && pos[0] < FS_W && pos[1] >= 0 && pos[1] < FS_H) { sx = pos[0]; sy = pos[1]; }
    else { if (g_touch_logged < FSW_TOUCH_LOG + 20) { g_touch_logged++; logf_("touch: a place outside the screen, not taken"); } continue; }
    if (now - g_touch_at < FSW_TOUCH_GAP_MS) continue;                      /* one finger, one press */
    g_touch_at = now;
    touch_to_picture(sx, sy, &px, &py);
    hit = fs_hit(tab, px, py, &kind, &index);
    g_mark.at = now; g_mark.x = px; g_mark.y = py; g_mark.on = 1; g_mark.hit = hit; dirty = 1;
    if (g_touch_sent < 400) logf_("touch: finger at %d,%d on the screen = %d,%d in the picture (screen %d): %s %d", sx, sy, px, py, tab,
                                  !hit ? "no button there" : kind == 0 ? "tile" : kind == 1 ? "home button" : "button", hit ? index : -1);
    if (hit && have_peer) {
      struct fs_touch t; memset(&t, 0, sizeof t);
      t.magic = FS_MAGIC; t.type = FS_TOUCH; t.tab = (uint8_t)tab; t.kind = (uint8_t)kind; t.index = (uint8_t)index;
      t.x = (int16_t)px; t.y = (int16_t)py; t.rx = (int16_t)sx; t.ry = (int16_t)sy; t.seq = (uint32_t)++g_touch_sent;
      sendto(sock, &t, sizeof t, 0, (const struct sockaddr *)peer, sizeof *peer);
    }
  }
  return dirty;
}

static int unz(unsigned char *d, unsigned long *n, const unsigned char *s, unsigned long m) {
  static int (*un)(unsigned char *, unsigned long *, const unsigned char *, unsigned long);
  if (!un) {
    static const char *const paths[] = {"libz.so.2", "/usr/lib/libz.so.2", "/lib/libz.so.2", "/fs/sda0/lib/libz.so.2", "libz.so.1", "libz.so", 0};
    void *h = 0; int i;
    for (i = 0; paths[i] && !h; i++) h = dlopen(paths[i], RTLD_NOW);
    if (h) *(void **)&un = dlsym(h, "uncompress");
    if (!un) { logf_("libz not found"); return -1; }
  }
  return un(d, n, s, m);
}

static unsigned char *file_all(const char *path, long *size) {   /* open / read: what the original's program also takes from libc */
  FILE *f = fopen(path, "rb"); unsigned char *p; long n, got = 0; int fd;
  if (!f) return 0;
  fseek(f, 0, SEEK_END); n = ftell(f); fclose(f);
  p = n > 0 ? (unsigned char *)malloc((size_t)n) : 0;
  if (!p || (fd = open(path, O_RDONLY)) < 0) { free(p); return 0; }
  while (got < n) { ssize_t r = read(fd, p + got, (size_t)(n - got)); if (r <= 0) break; got += r; }
  close(fd);
  if (got != n) { free(p); return 0; }
  *size = n; return p;
}

/* the factory card's pictures: this car's own two backgrounds (the names are HMI NBTEvo_ID5_2403's, as tools/theme/make_themes.py),
   the saved factory copy first (a theme may stand in the live file's place). Read once; nothing is written. */
static void factory_thumbs(void) {
  static const char *const rel[2] = {"mini/id6l/widgetasset/deliveries/Background/id6light_background/bitmaps/1d8b4c501eec13a2tex_backgroundglobal_bitmap.png",
                                     "mini/id6l/widgetasset/deliveries/Background/id6light_background/bitmaps/8c5802ca3764dfc3tex_backgroundgokart_bitmap.png"};
  static const char *const root[2] = {"/var/opt/hmi/data/ID5/MINITheme/factory/", "/fs/sda0/opt/hmi/ID5/data/ro/"};
  static const uint32_t ring[2] = {0x73F7FFu, 0xCC0511u};   /* the factory cursor colours, normal and sport */
  int k, r, ok = 0;
  for (k = 0; k < 2; k++) {
    unsigned char *file = 0, *rows; long size = 0; int w, h, bpp; char path[300];
    for (r = 0; r < 2 && !file; r++) { snprintf(path, sizeof path, "%s%s", root[r], rel[k]); file = file_all(path, &size); }
    if (!file) { logf_("factory picture %d: not on this car under its usual name", k); continue; }
    rows = fs_png_rows(file, (unsigned long)size, unz, malloc, free, &w, &h, &bpp);
    free(file);
    if (!rows) { logf_("factory picture %d: not read (%ld bytes)", k, size); continue; }
    fs_png_shrink(rows, w, h, bpp, g_fact_card[k], 114, 43); fs_png_ring(g_fact_card[k], 114, 43, ring[k]);
    fs_png_shrink(rows, w, h, bpp, g_fact_tile[k], 248, 93); fs_png_ring(g_fact_tile[k], 248, 93, ring[k]);
    free(rows); ok++;
    logf_("factory picture %d: %dx%d from %s", k, w, h, r == 1 ? "the saved factory copy" : "the live file");
  }
  g_fact_have = ok == 2;
}

static void car_cfg(const char *path) {
  char line[96] = "", body[16] = "", stripe[16] = "", under[16] = ""; int model = 0; FILE *f;
  A.car.model = 0; A.car.body = 0xE81228u; A.car.has_stripe = 0; A.car.under = 0x96BEFFu; A.car.has_under = 1;
  if (!path || !(f = fopen(path, "r"))) return;
  if (fgets(line, sizeof line, f) && sscanf(line, "%d %15s %15s %15s", &model, body, stripe, under) >= 2) {
    A.car.model = model >= 0 && model < 5 ? model : 0; A.car.body = (uint32_t)strtoul(body, 0, 16);
    if (stripe[0] && stripe[0] != '-') { A.car.stripe = (uint32_t)strtoul(stripe, 0, 16); A.car.has_stripe = 1; }
    if (under[0] == '-') A.car.has_under = 0; else if (under[0]) A.car.under = (uint32_t)strtoul(under, 0, 16);
  }
  fclose(f);
}

int main(int argc, char **argv) {
  struct sockaddr_in a, peer; int have_peer = 0; int sock, shown = 0, dirty = 0, failed = 0, waits = 0, shows_n = 0, shows_i = 0;
  long size = 0, t_show = -100000, t_any, t_draw = 0, t_hidden = 0, shows[FSW_MAX_SHOWS];
  struct fs_show show; unsigned char *pack;
  union { uint32_t magic; struct { uint32_t magic; uint8_t type; } h; unsigned char raw[1024]; } m;
  memset(&show, 0, sizeof show);
  logf_("mini-apps-screen " GAUGE_TAG);
  { static const int fatal[] = {4 /* ILL */, 6 /* ABRT */, 8 /* FPE */, 10 /* BUS */, 11 /* SEGV */, 12 /* SYS */, 13 /* PIPE */, 15 /* TERM */};
    unsigned i; for (i = 0; i < sizeof fatal / sizeof fatal[0]; i++) signal(fatal[i], on_signal); }
  stage("picture pack");
  if (argc < 2 || !(pack = file_all(argv[1], &size))) { logf_("no picture pack"); return 2; }
  if (!fs_open(pack, (unsigned long)size, unz, g_fb)) { logf_("picture pack not usable"); return 2; }
  logf_("picture pack: %ld bytes", size);
  fit_load(); logf_("picture size: %d%% of the screen", g_fit);
  car_cfg(argc > 2 ? argv[2] : 0);
  stage("factory pictures");
  factory_thumbs();
  stage("socket");
  sock = socket(AF_INET, SOCK_DGRAM, 0);
  memset(&a, 0, sizeof a);
#ifdef __QNX__
  a.sin_len = sizeof a;
#endif
  a.sin_family = AF_INET; a.sin_port = htons(FS_PORT); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  /* no SO_REUSEADDR: a second copy must fail to bind (UDP needs no address reuse), or two programs would draw the same window */
  if (sock < 0 || bind(sock, (struct sockaddr *)&a, sizeof a) != 0) { logf_("port %d taken", FS_PORT); return 3; }   /* another copy runs: leave it to that one */
  t_any = now_ms();
  stage("waiting for the plugin");
  for (;;) {
    long now; int want; ssize_t n;
    struct sockaddr_in from; socklen_t fl = sizeof from;
    while ((n = recvfrom(sock, m.raw, sizeof m.raw, MSG_DONTWAIT, (struct sockaddr *)&from, &fl)) > 0) {
      const socklen_t got = fl;
      fl = sizeof from;
      if (n < 5 || m.magic != FS_MAGIC) continue;
      if (got >= sizeof from) { peer = from; have_peer = 1; }   /* where a touch is told: the plugin's own socket */
      t_any = now_ms();
#define TAKE(T, dst) if ((size_t)n >= sizeof(T)) { memcpy(&(dst), m.raw, sizeof(T)); dirty = 1; }
      switch (m.h.type) {
      case FS_SHOW: if ((size_t)n >= sizeof show) { struct fs_show s; memcpy(&s, m.raw, sizeof s); if (s.tab != show.tab || s.sel != show.sel || s.visible != show.visible || s.gear != show.gear) dirty = 1; show = s; A.host_gear = s.gear; if (s.visible) t_show = t_any; } break;
      case FS_BOOST: TAKE(struct fs_boost, A.boost) break;
      case FS_SHIFT: TAKE(struct fs_shift, A.shift) break;
      case FS_LAUNCH: TAKE(struct fs_launch, A.launch) break;
      case FS_CODES: TAKE(struct fs_codes, A.codes) break;
      case FS_TYRES: TAKE(struct fs_tyres, A.tyres) break;
      case FS_SERVICE: TAKE(struct fs_service, A.svc) break;
      case FS_THEME: TAKE(struct fs_theme, A.theme) break;
      case FS_SIDE: TAKE(struct fs_side, A.side) break;
      case FS_CAR: if ((size_t)n >= sizeof(struct fs_carmsg)) { struct fs_carmsg c; memcpy(&c, m.raw, sizeof c); A.car.unit_chosen = c.pad[0] ? 1 : 0; A.car.model = c.model < 5 ? c.model : 0; A.car.body = c.body; A.car.stripe = c.stripe; A.car.under = c.under; A.car.has_stripe = c.has_stripe; A.car.has_under = c.has_under; A.car.punit = c.punit < 3 ? c.punit : 0; A.car.tunit = c.tunit ? 1 : 0; dirty = 1; } break;
      case FS_ODO: if ((size_t)n >= sizeof(struct fs_odo)) { struct fs_odo o; memcpy(&o, m.raw, sizeof o); A.odo_km = o.km; dirty = 1; } break;
      default: break;
      }
#undef TAKE
    }
    now = now_ms();
    if (touch_poll(show.tab == 255 ? FS_TAB_HOME : (int)show.tab, shown, sock, &peer, have_peer, now)) dirty = 1;
    want = show.visible && now - t_show < FSW_SHOW_MS && !failed;
    if (want && !shown) {
      int r;
      if (!waits) {                                             /* a new show (not the wait for the surface of this one) */
        if (shows_n == FSW_MAX_SHOWS && now - shows[shows_i] < FSW_SHOWS_MS) {
          failed = 1; logf_("shown and hidden %d times in %d s: staying out", FSW_MAX_SHOWS, FSW_SHOWS_MS / 1000); window_destroy(); continue;
        }
        shows[shows_i] = now; shows_i = (shows_i + 1) % FSW_MAX_SHOWS; if (shows_n < FSW_MAX_SHOWS) shows_n++;
      }
      if (!window_make()) { failed = 1; continue; }             /* no window on this unit: stay out of the way for good */
      if (!waits) stage("first picture");
      fs_render(show.tab, show.sel);
      if (!waits) stage("first post");
      if (!window_post()) { failed = 1; window_destroy(); continue; }
      if (!waits) stage("layer manager: show");
      r = lm_show();
      if (r < 0 || (r == 0 && ++waits >= FSW_BIND_TRIES)) {
        failed = 1; logf_(r < 0 ? "could not come to the front" : "the layer manager made no surface for the window");
        lm_hide(); window_destroy(); continue;
      }
      if (r == 0) { sleep_ms(60); continue; }
      waits = 0; shown = 1; dirty = 0; t_draw = now; g_stage = "shown"; logf_("shown, tab %d", (int)show.tab);
    } else if (!want && shown) {
      lm_hide(); shown = 0; waits = 0; t_hidden = now; logf_("hidden");
    } else if (shown && (dirty || now - t_draw >= 500) && now - t_draw >= FSW_FRAME_MS) {
      fs_render(show.tab, show.sel);
      touch_mark_draw(now);
      if (!window_post()) { failed = 1; lm_hide(); window_destroy(); shown = 0; continue; }
      dirty = 0; t_draw = now;
    }
    if (!want && !shown && g_win && now - t_hidden >= FSW_RELEASE_MS) { if (waits) lm_hide(); waits = 0; window_destroy(); }   /* a tab change comes back within this */
    if (now - t_any > FSW_IDLE_MS) { if (shown || waits) lm_hide(); logf_("no plugin, ending"); break; }
    sleep_ms(shown ? 15 : 60);
  }
  window_destroy();
  return 0;
}
