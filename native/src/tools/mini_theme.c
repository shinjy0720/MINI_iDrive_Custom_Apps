/* mini-theme-qnx — puts a MINI APPS theme's pictures in place of the iDrive's own, and puts the iDrive's own back (2026-12-31).
 * The method is ID6 Apps' deck-accent-qnx (inotbarnacle, MIT): save the factory file first, write through a temporary file,
 * read back, undo everything on any failure, and a probation that restores by itself after iDrive starts that do not last.
 * What differs: that tool recolours 14 BMW files it knows by checksum; this one replaces PNG pictures of the MINI screens
 * listed by a theme, and knows a file is safe to replace by its picture header (same width, height, depth and colour type as
 * the factory file; one change of kind is let through: an 8-bit grey + alpha factory picture may get an 8-bit RGBA one of the
 * same size, because grey cannot hold a theme's colour - most of the iDrive's icons are grey + alpha).
 *
 *   mini-theme-qnx --apply <theme file>  the theme's pictures. A theme is ONE file (tools/theme/make_themes.py: <key>.mth), so
 *                                        that installing six themes is six uploads, not four thousand:
 *                                          "MINITHEME1\n", then for each picture "<path below .../data/ro>\n<bytes>\n",
 *                                          the PNG file itself, "\n"
 *                                        A theme may come in up to four files (--apply <file> <file> ...): its backgrounds in
 *                                        one, its icons in another, so that an update of the app sends the car only the part
 *                                        that changed. Together they are one theme; no picture may be named twice.
 *   mini-theme-qnx --check <theme file>  would --apply work on this iDrive? changes nothing
 *   mini-theme-qnx --restore             every file this tool ever replaced, back to the saved factory copy
 *   mini-theme-qnx --started             iDrive started: counts it; after 3 starts in a row that did not last a minute, restores
 *   mini-theme-qnx --healthy             this start has lasted a minute
 *   mini-theme-qnx --sum <file>          prints "<POSIX cksum CRC> <bytes>\n" of any file and changes nothing (12/31 16:40: a car
 *                                        upgraded from ID4 has no usable cksum, so the installer app read every big file back
 *                                        and installing took 20 minutes; with this it compares on the car as with cksum)
 *
 * Safety:
 *   - only .png files (and, 12/31, .pbc colour tables: see table_fits) below mini/ (no "..", no absolute path); the file must exist on this iDrive and be a PNG with the same
 *     header as the new one - a theme made for another screen size is refused before anything is written (code 30);
 *   - the factory file is saved once to /var/opt/hmi/data/ID5/MINITheme/factory/<path> and compared; a saved copy is never
 *     written again, so it stays the factory file whatever is applied later;
 *   - the probation file is written before the first system file;
 *   - each write: temporary file beside it, fsync, rename, read back, compare; /fs/sda0 writable only for the writes;
 *   - a write that fails or does not read back puts every file of this run back;
 *   - a theme is the factory screen plus its own pictures: a file an earlier theme replaced and this one does not name gets
 *     its factory copy back in the same run.
 * The iDrive reads these files when it starts: a theme shows after the next start.
 *
 * Exit codes: 0 done (or nothing to change) · 2 bad arguments · 12 the theme folder or its list cannot be read ·
 *   30 a picture does not fit this iDrive (missing there, not a PNG, another size), nothing changed ·
 *   13 saving a factory file failed, nothing changed · 22 the probation could not be written, nothing changed ·
 *   14 the system partition could not be made writable, nothing changed · 15 a write failed, all put back ·
 *   16 a file did not read back, all put back · 19 a write failed AND putting back failed (run --restore) ·
 *   17 done, but the partition stayed writable (the next start fixes it) · 18 restore: some saved copies were missing ·
 *   20 --started put the factory pictures back by itself · 21 as 20, partition stayed writable */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
/* The head unit tools are built against a small set of headers and take from the car's libc only names known to be there:
 * the ones our own tools already use on cars (open, read, write, close, rename, unlink, fopen, fgets, fprintf, fclose,
 * snprintf, sscanf, memcmp, strcmp, strlen, strstr, system) and, new here, mkdir and fsync, which ID6 Apps' deck-accent-qnx
 * uses on the same head unit. The test switches (environment) exist only in the PC test build. */
int mkdir(const char *path, unsigned int mode);
int fsync(int fd);
#ifdef MINITHEME_HOST_TEST
#define TEST_ENV(name) getenv(name)
#define TEST_INT(text) atoi(text)
#else
#define TEST_ENV(name) ((const char *)0)
#define TEST_INT(text) 0
#endif
#include <unistd.h>

#ifndef GAUGE_TAG
#define GAUGE_TAG "gauge-dev"
#endif
#define PICTURE_GUARD_H_STATE
enum { GUARD_FAILED_STARTS = 3, GUARD_HEALTHY_STARTS = 3 };
enum { MAX_FILE = 4 * 1024 * 1024, MAX_FILES = 1600, MAX_REL = 220 };

