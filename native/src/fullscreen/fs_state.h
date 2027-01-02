/* What the MINI APPS plugin tells the full-screen program (UDP, 127.0.0.1:FS_PORT, one struct per packet). Plain C and C++. */
#ifndef FS_STATE_H
#define FS_STATE_H
#include <stdint.h>
#define FS_PORT 42951
#define FS_MAGIC 0x3153464Du /* "MFS1" */
enum { FS_SHOW = 1, FS_BOOST, FS_SHIFT, FS_LAUNCH, FS_CODES, FS_TYRES, FS_SERVICE, FS_CAR, FS_ODO, FS_THEME, FS_SIDE, FS_OPT };
enum { FS_TAB_BOOST, FS_TAB_SHIFT, FS_TAB_LAUNCH, FS_TAB_CODES, FS_TAB_TYRES, FS_TAB_SERVICE, FS_TAB_THEME, FS_TABS, FS_TAB_RTOPT = 16, FS_TAB_TYOPT = 17, FS_TAB_HOME = 255 };   /* 17: the tyre settings drawn by us (1.0.4); its sel = the place, 0..4 the lines, 5.. the body colours */
/* gear (0.9.13): iDrive's own value, 0 not known, 1 N, 2 R, 3 P, 4 + n = forward gear n */
struct fs_show { uint32_t magic; uint8_t type, tab, visible, sel; uint32_t seq; uint8_t gear, pad[3]; };          /* 10 a second while the app shows; tab FS_TAB_HOME = the start screen, sel = its chosen tile */
struct fs_cellv { char val[8], unit[6]; uint8_t signal, frac, flags, pad; };                /* frac 0..100; flags 1 valid, 2 alert */
struct fs_boost { uint32_t magic; uint8_t type, pad[3]; struct fs_cellv c[9]; };            /* c[8] = the tall cell (RPM by default); pad[0] 1 = warnings all off, pad[1] = warnings on now (1 coolant 2 oil temp 4 oil pressure) */
struct fs_shift { uint32_t magic; uint8_t type, kmh, pad[2]; int32_t rpm, speed, limit; char gear[4]; };
struct fs_launch { uint32_t magic; uint8_t type, state, mode, pad; int32_t ms, speed10, best_ms, rec_ms[3]; };  /* state 0 ready 1 running 2 done 3 best */
struct fs_coderow { char code[8]; uint8_t st, pad[3]; char desc[116]; };                    /* st 1 현재 2 대기 3 저장됨 */
struct fs_codes { uint32_t magic; uint8_t type, count, nrows, pad; char status[80]; struct fs_coderow row[4]; };
/* press: bar x 10 (limits and colours), temp: degC + 40; FL FR RL RR. 0.9.10: the car gives the pressure in the unit its own screen is
   set to, times ten (car 12/30, set to psi: 355 362 355 355 where its screen showed 35 36 35 35) - pad[0] = that unit (0 bar, 1 psi),
   raw = the car's own numbers, so that the same unit is shown as the car shows it. */
struct fs_tyres { uint32_t magic; uint8_t type, have, pad[2]; uint16_t press[4], temp[4], raw[4]; };
/* Service intervals as the car gives them (read only). km: remaining distance, -1 = none; year 0 = no date; frac 0..10 = how much is left; soon = due */
struct fs_svcitem { uint8_t id, frac, soon, month; int32_t km; uint16_t year, pad; };
struct fs_service { uint32_t magic; uint8_t type, count, state, pad; int32_t odo_km; char when[8]; struct fs_svcitem it[8]; };   /* state 0 not read 1 reading 2 read 3 no answer */
/* the car picture of the tyre screen, as chosen in its option list (also kept in a file, read when the program starts) */
/* 1.0.5: the realtime settings drawn by us (tab FS_TAB_RTOPT; sel = the place: 0..7 the lines, 8..16 the nine cells, 17.. the values).
   val: the seven settings as texts (pressure, speed, temperature unit, warning kind, the three warning limits); eng 0 petrol 1 diesel;
   cell: the value each cell shows now (8 = the large one); csel: the cell being changed, 255 none; nsig: how many values there are to choose */
struct fs_opt { uint32_t magic; uint8_t type, csel, eng, nsig; uint8_t cell[9], pad[3]; char val[7][20]; };
struct fs_carmsg { uint32_t magic; uint8_t type, model, has_stripe, has_under; uint32_t body, stripe, under; uint8_t punit, tunit, pad[2]; uint8_t paint, stripe_n, under_n, pad2; };   /* punit 0 bar 1 psi 2 kPa; tunit 0 degC 1 degF; 1.0.4: the picks as numbers too (paint = its place in fs_paints.h, stripe 0..3, under 0..3), for the settings screen */
/* the iDrive screen theme (12/31). applied, picked: 0 factory, 1 GP, 2 tailored, 3 spring, 4 summer, 5 autumn, 6 winter, 7 coral.
   state: 0 nothing done yet, 1 working, 2 applied, 3 factory pictures put back, 4 failed (code = mini-theme-qnx's exit code;
   90 = the restart command), 5 restart asked once (press again), 6 restarting iDrive's screen program, 7 restart refused (not standing in P/N) */
enum { FS_THEME_COUNT = 8 };
/* avail: bit k set = theme k's file is on the car (the installer puts only the chosen themes there, 12/31) */
struct fs_theme { uint32_t magic; uint8_t type, applied, picked, state; int32_t code; uint8_t avail, pad[3]; };
/* the left column's live values (12/31), from iDrive's own car data: v[0] revs, 1 speed km/h, 2 coolant degC, 3 oil degC,
   4 torque Nm, 5 accelerator pedal %; have: bit k = v[k] is known. Twice a second while a screen shows
   (1.0.3: the start screen too, for its top line). */
struct fs_side { uint32_t magic; uint8_t type, have, pad[2]; int16_t v[6]; };
struct fs_odo { uint32_t magic; uint8_t type, pad[3]; int32_t km; };   /* the odometer, for the service screen */
#endif
