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
 * Hiding is two steps and the first needs no other program: a fully see-through frame is posted at once (whatever iDrive
 * shows is visible again in the same frame), then the surface is taken out of the layer's order and made invisible.
 *
 * Facts about this head unit (numbers and command wording only; the code is ours):
 *   libscreen.so.1 is in /fs/sda0/lib; window properties BUFFER_SIZE 5, FORMAT 14, ID_STRING 20, POINTER 34, POSITION 35,
 *   RENDER_BUFFERS 37, SIZE 40, USAGE 48; format RGBA8888 = 8 (a pixel is 0xAARRGGBB); the window's ID string is the
 *   surface number in decimal; the first post makes the layer manager's surface.
 *   /opt/sys/bin/LayerManagerControl: "get layer 0x80000000" prints "surface render order: 256(0x100), 1281(0x501),";
 *   "set layer 0x80000000 render order 0x..,0x.."; "set surface N visibility 0|1", "source region x y w h",
 *   "destination region x y w h", "opacity 1.0". 256 is the iDrive picture, 1280-1282 CarPlay / Android Auto.
 * Not yet seen on a car by us: every line of this file. The log (FSW_LOG) says how far it got.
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
#include <dlfcn.h>
#include "fs_scenes.c"

#ifndef GAUGE_TAG
#define GAUGE_TAG "gauge-dev"
#endif
#define FSW_SURFACE 1320u                 /* ours; 256 iDrive, 1280-1282 phone projection, 1301-1317 another project's */
#define FSW_LAYER "0x80000000"
#ifndef FSW_LMC
#define FSW_LMC "LD_LIBRARY_PATH=/opt/sys/lib:/fs/sda0/opt/sys/lib:/lib:/fs/sda0/lib:/usr/lib /opt/sys/bin/LayerManagerControl"
#endif
#ifndef FSW_LOG
#define FSW_LOG "/dev/shmem/mini-apps-screen.log"
#endif
enum { FSW_SHOW_MS = 1000, FSW_IDLE_MS = 15000, FSW_FRAME_MS = 40, FSW_MAX_ORDER = 16 };
enum { P_BUFFER_SIZE = 5, P_FORMAT = 14, P_ID_STRING = 20, P_POINTER = 34, P_POSITION = 35, P_RENDER_BUFFERS = 37, P_SIZE = 40, P_USAGE = 48, F_RGBA8888 = 8 };

static struct {
  int (*create_context)(void **, int);
  int (*destroy_context)(void *);
  int (*create_window_type)(void **, void *, int);
  int (*destroy_window)(void *);
  int (*create_window_buffers)(void *, int);
  int (*set_iv)(void *, int, const int *);
  int (*set_cv)(void *, int, int, const char *);
  int (*get_pv)(void *, int, void **);
  int (*buf_pv)(void *, int, void **);
  int (*post)(void *, void *, int, const int *, int);
} S;
static void *g_ctx, *g_win;
static int g_surface_made, g_raised;
static uint32_t g_fb[FS_W * FS_H];

static long now_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (long)(t.tv_sec * 1000 + t.tv_nsec / 1000000); }

/* Lines are added, never started over by a new run: a second copy that only finds the port taken, or the program started
 * again after an idle end, must not wipe what the run before it wrote. A log past FSW_LOG_MAX is started over. */
enum { FSW_LOG_MAX = 120000 };
static void logf_(const char *fmt, ...) {
  char b[400]; va_list ap; FILE *f;
  va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  f = fopen(FSW_LOG, "a");
  if (f) { fseek(f, 0, SEEK_END); if (ftell(f) > FSW_LOG_MAX) { fclose(f); f = fopen(FSW_LOG, "w"); } }
  if (f) { fprintf(f, "%ld [%d] %s\n", now_ms(), (int)getpid(), b); fclose(f); }
}

