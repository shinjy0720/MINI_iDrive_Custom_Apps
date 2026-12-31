#ifndef FS_LINK_H
#define FS_LINK_H
// MINI APPS full-screen test build (-DMINIAPPS -DMINIAPPS_FS, 2026-12-30): each deck tells the host when its page shows and
// hands over the values it has just put on its own page; the host (mini_apps.cpp) starts mini-apps-screen-qnx and passes
// them on (UDP, fs_state.h). In every other build these are empty, so the decks behave exactly as before.
#include "../fullscreen/fs_state.h"
#if defined(MINIAPPS) && defined(MINIAPPS_FS)
extern "C" {
void fsl_visible(int tab, int visible);          // a deck's page became visible / hidden (iDrive's event 11)
void fsl_send(const void* packet, unsigned size);   // one struct of fs_state.h (the deck fills type and values; the magic is put in by the host)
// 0.9.14: a value iDrive itself gives its apps, for when the deck's own reader has none (a car whose engine control unit is
// held by another diagnostic device). what: 0 revs, 1 km/h, 2 coolant degC, 3 oil degC, 4 torque Nm, 5 pedal %. 1 = *value set.
int fsl_car(int what, int* value);
}
#else
static inline void fsl_visible(int, int) {}
static inline void fsl_send(const void*, unsigned) {}
static inline int fsl_car(int, int*) { return 0; }
#endif
#endif
