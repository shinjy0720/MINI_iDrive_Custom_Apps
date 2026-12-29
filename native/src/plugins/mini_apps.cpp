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
const char kFsCar[] = DECK_DIR("MINIApps") "fs_car.cfg";
const char kFsVehicle[] = DECK_DIR("MINIApps") "mini-most-vehicle-qnx";   // tyres (MOST 05/00, read only)
const char kFsCarInfo[] = DECK_DIR("MINIApps") "mini-car-info-qnx";       // service intervals, D/S/M (UDS 22, read only)
struct FsLink {
    bmw::PluginApp* host; int fd; struct sockaddr_in to; int tab; bool visible, ticking; pid_t child; unsigned seq; uint64_t hidden_at;
    int home_sel, focus;                                     // the cursor: the start screen's tile / the side tab (6 = home, 255 = not known)
} g_fs = {0, -1, {0}, 0, false, false, -1, 0, 0, 0, 255};
// the screens and actions tools/gauge/fs_xml.py adds to the screen definition (the same numbers there)
const unsigned kFsHome = 64000u, kFsTyres = 64001u, kFsService = 64002u, kFsHomeFocus = 64020u, kFsTabFocus = 64030u, kFsInnerFocus = 64070u;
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
    fsRaw(&s, sizeof s);
}
void fsProgram() {                                           // one copy; it ends by itself 15 s after the last packet
    if (g_fs.child > 0) {
        const pid_t ended = waitpid(g_fs.child, 0, WNOHANG);
        if (ended == g_fs.child || (ended < 0 && errno == ECHILD && kill(g_fs.child, 0) != 0 && errno == ESRCH)) g_fs.child = -1;
    }
    if (g_fs.child > 0) return;
    const char* const args[] = {kFsProgram, kFsPack, kFsCar, 0};
    g_fs.child = launch(args, -1);
}
void fsPostTick() {
    if (!g_fs.host) return;
    bmw::Parcel data;
    data.writeUInt32(kFsKey);
    g_fs.host->post(bmw::Message(0x40000003u, data), kFsTickMs);
    g_fs.ticking = true;
}
// the readers behind the tyre and service screens: one copy each, started when its screen opens
pid_t g_fs_tyres = -1, g_fs_service = -1;
bool fsAlive(pid_t& child) {
    if (child <= 0) return false;
    const pid_t ended = waitpid(child, 0, WNOHANG);
    if (ended == child || (ended < 0 && errno == ECHILD && kill(child, 0) != 0 && errno == ESRCH)) child = -1;
    return child > 0;
}
void fsTyres(bool on) {
    if (on) { if (!fsAlive(g_fs_tyres)) { const char* const args[] = {kFsVehicle, 0}; g_fs_tyres = launch(args, -1); } }
    else if (fsAlive(g_fs_tyres)) kill(g_fs_tyres, SIGTERM);
}
void fsService() {                                           // one read; it ends by itself and sends the list to the picture
    if (fsAlive(g_fs_service)) return;
    const char* const args[] = {kFsCarInfo, "--service", 0};
    g_fs_service = launch(args, -1);
}
// reverse gear (iDrive's own gear value: 2 = R): the camera picture must never be covered, whatever page is open
bool fsMayShow() { return cdsgear::g_gear != 2u; }
void fsTick() {
    g_fs.ticking = false;
    if (g_fs.visible) { fsProgram(); fsShow(fsMayShow()); fsPostTick(); return; }
    if (g_fs.hidden_at && fsNow() - g_fs.hidden_at < kFsGraceMs) { fsShow(fsMayShow()); fsPostTick(); return; }
    fsShow(false); fsShow(false);                            // really gone: say so (the program also notices the silence)
}
}  // namespace
extern "C" {
void fsl_visible(int tab, int visible) {   // a screen opens with the cursor on its own tab
    if (visible) { g_fs.tab = tab; g_fs.focus = tab; g_fs.visible = true; g_fs.hidden_at = 0; fsProgram(); fsShow(fsMayShow()); if (!g_fs.ticking) fsPostTick(); }
    else if (g_fs.tab == tab) { g_fs.visible = false; g_fs.hidden_at = fsNow(); }
}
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
    template <int Tab> bool pageVisible(const bmw::Parcel& event) {
        bool show;
        if (!event.readBool(show)) return true;
        fsl_visible(Tab, show ? 1 : 0);
        if (Tab == FS_TAB_TYRES) fsTyres(show);
        if (Tab == FS_TAB_SERVICE && show) fsService();      // read when the screen opens, and again by its button
        return true;
    }
    bool serviceRead(const bmw::Parcel&) { fsService(); return true; }
    template <int K> bool homeFocus(const bmw::Parcel&) { g_fs.home_sel = K; if (g_fs.visible && g_fs.tab == FS_TAB_HOME) fsShow(fsMayShow()); return true; }
    template <int K> bool tabFocus(const bmw::Parcel&) { g_fs.focus = K; if (g_fs.visible && g_fs.tab != FS_TAB_HOME) fsShow(fsMayShow()); return true; }
    void fsHandlers() {
        typedef bmw::Delegate<bool, const bmw::Parcel&> Action;
        Action a; a.m_obj = this;
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageVisible<FS_TAB_HOME> >;    addHandler(kFsHome, 11u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageVisible<FS_TAB_TYRES> >;   addHandler(kFsTyres, 11u, a);
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::pageVisible<FS_TAB_SERVICE> >; addHandler(kFsService, 11u, a);
#define HF(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::homeFocus<k> >; addHandler(kFsHomeFocus + k, a)
        HF(0); HF(1); HF(2); HF(3); HF(4); HF(5);
#undef HF
#define TF(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::tabFocus<k> >; addHandler(kFsTabFocus + k, a)
        TF(0); TF(1); TF(2); TF(3); TF(4); TF(5); TF(6);
#undef TF
#define IF(k) a.m_exec = &Action::execImpl<MiniApps, &MiniApps::tabFocus<10 + k> >; addHandler(kFsInnerFocus + k, a)   /* a button inside the screen */
        IF(0); IF(1); IF(2); IF(3); IF(4);
#undef IF
        a.m_exec = &Action::execImpl<MiniApps, &MiniApps::serviceRead>; addHandler(64040u, a);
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
        fsHandlers();
#endif
        return true;
    }

    // 덱마다 작업 프로세스(수집기·워커)를 띄우므로, 앱이 끝날 때 넷 모두 정리하게 넘긴다.
    virtual bool onFinalize() {
        for (int i = 0; i < 4; ++i)
            if (deck_[i]) deck_[i]->onFinalize();
#ifdef MINIAPPS_FS
        g_fs.visible = false; g_fs.hidden_at = 0; fsShow(false); g_fs.host = 0;
        if (g_fs.child > 0) kill(g_fs.child, SIGTERM);
        fsTyres(false);
        if (fsAlive(g_fs_service)) kill(g_fs_service, SIGTERM);
#endif
        return true;   // 단독 덱들과 같게(기본 onFinalize 는 부르지 않음)
    }

    // 각 덱의 poll 메시지는 덱마다 고유 키 — 키 맞는 덱이 처리. 아무 덱 것도 아니면 프레임워크 기본 처리로(단독 앱 때와 같음).
    virtual bool invokeDataUpdate(unsigned key, const bmw::Parcel& data) {
#ifdef MINIAPPS_FS
        if (key == kFsKey) { fsTick(); return true; }
#endif
        for (int i = 0; i < 4; ++i)
            if (deck_[i] && deck_[i]->invokeDataUpdate(key, data)) return true;
        return bmw::PluginApp::invokeDataUpdate(key, data);
    }
};

} // namespace

PluginAppInfo pluginAppInfo = {1, "MINIApps", "owner-development", 1, create_app<MiniApps>, destroy_app};

#endif // MINIAPPS