static char kRoot[300] = "/fs/sda0/opt/hmi/ID5/data/ro";
static char kDir[300] = "/var/opt/hmi/data/ID5/MINITheme";
static char kPart[64] = "/fs/sda0";
static char kFactory[360], kProbation[360], kList[360], kApplied[360], kLog[360];

static unsigned char g_a[MAX_FILE + 1], g_b[MAX_FILE + 1];
static char g_rel[MAX_FILES][MAX_REL];
static char g_old[MAX_FILES][MAX_REL];   /* every file ever replaced (the list restore reads), as it was before this run */
static int g_oldn;
static int g_n;
static unsigned char g_refit[MAX_FILES];  /* 1: this car's own file is written with the theme's values in it (table_refit, layout_refit) */
static unsigned char g_skip[MAX_FILES];   /* 1: this file of the theme does not fit this car - it is left out, never written */
static int g_write_no;
static long g_tsize[MAX_FILES];

static void say(const char *fmt, const char *a, const char *b) {
  FILE *f = fopen(kLog, "a");
  if (!f) return;
  fprintf(f, fmt, a ? a : "", b ? b : ""); fprintf(f, "\n");
  fclose(f);
}

static long read_file(const char *path, unsigned char *buf) {
  int fd = open(path, O_RDONLY);
  long total = 0;
  if (fd < 0) return -1;
  for (;;) {
    long n = (long)read(fd, buf + total, (size_t)(MAX_FILE + 1 - total));
    if (n <= 0) break;
    total += n;
    if (total > MAX_FILE) { close(fd); return -1; }
  }
  close(fd);
  return total;
}

/* temporary file beside path, fsync, rename over path */
static int replace_file(const char *path, const unsigned char *data, long n, int system_file) {
  char tmp[700];
  long done = 0;
  int fd, bad;
  if (system_file) {
    const char *f = TEST_ENV("MINITHEME_TEST_FAIL_WRITE");
    ++g_write_no;
    if (f && TEST_INT(f) == g_write_no) return -1;
  }
  snprintf(tmp, sizeof tmp, "%s.minitheme-new", path);
  fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (fd < 0) return -1;
  while (done < n) {
    long w = (long)write(fd, data + done, (size_t)(n - done));
    if (w <= 0) { close(fd); unlink(tmp); return -1; }
    done += w;
  }
  bad = fsync(fd) != 0;
  if (close(fd) != 0 || bad) { unlink(tmp); return -1; }
  if (rename(tmp, path) != 0) { unlink(tmp); return -1; }
  if (system_file) {
    const char *f = TEST_ENV("MINITHEME_TEST_BAD_READBACK");
    if (f && TEST_INT(f) == g_write_no) { FILE *h = fopen(path, "r+b"); if (h) { fprintf(h, "Z"); fclose(h); } }
  }
  return 0;
}

static int same_contents(const char *path, const unsigned char *data, long n) {
  static unsigned char scratch[MAX_FILE + 1];
  long m = read_file(path, scratch);
  return m == n && memcmp(scratch, data, (size_t)n) == 0;
}

/* a PNG's signature and the 10 header bytes that say what kind of picture it is: width, height, bit depth, colour type */
static int png_kind(const unsigned char *d, long n, unsigned char kind[10]) {
  static const unsigned char sig[8] = {0x89, 'P', 'N', 'G', 0x0d, 0x0a, 0x1a, 0x0a};
  if (n < 33 || memcmp(d, sig, 8) != 0 || memcmp(d + 12, "IHDR", 4) != 0) return 0;
  memcpy(kind, d + 16, 10);
  return 1;
}

/* may a picture of kind b take the place of a factory picture of kind a? the same kind, or 8-bit grey + alpha -> 8-bit RGBA */
static int kind_fits(const unsigned char a[10], const unsigned char b[10]) {
  if (memcmp(a, b, 10) == 0) return 1;
  return memcmp(a, b, 8) == 0 && a[8] == 8 && b[8] == 8 && a[9] == 4 && b[9] == 6;
}

/* 1/1 (a theme's frame as whole pictures, tools/theme/theme_frames.py FRAME_BOX): the picture under the main menu's preview and
 * the one over it, for normal and for sport, may be of another size than the car's (360 x 360): a square of up to 1024, the
 * same depth and colour type. They stand in the preview's box, which the layout file sets; the other pictures keep the rule. */
static int size_free(const char *rel) {
  return strstr(rel, "/widgetasset/mainmenupreviewbg/main_menu_mask_background_") != 0 || strstr(rel, "/widgetasset/mainmenupreviewfg/mask_mainmenu_lupe_") != 0;
}
static unsigned long be32(const unsigned char *p) { return ((unsigned long)p[0] << 24) | ((unsigned long)p[1] << 16) | ((unsigned long)p[2] << 8) | p[3]; }
static int kind_fits_free(const unsigned char a[10], const unsigned char b[10]) {
  const unsigned long w = be32(b), h = be32(b + 4);
  return a[8] == b[8] && a[9] == b[9] && w == h && w >= 64 && w <= 1024;
}

/* 1/1: one layout file may be part of a theme - where the main menu's round preview (the album cover) stands and how big it is.
 * As with a colour table only fixed 4-byte numbers of the car's own file may differ; nothing else, never another length. */
