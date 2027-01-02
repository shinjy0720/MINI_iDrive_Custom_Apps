// MINI APPS (2026-12-23): 게이지 4덱(BoostDeck·ShiftDeck·LaunchDeck·EngineCodes)을 iDrive 한 앱으로.
// 프레임워크에 붙는 실제 bmw::PluginApp 은 이 호스트 하나뿐.  각 덱은 miniapps::SubApp 으로 만들어 host 에 'id 베이스'를
// 더해 중계한다(deck_base.h).  좌측 스트립 전환은 병합 XML 의 raAction(targetState)로 처리 — 호스트는 생성·연결·입력 라우팅만.
//
// 이 파일은 병합 빌드(-DMINIAPPS)에서만 쓴다.  일반 빌드에선 각 덱이 자기 .so/앱으로 남는다(폴백).

#include "plugin_factory.h"
#include "deck_base.h"
#ifdef MINIAPPS_FS
#include <stdint.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include "fs_link.h"
#include "deck_dir.h"
#include "diagnostic_worker.h"
#include "cds_gear.h"
#include "ko_text.h"
#include "../fullscreen/fs_paints.h"
#include "boost_preferences.h"
#include "gauge_core.h"
#include <stdio.h>
#include <stdlib.h>
#endif

#ifdef MINIAPPS

// 각 덱 .cpp 의 #ifdef MINIAPPS 에서 정의한 팩토리. 덱 쪽이 extern "C" { } 안에 정의하므로 여기도 C 이름으로 선언해야 한다
// (12/24: C++ 이름으로 선언해 .so 에 make_* 가 '없는 이름'으로 남았고, 실차에서 앱이 아예 로드 안 됨 — build.sh 가 이제 잡음).
extern "C" {
miniapps::SubApp* make_BoostDeck  (bmw::IDispatcher&, bmw::BasicString<char>, bmw::RHMIInterfaceVersion, const bmw::Bundle&, const bmw::Bundle&);
miniapps::SubApp* make_ShiftDeck  (bmw::IDispatcher&, bmw::BasicString<char>, bmw::RHMIInterfaceVersion, const bmw::Bundle&, const bmw::Bundle&);
miniapps::SubApp* make_LaunchDeck (bmw::IDispatcher&, bmw::BasicString<char>, bmw::RHMIInterfaceVersion, const bmw::Bundle&, const bmw::Bundle&);
miniapps::SubApp* make_EngineCodes(bmw::IDispatcher&, bmw::BasicString<char>, bmw::RHMIInterfaceVersion, const bmw::Bundle&, const bmw::Bundle&);
}

