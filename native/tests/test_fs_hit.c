#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#include "fs_scenes.c"
int main(void) {
  int k = -1, i = -1, n = 0, t, j;
  for (j = 0; j < 7; j++) {                       /* the middle of every tile */
    int x = j == 6 ? 952 + 144 : 40 + (j % 3) * 304 + 146, y = j == 6 ? 88 + 174 : 88 + (j / 3) * 184 + 82;
    assert(fs_hit(FS_TAB_HOME, x, y, &k, &i) && k == 0 && i == j); n++;
  }
  assert(fs_hit(FS_TAB_HOME, 40 + 292 + 5, 120, &k, &i) && i == 0);        /* 5 px right of tile 0: still tile 0 */
  assert(fs_hit(FS_TAB_HOME, 40 + 304 - 5, 120, &k, &i) && i == 1);        /* 5 px left of tile 1 */
  assert(!fs_hit(FS_TAB_HOME, 640, 40, &k, &i));                           /* the title strip: nothing */
  for (t = 0; t < FS_TABS; t++) {
    assert(fs_hit(t, 14 + 56, 12 + 24, &k, &i) && k == 1);                 /* the home button of every screen */
    for (j = 0; j < 11; j++) { const short *r = kFsInner[t][j]; if (r[2] <= 0 || t == FS_TAB_THEME) continue;
      assert(fs_hit(t, r[0] + r[2] / 2, r[1] + r[3] / 2, &k, &i) && k == 2 && i == j); n++; }
  }
  assert(!fs_hit(FS_TAB_BOOST, 640, 240, &k, &i));
  printf("hit test ok (%d buttons)\n", n); return 0;
}
