/* mini-theme-qnx — puts a MINI APPS theme's pictures in place of the iDrive's own, and puts the iDrive's own back (2026-12-31).
 * The method is ID6 Apps' deck-accent-qnx (inotbarnacle, MIT): save the factory file first, write through a temporary file,
 * read back, undo everything on any failure, and a probation that restores by itself after iDrive starts that do not last.
 * What differs: that tool recolours 14 BMW files it knows by checksum; this one replaces PNG pictures of the MINI screens
 * listed by a theme, and knows a file is safe to replace by its picture header (same width, height, depth and colour type).
 *
 *   mini-theme-qnx --apply <theme dir>   the theme's pictures (its files.txt lists them, one path below .../data/ro a line;
 *                                        the picture is at <theme dir>/<that path>)
 *   mini-theme-qnx --check <theme dir>   would --apply work on this iDrive? changes nothing
 *   mini-theme-qnx --restore             every file this tool ever replaced, back to the saved factory copy
 *   mini-theme-qnx --started             iDrive started: counts it; after 3 starts in a row that did not last a minute, restores
 *   mini-theme-qnx --healthy             this start has lasted a minute
 *
 * Safety:
 *   - only .png files below mini/ (no "..", no absolute path); the file must exist on this iDrive and be a PNG with the same
 *     header as the new one - a theme made for another screen size is refused before anything is written (code 30);
 *   - the factory file is saved once to /var/opt/hmi/data/ID5/MINITheme/factory/<path> and compared; a saved copy is never
 *     written again, so it stays the factory file whatever is applied later;
 *   - the probation file is written before the first system file;
 *   - each write: temporary file beside it, fsync, rename, read back, compare; /fs/sda0 writable only for the writes;
 *   - a write that fails or does not read back puts every file of this run back.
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
static int g_n;
static int g_write_no;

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

static int rel_ok(const char *rel) {
  size_t n = strlen(rel);
  if (n < 10 || n >= MAX_REL || memcmp(rel, "mini/", 5) != 0 || strstr(rel, "..") || strstr(rel, "//")) return 0;
  return strcmp(rel + n - 4, ".png") == 0;
}

/* every folder of path (not its last part) */
static void make_folders(const char *path) {
  char p[700];
  size_t i;
  snprintf(p, sizeof p, "%s", path);
  for (i = 1; p[i]; ++i)
    if (p[i] == '/') { p[i] = 0; mkdir(p, 0755); p[i] = '/'; }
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

int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : 0, *theme = argc > 2 ? argv[2] : 0, *t = TEST_ENV("MINITHEME_TEST_ROOT");
  char p[700], s[700], src[700];
  int i, result = 0, automatic = 0, changed = 0, was_rw;
  guard_state guard;
  if (t) { snprintf(kRoot, sizeof kRoot, "%s/live", t); snprintf(kDir, sizeof kDir, "%s/var", t); }
  snprintf(kFactory, sizeof kFactory, "%s/factory", kDir);
  snprintf(kProbation, sizeof kProbation, "%s/probation", kDir);
  snprintf(kList, sizeof kList, "%s/files.txt", kDir);
  snprintf(kApplied, sizeof kApplied, "%s/applied", kDir);
  snprintf(kLog, sizeof kLog, "%s/log.txt", kDir);
  if (!mode) return 2;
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

  snprintf(src, sizeof src, "%s/files.txt", theme);
  if (read_list(src) <= 0) { say("the theme's list cannot be read: %s%s", src, 0); return 12; }

  /* 1. every picture must fit this iDrive - nothing is changed while this runs */
  for (i = 0; i < g_n; ++i) {
    unsigned char ka[10], kb[10];
    long na, nb;
    live_path(p, sizeof p, i); snprintf(src, sizeof src, "%s/%s", theme, g_rel[i]);
    na = read_file(p, g_a); nb = read_file(src, g_b);
    if (nb <= 0) { say("missing in the theme: %s%s", g_rel[i], 0); return 12; }
    if (na <= 0 || !png_kind(g_a, na, ka)) { say("not on this iDrive as a picture: %s%s", g_rel[i], 0); return 30; }
    if (!png_kind(g_b, nb, kb) || memcmp(ka, kb, 10) != 0) { say("another size or kind of picture than this iDrive's: %s%s", g_rel[i], 0); return 30; }
  }
  if (!strcmp(mode, "--check")) return 0;

  /* 2. the factory files, saved once (a saved copy is never written again) */
  mkdir(kFactory, 0755);
  for (i = 0; i < g_n; ++i) {
    long n;
    live_path(p, sizeof p, i); saved_path(s, sizeof s, i);
    { int have = open(s, O_RDONLY); if (have >= 0) { close(have); continue; } }
    n = read_file(p, g_a);
    make_folders(s);
    if (n <= 0 || replace_file(s, g_a, n, 0) != 0 || !same_contents(s, g_a, n)) { unlink(s); say("saving the factory file failed: %s%s", g_rel[i], 0); return 13; }
  }
  /* the list of everything ever replaced: the earlier list's lines kept, this theme's added (restore reads it) */
  {
    static char old[MAX_FILES][MAX_REL];
    int oldn = 0, j;
    FILE *f = fopen(kList, "r");
    char line[400], tmp[420];
    if (f) {
      while (oldn < MAX_FILES && fgets(line, sizeof line, f)) {
        size_t n = strlen(line);
        while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
        if (rel_ok(line)) snprintf(old[oldn++], MAX_REL, "%s", line);
      }
      fclose(f);
    }
    snprintf(tmp, sizeof tmp, "%s.new", kList);
    f = fopen(tmp, "w");
    if (!f) return 13;
    for (j = 0; j < oldn; ++j) fprintf(f, "%s\n", old[j]);
    for (i = 0; i < g_n; ++i) {
      for (j = 0; j < oldn; ++j) if (!strcmp(old[j], g_rel[i])) break;
      if (j == oldn) fprintf(f, "%s\n", g_rel[i]);
    }
    if (fclose(f) != 0 || rename(tmp, kList) != 0) { unlink(tmp); return 13; }
  }

  /* 3. the probation first: the new pictures are never on the car without the automatic restore behind them */
  guard.pending = guard.healthy = 0;
  if (guard_write(&guard) != 0) return 22;

  /* 4. the writes */
  was_rw = partition_writable();
  if (!was_rw && run_mount("-uw") != 0) { unlink(kProbation); return 14; }
  for (i = 0; i < g_n && result == 0; ++i) {
    long n;
    live_path(p, sizeof p, i); snprintf(src, sizeof src, "%s/%s", theme, g_rel[i]);
    n = read_file(src, g_b);
    if (n <= 0) { result = 15; break; }
    if (same_contents(p, g_b, n)) continue;
    if (replace_file(p, g_b, n, 1) != 0) result = 15;
    else if (!same_contents(p, g_b, n)) result = 16;
    else ++changed;
    if (result) say("%s: %s", g_rel[i], result == 15 ? "write failed" : "did not read back");
  }
  if (result) {                                              /* every file of this run back to the saved factory copy */
    for (i = 0; i < g_n; ++i) {
      long n;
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
  } else if (result == 15 || result == 16) unlink(kProbation);
  say("mini-theme " GAUGE_TAG ": apply %s -> %s", theme, result == 0 ? "done" : result == 17 ? "done, partition stayed writable" : "failed, see code");
  return result;
}