#define LAYOUT_FILE "mini/id6l/widget/MainMenuGraphicSlot.pbw"
static int rel_ok(const char *rel) {
  size_t n = strlen(rel);
  if (n < 10 || n >= MAX_REL || memcmp(rel, "mini/", 5) != 0 || strstr(rel, "..") || strstr(rel, "//")) return 0;
  return strcmp(rel + n - 4, ".png") == 0 || strcmp(rel + n - 4, ".pbc") == 0 || strcmp(rel, LAYOUT_FILE) == 0;
}
static int is_layout(const char *rel) { return strcmp(rel, LAYOUT_FILE) == 0; }
static int is_table(const char *rel) { size_t n = strlen(rel); return (n > 4 && strcmp(rel + n - 4, ".pbc") == 0) || is_layout(rel); }

/* A colour table (.pbc, 12/31): iDrive's list of named colours - cursor, panels, text. It is a protobuf message; a colour is a
 * 4-byte field: alpha, blue, green, red. A theme's table may differ from the factory one ONLY in the blue, green and red bytes
 * of those fields: the same length, the same names, the same everything else. So a table made for another iDrive version, or
 * a damaged one, is refused and nothing is changed. */
enum { MAX_TABLE = 65536 };
static unsigned char g_fixed4[MAX_TABLE];   /* 1: this byte of the file is part of a 4-byte field (a colour, a layout number) */
static int pb_number(const unsigned char *b, long *i, long hi, unsigned long *v) {
  int shift = 0; *v = 0;
  while (*i < hi && shift < 35) { unsigned char c = b[(*i)++]; *v |= (unsigned long)(c & 0x7f) << shift; shift += 7; if (!(c & 0x80)) return 1; }
  return 0;
}
static int pb_text(const unsigned char *b, long lo, long hi) {
  long i; if (hi - lo < 3) return 0;
  for (i = lo; i < hi; ++i) if (b[i] < 32 || b[i] > 126) return 0;
  return 1;
}
/* is b[lo..hi) a message? with mark set, its colour bytes are noted (those of the messages inside it too) */
static int pb_walk(const unsigned char *b, long lo, long hi, int mark, int depth) {
  long i = lo;
  if (depth > 8) return 0;
  while (i < hi) {
    unsigned long key, n; long a;
    if (!pb_number(b, &i, hi, &key) || (key >> 3) == 0) return 0;
    switch ((int)(key & 7)) {
      case 0: if (!pb_number(b, &i, hi, &n)) return 0; break;
      case 1: if (i + 8 > hi) return 0; i += 8; break;
      case 5: if (i + 4 > hi) return 0; if (mark) { g_fixed4[i] = g_fixed4[i + 1] = g_fixed4[i + 2] = g_fixed4[i + 3] = 1; } i += 4; break;   /* A, B, G, R (0.9.22: the alpha too) */
      case 2:
        if (!pb_number(b, &i, hi, &n) || n > (unsigned long)(hi - i)) return 0;
        a = i; i += (long)n;
        if (mark && n > 1 && !pb_text(b, a, i) && pb_walk(b, a, i, 0, depth + 1)) pb_walk(b, a, i, 1, depth + 1);
        break;
      default: return 0;
    }
  }
  return 1;
}
static int table_fits(const unsigned char *factory, long nf, const unsigned char *theme, long nt) {
  long i;
  if (nf <= 0 || nf != nt || nf > MAX_TABLE || !pb_walk(factory, 0, nf, 0, 0)) return 0;
  memset(g_fixed4, 0, sizeof g_fixed4); pb_walk(factory, 0, nf, 1, 0);
  for (i = 0; i < nf; ++i) if (factory[i] != theme[i] && !g_fixed4[i]) return 0;
  return 1;
}

/* 12/31 23:20 (a second car, iDrive 2103: its two tables are a few colours shorter than the ones the themes were made from,
 * so 0.9.31 left the colours out). A table of another length is not written; instead THIS car's own table is taken and only
 * the colour bytes of the entries the theme's table has under the same name (with the same count of colours) are set from
 * it. Names, order, length and every other byte stay this car's. An entry the car has and the theme has not keeps its colour. */