#ifdef MINIAPPS_FS
// ---- the full-screen test build: what the decks hand over goes on to mini-apps-screen-qnx (see fs_link.h, fs_state.h) ----
namespace {
const unsigned kFsKey = 0x4D465331u;                         // our tick's key ("MFS1"), no deck's
const unsigned kFsTickMs = 100u, kFsGraceMs = 250u;          // a tab change is "hidden, then visible": no hide in between
const char kFsProgram[] = DECK_DIR("MINIApps") "mini-apps-screen-qnx";
const char kFsPack[] = DECK_DIR("MINIApps") "fs_pack.bin";
const char kFsCar[] = "/var/opt/hmi/data/ID5/MINIApps.car";      // the tyre screen's settings: "v2 model paint stripe under pressure-unit temperature-unit" (kept where the decks keep theirs)
const char kFsCarNames[] = DECK_DIR("MINIApps") "fs_car_names.txt";   // the tyre settings' texts: number, Korean, English (tools/gauge/fs_xml.py)
const char kFsButtons[] = DECK_DIR("MINIApps") "fs_buttons.txt";   // the cursor buttons of each screen, in the order the eye reads them (tools/gauge/fs_xml.py)
const char kFsVehicle[] = DECK_DIR("MINIApps") "mini-most-vehicle-qnx";   // tyres (MOST 05/00, read only)
const char kFsCarInfo[] = DECK_DIR("MINIApps") "mini-car-info-qnx";       // service intervals, D/S/M (UDS 22, read only)
struct FsLink {
    bmw::PluginApp* host; int fd; struct sockaddr_in to; int tab; bool visible, ticking; pid_t child; unsigned seq; uint64_t hidden_at;
    int home_sel, focus;                                     // the cursor: the start screen's tile / the side tab (7 = home, 10.. = a button inside, 255 = not known)
} g_fs = {0, -1, {0}, 0, false, false, -1, 0, 0, 0, 255};
// the screens and actions tools/gauge/fs_xml.py adds to the screen definition (the same numbers there)
const unsigned kFsHome = 64000u, kFsTyres = 64001u, kFsService = 64002u, kFsTheme = 64003u, kFsHomeFocus = 64020u, kFsTabFocus = 64030u, kFsInnerFocus = 64070u;
// 12/31 (the eighth theme): the theme screen's numbers moved to 64470.. - pick +7 would have been the restart's 64087
// 1.0.4: the tyre settings drawn by us. Its page, and for every place on it (0..4 the lines, 5.. the 62 body colours) a cursor
// notice kFsOptFocus + place and a press kFsOptPress + place (tools/gauge/fs_xml.py, the same numbers).
const unsigned kFsTyOpt = 64005u, kFsSetPress = 64007u, kFsOptFocus = 65000u, kFsOptPress = 65200u;
enum { kFsOptLines = 5 };
// 1.0.5: the realtime settings drawn by us, the same way. Places 0..7 the lines, 8..16 the nine cells, 17.. the 32 values.
const unsigned kFsRtOpt = 64004u, kFsRtSetPress = 64051u, kFsRtFocus = 65100u, kFsRtPress = 65300u;
enum { kFsRtLines = 8, kFsRtCells = 9, kFsRtList = kFsRtLines + kFsRtCells, kFsRtValues = 32 };
typedef char fs_rt_values_are_the_signals[BD_COUNT == kFsRtValues ? 1 : -1];
const unsigned char kFsRtPref[7] = {BOOST_PRESSURE, BOOST_SPEED, BOOST_TEMPERATURE, BOOST_CHIME, BOOST_COOLANT_ALERT, BOOST_OIL_TEMP_ALERT, BOOST_OIL_PRESSURE_ALERT};
struct fs_opt g_optmsg; int g_opt_cell = -1;               // what the realtime settings show, as last filled in; the cell being changed
void fsRaw(const void* p, unsigned n);
void fsOptSend() { if (g_optmsg.magic) fsRaw(&g_optmsg, sizeof g_optmsg); }
const unsigned kFsThemePick = 64470u, kFsThemeApply = 64480u, kFsThemeRestore = 64481u, kFsThemeRestart = 64482u;
// What the host saw and did, kept across a head-unit restart (12/30: the first car restarted and every log in RAM was gone).
// Few lines: page focus changes, program starts, giving up. At most kFsLogLines per HMI run; a file past 60 kB starts over.
const char kFsHostLog[] = "/var/opt/hmi/data/ID5/MINIApps.host.log";
const unsigned kFsLogLines = 1200u;
unsigned g_fs_log_lines = 0;
uint64_t fsNow();
// 0.9.48: the cursor's lines wait in memory (fsLogLater) and are written together - within a second, when a screen is left, and
// before any other line, so the order in the file stays the order of the events. Every cursor step used to open, write and
// close the file on iDrive's own thread, in the middle of the turn of the controller. A sudden restart can lose the last
// second of cursor lines; every other line is written at once as before.
char g_fs_log_wait[2400]; unsigned g_fs_log_wait_n = 0; uint64_t g_fs_log_wait_at = 0;
void fsLogWrite(const char* text, unsigned n) {
    FILE* f = fopen(kFsHostLog, "a");
    if (!f) return;
    fseek(f, 0, SEEK_END);
    if (ftell(f) > 60000) { fclose(f); f = fopen(kFsHostLog, "w"); if (!f) return; }
    fwrite(text, 1, n, f); fclose(f);
}
void fsLogFlush() { if (g_fs_log_wait_n) fsLogWrite(g_fs_log_wait, g_fs_log_wait_n); g_fs_log_wait_n = 0; }
void fsLogLine(bool later, const char* fmt, va_list ap) {
    if (g_fs_log_lines >= kFsLogLines) return;
    ++g_fs_log_lines;
    char text[200], line[232];
    vsnprintf(text, sizeof text, fmt, ap);
    const int len = snprintf(line, sizeof line, "%lu %s\n", static_cast<unsigned long>(fsNow()), text);
    const unsigned n = len < 0 ? 0u : len >= static_cast<int>(sizeof line) ? static_cast<unsigned>(sizeof line) - 1u : static_cast<unsigned>(len);
    if (!later) { fsLogFlush(); fsLogWrite(line, n); return; }
    if (g_fs_log_wait_n + n > sizeof g_fs_log_wait) fsLogFlush();
    if (!g_fs_log_wait_n) g_fs_log_wait_at = fsNow();
    memcpy(g_fs_log_wait + g_fs_log_wait_n, line, n); g_fs_log_wait_n += n;
}
void fsLog(const char* fmt, ...) { va_list ap; va_start(ap, fmt); fsLogLine(false, fmt, ap); va_end(ap); }
void fsLogLater(const char* fmt, ...) { va_list ap; va_start(ap, fmt); fsLogLine(true, fmt, ap); va_end(ap); }
uint64_t fsNow() { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return static_cast<uint64_t>(t.tv_sec) * 1000u + static_cast<uint64_t>(t.tv_nsec / 1000000); }
void fsRaw(const void* p, unsigned n) {
    if (g_fs.fd < 0) {
        g_fs.fd = socket(AF_INET, SOCK_DGRAM, 0);
        if (g_fs.fd < 0) return;
        fcntl(g_fs.fd, F_SETFL, O_NONBLOCK); fcntl(g_fs.fd, F_SETFD, FD_CLOEXEC);
        memset(&g_fs.to, 0, sizeof g_fs.to);
#ifdef __QNX__
        g_fs.to.sin_len = sizeof g_fs.to;
#endif
        g_fs.to.sin_family = AF_INET; g_fs.to.sin_port = htons(FS_PORT); g_fs.to.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    }
    sendto(g_fs.fd, p, n, 0, reinterpret_cast<const struct sockaddr*>(&g_fs.to), sizeof g_fs.to);
}
void fsShow(bool visible) {
    struct fs_show s; memset(&s, 0, sizeof s);
    s.magic = FS_MAGIC; s.type = FS_SHOW; s.tab = static_cast<uint8_t>(g_fs.tab); s.visible = visible ? 1 : 0; s.seq = ++g_fs.seq;
    s.sel = static_cast<uint8_t>(g_fs.tab == FS_TAB_HOME ? g_fs.home_sel : g_fs.focus);
    s.gear = static_cast<uint8_t>(cdsgear::gear() < 256u ? cdsgear::gear() : 0u);   // iDrive's own gear value, for the realtime screen
    fsRaw(&s, sizeof s);
}
bool fsAlive(pid_t& child) {
    if (child <= 0) return false;
    const pid_t ended = waitpid(child, 0, WNOHANG);
    if (ended == child || (ended < 0 && errno == ECHILD && kill(child, 0) != 0 && errno == ESRCH)) child = -1;
    return child > 0;
}
// One copy; it ends by itself 15 s after the last packet. This is called on every tick while a page is open, so a program
// that ends at once (no picture pack, no window on this unit, its port still held by an older copy) must not be started ten
// times a second: starts are kFsStartGapMs apart, and after kFsQuickMax runs in a row that each ended within kFsQuickMs
// the next try waits kFsLongGapMs.
const unsigned kFsStartGapMs = 2000u, kFsQuickMs = 5000u, kFsQuickMax = 5u, kFsLongGapMs = 60000u;
uint64_t g_fs_started_at = 0; unsigned g_fs_quick = 0; bool g_fs_running = false;
// the picture program's own end, with how it ended (0.9.6: on the first car it ended within 2 s of every start and nothing said why)
bool fsProgramAlive() {
    if (g_fs.child <= 0) return false;
    int status = 0;
    const pid_t child = g_fs.child, ended = waitpid(child, &status, WNOHANG);
    if (ended == child) {
        g_fs.child = -1;
        if ((status & 0x7f) == 0) fsLog("picture program %d ended: exit code %d", static_cast<int>(child), (status >> 8) & 0xff);
        else fsLog("picture program %d ended: signal %d (status 0x%x)", static_cast<int>(child), status & 0x7f, status);
    } else if (ended < 0 && errno == ECHILD && kill(child, 0) != 0 && errno == ESRCH) {
        g_fs.child = -1;
        fsLog("picture program %d is gone (no exit status to read)", static_cast<int>(child));
    }
    return g_fs.child > 0;
}
void fsProgram() {
    const uint64_t now = fsNow();
    if (fsProgramAlive()) return;
    if (g_fs_running) {                                      // its end is seen here, once
        g_fs_running = false;
        g_fs_quick = now - g_fs_started_at < kFsQuickMs ? g_fs_quick + 1 : 0;
    }
    if (g_fs_started_at && now - g_fs_started_at < (g_fs_quick >= kFsQuickMax ? kFsLongGapMs : kFsStartGapMs)) return;
    if (g_fs_quick >= kFsQuickMax) g_fs_quick = 0;           // the long wait is over: a fresh round
    const char* const args[] = {kFsProgram, kFsPack, 0};   // the car picture is sent to it (fsCarSend)
    g_fs.child = launch(args, -1);
    g_fs_started_at = now ? now : 1; g_fs_running = g_fs.child > 0;
    fsLog("picture program started: pid %d (quick ends so far %u)", static_cast<int>(g_fs.child), g_fs_quick);
}
void fsPostTick() {
    if (!g_fs.host) return;
    bmw::Parcel data;
    data.writeUInt32(kFsKey);
    g_fs.host->post(bmw::Message(0x40000003u, data), kFsTickMs);
    g_fs.ticking = true;
}
// the readers behind the tyre and service screens: one copy each, started when its screen opens
pid_t g_fs_tyres = -1, g_fs_service = -1, g_fs_km = -1;
pid_t g_fs_gear = -1;
void fsGear(bool on) {                                       // the gear from MOST 05/00 0x228 (read only), while one of our screens shows
    if (on) { if (!fsAlive(g_fs_gear)) { const char* const args[] = {kFsVehicle, "--gear", 0}; g_fs_gear = launch(args, -1); } }
    else if (fsAlive(g_fs_gear)) kill(g_fs_gear, SIGTERM);
}
void fsGearLog() {                                           // what iDrive itself says for driving.gear, each new text (bounded)
    static unsigned seen = 0, said = 0; static char last[64];
    if (cdsgear::g_raw_n == seen) return;
    seen = cdsgear::g_raw_n;
    if (said < 40 && strcmp(last, cdsgear::g_raw)) { ++said; snprintf(last, sizeof last, "%s", cdsgear::g_raw); fsLog("car data driving.gear: %s", last); }
}
void fsTyres(bool on) {
    if (on) { if (!fsAlive(g_fs_tyres)) { const char* const args[] = {kFsVehicle, 0}; g_fs_tyres = launch(args, -1); } }
    else if (fsAlive(g_fs_tyres)) kill(g_fs_tyres, SIGTERM);
}
void fsService() {                                           // one read; it ends by itself and sends the list to the picture
    if (fsAlive(g_fs_service)) return;
    const char* const args[] = {kFsCarInfo, "--service", 0};
    g_fs_service = launch(args, -1);
    const char* const km[] = {kFsVehicle, "--km", 0};         // the odometer, from the car's own vehicle block; ends by itself
    if (!fsAlive(g_fs_km)) g_fs_km = launch(km, -1);
}
// ---- where the cursor stands when a screen opens (0.9.11)
// The car of 12/30: on this iDrive, clockwise goes to the button written EARLIER in the screen definition, nothing wraps round, and
// a screen opens with the cursor on its first visible button. So the buttons are written in reverse (clockwise = the next one
// to the eye), and the cursor is put on the wanted button the way the 0.8 realtime page did it for its touch-only buttons
// (worked on cars): while a screen is not open, all its cursor buttons but the wanted one are hidden (property 3); 0.6 s
// after it opens they are shown again. Slot 0..6 = the seven screens (wanted: the screen's own tab), 7 = the start screen
// (wanted: the tile last chosen).
// 1.0.4: slot 8 = the tyre settings (wanted: its first line), 67 buttons.
enum { kFsSlots = FS_TABS + 3, kFsHomeSlot = FS_TABS, kFsOptSlot = FS_TABS + 1, kFsRtSlot = FS_TABS + 2 };   // 1.0.5: slot 9 = the realtime settings, 49 buttons
struct FsButtons { int n; unsigned id[80]; } g_btn[kFsSlots];
// 12/31 22:51 (car: after OPTION -> 'gauge layout' / 'settings' the picture stayed up, nothing reacted): the pages of ours
// that have no picture - the decks' layout, settings and list pages, the tyre screen's setting pages. When one of them takes
// the focus the picture must be gone, whatever iDrive told the picture's own page. Lines "90 <ids>" of fs_buttons.txt.
unsigned g_other[160]; int g_other_n = 0;
bool g_btn_parked = false; uint64_t g_btn_show_at = 0; int g_btn_show_slot = -1;
// 0.9.16: when the open screen got the focus. Cursor notices in the first half second are the left screen's buttons being
// hidden under the cursor (log 12/30 21:08: tab 1..5 within 6 ms of 'focus 0 on' after leaving the service screen): the
// picture's white cursor went to another tab than iDrive's own cursor, which stands on the open screen's tab.
uint64_t g_fs_opened_at = 0; const unsigned kFsSettleMs = 500u;
// 0.9.48 (car log 12/31: with every change of screen the picture was away for 1.05-1.36 s, iDrive's own change of page, and then
// took 0.55 s to come back - the window is made again): a press of ours that leads to another screen of ours (a start-screen
// tile, a screen's home button) keeps the picture that is up until iDrive reaches the new page, at most kFsHoldMs; then the
// picture and its cursor change together (owner 1/1: "the cursor and the change of screen at the same moment"). Nothing is
// drawn ahead. Reverse gear hides at once as before (fsMayShow), and a page that never comes is given up after the hold.
uint64_t g_fs_hold_until = 0, g_fs_press_at = 0; const unsigned kFsHoldMs = 2000u;
void fsHold(const char* what, int k) {
    g_fs_press_at = fsNow(); g_fs_hold_until = g_fs_press_at + kFsHoldMs;
    fsLog("%s %d pressed (shown tab %d): the picture stays until the new screen", what, k, static_cast<int>(g_fs.tab));
}
const unsigned kPropVisibleFs = 3u, kFsBtnShowMs = 600u, kFsBtnFirstMs = 1500u;
void fsButtonsLoad() {
    memset(g_btn, 0, sizeof g_btn);
    FILE* f = fopen(kFsButtons, "r");
    if (!f) { fsLog("cursor buttons: no list (%s)", kFsButtons); return; }
    char line[1024]; int rows = 0;                           // the line of the settings screen is 67 numbers long
    while (fgets(line, sizeof line, f)) {
        char* p = line; char* e = 0;
        const unsigned long slot = strtoul(p, &e, 10);       // strtoul and fgets: names the picture program already takes from this unit
        if (e != p && slot == 90ul) {
            for (p = e; g_other_n < 160; p = e) { const unsigned long v = strtoul(p, &e, 10); if (e == p) break; g_other[g_other_n++] = static_cast<unsigned>(v); }
            continue;
        }
        if (e == p || slot >= kFsSlots) continue;
        FsButtons& b = g_btn[slot]; b.n = 0;
        for (p = e; b.n < 80; p = e) { const unsigned long v = strtoul(p, &e, 10); if (e == p) break; b.id[b.n++] = static_cast<unsigned>(v); }
        ++rows;
    }
    fclose(f);
    fsLog("cursor buttons: %d screens", rows);
}
int fsThemeShown();                                          // bit k: theme k has a card on the theme screen (below)
void fsButtonsSet(int slot, int only) {                     // only >= 0: that one alone is visible; -1: all of them
    if (!g_fs.host || slot < 0 || slot >= kFsSlots) return;
    { static unsigned n = 0; if (n < 120u) { ++n; if (only < 0) fsLog("buttons of screen %d: all shown (%d)", slot == kFsHomeSlot ? 255 : slot, g_btn[slot].n);
                                             else fsLog("buttons of screen %d: only %d left", slot == kFsHomeSlot ? 255 : slot, only); } }
    const FsButtons& b = g_btn[slot];
    // the theme screen (12/31): its list is home, 8 theme cards, apply, back, restart. A theme that is not on the car has no card
    // in the picture, so the cursor must not stop there either: its button stays hidden.
    const int shown = slot == FS_TAB_THEME ? fsThemeShown() : 0xff;
    for (int i = 0; i < b.n; ++i) {
        const int card = slot == FS_TAB_THEME ? i - 1 : -1;
        const bool there = card < 0 || card >= FS_THEME_COUNT || (shown >> card & 1);
        bmw::Parcel v((only < 0 || i == only) && there);
        g_fs.host->setProperty(b.id[i], kPropVisibleFs, v);
    }
}
int fsSlot(int tab) { return tab == FS_TAB_HOME ? kFsHomeSlot : tab == FS_TAB_TYOPT ? kFsOptSlot : tab == FS_TAB_RTOPT ? kFsRtSlot : (tab >= 0 && tab < FS_TABS) ? tab : -1; }
void fsButtonsPark(int slot) {
    if (slot < 0 || !g_btn[slot].n) return;
    int want = slot == kFsHomeSlot ? g_fs.home_sel : 0;      // a screen: its home button (12/31: the first, and the only one outside the screen's own)
    if (want < 0 || want >= g_btn[slot].n) want = 0;
    fsButtonsSet(slot, want);
}
void fsButtonsTick() {                                       // on the app's thread, with every tick and once 1.5 s after the app starts
    if (!g_btn_parked) { g_btn_parked = true; for (int s = 0; s < kFsSlots; ++s) if (s != g_btn_show_slot) fsButtonsPark(s); }
    if (g_btn_show_at && fsNow() >= g_btn_show_at) { g_btn_show_at = 0; fsButtonsSet(g_btn_show_slot, -1); }
}
// ---- the car's own values from iDrive (0.9.14): the other way to the numbers
// The engine's numbers come from the engine control unit over the head unit's diagnostic link. A car with another diagnostic
// device on its OBD socket (12/30: an extra display reading the engine all the time) gets no answer there. iDrive itself hands
// its apps a few of the same values ("car data", the way the gear already comes: common/cds_gear.h) - not asked of the engine,
// so they come on such a car too. They are used only where the usual reader has nothing: a deck asks fsl_car().
// what: 0 revs, 1 speed km/h, 2 coolant degC, 3 oil degC, 4 torque Nm, 5 accelerator pedal %.
struct FsCarData { bool have; int value; unsigned seen; } g_cd[6];
int cdNumber(const unsigned short* p, const char* key, int* out) {   // the number after "key": in iDrive's text ({"RPMSpeed":701}); 1 = found
    if (!p) return 0;
    for (int i = 0; p[i] && i < 400; ++i) {
        int k = 0;
        while (key[k] && p[i + k] == static_cast<unsigned short>(key[k])) ++k;
        if (key[k]) continue;
        int j = i + k;
        if (p[j] == '"') ++j;
        while (p[j] == ' ') ++j;
        if (p[j] != ':') continue;
        ++j;
        while (p[j] == ' ') ++j;
        bool neg = false;
        if (p[j] == '-') { neg = true; ++j; }
        if (p[j] < '0' || p[j] > '9') continue;
        long v = 0;
        while (p[j] >= '0' && p[j] <= '9' && v < 100000) v = v * 10 + (p[j++] - '0');
        if (p[j] == '.' && p[j + 1] >= '5' && p[j + 1] <= '9') ++v;      // rounded
        *out = static_cast<int>(neg ? -v : v);
        return 1;
    }
    return 0;
}
void cdTake(int what, const bmw::BasicString<unsigned short>& text, const char* key, const char* name) {
    const unsigned short* p = *reinterpret_cast<const unsigned short* const*>(&text);   // the string's first field = its buffer (as cds_gear.h)
    int v = 0;
    const int ok = cdNumber(p, key, &v);
    FsCarData& d = g_cd[what];
    if (d.seen < 2u) {                                       // the first two of each, as they came: the format is not known from a car yet
        char a[100]; int n = 0;
        for (; p && p[n] && n < 99; ++n) a[n] = p[n] < 128 ? static_cast<char>(p[n]) : '?';
        a[n] = 0;
        fsLog("car data %s: %s -> %s %d", name, a, ok ? "value" : "not understood", v);
    }
    ++d.seen;
    if (ok) { d.value = v; d.have = true; }
}
bool cdRpm(void*, const bmw::BasicString<unsigned short>& t)     { cdTake(0, t, "RPMSpeed", "engine.RPMSpeed"); return true; }
bool cdSpeed(void*, const bmw::BasicString<unsigned short>& t)   { cdTake(1, t, "speedActual", "driving.speedActual"); return true; }
bool cdTemp(void*, const bmw::BasicString<unsigned short>& t)    { cdTake(2, t, "engine", "engine.temperature"); cdTake(3, t, "oil", "engine.temperature (oil)"); return true; }
bool cdTorque(void*, const bmw::BasicString<unsigned short>& t)  { cdTake(4, t, "torque", "engine.torque"); return true; }
bool cdPedal(void*, const bmw::BasicString<unsigned short>& t)   { cdTake(5, t, "position", "driving.acceleratorPedal"); return true; }
class CarDataSubscribe : public bmw::Runnable {
    bmw::PluginApp* app_;
public:
    explicit CarDataSubscribe(bmw::PluginApp* app) : app_(app) {}
    virtual void run() {
        cdsgear::CdsFn cds = reinterpret_cast<cdsgear::CdsFn>(cdsgear::frameworkSym(
            "_ZN3bmw9PluginApp33cdsAddPropertyChangedEventHandlerERNS_11BasicStringIcEEjRKNS_8DelegateIbRKNS1_ItEEvvvEE"));
        if (cds) {
            static const struct { const char* name; bool (*fn)(void*, const bmw::BasicString<unsigned short>&); } kWant[5] = {
                {"engine.RPMSpeed", cdRpm}, {"driving.speedActual", cdSpeed}, {"engine.temperature", cdTemp},
                {"engine.torque", cdTorque}, {"driving.acceleratorPedal", cdPedal}};
            for (int i = 0; i < 5; ++i) {
                bmw::BasicString<char> name(kWant[i].name);
                cdsgear::GearDelegate d; d.m_obj = 0; d.m_exec = kWant[i].fn;
                cds(app_, name, 0, d);
            }
            fsLog("car data: asked iDrive for revs, speed, engine temperature, torque, pedal");
        } else fsLog("car data: iDrive's car data is not there");
        delete this;
    }
};
// ---- the iDrive screen theme (12/31): chosen on the theme screen, put on the car by mini-theme-qnx (src/tools/mini_theme.c)
// That tool keeps the factory pictures, checks every write and undoes a failed run; this side only starts it and shows what it
// answered. The order is fs_state.h's: 0 the car's own pictures, then the seven theme folders.
const char kThemeTool[] = DECK_DIR("MINIApps") "mini-theme-qnx";
const char kThemeApplied[] = "/var/opt/hmi/data/ID5/MINITheme/applied";   // the tool's own note: the applied theme's file, or "factory"
const char* const kThemeKey[FS_THEME_COUNT] = {"", "gp", "tailored", "spring", "summer", "autumn", "winter", "coral"};
struct FsTheme { int applied, picked, state, code, doing; pid_t child, aux; unsigned boot_ticks; bool picked_set; int avail; } g_theme = {0, 0, 0, 0, 0, -1, -1, 0, false, 1};
const unsigned kThemeBootKey = 0x4D465332u, kThemeBootMs = 1500u, kThemeBootTicks = 40u;   // "MFS2": 40 x 1.5 s = the minute a start must last
void fsThemeRead() {
    int found = 0;
    FILE* f = fopen(kThemeApplied, "r");
    if (f) {
        char line[260]; line[0] = 0;
        if (fgets(line, sizeof line, f)) {
            size_t n = strlen(line);
            while (n && (line[n - 1] == '\n' || line[n - 1] == '\r' || line[n - 1] == '/' || line[n - 1] == ' ')) line[--n] = 0;
            const char* name = line;
            for (const char* q = line; *q; ++q) if (*q == '/') name = q + 1;
            n = strlen(name);
            if (n > 4 && !strcmp(name + n - 4, ".mth")) line[(name - line) + n - 4] = 0;   // the theme file's name without its ending
            for (int k = 1; k < FS_THEME_COUNT; ++k) if (!strcmp(name, kThemeKey[k])) found = k;
        }
        fclose(f);
    }
    g_theme.applied = found;
    if (!g_theme.picked_set) g_theme.picked = found;
    g_theme.avail = 1;                                       // which theme files are on the car (the installer puts only the chosen ones)
    for (int k = 1; k < FS_THEME_COUNT; ++k) {
        char path[160];
        snprintf(path, sizeof path, DECK_DIR("MINIApps") "themes/%s.mth", kThemeKey[k]);
        FILE* t = fopen(path, "r");
        if (t) { fclose(t); g_theme.avail |= 1 << k; }
    }
    if (!(fsThemeShown() >> g_theme.picked & 1)) { g_theme.picked = found; g_theme.picked_set = false; }   // its card is gone
}
int fsThemeShown() { return g_theme.avail | 1 | 1 << g_theme.applied; }
void fsThemeSend() {
    struct fs_theme t; memset(&t, 0, sizeof t);
    t.magic = FS_MAGIC; t.type = FS_THEME; t.applied = static_cast<uint8_t>(g_theme.applied); t.picked = static_cast<uint8_t>(g_theme.picked);
    t.state = static_cast<uint8_t>(g_theme.state); t.code = g_theme.code; t.avail = static_cast<uint8_t>(g_theme.avail);
    fsRaw(&t, sizeof t);
}
int fsEnded(pid_t& child, int* code) {                      // 1 = it has ended (code: its exit code, or 1000 + the signal), 0 = still running or none
    if (child <= 0) return 0;
    int status = 0;
    const pid_t c = child, ended = waitpid(c, &status, WNOHANG);
    if (ended == c) { child = -1; *code = (status & 0x7f) == 0 ? (status >> 8) & 0xff : 1000 + (status & 0x7f); return 1; }
    if (ended < 0 && errno == ECHILD && kill(c, 0) != 0 && errno == ESRCH) { child = -1; *code = 999; return 1; }   // gone, no status to read
    return 0;
}
// ---- 'iDrive 다시 시작' on the theme screen (owner 12/31 19:12: "a safe way to restart"): the HMI app reset the installer app's
// 'HMI 리셋' button sends (OnOffDSICommander appreset - iDrive's screen program only, never a shutdown or reboot of the unit).
// Only standing still (iDrive's own speed 0, known) in P or N, never while the theme tool writes, and only on a second press.
// Not yet seen on a car: whether the command runs when the HMI itself starts it.
struct FsRestart { bool armed; pid_t child; } g_restart = {false, -1};
void fsThemeSend();
void fsRestartDisarm() { if (!g_restart.armed) return; g_restart.armed = false; if (g_theme.state == 5) { g_theme.state = 0; fsThemeSend(); } }
void fsRestartPress() {
    int code = 0, speed = -1;
    if (g_theme.child > 0 && !fsEnded(g_theme.child, &code)) { fsLog("restart: the theme tool still works, press not taken"); return; }
    if (g_restart.child > 0 && !fsEnded(g_restart.child, &code)) return;                 // already asked
    const bool have = g_cd[1].have; if (have) speed = g_cd[1].value;
    const unsigned gear = cdsgear::gear();                                              // 1 N, 2 R, 3 P, 4.. a gear
    // 12/31 21:36 (car: refused while standing in P): the speed is only told when it changes, so a car that has stood since
    // iDrive started may never have sent it. In P the car stands: P alone is enough (a known speed must still be 0);
    // neutral still needs the speed to be known and 0.
    // 12/31 22:38 (a second car: the gear cell shows "--", iDrive does not tell this car's gear at all - owner: allow it):
    // with no gear value, a known speed of 0 is enough. A known gear other than P or N still refuses.
    const bool still = gear == 3u ? (!have || speed == 0) : ((gear == 1u || gear == 0u) && have && speed == 0);
    if (!still) {
        fsLog("restart: refused (speed %d%s, gear %u)", speed, have ? "" : " not known", gear);
        g_restart.armed = false; g_theme.state = 7;
        g_theme.code = static_cast<int>(gear & 0xffu) * 1000 + (have ? (speed < 0 ? 998 : speed > 997 ? 997 : speed) : 999);   // shown, to tell which value was missing
        fsThemeSend(); return;
    }
    if (!g_restart.armed) { g_restart.armed = true; g_theme.state = 5; fsLog("restart: asked once (speed 0, gear %u), waiting for the second press", gear); fsThemeSend(); return; }
    g_restart.armed = false;
    static const char kCmd[] = "on -f hu-jacinto /opt/car/bin/OnOffDSICommander appreset || /opt/car/bin/OnOffDSICommander appreset"
                               " || /opt/core/bin/OnOffDSICommander appreset || on -f hu-omap /opt/core/bin/OnOffDSICommander appreset";
    const char* const args[] = {"/bin/sh", "-c", kCmd, 0};
    g_restart.child = launch(args, -1);
    fsLog("restart: HMI app reset started, pid %d", static_cast<int>(g_restart.child));
    if (g_restart.child > 0) g_theme.state = 6; else { g_theme.state = 4; g_theme.code = 90; }
    fsThemeSend();
}
void fsThemePoll() {
    int code = 0;
    if (fsEnded(g_restart.child, &code)) {                   // it ended and iDrive is still here: with 0 the reset is on its way
        fsLog("restart: the command ended with %d", code);
        if (code != 0 && g_theme.state == 6) { g_theme.state = 4; g_theme.code = 90; fsThemeSend(); }
    }
    if (fsEnded(g_theme.aux, &code)) fsLog("theme: start check ended with %d%s", code, code == 20 ? " (the factory pictures were put back automatically)" : "");
    if (!fsEnded(g_theme.child, &code)) return;
    fsThemeRead();
    const bool ok = code == 0 || code == 17;                 // 17: done, the partition stayed writable
    g_theme.state = ok ? (g_theme.doing ? 2 : 3) : 4; g_theme.code = code;
    if (ok) { g_theme.picked = g_theme.applied; g_theme.picked_set = false; }
    fsLog("theme: %s ended with %d, applied now %d", g_theme.doing ? kThemeKey[g_theme.doing] : "factory", code, g_theme.applied);
    fsThemeSend();
}
void fsThemeStart(int which) {                               // 0 = the factory pictures back, 1.. = that theme
    static char dir[160], icons[170];
    int code = 0;
    if (which < 0 || which >= FS_THEME_COUNT) return;
    if (g_theme.child > 0 && !fsEnded(g_theme.child, &code)) { fsLog("theme: still working, press not taken"); return; }
    g_theme.doing = which;
    if (which && !(g_theme.avail >> which & 1)) {             // not installed: nothing to start
        fsLog("theme: %s is not on the car", kThemeKey[which]);
        g_theme.state = 4; g_theme.code = 12; fsThemeSend(); return;
    }
    if (which) {
        snprintf(dir, sizeof dir, DECK_DIR("MINIApps") "themes/%s.mth", kThemeKey[which]);
        // the theme's second file (its icons), when it is there: one theme in two files, so that an update sends only what changed
        snprintf(icons, sizeof icons, DECK_DIR("MINIApps") "themes/%s.icons.mth", kThemeKey[which]);
        FILE* f = fopen(icons, "r");
        if (f) fclose(f);
        const char* const args[] = {kThemeTool, "--apply", dir, f ? icons : 0, 0};
        g_theme.child = launch(args, -1);
    } else {
        const char* const args[] = {kThemeTool, "--restore", 0};
        g_theme.child = launch(args, -1);
    }
    fsLog("theme: %s started, pid %d", which ? kThemeKey[which] : "factory", static_cast<int>(g_theme.child));
    if (g_theme.child > 0) { g_theme.state = 1; g_theme.code = 0; } else { g_theme.state = 4; g_theme.code = 2; }
    fsThemeSend();
}
// Every iDrive start is told to the tool at once; a start that lasts a minute is told too. After a theme change, three starts
// in a row that did not last make the tool put the factory pictures back by itself (its probation; nothing happens without one).
void fsThemeBootPost() {
    if (!g_fs.host) return;
    bmw::Parcel data;
    data.writeUInt32(kThemeBootKey);
    g_fs.host->post(bmw::Message(0x40000003u, data), kThemeBootMs);
}
void fsThemeBoot() {
    const char* const args[] = {kThemeTool, "--started", 0};
    g_theme.aux = launch(args, -1);
    g_theme.boot_ticks = 0;
    fsThemeBootPost();
}
void fsThemeBootTick() {
    int code = 0;
    if (++g_theme.boot_ticks < kThemeBootTicks) { fsThemeBootPost(); return; }
    if (fsEnded(g_theme.aux, &code)) fsLog("theme: start check ended with %d%s", code, code == 20 ? " (the factory pictures were put back automatically)" : "");
    if (g_theme.aux > 0) return;                             // the start check still runs after a minute: leave it alone
    const char* const args[] = {kThemeTool, "--healthy", 0};
    g_theme.aux = launch(args, -1);
}
// reverse gear (iDrive's own gear value: 2 = R): the camera picture must never be covered, whatever page is open
// Touch (0.9.49, a trial) is taken out again (1.0.2, owner 1/1 22:47 after the first car videos: "take touch out, I won't
// have it"). The picture's window still keeps the touch for itself, so that a finger does not press iDrive's buttons under it.
bool fsSettling();
void fsCarTexts(bool all);
bool fsMayShow() { return cdsgear::gear() != 2u && cdsgear::g_gear != 2u; }   // reverse by either source hides the picture
void fsCarSend();
void fsTick() {
    g_fs.ticking = false;
    { static bool texts = false; if (!texts) { texts = true; fsCarTexts(true); } }   // the first tick: 1.5 s after the app started
    fsButtonsTick();
    fsThemePoll();
    { static unsigned n = 0;                                 // the left column's live values, twice a second while a screen shows
      // 1.0.3: on the start screen too (its top line shows them) - iDrive's own car data, already here; nothing more is read for it
      if (g_fs.visible && ++n % 5u == 0) {
          struct fs_side s; memset(&s, 0, sizeof s);
          s.magic = FS_MAGIC; s.type = FS_SIDE;
          for (int k = 0; k < 6; ++k) if (g_cd[k].have) { s.have |= 1 << k; s.v[k] = static_cast<int16_t>(g_cd[k].value < -32000 ? -32000 : g_cd[k].value > 32000 ? 32000 : g_cd[k].value); }
          fsRaw(&s, sizeof s);
      } }
    fsGearLog();
    if (g_fs_log_wait_n && fsNow() - g_fs_log_wait_at >= 1000u) fsLogFlush();
    // 12/31 23:38 (car: the start screen's theme tile said "factory" after GP was applied, until a screen was opened and left):
    // the applied theme is sent when a screen opens, but the picture program that has just been started is not listening yet
    // and the message is lost. Sent again every tenth tick while a screen shows (a small datagram, the same values).
    if (g_fs.visible) {
        static unsigned again = 0;
        if (++again % 10u == 0) { fsThemeSend(); fsCarSend(); if (g_fs.tab == FS_TAB_RTOPT) fsOptSend(); }
        fsProgram(); fsGear(true); fsShow(fsMayShow()); fsPostTick(); return;
    }
    if (g_fs.hidden_at && (fsNow() - g_fs.hidden_at < kFsGraceMs || fsNow() < g_fs_hold_until)) { fsShow(fsMayShow()); fsPostTick(); return; }
    if (g_fs_press_at) { fsLog("the screen asked for did not come within %u ms: the picture goes", kFsHoldMs); g_fs_press_at = 0; }
    g_fs_hold_until = 0;
    fsLogFlush();
    fsGear(false);
    fsShow(false); fsShow(false);                            // really gone: say so (the program also notices the silence)
}
}  // namespace
extern "C" {
// The picture is up only while its iDrive page has the FOCUS (event 1), as the original ID6 full-screen apps do it: the
// option list, a popup or another page takes the focus, the picture steps aside and iDrive's own list is seen.
// Visibility (event 11, what the decks report through fsl_visible) never brings the picture up: iDrive also makes a page
// "visible" when it only shows it as the PREVIEW beside a list (the start screen's tiles get one), and on the first car
// (12/30) the visibility fallback we had then showed and hid the picture with every preview. No focus events on a unit
// means no picture there, and the plain iDrive pages underneath stay usable.
void fsl_visible(int tab, int visible);
}
namespace {
void fsFocus(int tab, bool focused) {   // a screen opens with the cursor on its own tab
    if (focused) {
        if (g_fs_press_at) fsLog("screen change: %lu ms from the press to the new screen %d", static_cast<unsigned long>(fsNow() - g_fs_press_at), tab);
        g_fs_press_at = 0; g_fs_hold_until = 0;
        if (tab == FS_TAB_TYRES) fsCarTexts(true);            // its settings' texts, again each time the screen opens (they are the only text those lines have)
        g_fs.tab = tab; g_fs.focus = tab == FS_TAB_HOME ? tab : tab == FS_TAB_TYOPT || tab == FS_TAB_RTOPT ? 0 : FS_TABS;   /* in a screen the cursor starts on its home button, in the settings on the first line */ g_fs.visible = true; g_fs.hidden_at = 0; g_fs_opened_at = fsNow(); fsProgram(); fsShow(fsMayShow()); if (!g_fs.ticking) fsPostTick();
        g_btn_show_slot = fsSlot(tab); g_btn_show_at = fsNow() + kFsBtnShowMs; }      // its other buttons come back once the cursor has settled
    else {
        if (g_fs.tab == tab) { g_fs.visible = false; g_fs.hidden_at = fsNow(); }
        if (g_btn_show_slot == fsSlot(tab)) { g_btn_show_at = 0; g_btn_show_slot = -1; }
        fsButtonsPark(fsSlot(tab));                             // left: only the wanted button stays, for the next time it opens
    }
}
// ---- the car picture of the tyre screen: chosen in that screen's option list, kept in a file, told to the picture
// stripe 0 none 1 white 2 black 3 red; under 0 bluish white 1 red 2 body 3 off; punit 0 bar 1 psi 2 kPa; tunit 0 degC 1 degF
struct FsCar { int model, paint, stripe, under, punit, tunit; } g_car = {0, 0, 0, 0, 0, 0};
bool g_car_unit_chosen = false;     // a unit read from the file or picked in the list: the picture's own guess stops (fs_carmsg pad[0])
void fsCarSend() {
    static const unsigned kStripe[4] = {0, 0xF0F0ECu, 0x16171Au, 0xD61626u};
    const unsigned body = kFsPaints[g_car.paint >= 0 && g_car.paint < FS_PAINT_COUNT ? g_car.paint : 0];
    struct fs_carmsg c; memset(&c, 0, sizeof c);
    c.magic = FS_MAGIC; c.type = FS_CAR; c.model = static_cast<uint8_t>(g_car.model); c.body = body;
    c.has_stripe = g_car.stripe ? 1 : 0; c.stripe = kStripe[g_car.stripe & 3];
    c.has_under = g_car.under != 3; c.under = g_car.under == 1 ? 0xE81228u : g_car.under == 2 ? body : 0x96BEFFu;
    c.punit = static_cast<uint8_t>(g_car.punit); c.tunit = static_cast<uint8_t>(g_car.tunit);
    c.pad[0] = g_car_unit_chosen ? 1 : 0;
    c.paint = static_cast<uint8_t>(g_car.paint); c.stripe_n = static_cast<uint8_t>(g_car.stripe); c.under_n = static_cast<uint8_t>(g_car.under);
    fsRaw(&c, sizeof c);
}
void fsCarLoad() {
    FILE* f = fopen(kFsCar, "r");
    if (!f) return;
    int m = 0, p = 0, s = 0, u = 0, pu = 0, tu = 0, ver = 0;
    // "v1 model paint stripe under", from 12/30 "v2 ... pressure-unit temperature-unit" (a v1 file keeps bar and degC)
    const int got = fscanf(f, "v%d %d %d %d %d %d %d", &ver, &m, &p, &s, &u, &pu, &tu);
    if (got >= 7 && ver >= 2 && pu >= 0 && pu < 3 && tu >= 0 && tu < 2) { g_car.punit = pu; g_car.tunit = tu; g_car_unit_chosen = true; }
    if (got >= 5 && m >= 0 && m < 5 && p >= 0 && p < FS_PAINT_COUNT && s >= 0 && s < 4 && u >= 0 && u < 4) { g_car.model = m; g_car.paint = p; g_car.stripe = s; g_car.under = u; }
    fclose(f);
}
// 0.9.50 (owner 1/1: "after picking something in the options there is no telling whether it was picked"): the plugin writes the
// texts of the tyre settings. A settings line says its value ("압력 단위: psi"), and in a list the line that is picked says so
// ("psi (선택됨)"). Text models 64150 + line and 64700 + pick number; the words come from fs_car_names.txt.
const unsigned kCarRowText = 64150u, kCarPickText = 64700u;
char g_car_name[106][2][56]; bool g_car_names = false; int g_car_marked[6] = {-1, -1, -1, -1, -1, -1};
struct FsTextApp {                                            // what ko::text needs: the two ways a text goes to iDrive
    void updateModel(unsigned m, const bmw::BasicString<char>& s) { if (g_fs.host) g_fs.host->updateModel(m, s); }
    void updateModelWide(ko::WideUpdate fn, unsigned m, const wchar_t* w) { if (g_fs.host) fn(g_fs.host, m, w); }
};
void fsCarNamesLoad() {
    g_car_names = true;
    FILE* f = fopen(kFsCarNames, "r");
    if (!f) { fsLog("tyre settings: no texts (%s)", kFsCarNames); return; }
    char line[200]; int rows = 0;
    while (fgets(line, sizeof line, f)) {
        char* e = 0;
        const unsigned long n = strtoul(line, &e, 10);
        if (e == line || n >= 106ul || *e != '\t') continue;
        char* ko_ = e + 1; char* en = strchr(ko_, '\t');
        if (!en) continue;
        *en++ = 0;
        en[strcspn(en, "\r\n")] = 0;
        snprintf(g_car_name[n][0], sizeof g_car_name[n][0], "%s", ko_); snprintf(g_car_name[n][1], sizeof g_car_name[n][1], "%s", en);
        ++rows;
    }
    fclose(f);
    fsLog("tyre settings: %d texts", rows);
}
int fsCarValue(int line) {                                    // the pick number that is the value of a settings line now
    switch (line) { case 0: return 94 + g_car.punit; case 1: return 97 + g_car.tunit; case 2: return g_car.model;
                    case 3: return 10 + g_car.paint; case 4: return 80 + g_car.stripe; default: return 90 + g_car.under; }
}
void fsCarText(int n, bool picked) {
    if (n < 0 || n >= 100 || !g_car_name[n][0][0]) return;
    const int lang = ko::on() ? 0 : 1;
    char text[96]; snprintf(text, sizeof text, picked ? (lang ? "%s (selected)" : "%s (\xEC\x84\xA0\xED\x83\x9D\xEB\x90\xA8)") : "%s", g_car_name[n][lang]);
    FsTextApp app; ko::text(&app, kCarPickText + static_cast<unsigned>(n), text);
}
void fsCarTexts(bool all) {                                   // all: every line of every list (once, and the file may have come late)
    if (!g_fs.host) return;
    if (!g_car_names) fsCarNamesLoad();
    const int lang = ko::on() ? 0 : 1;
    if (all) for (int n = 0; n < 100; ++n) fsCarText(n, false);
    for (int line = 0; line < 6; ++line) {
        const int now = fsCarValue(line);
        if (g_car_marked[line] != now || all) { if (g_car_marked[line] >= 0 && g_car_marked[line] != now) fsCarText(g_car_marked[line], false); fsCarText(now, true); g_car_marked[line] = now; }
        char text[128]; snprintf(text, sizeof text, "%s: %s", g_car_name[100 + line][lang], now >= 0 && now < 100 ? g_car_name[now][lang] : "");
        FsTextApp app; ko::text(&app, kCarRowText + static_cast<unsigned>(line), text);
    }
}
void fsCarPick(int n) {                 // tools/gauge/fs_xml.py's numbers: 0~4 model, 10~ body colour, 80~83 stripes, 90~93 light under the car, 94~98 units
    if (n >= 0 && n < 5) g_car.model = n;
    else if (n >= 10 && n < 10 + FS_PAINT_COUNT) g_car.paint = n - 10;
    else if (n >= 80 && n < 84) g_car.stripe = n - 80;
    else if (n >= 90 && n < 94) g_car.under = n - 90;
    else if (n >= 94 && n < 97) { g_car.punit = n - 94; g_car_unit_chosen = true; }   // bar, psi, kPa
    else if (n >= 97 && n < 99) g_car.tunit = n - 97;        // degC, degF
    FILE* f = fopen(kFsCar, "w");
    if (f) { fprintf(f, "v2 %d %d %d %d %d %d\n", g_car.model, g_car.paint, g_car.stripe, g_car.under, g_car.punit, g_car.tunit); fclose(f); }
    fsCarSend();
    fsCarTexts(false);
}
}
extern "C" {
// A deck being visible is not the picture's business (see above), but it is when the deck starts its reader: one line each
// change, a bounded number (0.9.8 on the car: engine running, no live value on any screen, and nothing in the log to tell why).
void fsl_visible(int tab, int visible) { static unsigned n = 0; if (n < 60u) { ++n; fsLog("deck %d visible %d", tab, visible); } }
int fsl_car(int what, int* value) { if (what < 0 || what > 5 || !g_cd[what].have) return 0; *value = g_cd[what].value; return 1; }
void fsl_send(const void* packet, unsigned size) {
    if (size < 8 || size > 1024) return;
    unsigned char b[1024]; memcpy(b, packet, size);
    const uint32_t magic = FS_MAGIC; memcpy(b, &magic, 4);    // the decks fill type and values; the magic is put in here
    fsRaw(b, size);
}
}
#endif