/* one layer-manager command; what it printed (cut to the buffer) comes back */
static int lmc(char *out, size_t size, const char *fmt, ...) {
  char cmd[700]; va_list ap; FILE *p; size_t n = 0; int k;
  k = snprintf(cmd, sizeof cmd, "%s ", FSW_LMC);
  va_start(ap, fmt); vsnprintf(cmd + k, sizeof cmd - (size_t)k, fmt, ap); va_end(ap);
  if (out && size) out[0] = 0;
  p = popen(cmd, "r");
  if (!p) { logf_("lmc cannot run: %s", cmd + k); return -1; }
  if (out && size) { size_t r; while (n + 1 < size && (r = fread(out + n, 1, size - 1 - n, p)) > 0) n += r; out[n] = 0; }
  else { char sink[128]; while (fread(sink, 1, sizeof sink, p) > 0) {} }
  return pclose(p);
}

/* the layer's surfaces, front first, as the layer manager prints them; -1 = the line is not there (then nothing is changed) */
static int order_read(unsigned *ids, int max) {
  char out[2048]; const char *k; int n = 0;
  lmc(out, sizeof out, "get layer " FSW_LAYER);
  k = strstr(out, "surface render order:");
  if (!k) { logf_("render order not readable"); return -1; }
  k += strlen("surface render order:");
  while (n < max) {
    char *e; unsigned long v;
    while (*k == ' ' || *k == ',') k++;
    if (*k < '0' || *k > '9') break;
    v = strtoul(k, &e, 10);
    if (e == k) break;
    ids[n++] = (unsigned)v; k = e;
    if (*k == '(') { while (*k && *k != ')') k++; if (*k) k++; }
  }
  return n;
}
static void order_write(const unsigned *ids, int n) {
  char list[220]; size_t u = 0; int i;
  list[0] = 0;
  for (i = 0; i < n && u + 14 < sizeof list; i++) u += (size_t)snprintf(list + u, sizeof list - u, "%s0x%x", i ? "," : "", ids[i]);
  lmc(0, 0, "set layer " FSW_LAYER " render order %s", list);
  logf_("render order = %s", list);
}

static int bind_screen(void) {
  static const char *const paths[] = {"libscreen.so.1", "/fs/sda0/lib/libscreen.so.1", "/lib/libscreen.so.1", "/usr/lib/libscreen.so.1", 0};
  void *h = 0; int i;
  for (i = 0; paths[i] && !h; i++) h = dlopen(paths[i], RTLD_NOW);
  if (!h) { logf_("libscreen not found"); return 0; }
#define SYM(field, name) do { *(void **)&S.field = dlsym(h, name); if (!S.field) { logf_("no %s", name); return 0; } } while (0)
  SYM(create_context, "screen_create_context"); SYM(destroy_context, "screen_destroy_context");
  SYM(create_window_type, "screen_create_window_type"); SYM(destroy_window, "screen_destroy_window");
  SYM(create_window_buffers, "screen_create_window_buffers"); SYM(set_iv, "screen_set_window_property_iv");
  SYM(set_cv, "screen_set_window_property_cv"); SYM(get_pv, "screen_get_window_property_pv");
  SYM(buf_pv, "screen_get_buffer_property_pv"); SYM(post, "screen_post_window");
#undef SYM
  return 1;
}

static int window_make(void) {
  int usage = 1 | 4, format = F_RGBA8888, size[2] = {FS_W, FS_H}, pos[2] = {0, 0}; char id[16];
  if (g_win) return 1;
  if (!S.post && !bind_screen()) return 0;
  if (S.create_context(&g_ctx, 0) != 0 || !g_ctx) { logf_("create_context failed"); return 0; }
  if (S.create_window_type(&g_win, g_ctx, 0) != 0 || !g_win) { logf_("create_window failed"); S.destroy_context(g_ctx); g_ctx = g_win = 0; return 0; }
  snprintf(id, sizeof id, "%u", FSW_SURFACE);
  S.set_cv(g_win, P_ID_STRING, (int)strlen(id), id);
  S.set_iv(g_win, P_USAGE, &usage); S.set_iv(g_win, P_FORMAT, &format);
  S.set_iv(g_win, P_BUFFER_SIZE, size); S.set_iv(g_win, P_SIZE, size); S.set_iv(g_win, P_POSITION, pos);
  if (S.create_window_buffers(g_win, 2) != 0) { logf_("create_window_buffers failed"); S.destroy_window(g_win); S.destroy_context(g_ctx); g_ctx = g_win = 0; return 0; }
  logf_("window made, id %s", id);
  return 1;
}