enum { MAX_ENTRIES = 400, MAX_NAME = 96, MAX_COLS = 6 };
struct tentry { char name[MAX_NAME]; long col[MAX_COLS]; int ncol; };
static struct tentry g_te[2][MAX_ENTRIES];
static int entry_walk(const unsigned char *b, long lo, long hi, struct tentry *e, int depth) {
  long i = lo;
  if (depth > 8) return 0;
  while (i < hi) {
    unsigned long key, n; long a;
    if (!pb_number(b, &i, hi, &key) || (key >> 3) == 0) return 0;
    switch ((int)(key & 7)) {
      case 0: if (!pb_number(b, &i, hi, &n)) return 0; break;
      case 1: if (i + 8 > hi) return 0; i += 8; break;
      case 5: if (i + 4 > hi) return 0; if (e->ncol < MAX_COLS) e->col[e->ncol] = i; ++e->ncol; i += 4; break;
      case 2:
        if (!pb_number(b, &i, hi, &n) || n > (unsigned long)(hi - i)) return 0;
        a = i; i += (long)n;
        if (pb_text(b, a, i)) { if (!e->name[0] && n < MAX_NAME) { memcpy(e->name, b + a, n); e->name[n] = 0; } }
        else if (n > 1 && pb_walk(b, a, i, 0, depth + 1)) entry_walk(b, a, i, e, depth + 1);
        break;
      default: return 0;
    }
  }
  return 1;
}
static int table_entries(const unsigned char *b, long n, struct tentry *out) {
  long i = 0; int count = 0;
  if (n <= 0 || n > MAX_TABLE || !pb_walk(b, 0, n, 0, 0)) return -1;
  while (i < n) {
    unsigned long key, len;
    if (!pb_number(b, &i, n, &key)) return -1;
    switch ((int)(key & 7)) {
      case 0: if (!pb_number(b, &i, n, &len)) return -1; break;
      case 1: i += 8; break;
      case 5: i += 4; break;
      case 2:
        if (!pb_number(b, &i, n, &len) || len > (unsigned long)(n - i)) return -1;
        if (count >= MAX_ENTRIES) return -1;
        memset(&out[count], 0, sizeof out[count]);
        if (entry_walk(b, i, i + (long)len, &out[count], 1) && out[count].name[0] && out[count].ncol > 0 && out[count].ncol <= MAX_COLS) ++count;
        i += (long)len; break;
      default: return -1;
    }
  }
  return count;
}
/* the car's table (nf bytes) with the theme's colours by name, left in `theme`; returns its length (nf), 0 if it cannot be done */
static long table_refit(const unsigned char *factory, long nf, unsigned char *theme, long nt, int *set) {
  static unsigned char out[MAX_TABLE];
  int na = table_entries(factory, nf, g_te[0]), nb = table_entries(theme, nt, g_te[1]), i, j, k, done = 0, from = 0;
  if (na <= 0 || nb <= 0) return 0;
  memcpy(out, factory, (size_t)nf);
  for (i = 0; i < na; ++i) {
    for (k = 0; k < nb; ++k) { j = (from + k) % nb; if (!strcmp(g_te[0][i].name, g_te[1][j].name)) break; }   /* same order: the next one, almost always */
    if (k == nb) continue;
    from = j + 1;
    if (g_te[0][i].ncol != g_te[1][j].ncol) continue;
    for (k = 0; k < g_te[0][i].ncol; ++k) memcpy(out + g_te[0][i].col[k], theme + g_te[1][j].col[k], 4);
    ++done;
  }
  if (done * 2 < na) return 0;                              /* less than half the names known: not the same kind of table */
  memcpy(theme, out, (size_t)nf);
  if (set) *set = done;
  return table_fits(factory, nf, theme, nf) ? nf : 0;       /* the same rule as ever: only colour bytes differ from this car's table */
}

/* The layout file: the theme's copy only carries numbers. This car's own file is taken and its 4-byte numbers are set, in
 * order, from the theme's - so a car whose file has another length (names instead of numbers for its parts, iDrive 2403)
 * gets them too. The count must be the same, every number finite and within +-4000. Left in `theme`; returns its length,
 * 0 if it cannot be done. Car 1/1: 13 numbers - opacity, the big graphic's size and place, the small one's. */
enum { MAX_NUMS = 64 };
static int fixed_offsets(const unsigned char *b, long n, long *at) {
  long i; int count = 0;
  if (n <= 0 || n > MAX_TABLE || !pb_walk(b, 0, n, 0, 0)) return -1;
  memset(g_fixed4, 0, sizeof g_fixed4); pb_walk(b, 0, n, 1, 0);
  for (i = 0; i + 3 < n; ++i) if (g_fixed4[i]) { if (count >= MAX_NUMS) return -1; at[count++] = i; i += 3; }
  return count;
}
static int number_sane(const unsigned char *p) {
  float f; memcpy(&f, p, 4);
  return f == f && f > -4000.0f && f < 4000.0f;
}
static long layout_refit(const unsigned char *factory, long nf, unsigned char *theme, long nt, int *set) {
  static unsigned char out[MAX_TABLE]; static long fa[MAX_NUMS], ta[MAX_NUMS];
  const int a = fixed_offsets(factory, nf, fa), b = fixed_offsets(theme, nt, ta); int k;
  if (a <= 0 || a != b) return 0;
  memcpy(out, factory, (size_t)nf);
  for (k = 0; k < a; ++k) { if (!number_sane(theme + ta[k])) return 0; memcpy(out + fa[k], theme + ta[k], 4); }
  memcpy(theme, out, (size_t)nf);
  if (set) *set = a;
  return table_fits(factory, nf, theme, nf) ? nf : 0;
}

/* this car's own file with the theme's values, left in `theme`: a layout file by the order of its numbers, a colour table by name */
static long refit(const char *rel, const unsigned char *factory, long nf, unsigned char *theme, long nt, int *set) {
  return is_layout(rel) ? layout_refit(factory, nf, theme, nt, set) : table_refit(factory, nf, theme, nt, set);
}