namespace {

// 덱 순서 = merge_apps.DECKS = miniapps_ids.h kIdMaps (0 Boost 호스트·1 Shift·2 Launch·3 EngineCodes). 엠비언트는 합본 제외.

class MiniApps : public bmw::PluginApp {
    bmw::IDispatcher&        disp_;
    bmw::BasicString<char>   name_;
    bmw::RHMIInterfaceVersion version_;
    const bmw::Bundle&       cfg_;
    const bmw::Bundle&       res_;
    miniapps::SubApp*        deck_[4];
#ifdef MINIAPPS_FS
    // the three screens that exist only in the full-screen picture, and where the controller's cursor stands
    static void pageShown(int tab, bool on) {
        fsFocus(tab, on);
        if (on) fsCarSend();                                 // the picture program may have started just now
        if (on) { fsThemeRead(); fsThemeSend(); }            // the start screen's theme tile and the theme screen
        if (tab == FS_TAB_TYRES) fsTyres(on);
        if (tab == FS_TAB_SERVICE && on) fsService();        // read when the screen opens, and again by its button
    }
    template <int Tab> bool pageFocus(const bmw::Parcel& event) {
        bool focused;
        if (!event.readBool(focused)) return true;
        fsLog("focus %d %s", Tab, focused ? "on" : "off");
        if (focused) cursorCount(Tab) = 0;
        pageShown(Tab, focused);
        const int deck = Tab == FS_TAB_RTOPT ? 0 : Tab;      // the realtime settings show the cells' live values: the realtime reader stays
        for (int k = 0; k < 4; ++k) if (deck_[k]) deck_[k]->fsShown(focused && k == deck);   // one reader at a time: the open screen's
        if (focused && Tab == FS_TAB_RTOPT) { g_opt_cell = -1; rtFill(); fsOptSend(); }
        return true;
    }
    // a page of ours without a picture took (or left) the focus
    bool otherFocus(const bmw::Parcel& event) {
        bool focused;
        if (!event.readBool(focused)) return true;
        { static unsigned n = 0; if (n < 60u) { ++n; fsLog("another page of ours: focus %s (picture %s, screen %d)", focused ? "on" : "off", g_fs.visible ? "up" : "down", g_fs.tab); } }
        if (focused) {
            g_fs.visible = false; g_fs.hidden_at = 0;            // no grace: this is not a change between two pictures
            fsShow(false);
            for (int k = 0; k < 4; ++k) if (deck_[k]) deck_[k]->fsShown(false);
        }
        return true;
    }
    // 1.0.5: the realtime settings drawn by us
    void rtFill() {
        memset(&g_optmsg, 0, sizeof g_optmsg);
        g_optmsg.magic = FS_MAGIC; g_optmsg.type = FS_OPT; g_optmsg.nsig = kFsRtValues;
        g_optmsg.csel = static_cast<uint8_t>(g_opt_cell >= 0 && g_opt_cell < kFsRtCells ? g_opt_cell : 255);
        if (!deck_[0]) return;
        for (int i = 0; i < 7; ++i) deck_[0]->fsSettingText(kFsRtPref[i], g_optmsg.val[i], sizeof g_optmsg.val[i]);
        { char e[20]; deck_[0]->fsSettingText(100, e, sizeof e); g_optmsg.eng = static_cast<uint8_t>(static_cast<unsigned char>(e[0]) == 0xEBu ? 1 : 0); }   // 디젤 begins with EB, 가솔린 with EA
        for (int i = 0; i < kFsRtCells; ++i) g_optmsg.cell[i] = static_cast<uint8_t>(deck_[0]->fsCellSignal(i));
    }
    template <int K> bool rtFocus(const bmw::Parcel&) {
        if (g_fs.tab != FS_TAB_RTOPT) return true;
        if (settling()) { cursorLog("not taken (the screen just opened): realtime settings place", K, FS_TAB_RTOPT); return true; }
        cursorLog("realtime settings place", K, FS_TAB_RTOPT); g_fs.focus = K; if (g_fs.visible) fsShow(fsMayShow()); return true;
    }
    template <int K> bool rtPress(const bmw::Parcel&) {
        fsLog("realtime settings: place %d pressed", K);
        if (deck_[0]) {
            if (K < 7) deck_[0]->fsNextSetting(kFsRtPref[K]);
            else if (K == 7) deck_[0]->fsNextSetting(100);
            else if (K < kFsRtList) g_opt_cell = K - kFsRtLines;
            else if (g_opt_cell >= 0 && K - kFsRtList < kFsRtValues && !deck_[0]->fsSetCell(g_opt_cell, K - kFsRtList)) fsLog("realtime settings: the cell could not be saved");
        }
        rtFill(); fsOptSend();
        if (g_fs.tab == FS_TAB_RTOPT) { g_fs.focus = K; if (g_fs.visible) fsShow(fsMayShow()); }
        return true;
    }
    bool rtSetPress(const bmw::Parcel&) { if (g_fs.visible && g_fs.tab == FS_TAB_BOOST) fsHold("settings button of screen", FS_TAB_BOOST); return true; }
    // 1.0.4: the tyre settings drawn by us. A line takes its next value with each press, a colour is taken as it is.
    template <int K> bool optFocus(const bmw::Parcel&) {
        if (g_fs.tab != FS_TAB_TYOPT) return true;             // the buttons being hidden under the cursor after the screen was left
        if (settling()) { cursorLog("not taken (the screen just opened): settings place", K, FS_TAB_TYOPT); return true; }
        cursorLog("settings place", K, FS_TAB_TYOPT); g_fs.focus = K; if (g_fs.visible) fsShow(fsMayShow()); return true;
    }
    bool setPress(const bmw::Parcel&) { if (g_fs.visible && g_fs.tab == FS_TAB_TYRES) fsHold("tyre settings button of screen", FS_TAB_TYRES); return true; }
    template <int K> bool optPress(const bmw::Parcel&) {
        fsLog("tyre settings: place %d pressed", K);
        if (K == 0) fsCarPick(94 + (g_car.punit + 1) % 3);
        else if (K == 1) fsCarPick(97 + (g_car.tunit + 1) % 2);
        else if (K == 2) fsCarPick((g_car.model + 1) % 5);
        else if (K == 3) fsCarPick(80 + (g_car.stripe + 1) % 4);
        else if (K == 4) fsCarPick(90 + (g_car.under + 1) % 4);
        else if (K - kFsOptLines < FS_PAINT_COUNT) fsCarPick(10 + K - kFsOptLines);
        if (g_fs.tab == FS_TAB_TYOPT && g_fs.focus != K) { g_fs.focus = K; if (g_fs.visible) fsShow(fsMayShow()); }   // a press says where the cursor is, too
        return true;
    }
    template <int N> bool carPick(const bmw::Parcel&) { fsLog("tyre setting picked: %d", N); fsCarPick(N); return true; }
    bool serviceRead(const bmw::Parcel&) { fsService(); return true; }
    // the theme screen: a card picks, the two buttons under them do it (nothing is written to the car by a pick)
    template <int K> bool themePick(const bmw::Parcel&) { fsRestartDisarm(); fsLog("theme: picked %d", K); g_theme.picked = K; g_theme.picked_set = true; if (g_theme.state != 1) g_theme.state = 0; fsThemeSend(); return true; }
    bool themeRestart(const bmw::Parcel&) { fsRestartPress(); return true; }
    bool themeApply(const bmw::Parcel&) { fsRestartDisarm(); fsLog("theme: apply pressed (picked %d, applied %d)", g_theme.picked, g_theme.applied); fsThemeStart(g_theme.picked); return true; }
    bool themeRestore(const bmw::Parcel&) { fsRestartDisarm(); fsLog("theme: back to factory pressed"); g_theme.picked = 0; g_theme.picked_set = true; fsThemeStart(0); return true; }
    // 0.9.8: every cursor move is a line in the log (the unit restarted when leaving the start screen; the log could not tell a turn
    // of the controller from a press). fsLog stops by itself after kFsLogLines lines in one iDrive run.
    // 0.9.15: counted for each screen, and the count starts again each time that screen is opened, so the lines of the
    // screen in question are there however long the run was (log 12/30: the 60 of the run were used up early).
    static unsigned& cursorCount(int tab) { static unsigned n[FS_TABS + 1]; return n[tab >= 0 && tab < FS_TABS ? tab : FS_TABS]; }
    static void cursorLog(const char* what, int k, int tab) { unsigned& n = cursorCount(tab); const unsigned cap = tab == 0 ? 200u : 12u; if (n < cap) { ++n; fsLogLater("cursor: %s %d (screen %d)%s", what, k, tab, n == cap ? " - no more until this screen is opened again" : ""); } }
    static bool settling() { return g_fs.tab != FS_TAB_HOME && g_fs_opened_at && fsNow() - g_fs_opened_at < kFsSettleMs; }
    template <int K> bool homeFocus(const bmw::Parcel&) { cursorLog("start screen tile", K, 255); g_fs.home_sel = K; if (g_fs.visible && g_fs.tab == FS_TAB_HOME) fsShow(fsMayShow()); return true; }
    template <int K> bool tabFocus(const bmw::Parcel&) {
        if (settling()) { cursorLog("not taken (the screen just opened): tab", K >= 10 ? K - 10 : K, g_fs.tab); return true; }
        if (K != 20) fsRestartDisarm();                       // the cursor left the restart button: the first press is forgotten
        cursorLog(K >= 10 ? "inner button" : "tab", K >= 10 ? K - 10 : K, g_fs.tab); g_fs.focus = K; if (g_fs.visible && g_fs.tab != FS_TAB_HOME) fsShow(fsMayShow()); return true; }
    template <int K> bool homePress(const bmw::Parcel&) { if (g_fs.visible && g_fs.tab != FS_TAB_HOME) fsHold("home button of screen", K); else fsLog("home button pressed (screen %d, shown tab %d)", K, static_cast<int>(g_fs.tab)); return true; }
    template <int K> bool tilePress(const bmw::Parcel&) { if (g_fs.visible && g_fs.tab == FS_TAB_HOME) fsHold("start screen tile", K); else fsLog("start screen tile %d pressed (shown tab %d)", K, static_cast<int>(g_fs.tab)); return true; }
    void fsHandlers() {
        typedef bmw::Delegate<bool, const bmw::Parcel&> Action;
        Action a; a.m_obj = this;
        // event 1 = focus. The four decks' pages by their numbers in the merged screen definition (deck_base.h)
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_BOOST> >;   addHandler(100u, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_SHIFT> >;   if (deck_[1] && deck_[1]->id(100u)) addHandler(deck_[1]->id(100u), 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_LAUNCH> >;  if (deck_[2] && deck_[2]->id(100u)) addHandler(deck_[2]->id(100u), 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_CODES> >;   if (deck_[3] && deck_[3]->id(101u)) addHandler(deck_[3]->id(101u), 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_HOME> >;    addHandler(kFsHome, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_TYRES> >;   addHandler(kFsTyres, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_SERVICE> >; addHandler(kFsService, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_THEME> >;   addHandler(kFsTheme, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_TYOPT> >;   addHandler(kFsTyOpt, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::setPress>; addHandler(kFsSetPress, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageFocus<FS_TAB_RTOPT> >;   addHandler(kFsRtOpt, 1u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::rtSetPress>; addHandler(kFsRtSetPress, a);
#define RP(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::rtFocus<k> >; addHandler(kFsRtFocus + k, a); a.m_exec = &Action::execImpl<MiniApps, &MiniApps::rtPress<k> >; addHandler(kFsRtPress + k, a)
#define RP10(b) RP(b); RP(b + 1); RP(b + 2); RP(b + 3); RP(b + 4); RP(b + 5); RP(b + 6); RP(b + 7); RP(b + 8); RP(b + 9)
        RP10(0); RP10(10); RP10(20); RP10(30); RP(40); RP(41); RP(42); RP(43); RP(44); RP(45); RP(46); RP(47); RP(48);   // 8 lines + 9 cells + 32 values
#undef RP10
#undef RP
#define OP(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::optFocus<k> >; addHandler(kFsOptFocus + k, a); a.m_exec = &Action::execImpl<MiniApps, &MiniApps::optPress<k> >; addHandler(kFsOptPress + k, a)
#define OP10(b) OP(b); OP(b + 1); OP(b + 2); OP(b + 3); OP(b + 4); OP(b + 5); OP(b + 6); OP(b + 7); OP(b + 8); OP(b + 9)
        OP10(0); OP10(10); OP10(20); OP10(30); OP10(40); OP10(50); OP(60); OP(61); OP(62); OP(63); OP(64); OP(65); OP(66);   // 5 lines + 62 body colours
#undef OP10
#undef OP
#define CP(n) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::carPick<n> >; addHandler(64200u + n, a)
#define CP10(b) CP(b); CP(b + 1); CP(b + 2); CP(b + 3); CP(b + 4); CP(b + 5); CP(b + 6); CP(b + 7); CP(b + 8); CP(b + 9)
        CP(0); CP(1); CP(2); CP(3); CP(4);                                        // model
        CP10(10); CP10(20); CP10(30); CP10(40); CP10(50); CP10(60); CP(70); CP(71);   // 62 body colours
        CP(80); CP(81); CP(82); CP(83); CP(90); CP(91); CP(92); CP(93); CP(94); CP(95); CP(96); CP(97); CP(98);   // stripes, light under the car, units
#undef CP10
#undef CP
#define HP(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::homePress<k> >; addHandler(64300u + k, a)
        HP(0); HP(1); HP(2); HP(3); HP(4); HP(5); HP(6);
#undef HP
#define TP(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::tilePress<k> >; addHandler(64330u + k, a)
        TP(0); TP(1); TP(2); TP(3); TP(4); TP(5); TP(6);
#undef TP
#define HF(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::homeFocus<k> >; addHandler(kFsHomeFocus + k, a)
        HF(0); HF(1); HF(2); HF(3); HF(4); HF(5); HF(6);
#undef HF
#define TF(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::tabFocus<k> >; addHandler(kFsTabFocus + k, a)
        TF(0); TF(1); TF(2); TF(3); TF(4); TF(5); TF(6); TF(7);
#undef TF
#define IF(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::tabFocus<10 + k> >; addHandler(kFsInnerFocus + k, a)   /* a button inside the screen */
        IF(0); IF(1); IF(2); IF(3); IF(4); IF(5); IF(6); IF(7); IF(8); IF(9); IF(10);
#undef IF
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::serviceRead>; addHandler(64040u, a);
#define TP(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::themePick<k> >; addHandler(kFsThemePick + k, a)
        TP(0); TP(1); TP(2); TP(3); TP(4); TP(5); TP(6); TP(7);
#undef TP
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::themeApply>; addHandler(kFsThemeApply, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::themeRestore>; addHandler(kFsThemeRestore, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::themeRestart>; addHandler(kFsThemeRestart, a);
    }
#endif

public:
    MiniApps(bmw::IDispatcher& d, bmw::BasicString<char> n, unsigned maj, unsigned mn,
             bmw::RHMIInterfaceVersion v, const bmw::Bundle& c, const bmw::Bundle& r)
        : bmw::PluginApp(d, n, maj, mn, v, c, r), disp_(d), name_(n), version_(v), cfg_(c), res_(r) {
        for (int i = 0; i < 4; ++i) deck_[i] = 0;
    }
    virtual ~MiniApps() { for (int i = 0; i < 4; ++i) delete deck_[i]; }

    virtual bool onInit() {
        deck_[0] = make_BoostDeck  (disp_, name_, version_, cfg_, res_);
        deck_[1] = make_ShiftDeck  (disp_, name_, version_, cfg_, res_);
        deck_[2] = make_LaunchDeck (disp_, name_, version_, cfg_, res_);
        deck_[3] = make_EngineCodes(disp_, name_, version_, cfg_, res_);
        for (int i = 0; i < 4; ++i)
            if (deck_[i]) { deck_[i]->attachHost(this, (unsigned)i); deck_[i]->onInit(); }
#ifdef MINIAPPS_FS
        g_fs.host = this;
        cdsgear::start(this);
        post(new CarDataSubscribe(this), 1200u);
        fsCarLoad();
        fsHandlers();
        fsButtonsLoad();
        { typedef bmw::Delegate<bool, const bmw::Parcel&> Action; Action a; a.m_obj = this; a.m_exec = &Action::execImpl<MiniApps, &MiniApps::otherFocus>;
          for (int i = 0; i < g_other_n; ++i) addHandler(g_other[i], 1u, a);
          fsLog("pages without a picture: %d", g_other_n); }
        fsThemeBoot();                                       // tells the theme tool of this start (its automatic restore)
        { bmw::Parcel data; data.writeUInt32(kFsKey); post(bmw::Message(0x40000003u, data), kFsBtnFirstMs); }   // the first hiding, once iDrive has built the screens
#endif
        return true;
    }

    // 덱마다 작업 프로세스(수집기·워커)를 띄우므로, 앱이 끝날 때 넷 모두 정리하게 넘긴다.
    virtual bool onFinalize() {
        for (int i = 0; i < 4; ++i)
            if (deck_[i]) deck_[i]->onFinalize();
#ifdef MINIAPPS_FS
        g_fs.visible = false; g_fs.hidden_at = 0; fsShow(false); g_fs.host = 0;
        if (fsAlive(g_fs.child)) kill(g_fs.child, SIGTERM);
        fsTyres(false); fsGear(false);
        if (fsAlive(g_fs_service)) kill(g_fs_service, SIGTERM);
        if (fsAlive(g_fs_km)) kill(g_fs_km, SIGTERM);
        // the theme tool is never stopped half-way: it ends by itself
#endif
        return true;   // 단독 덱들과 같게(기본 onFinalize 는 부르지 않음)
    }

    // 각 덱의 poll 메시지는 덱마다 고유 키 — 키 맞는 덱이 처리. 아무 덱 것도 아니면 프레임워크 기본 처리로(단독 앱 때와 같음).
    virtual bool invokeDataUpdate(unsigned key, const bmw::Parcel& data) {
#ifdef MINIAPPS_FS
        if (key == kFsKey) { fsTick(); return true; }
        if (key == kThemeBootKey) { fsThemeBootTick(); return true; }
#endif
        for (int i = 0; i < 4; ++i)
            if (deck_[i] && deck_[i]->invokeDataUpdate(key, data)) return true;
        return bmw::PluginApp::invokeDataUpdate(key, data);
    }
};

} // namespace

PluginAppInfo pluginAppInfo = {1, "MINIApps", "owner-development", 1, create_app<MiniApps>, destroy_app};

#endif // MINIAPPS
