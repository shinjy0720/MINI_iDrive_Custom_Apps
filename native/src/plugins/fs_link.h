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
}
#else
static inline void fsl_visible(int, int) {}
static inline void fsl_send(const void*, unsigned) {}
#endif
#endif