/* every folder of path (not its last part) */
static void make_folders(const char *path) {
  char p[700];
  size_t i;
  snprintf(p, sizeof p, "%s", path);
  for (i = 1; p[i]; ++i)
    if (p[i] == '/') { p[i] = 0; mkdir(p, 0755); p[i] = '/'; }
}

/* ---- a theme file, read from its start to its end (pictures are asked for in rising order; going back opens it again) ---- */
enum { MAX_PARTS = 4 };
static char g_parts[MAX_PARTS][300];
static int g_nparts, g_tpart = -1;
static int g_part_of[MAX_FILES], g_at[MAX_FILES];         /* picture i: in which of the theme's files, and where in it */
static unsigned char g_tbuf[8192];
static int g_tfd = -1, g_tlen, g_tpos, g_tcur;
static int t_byte(void) {
  if (g_tpos == g_tlen) {
    long n = g_tfd < 0 ? 0 : (long)read(g_tfd, g_tbuf, sizeof g_tbuf);
    g_tpos = 0; g_tlen = n > 0 ? (int)n : 0;
    if (!g_tlen) return -1;
  }
  return g_tbuf[g_tpos++];
}
static int t_line(char *out, int cap) {                       /* a line's length, -1 at the end of the file or when it is too long */
  int n = 0, c;
  while ((c = t_byte()) >= 0 && c != '\n') { if (n >= cap - 1) return -1; out[n++] = (char)c; }
  out[n] = 0;
  return (c < 0 && n == 0) ? -1 : n;
}
static int t_open(int part) {
  char head[32];
  if (g_tfd >= 0) close(g_tfd);
  g_tpart = part;
  g_tfd = open(g_parts[part], O_RDONLY); g_tlen = g_tpos = g_tcur = 0;
  return (g_tfd >= 0 && t_line(head, sizeof head) > 0 && !strcmp(head, "MINITHEME1")) ? 0 : -1;
}
/* the next picture: its path and size read, its bytes into dst (0: passed over). The size, or -1. */
static long t_next(char *rel, int cap, unsigned char *dst) {
  char num[24];
  long size = -1, got = 0;
  if (t_line(rel, cap) <= 0 || t_line(num, sizeof num) <= 0 || sscanf(num, "%ld", &size) != 1 || size <= 0 || size > MAX_FILE) return -1;
  while (got < size) { const int c = t_byte(); if (c < 0) return -1; if (dst) dst[got] = (unsigned char)c; ++got; }
  if (t_byte() != '\n') return -1;
  ++g_tcur;
  return size;
}
/* the theme's pictures, of all its files: g_rel, g_n. The count; 0 or less when a file is not a theme, names a path a theme
   may not name, or names a picture another of the files has already named. */
static int theme_list(void) {
  char rel[400];
  int part, j;
  g_n = 0;
  for (part = 0; part < g_nparts; ++part) {
  if (t_open(part) != 0) return -1;
  for (;;) {
    long size;
    if (t_byte() < 0) break;                                  /* the end of the file, between two pictures */
    --g_tpos;                                                 /* (that byte is read again as the path's first) */
    size = t_next(rel, sizeof rel, 0);
    if (size < 0) return -1;
    if (!rel_ok(rel) || g_n >= MAX_FILES) { say("not a path a theme may name: %s%s", rel, 0); return -2; }
    for (j = 0; j < g_n; ++j) if (!strcmp(g_rel[j], rel)) { say("named twice in the theme: %s%s", rel, 0); return -2; }
    g_part_of[g_n] = part; g_at[g_n] = g_tcur - 1;
    g_tsize[g_n] = size; snprintf(g_rel[g_n++], MAX_REL, "%s", rel);
  }
  }
  return g_n;
}
/* picture i of the theme into dst. Its size, or -1. */
static long theme_picture(int i, unsigned char *dst) {
  char rel[400];
  if ((g_tpart != g_part_of[i] || g_at[i] < g_tcur) && t_open(g_part_of[i]) != 0) return -1;
  while (g_tcur < g_at[i]) if (t_next(rel, sizeof rel, 0) < 0) return -1;
  { const long size = t_next(rel, sizeof rel, dst); return (size > 0 && !strcmp(rel, g_rel[i])) ? size : -1; }
}

static int read_list(const char *file) {
  FILE *f = fopen(file, "r");
  char line[400];
  g_n = 0;
  if (!f) return -1;
  while (fgets(line, sizeof line, f)) {
    size_t n = strlen(line);
    while (n && (line[n - 1] == '\n' || line[n - 1] == '\r' || line[n - 1] == ' ')) line[--n] = 0;
    if (!n || line[0] == '#') continue;
    if (!rel_ok(line) || g_n >= MAX_FILES) { fclose(f); say("not a path a theme may name: %s%s", line, 0); return -2; }
    snprintf(g_rel[g_n++], MAX_REL, "%s", line);
  }
  fclose(f);
  return g_n;
}

