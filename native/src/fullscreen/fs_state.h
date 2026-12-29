/* What the MINI APPS plugin tells the full-screen program (UDP, 127.0.0.1:FS_PORT, one struct per packet). Plain C and C++. */
#ifndef FS_STATE_H
#define FS_STATE_H
#include <stdint.h>
#define FS_PORT 42951
#define FS_MAGIC 0x3153464Du /* "MFS1" */
enum { FS_SHOW = 1, FS_BOOST, FS_SHIFT, FS_LAUNCH, FS_CODES, FS_TYRES };
enum { FS_TAB_BOOST, FS_TAB_SHIFT, FS_TAB_LAUNCH, FS_TAB_CODES, FS_TAB_TYRES, FS_TABS };
struct fs_show { uint32_t magic; uint8_t type, tab, visible, pad; uint32_t seq; };          /* 10 a second while a deck's page shows */
struct fs_cellv { char val[8], unit[6]; uint8_t signal, frac, flags, pad; };                /* frac 0..100; flags 1 valid, 2 alert */
struct fs_boost { uint32_t magic; uint8_t type, pad[3]; struct fs_cellv c[9]; };            /* c[8] = the tall cell (RPM by default) */
struct fs_shift { uint32_t magic; uint8_t type, kmh, pad[2]; int32_t rpm, speed, limit; char gear[4]; };
struct fs_launch { uint32_t magic; uint8_t type, state, mode, pad; int32_t ms, speed10, best_ms, rec_ms[3]; };  /* state 0 ready 1 running 2 done 3 best */
struct fs_coderow { char code[8]; uint8_t st, pad[3]; char desc[116]; };                    /* st 1 현재 2 대기 3 저장됨 */
struct fs_codes { uint32_t magic; uint8_t type, count, nrows, pad; char status[80]; struct fs_coderow row[4]; };
struct fs_tyres { uint32_t magic; uint8_t type, have, pad[2]; uint16_t press[4], temp[4]; };   /* raw: bar x 10, degC + 40; FL FR RL RR */
#endif