/* the frame (or nothing at all when clear) into the buffer that is drawn next, and on to the screen */
static int window_post(int clear) {
  void *bufs[2] = {0, 0}; void *px = 0; const int rect[4] = {0, 0, FS_W, FS_H}; uint32_t *d; int i;
  if (!g_win) return 0;
  S.get_pv(g_win, P_RENDER_BUFFERS, bufs);
  if (!bufs[0]) { logf_("no render buffer"); return 0; }
  S.buf_pv(bufs[0], P_POINTER, &px);
  if (!px) { logf_("no buffer memory"); return 0; }
  d = (uint32_t *)px;
  if (clear) memset(d, 0, sizeof g_fb);
  else for (i = 0; i < FS_W * FS_H; i++) d[i] = 0xFF000000u | g_fb[i];
  return S.post(g_win, bufs[0], 1, rect, 0) == 0;
}

static void raise_(void) {
  unsigned ids[FSW_MAX_ORDER + 1], out[FSW_MAX_ORDER + 1]; int n, m = 0, i;
  if (!g_surface_made) {                                        /* the first post makes the surface; then where it goes */
    window_post(1);
    lmc(0, 0, "set surface %u source region 0 0 %d %d", FSW_SURFACE, FS_W, FS_H);
    lmc(0, 0, "set surface %u destination region 0 0 %d %d", FSW_SURFACE, FS_W, FS_H);
    lmc(0, 0, "set surface %u opacity 1.0", FSW_SURFACE);
    g_surface_made = 1;
  }
  n = order_read(ids, FSW_MAX_ORDER);
  if (n < 0) return;                                            /* not readable: nothing is touched, the window stays unseen */
  out[m++] = FSW_SURFACE;
  for (i = 0; i < n; i++) if (ids[i] != FSW_SURFACE) out[m++] = ids[i];
  order_write(out, m);
  lmc(0, 0, "set surface %u visibility 1", FSW_SURFACE);
  g_raised = 1;
}
static void lower_(void) {
  unsigned ids[FSW_MAX_ORDER]; int n, m = 0, i;
  window_post(1);                                               /* at once, by ourselves */
  if (!g_surface_made) return;
  n = order_read(ids, FSW_MAX_ORDER);
  if (n >= 0) {
    for (i = 0; i < n; i++) if (ids[i] != FSW_SURFACE) ids[m++] = ids[i];
    if (m != n) { if (!m) { ids[0] = 0x100u; m = 1; } order_write(ids, m); }
  }
  lmc(0, 0, "set surface %u visibility 0", FSW_SURFACE);
  g_raised = 0;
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

static unsigned char *file_all(const char *path, long *size) {
  FILE *f = fopen(path, "rb"); unsigned char *p; long n;
  if (!f) return 0;
  fseek(f, 0, SEEK_END); n = ftell(f); fseek(f, 0, SEEK_SET);
  p = n > 0 ? (unsigned char *)malloc((size_t)n) : 0;
  if (p && fread(p, 1, (size_t)n, f) != (size_t)n) { free(p); p = 0; }
  fclose(f); *size = n; return p;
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
  struct sockaddr_in a; int sock, shown = 0, dirty = 0, failed = 0; long size = 0, t_show = -100000, t_any, t_draw = 0;
  struct fs_show show; unsigned char *pack;
  union { uint32_t magic; struct { uint32_t magic; uint8_t type; } h; unsigned char raw[1024]; } m;
  memset(&show, 0, sizeof show);
  logf_("mini-apps-screen " GAUGE_TAG);
  if (argc < 2 || !(pack = file_all(argv[1], &size))) { logf_("no picture pack"); return 2; }
  if (!fs_open(pack, (unsigned long)size, unz, g_fb)) { logf_("picture pack not usable"); return 2; }
  car_cfg(argc > 2 ? argv[2] : 0);
  sock = socket(AF_INET, SOCK_DGRAM, 0);
  memset(&a, 0, sizeof a);
#ifdef __QNX__
  a.sin_len = sizeof a;
#endif
  a.sin_family = AF_INET; a.sin_port = htons(FS_PORT); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  /* no SO_REUSEADDR: a second copy must fail to bind (UDP needs no address reuse), or two programs would draw the same window */
  if (sock < 0 || bind(sock, (struct sockaddr *)&a, sizeof a) != 0) { logf_("port %d taken", FS_PORT); return 3; }   /* another copy runs: leave it to that one */
  t_any = now_ms();
  for (;;) {
    long now; int want; ssize_t n;
    while ((n = recvfrom(sock, m.raw, sizeof m.raw, MSG_DONTWAIT, 0, 0)) > 0) {
      if (n < 5 || m.magic != FS_MAGIC) continue;
      t_any = now_ms();
#define TAKE(T, dst) if ((size_t)n >= sizeof(T)) { memcpy(&(dst), m.raw, sizeof(T)); dirty = 1; }
      switch (m.h.type) {
      case FS_SHOW: if ((size_t)n >= sizeof show) { struct fs_show s; memcpy(&s, m.raw, sizeof s); if (s.tab != show.tab || s.sel != show.sel || s.visible != show.visible) dirty = 1; show = s; if (s.visible) t_show = t_any; } break;
      case FS_BOOST: TAKE(struct fs_boost, A.boost) break;
      case FS_SHIFT: TAKE(struct fs_shift, A.shift) break;
      case FS_LAUNCH: TAKE(struct fs_launch, A.launch) break;
      case FS_CODES: TAKE(struct fs_codes, A.codes) break;
      case FS_TYRES: TAKE(struct fs_tyres, A.tyres) break;
      case FS_SERVICE: TAKE(struct fs_service, A.svc) break;
      case FS_CAR: if ((size_t)n >= sizeof(struct fs_carmsg)) { struct fs_carmsg c; memcpy(&c, m.raw, sizeof c); A.car.model = c.model < 5 ? c.model : 0; A.car.body = c.body; A.car.stripe = c.stripe; A.car.under = c.under; A.car.has_stripe = c.has_stripe; A.car.has_under = c.has_under; A.car.punit = c.punit < 3 ? c.punit : 0; A.car.tunit = c.tunit ? 1 : 0; dirty = 1; } break;
      case FS_ODO: if ((size_t)n >= sizeof(struct fs_odo)) { struct fs_odo o; memcpy(&o, m.raw, sizeof o); A.odo_km = o.km; dirty = 1; } break;
      default: break;
      }
#undef TAKE
    }
    now = now_ms();
    want = show.visible && now - t_show < FSW_SHOW_MS && !failed;
    if (want && !shown) {
      if (!window_make()) { failed = 1; continue; }             /* no window on this unit: stay out of the way for good */
      fs_render(show.tab, show.sel);
      raise_();
      if (!g_raised) { failed = 1; lower_(); logf_("could not come to the front"); continue; }
      window_post(0); shown = 1; dirty = 0; t_draw = now; logf_("shown, tab %d", (int)show.tab);
    } else if (!want && shown) {
      lower_(); shown = 0; logf_("hidden");
    } else if (shown && (dirty || now - t_draw >= 500) && now - t_draw >= FSW_FRAME_MS) {
      fs_render(show.tab, show.sel); window_post(0); dirty = 0; t_draw = now;
    }
    if (now - t_any > FSW_IDLE_MS) { if (shown) lower_(); logf_("no plugin, ending"); break; }
    usleep(shown ? 15000 : 60000);
  }
  if (g_win) { S.destroy_window(g_win); S.destroy_context(g_ctx); }
  return 0;
}