/* ---- the probation (ID6 Apps picture_guard.h, MIT): pending = starts since the last one that lasted ---- */
typedef struct { int pending, healthy; } guard_state;
static int guard_read(guard_state *s) {
  FILE *f = fopen(kProbation, "r");
  s->pending = s->healthy = 0;
  if (!f) return 0;
  {
    char line[80];
    if (!fgets(line, sizeof line, f) || sscanf(line, "pending=%d healthy=%d", &s->pending, &s->healthy) != 2 || s->pending < 0 || s->healthy < 0 ||
        s->pending > 1000 || s->healthy > 1000)
      s->pending = s->healthy = 0;
  }
  fclose(f);
  return 1;
}
static int guard_write(const guard_state *s) {
  char tmp[420];
  FILE *f;
  snprintf(tmp, sizeof tmp, "%s.new", kProbation);
  f = fopen(tmp, "w");
  if (!f) return -1;
  fprintf(f, "pending=%d healthy=%d\n", s->pending, s->healthy);
  if (fclose(f) != 0 || rename(tmp, kProbation) != 0) { unlink(tmp); return -1; }
  return 0;
}

/* ---- the system partition: writable only for the writes ---- */
static int partition_writable(void) {
  char probe[420];
  int fd;
  if (TEST_ENV("MINITHEME_TEST_ROOT")) return 0;
  snprintf(probe, sizeof probe, "%s/.minitheme-probe", kRoot);
  fd = open(probe, O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (fd < 0) return 0;
  close(fd); unlink(probe);
  return 1;
}
static int run_mount(const char *option) {
  char cmd[160];
  if (TEST_ENV("MINITHEME_TEST_ROOT")) return TEST_ENV("MINITHEME_TEST_FAIL_MOUNT") ? -1 : 0;
  snprintf(cmd, sizeof cmd, "/bin/mount %s %s >/dev/null 2>&1", option, kPart);
  return system(cmd) == 0 ? 0 : -1;
}

static void live_path(char *out, size_t cap, int i) { snprintf(out, cap, "%s/%s", kRoot, g_rel[i]); }
static void saved_path(char *out, size_t cap, int i) { snprintf(out, cap, "%s/%s", kFactory, g_rel[i]); }

/* the saved factory copies over every listed live file that differs. 0, 14, 17, 18, 19. */
static int put_back(void) {
  char p[700], s[700];
  int i, result = 0, missing = 0;
  const int was_rw = partition_writable();
  if (!was_rw && run_mount("-uw") != 0) return 14;
  for (i = 0; i < g_n; ++i) {
    long n;
    live_path(p, sizeof p, i); saved_path(s, sizeof s, i);
    n = read_file(s, g_a);
    if (n <= 0) { ++missing; continue; }
    if (same_contents(p, g_a, n)) continue;
    if (replace_file(p, g_a, n, 1) != 0 || !same_contents(p, g_a, n)) { say("putting the factory file back failed: %s%s", g_rel[i], 0); result = 19; }
  }
  if (!was_rw && run_mount("-ur") != 0 && result == 0) result = 17;
  if (result == 0 && missing) result = 18;
  return result;
}

/* --sum: POSIX 1003.2 cksum (polynomial 04C11DB7, not reflected, the length appended low byte first, complemented) */
static int sum_file(const char *path) {
  static unsigned tab[256];
  unsigned crc = 0, c, len = 0, k; int i, j, fd; long n; char out[40];
  for (i = 0; i < 256; i++) { c = (unsigned)i << 24; for (j = 0; j < 8; j++) c = (c & 0x80000000u) ? (c << 1) ^ 0x04C11DB7u : c << 1; tab[i] = c; }
  fd = open(path, O_RDONLY);
  if (fd < 0) return 1;
  while ((n = read(fd, g_tbuf, sizeof g_tbuf)) > 0) { for (i = 0; i < n; i++) crc = (crc << 8) ^ tab[(crc >> 24) ^ g_tbuf[i]]; len += (unsigned)n; }
  close(fd);
  if (n < 0) return 1;
  for (k = len; k; k >>= 8) crc = (crc << 8) ^ tab[(crc >> 24) ^ (k & 0xff)];
  n = snprintf(out, sizeof out, "%u %u\n", ~crc & 0xffffffffu, len);
  return write(1, out, (size_t)n) == n ? 0 : 1;
}

int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : 0, *theme = argc > 2 ? argv[2] : 0, *t = TEST_ENV("MINITHEME_TEST_ROOT");
  char p[700], s[700];
  int i, result = 0, automatic = 0, changed = 0, was_rw, skipped = 0;
  guard_state guard;
  if (t) { snprintf(kRoot, sizeof kRoot, "%s/live", t); snprintf(kDir, sizeof kDir, "%s/var", t); }
  snprintf(kFactory, sizeof kFactory, "%s/factory", kDir);
  snprintf(kProbation, sizeof kProbation, "%s/probation", kDir);
  snprintf(kList, sizeof kList, "%s/files.txt", kDir);
  snprintf(kApplied, sizeof kApplied, "%s/applied", kDir);
  snprintf(kLog, sizeof kLog, "%s/log.txt", kDir);
  if (!mode) return 2;
  if (!strcmp(mode, "--sum")) return theme ? sum_file(theme) : 2;          /* reads one file, touches nothing else */
  mkdir(kDir, 0755);

  if (!strcmp(mode, "--healthy")) {
    if (!guard_read(&guard)) return 0;
    guard.pending = 0;
    if (++guard.healthy >= GUARD_HEALTHY_STARTS) unlink(kProbation); else guard_write(&guard);
    return 0;
  }
  if (!strcmp(mode, "--started")) {
    if (!guard_read(&guard)) return 0;
    if (guard.pending < GUARD_FAILED_STARTS) { ++guard.pending; guard_write(&guard); return 0; }
    say("mini-theme " GAUGE_TAG ": %s iDrive starts in a row did not last a minute after a theme change: putting the factory pictures back%s", "3", 0);
    automatic = 1; mode = "--restore";
  }
  if (!strcmp(mode, "--restore")) {
    if (read_list(kList) < 0) return automatic ? 20 : 0;                    /* nothing was ever replaced */
    result = put_back();
    if (result == 0 || result == 17 || result == 18) {
      FILE *f; unlink(kProbation); f = fopen(kApplied, "w"); if (f) { fprintf(f, "%s\n", automatic ? "factory (put back automatically)" : "factory"); fclose(f); }
    }
    say("mini-theme " GAUGE_TAG ": restore -> %s%s", result == 0 ? "done" : "see code", 0);
    if (automatic && result == 0) return 20;
    if (automatic && result == 17) return 21;
    return result;
  }
  if ((strcmp(mode, "--apply") && strcmp(mode, "--check")) || !theme) return 2;

  for (g_nparts = 0; g_nparts < MAX_PARTS && 2 + g_nparts < argc; ++g_nparts) snprintf(g_parts[g_nparts], sizeof g_parts[0], "%s", argv[2 + g_nparts]);
  if (2 + g_nparts < argc) return 2;                          /* more files than a theme may have */
  if (theme_list() <= 0) { say("not a theme file: %s%s", theme, 0); return 12; }

  /* 1. every picture must fit this iDrive - nothing is changed while this runs */
  for (i = 0; i < g_n; ++i) {
    unsigned char ka[10], kb[10];
    long na, nb;
    live_path(p, sizeof p, i);
    na = read_file(p, g_a); nb = theme_picture(i, g_b);
    if (nb <= 0) { say("missing in the theme: %s%s", g_rel[i], 0); return 12; }
    if (is_table(g_rel[i])) {                               /* a colour table: against the factory one (its saved copy once a theme is in its place) */
      long nf;
      if (na <= 0) { say("not on this iDrive, left out: %s%s", g_rel[i], 0); g_skip[i] = 1; ++skipped; continue; }
      saved_path(s, sizeof s, i); nf = read_file(s, g_a); if (nf <= 0) nf = read_file(p, g_a);
      if (is_layout(g_rel[i]) || !table_fits(g_a, nf, g_b, nb)) {      /* a table that fits as it is is written as it is */
        const int lay = is_layout(g_rel[i]); int set = 0; char num[40];
        if (refit(g_rel[i], g_a, nf, g_b, nb, &set) > 0) {
          g_refit[i] = 1; snprintf(num, sizeof num, lay ? " (%d numbers)" : " (%d colours by name)", set);
          say(lay ? "this iDrive's own layout file takes the theme's numbers: %s%s" : "this iDrive's own colour table takes the theme's colours: %s%s", g_rel[i], num);
        } else {
          say(lay ? "another layout file than this iDrive's, left out: %s%s" : "another colour table than this iDrive's, left out: %s%s", g_rel[i], 0);
          g_skip[i] = 1; ++skipped;
        }
      }
      continue;
    }
    if (na <= 0 || !png_kind(g_a, na, ka)) { say("not on this iDrive as a picture, left out: %s%s", g_rel[i], 0); g_skip[i] = 1; ++skipped; continue; }
    saved_path(s, sizeof s, i);                             /* the kind to fit is the factory file's: its saved copy once an earlier theme is in its place */
    { long ns = read_file(s, g_a); unsigned char ks[10]; if (ns > 0 && png_kind(g_a, ns, ks)) memcpy(ka, ks, 10); }
    if (!png_kind(g_b, nb, kb) || !(kind_fits(ka, kb) || (size_free(g_rel[i]) && kind_fits_free(ka, kb)))) { say("another size or kind of picture than this iDrive's, left out: %s%s", g_rel[i], 0); g_skip[i] = 1; ++skipped; }
  }
  /* 12/31 22:38 (a second car refused a whole theme, "not for this iDrive version"): a file that does not fit this car is
     left out - never written - and the rest of the theme goes on. Only a theme of which nothing fits is refused. */
  if (skipped >= g_n) { say("nothing of this theme fits this iDrive%s%s", "", 0); return 30; }
  if (skipped) { char num[24]; snprintf(num, sizeof num, "%d", skipped); say("files left out because they do not fit this iDrive: %s%s", num, 0); }
  if (!strcmp(mode, "--check")) return 0;

  /* 2. the factory files, saved once (a saved copy is never written again) */
  mkdir(kFactory, 0755);
  for (i = 0; i < g_n; ++i) {
    long n;
    if (g_skip[i]) continue;
    live_path(p, sizeof p, i); saved_path(s, sizeof s, i);
    { int have = open(s, O_RDONLY); if (have >= 0) { close(have); continue; } }
    n = read_file(p, g_a);
    make_folders(s);
    if (n <= 0 || replace_file(s, g_a, n, 0) != 0 || !same_contents(s, g_a, n)) { unlink(s); say("saving the factory file failed: %s%s", g_rel[i], 0); return 13; }
  }
  /* the list of everything ever replaced: the earlier list's lines kept, this theme's added (restore reads it) */
  {
    int j;
    g_oldn = 0;
    FILE *f = fopen(kList, "r");
    char line[400], tmp[420];
    if (f) {
      while (g_oldn < MAX_FILES && fgets(line, sizeof line, f)) {
        size_t n = strlen(line);
        while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
        if (rel_ok(line)) snprintf(g_old[g_oldn++], MAX_REL, "%s", line);
      }
      fclose(f);
    }
    snprintf(tmp, sizeof tmp, "%s.new", kList);
    f = fopen(tmp, "w");
    if (!f) return 13;
    for (j = 0; j < g_oldn; ++j) fprintf(f, "%s\n", g_old[j]);
    for (i = 0; i < g_n; ++i) {
      if (g_skip[i]) continue;
      for (j = 0; j < g_oldn; ++j) if (!strcmp(g_old[j], g_rel[i])) break;
      if (j == g_oldn) fprintf(f, "%s\n", g_rel[i]);
    }
    if (fclose(f) != 0 || rename(tmp, kList) != 0) { unlink(tmp); return 13; }
  }

  /* 3. the probation first: the new pictures are never on the car without the automatic restore behind them */
  guard.pending = guard.healthy = 0;
  if (guard_write(&guard) != 0) return 22;

  /* 4. the writes */
  was_rw = partition_writable();
  if (!was_rw && run_mount("-uw") != 0) { unlink(kProbation); return 14; }
  {                                                          /* what an earlier theme replaced and this one does not name: factory again */
    int j, k;
    for (j = 0; j < g_oldn && result == 0; ++j) {
      long n;
      for (k = 0; k < g_n; ++k) if (!g_skip[k] && !strcmp(g_old[j], g_rel[k])) break;
      if (k < g_n) continue;
      snprintf(p, sizeof p, "%s/%s", kRoot, g_old[j]); snprintf(s, sizeof s, "%s/%s", kFactory, g_old[j]);
      n = read_file(s, g_a);
      if (n <= 0 || same_contents(p, g_a, n)) continue;
      if (replace_file(p, g_a, n, 1) != 0 || !same_contents(p, g_a, n)) { say("putting the factory file back failed: %s%s", g_old[j], 0); result = 19; }
      else ++changed;
    }
  }
  for (i = 0; i < g_n && result == 0; ++i) {
    long n;
    if (g_skip[i]) continue;
    live_path(p, sizeof p, i);
    n = theme_picture(i, g_b);
    if (n <= 0) { result = 15; break; }
    if (g_refit[i]) {                                       /* this car's own table (its saved factory copy) with the theme's colours */
      long nf; saved_path(s, sizeof s, i); nf = read_file(s, g_a);
      n = nf > 0 ? refit(g_rel[i], g_a, nf, g_b, n, 0) : 0;
      if (n <= 0) { say("%s: %s", g_rel[i], "colour table could not be fitted"); result = 15; break; }
    }
    if (same_contents(p, g_b, n)) continue;
    if (replace_file(p, g_b, n, 1) != 0) result = 15;
    else if (!same_contents(p, g_b, n)) result = 16;
    else ++changed;
    if (result) say("%s: %s", g_rel[i], result == 15 ? "write failed" : "did not read back");
  }
  if (result) {                                              /* every file of this run back to the saved factory copy */
    for (i = 0; i < g_n; ++i) {
      long n;
      if (g_skip[i]) continue;
      live_path(p, sizeof p, i); saved_path(s, sizeof s, i);
      n = read_file(s, g_a);
      if (n > 0 && same_contents(p, g_a, n)) continue;
      if (n <= 0 || replace_file(p, g_a, n, 1) != 0 || !same_contents(p, g_a, n)) { say("putting the factory file back failed: %s%s", g_rel[i], 0); result = 19; }
    }
  }
  if (!was_rw && run_mount("-ur") != 0 && result == 0) result = 17;
  if (result == 0 || result == 17) {
    FILE *f = fopen(kApplied, "w");
    if (f) { fprintf(f, "%s\n", theme); fclose(f); }
    if (!changed) unlink(kProbation);                        /* nothing new on the car: nothing to prove */
  } else if (result == 15 || result == 16) {                 /* all put back: the car shows its factory pictures */
    FILE *f = fopen(kApplied, "w");
    if (f) { fprintf(f, "factory\n"); fclose(f); }
    unlink(kProbation);
  }
  say("mini-theme " GAUGE_TAG ": apply %s -> %s", theme, result == 0 ? "done" : result == 17 ? "done, partition stayed writable" : "failed, see code");
  return result;
}
