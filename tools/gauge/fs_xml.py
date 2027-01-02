# MINI APPS 풀스크린 시험판의 화면 정의(XML) — 병합된 MINIApps.xml 에 시작 화면·타이어·정비·테마 화면과 탭 8칸을 더한다(2026-12-30, 테마 12-31).
#
# 화면에 보이는 것은 전부 mini-apps-screen-qnx 가 그리고, iDrive 쪽 화면은 그 밑에 깔려 '조작'만 받는다:
#   - 화면(hmiState) 이동: 버튼 action → hmiAction target (지금 MINI APPS 탭이 쓰는, 실차에서 되는 방식)
#   - 커서가 어느 버튼에 있는지: 버튼 selectAction → raAction (원작 ID6 Apps 의 풀스크린 앱들이 쓰는 방식, MIT)
#     → 플러그인이 받아 창 프로그램에 넘기고, 창이 그 칸을 강조해 그린다.
#   - 버튼 자리는 우리 그림의 칸 자리와 같게(터치가 밑의 iDrive 화면으로 가는 경우 같은 칸이 눌리도록).
# 번호는 64000~64499 를 쓴다(병합 XML 에 없어야 함 — 있으면 멈춤). native/src/plugins/fs_link.h 의 번호와 같아야 한다.
import xml.etree.ElementTree as ET

HOME, TYRES, SERVICE, THEME = 64000, 64001, 64002, 64003
NT = 7                # 화면(탭) 수: 실시간·변속·런치·고장 코드·타이어·정비·테마
GO = 64010            # +0..6: 실시간·변속·런치·고장 코드·타이어·정비·테마 화면으로, +7: 시작 화면으로 — 정의만 남아 있음(홈 버튼은 0.9.36 부터 HOME_COMBO, 타일은 0.9.48 부터 TILE_COMBO)
HOME_FOCUS = 64020    # +0..6: 시작 화면의 칸에 커서(6 = 오른쪽의 큰 테마 칸)
TAB_FOCUS = 64030     # +0..6: 왼쪽 탭에 커서, +7: '홈'에 커서
SVC_READ = 64040      # 정비 '다시 읽기'
# 타이어 화면의 옵션 목록(차 그림 고르기): 옵션 줄 4개 → 고르는 화면 4개. 고르기 동작 = CAR_PICK + 번호
CAR_OPT_BTN, CAR_OPT_GO, CAR_STATE, CAR_PICK, CAR_BTN = 64100, 64120, 64130, 64200, 64300   # six lines each; picks 0..98
CAR_SET, CAR_SET_GO, CAR_SET_BTN = 64140, 64141, 64142          # the one settings page the four lines live on
# 0.9.50 (사용자 1/1: "옵션에서 뭘 선택하면 선택이 된 건지 안 된 건지 구분이 안 감"): 설정 줄과 고르는 줄의 글자를 플러그인이 써 넣는다
# (글자 모델). 설정 줄 = "압력 단위: psi", 고르는 목록에서 지금 것 = "psi (선택됨)". 글자 모델 번호: 줄 +0..5 / 고르기 +0..98.
CAR_ROW_TEXT, CAR_PICK_TEXT = 64150, 64700
CAR_TITLES_EN = ["Pressure unit", "Temperature unit", "Model", "Body colour", "Bonnet stripes", "Light under the car"]
CAR_MODELS_EN = ["3-door (F56)", "5-door (F55)", "Convertible (F57)", "Clubman (F54)", "Countryman (F60)"]
CAR_STRIPES_EN = ["None", "White", "Black", "Red"]
CAR_UNDERS_EN = ["Bluish white", "Red", "Body colour", "Off"]
CAR_MODELS = ["3도어 (F56)", "5도어 (F55)", "컨버터블 (F57)", "클럽맨 (F54)", "컨트리맨 (F60)"]          # 번호 0~4
CAR_STRIPES = ["없음", "흰색", "검정", "빨강"]                                                  # 번호 80~83
CAR_UNDERS = ["푸른빛 흰색", "빨강", "차체색", "끔"]                                             # 번호 90~93  (차체 색은 10 + 색 순서)
INNER_FOCUS = 64070   # +0..10: 화면 안쪽 버튼(변속 알림 5칸 / 런치 3칸 / 고장 코드 3칸 / 정비 1칸 / 테마 11칸)에 커서
HOME_BTN, SVC_BTN = 64060, 64057   # 시작 화면의 칸 +0..6 / 정비 '다시 읽기'
# 테마 화면(12/31): 카드 8장(순정·GP·테일러드·봄·여름·가을·겨울·코랄)을 누르면 고름(THEME_PICK + 번호), 그 아래 '이 테마 적용'·'순정으로 되돌리기'.
# 전부 raAction 이라 화면이 바뀌지 않는다. 실제로 그림을 바꾸는 것은 플러그인이 부르는 mini-theme-qnx.
# 12/31 여덟 번째 테마(코랄): 고르기 +7 이 '다시 시작'의 64087 과 겹쳐서 테마 화면 번호를 64470~ 으로 옮겼다(탭 버튼은 64467 까지).
THEME_PICK, THEME_APPLY, THEME_RESTORE, THEME_BTN = 64470, 64480, 64481, 64484   # 고르기 +0..7 / 적용 / 되돌리기 / 버튼 번호 +0..10
THEME_RESTART = 64482  # 12/31: 'iDrive 다시 시작'(플러그인이 HMI 앱 리셋을 보냄 — 정차 · P/N, 두 번 눌러야)
THEME_CARDS = 8
# 탭·홈 버튼의 부품 번호 = BTN + 화면 * 10 + 칸(화면 0~6, 칸 0~7 → 64400~64467). 부품 번호는 앱 전체에서 하나씩이어야 한다:
# 0.9.0~0.9.7 은 여섯 화면이 64050~64056 을 같이 썼고, 실차에서 시작 화면(안 겹침)은 뜨고 다른 화면으로 넘어가는 순간
# iDrive 가 멈춰 헤드유닛이 재부팅됐다(12/30). 원작의 화면 정의 17개와 우리 0.8.18 에는 겹치는 번호가 하나도 없다.
BTN = 64400
TILE_PRESS, TILE_COMBO, TILE_GO2 = 64330, 64340, 64350   # 시작 화면의 타일마다(+0..6): 누름 알림 / 묶음 동작 / 그 화면으로 (0.9.48)
HOME_PRESS, HOME_COMBO, HOME_GO2 = 64300, 64310, 64320   # 화면마다(+0..6): 홈 버튼 누름 알림 / 묶음 동작 / 시작 화면으로
TAB_IMAGES = set(range(60020, 60024)) | set(range(60030, 60034))
TAB_RECT = lambda i: (14, 12 + i * 56, 112, 48)      # 탭이 일곱이라 간격을 64 → 56 으로(12/31)
HOME_RECT = (14, 12, 112, 48)      # 12/31: 왼쪽 탭을 없애고 홈 버튼 하나만, 맨 위에
# 시작 화면(12/31, 사용자: "테마를 우측에 크게 넣어줘 2칸짜리로"): 여섯 칸은 3 x 2 로 좁게, 오른쪽에 두 줄 높이의 테마 칸
TILE_RECT = lambda i: (952, 88, 288, 348) if i == 6 else (40 + (i % 3) * 304, 88 + (i // 3) * 184, 292, 164)
# 테마 화면의 버튼 자리: 카드 8장, 적용, 되돌리기, 다시 시작. native/src/fullscreen/fs_scenes.c 의 kInner 와 같아야 한다.
THEME_RECTS = [(150 + i * 140, 86, 130, 196) for i in range(THEME_CARDS)] + [(150, 414, 200, 44), (362, 414, 200, 44), (574, 414, 200, 44)]
# 화면 안쪽 버튼이 우리 그림에서 놓이는 자리(덱 순서: 실시간·변속·런치·고장 코드). native/src/fullscreen/fs_scenes.c 의 kInner 와 같아야 한다.
INNER_RECTS = [
    [],
    [(930 + i * 66, 366, 60, 34) for i in range(5)],                       # 변속 알림 5,000 ~ 7,000
    [(150, 40, 150, 44), (310, 40, 150, 44), (1116, 40, 150, 44)],        # 0–100 · 100–200 · 기록 초기화
    [(398, 378, 210, 52), (618, 378, 150, 52), (1086, 378, 180, 52)],     # 엔진 코드 읽기 · 다음 쪽 · 코드 지우기
]
SVC_RECT = (462, 396, 180, 40)
# 1.0.4 (사용자 1/2: "미니도 타이어 설정 저런 식으로"): 우리가 그리는 타이어 설정 화면. 타이어 화면의 '타이어 설정' 버튼(SET_BTN)으로 들어가고
# 뒤로 버튼으로 나온다. 화면의 자리마다 버튼 하나: 0~4 줄(압력 단위·온도 단위·차종·보닛 줄무늬·언더라이트), 5~ 차체 색 62개.
# 자리는 native/src/fullscreen/fs_scenes.c 의 scene_tyopt(OPT_*)와 같아야 한다. OPTION 의 옛 목록도 그대로 둔다.
TYOPT, OPT_GO, SET_PRESS, SET_COMBO, SET_BTN = 64005, 64006, 64007, 64008, 64058
OPT_FOCUS, OPT_PRESS, OPT_BTN = 65000, 65200, 65400          # + 자리
SET_RECT = (1072, 440, 184, 32)
OPT_LINES, OPT_PAINTS = 5, 62
# 1.0.5 (사용자 1/2: "실시간 게이지도 옮겨"): 같은 식의 실시간 게이지 설정 화면. 자리 0~7 줄, 8~16 칸 아홉(실시간 화면과 같은 배치, 8 = 가운데 큰 칸),
# 17~ 값 32개(두 줄 세로로). 자리는 fs_scenes.c 의 scene_rtopt(RT_*)와 같아야 한다.
RTOPT, RT_GO, RT_SET_PRESS, RT_SET_COMBO, RT_SET_BTN = 64004, 64009, 64051, 64052, 64059
RT_FOCUS, RT_PRESS, RT_BTN = 65100, 65300, 65470              # + 자리 (번호는 65535 까지: 65470 + 48 = 65518)
RT_LINES, RT_CELLS, RT_VALUES = 8, 9, 32
def _rt_cell(i):
    if i == 8: return (536, 96, 100, 180)
    return ((344, 440, 640, 736)[(i % 2) + (0 if i < 4 else 2)], 96 + ((i // 2) % 2) * 92, 92, 88)
RT_RECTS = [(40, 74 + i * 46, 280, 40) for i in range(RT_LINES)] + [_rt_cell(i) for i in range(RT_CELLS)] + [(852 + (k // 16) * 196, 78 + (k % 16) * 22, 190, 20) for k in range(RT_VALUES)]
OPT_RECTS = [(40, 74 + i * 68, 300, 58) for i in range(OPT_LINES)] + [(372 + (k % 11) * 50, 96 + (k // 11) * 50, 42, 42) for k in range(OPT_PAINTS)]
NAMES = ["실시간 게이지", "변속 게이지", "런치/가속 타이머", "엔진 고장 코드", "타이어", "정비", "테마"]


def _button(parent, bid, rect, image_model, action=None, select=None, first=False):
    at = {"id": str(bid), "imageModel": str(image_model)}
    if action is not None:
        at["action"] = str(action)
    if select is not None:
        at["selectAction"] = str(select)
    b = ET.Element("button", at)
    parent.insert(0, b) if first else parent.append(b)
    # 0.9.10 은 자리·크기를 뺐었다: 실차에서 방향은 그대로였고 화면 안에서 다이얼이 안 먹음 → 0.9.11 에서 되돌림.
    pr = ET.SubElement(b, "properties")
    x, y, w, h = rect
    for pid, val in (("20", x), ("21", y), ("9", w), ("10", h), ("2", "true"), ("3", "true")):
        ET.SubElement(pr, "property", id=pid, value=str(val))
    return b


def add_fullscreen(root):
    app = root.find("pluginApp")
    actions, models, states = app.find("actions"), app.find("models"), app.find("hmiStates")
    used = set()
    for el in app.iter():
        if el.tag == "property":
            continue
        for k in ("id", "action", "selectAction", "target", "model", "textModel", "imageModel", "previewModel", "parentId"):
            v = el.get(k)
            if v and v.isdigit():
                used.add(int(v))
    clash = sorted(i for i in used if 64000 <= i <= 64499 or 65000 <= i <= 65599)
    if clash:
        raise SystemExit("fs_xml: 64000~64499 번호가 이미 쓰임: %s" % clash[:8])

    tab_models = {m.get("id"): int(m.get("imageId")) for m in models if m.tag == "imageIdModel" and int(m.get("imageId")) in TAB_IMAGES}
    off_model = next(k for k, v in sorted(tab_models.items()) if v == 60020)        # 밑에 깔리는 버튼의 그림(보이지 않음)
    other_model = next(m.get("id") for m in models if m.tag == "imageIdModel" and m.get("id") not in tab_models)
    # 지금 네 화면: 탭 그림을 쓰는 버튼이 있는 화면. 그 화면의 '동작 없는 탭' = 자기 탭, 순서는 탭의 y 자리
    decks = []
    for st in states:
        tabs = [b for b in st.iter("button") if b.get("imageModel") in tab_models]
        if not tabs:
            continue
        cur = next(b for b in tabs if b.get("action") is None)
        y = int(next(p.get("value") for p in cur.find("properties") if p.get("id") == "21"))
        decks.append((y, st))
    decks = [st for _, st in sorted(decks, key=lambda t: t[0])]
    if len(decks) != 4:
        raise SystemExit("fs_xml: 탭 있는 화면이 %d개(4개여야 함)" % len(decks))
    targets = [int(st.get("id")) for st in decks] + [TYRES, SERVICE, THEME]

    for k, t in enumerate(targets + [HOME]):
        ET.SubElement(actions, "hmiAction", id=str(GO + k), target=str(t))
    for k in range(NT):
        ET.SubElement(actions, "raAction", id=str(HOME_FOCUS + k))
    for k in range(NT + 1):
        ET.SubElement(actions, "raAction", id=str(TAB_FOCUS + k))
    ET.SubElement(actions, "raAction", id=str(SVC_READ))
    for k in range(11):
        ET.SubElement(actions, "raAction", id=str(INNER_FOCUS + k))
    for k in list(range(THEME_CARDS)) + [THEME_APPLY - THEME_PICK, THEME_RESTORE - THEME_PICK, THEME_RESTART - THEME_PICK]:
        ET.SubElement(actions, "raAction", id=str(THEME_PICK + k))

    # 돌리는 순서(0.9.11). 실차 12/30: 이 iDrive 는 **시계 방향 = 화면 정의에서 앞에 적힌 버튼**, 끝에서 넘어가지 않고, 화면에 들어오면
    # 커서는 보이는 버튼 중 맨 앞 것. 그래서 버튼을 '눈에 보이는 순서의 거꾸로' 적는다(시계 방향 = 눈으로 다음 칸).
    # 들어올 때 커서를 원하는 칸에 두는 것은 플러그인 몫: 화면을 떠날 때 그 칸만 남기고 숨겼다가(속성 3) 들어온 0.6초 뒤 다시 보임
    # (0.8 의 실시간 화면이 터치 전용 버튼에 쓰던, 실차에서 된 방식). order[화면] = 눈에 보이는 순서의 버튼 번호 → fs_buttons.txt.
    order = {}

    def strip(st, d):
        comps = st.find("components")
        for b in [b for b in comps if b.tag == "button" and b.get("imageModel") in tab_models]:
            comps.remove(b)
        # 12/31 (사용자: "좌측 탭을 다 없애고 … 홈 버튼만"): 화면마다 커서 버튼은 홈 하나 + 그 화면의 안쪽 버튼.
        # 실차에서 실시간 화면만 다이얼이 탭으로 안 갔다(원인 미확정). 버튼이 하나면 커서가 갈 곳을 잃을 일이 없다.
        # 눈에 보이는 순서: 홈 → 안쪽 버튼. 화면끼리는 첫 화면을 거쳐 오간다.
        # 12/31 23:55 (실차 0.9.35: 실시간 화면에서만 홈 버튼이 반응 없음, 다른 덱은 됨 — 원인 모름): 홈 버튼의 동작을
        # '플러그인에 알림 + 시작 화면으로'의 묶음 동작으로(원본 앱의 설정 버튼이 쓰는, 실차에서 되는 짜임). 누름이 플러그인에
        # 오는지 기록으로 알 수 있다. 번호 64300+화면(알림) / 64310+화면(묶음) / 64320+화면(이동).
        combo = ET.SubElement(actions, "combinedAction", id=str(HOME_COMBO + d))
        ca = ET.SubElement(combo, "actions")
        ET.SubElement(ca, "raAction", id=str(HOME_PRESS + d))
        ET.SubElement(ca, "hmiAction", id=str(HOME_GO2 + d), target=str(HOME))
        made = [_button(comps, BTN + d * 10 + NT, HOME_RECT, off_model, action=HOME_COMBO + d, select=TAB_FOCUS + NT)]
        # 화면 안쪽 버튼: 자리를 우리 그림의 자리로 옮기고 커서 알림을 달아, 탭·홈 뒤로 보낸다(돌리는 순서: 지금 탭 → 탭들 → 홈 → 안쪽 버튼)
        if d < len(INNER_RECTS):
            inner = [b for b in comps if b.tag == "button" and b.get("selectAction") is None]
            if len(inner) != len(INNER_RECTS[d]):
                raise SystemExit("fs_xml: 화면 %s 의 안쪽 버튼이 %d개(기대 %d개) — 화면 정의가 바뀌었으면 INNER_RECTS 를 맞출 것" % (st.get("id"), len(inner), len(INNER_RECTS[d])))
            for k, (b, rect) in enumerate(zip(inner, INNER_RECTS[d])):
                b.set("selectAction", str(INNER_FOCUS + k))
                for pr in b.find("properties"):
                    v = dict(zip(("20", "21", "9", "10"), rect)).get(pr.get("id"))
                    if v is not None:
                        pr.set("value", str(v))
                made.append(b)
        finish(st, d, made)

    def finish(st, d, made):        # 버튼들을 거꾸로 순서로 화면 끝에 다시 적고, 눈에 보이는 순서를 기록
        comps = st.find("components")
        for b in made:
            if b in list(comps):
                comps.remove(b)
        # 1/1 00:01 (실차 0.9.35: 실시간 화면에서만 홈 버튼을 눌러도 반응이 없음. 사용자: "누름이 기록되지 않는다고 보고 고쳐 봐"):
        # 실시간 화면만 부품이 80개(그림)이고 버튼이 그 뒤 81번째였다. 다른 화면은 22개 이하. 버튼을 화면 정의의 **맨 앞**에
        # 적는다(버튼끼리의 순서 = 돌리는 순서는 그대로). 그림들은 우리 그림 아래라 그리는 순서는 상관없다.
        for i, b in enumerate(reversed(made)):
            comps.insert(i, b)
        order[d] = [int(b.get("id")) for b in made]

    for d, st in enumerate(decks):
        strip(st, d)
    # 1.0.5: 실시간 화면의 홈 뒤에 '게이지 설정'(타이어 화면의 것과 같은 짜임)
    if any(b.tag == "button" and b.get("selectAction") is None for b in decks[0].find("components")):
        raise SystemExit("fs_xml: 실시간 화면에 커서 알림 없는 버튼이 있음 — '게이지 설정' 버튼의 순서를 다시 볼 것")
    combo = ET.SubElement(actions, "combinedAction", id=str(RT_SET_COMBO))
    ca = ET.SubElement(combo, "actions")
    ET.SubElement(ca, "raAction", id=str(RT_SET_PRESS))
    ET.SubElement(ca, "hmiAction", id=str(RT_GO), target=str(RTOPT))
    rsb = _button(decks[0].find("components"), RT_SET_BTN, SET_RECT, other_model, action=RT_SET_COMBO, select=INNER_FOCUS)
    finish(decks[0], 0, sorted((b for b in decks[0].find("components") if b.tag == "button" and b is not rsb), key=lambda b: int(b.get("id"))) + [rsb])
    root_deck = str(targets[0])
    for d, sid in ((4, TYRES), (5, SERVICE), (6, THEME)):
        st = ET.SubElement(states, "hmiState", id=str(sid), text=NAMES[d], parentId=root_deck)
        ET.SubElement(st, "components")
        strip(st, d)
        if sid == SERVICE:
            sb = _button(st.find("components"), SVC_BTN, SVC_RECT, other_model, action=SVC_READ, select=INNER_FOCUS)   # not a tab: another (unseen) picture
            made = [b for b in st.find("components") if b.tag == "button" and b is not sb]
            finish(st, d, sorted(made, key=lambda b: int(b.get("id"))) + [sb])
        if sid == TYRES:      # 1.0.4: 홈 뒤에 '타이어 설정'. 누르면 플러그인에 알리고(그림을 새 화면까지 그대로 둠) 설정 화면으로
            combo = ET.SubElement(actions, "combinedAction", id=str(SET_COMBO))
            ca = ET.SubElement(combo, "actions")
            ET.SubElement(ca, "raAction", id=str(SET_PRESS))
            ET.SubElement(ca, "hmiAction", id=str(OPT_GO), target=str(TYOPT))
            sb = _button(st.find("components"), SET_BTN, SET_RECT, other_model, action=SET_COMBO, select=INNER_FOCUS)
            made = [b for b in st.find("components") if b.tag == "button" and b is not sb]
            finish(st, d, sorted(made, key=lambda b: int(b.get("id"))) + [sb])
        if sid == THEME:      # 탭·홈 뒤에 카드 8장, 적용, 되돌리기, 다시 시작(탭 그림이 아닌 다른 그림: 탭 수 검사에 안 걸림)
            tabs = sorted((b for b in st.find("components") if b.tag == "button"), key=lambda b: int(b.get("id")))
            acts = [THEME_PICK + k for k in range(THEME_CARDS)] + [THEME_APPLY, THEME_RESTORE, THEME_RESTART]
            tb = [_button(st.find("components"), THEME_BTN + k, THEME_RECTS[k], other_model, action=acts[k], select=INNER_FOCUS + k) for k in range(len(acts))]
            finish(st, d, tabs + tb)
    # 타이어 화면의 옵션 목록 — 지금 앱의 옵션 줄과 같은 모양(글자 버튼 → 고르는 화면의 글자 버튼, 고르면 raAction)
    import json, os
    paints = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fullscreen", "all_paints.json"), encoding="utf-8"))
    groups = [("압력 단위", [(94, "bar"), (95, "psi"), (96, "kPa")]), ("온도 단위", [(97, "°C"), (98, "°F")]),   # 12/30 (사용자: bar 로 안 볼 수도 있다)
              ("차종", [(k, t) for k, t in enumerate(CAR_MODELS)]),
              ("차체 색", [(10 + k, p["ko"] + (" (%s)" % p["code"] if p.get("code") else "")) for k, p in enumerate(paints)]),
              ("보닛 줄무늬", [(80 + k, t) for k, t in enumerate(CAR_STRIPES)]),
              ("언더라이트", [(90 + k, t) for k, t in enumerate(CAR_UNDERS)])]
    tyres = next(st for st in states if st.get("id") == str(TYRES))
    # 12/30 (사용자: 하나 고르면 타이어 화면으로 나가 버림 → 다 고르고 iDrive 뒤로 버튼으로 나가게): 옵션 줄은 '타이어 설정' 하나,
    # 그 안에 여섯 줄(단위 둘 + 차 그림 넷, 지금 앱의 '설정' 화면과 같은 짜임). 고르는 화면의 부모가 이 설정 화면이라 뒤로를 누르면 여기로 돌아온다.
    # 값을 고르는 것은 raAction 뿐이라 화면이 바뀌지 않는다(목록에 그대로 있음).
    names = []
    def english(n, text):
        if n < 5: return CAR_MODELS_EN[n]
        if 10 <= n < 80: return (paints[n - 10].get("code") or "Colour %d" % (n - 9))
        if 80 <= n < 84: return CAR_STRIPES_EN[n - 80]
        if 90 <= n < 94: return CAR_UNDERS_EN[n - 90]
        return text.replace("°", "deg ")
    oc = ET.Element("optionComponents"); tyres.insert(0, oc)
    ET.SubElement(actions, "hmiAction", id=str(CAR_SET_GO), target=str(CAR_SET))
    ET.SubElement(oc, "button", id=str(CAR_SET_BTN), action=str(CAR_SET_GO), text="타이어 설정")
    cs = ET.SubElement(ET.SubElement(states, "hmiState", id=str(CAR_SET), parentId=str(TYRES), text="타이어 설정"), "components")
    for gi, (title, rows) in enumerate(groups):
        ET.SubElement(actions, "hmiAction", id=str(CAR_OPT_GO + gi), target=str(CAR_STATE + gi))
        ET.SubElement(models, "raDataModel", id=str(CAR_ROW_TEXT + gi), modelType="Richtext")
        ET.SubElement(cs, "button", id=str(CAR_OPT_BTN + gi), action=str(CAR_OPT_GO + gi), text="", model=str(CAR_ROW_TEXT + gi))
        names.append("%d\t%s\t%s" % (100 + gi, title, CAR_TITLES_EN[gi]))
        stg = ET.SubElement(states, "hmiState", id=str(CAR_STATE + gi), parentId=str(CAR_SET), text=title)
        cg = ET.SubElement(stg, "components")
        for n, text in rows:
            ET.SubElement(actions, "raAction", id=str(CAR_PICK + n))
            ET.SubElement(models, "raDataModel", id=str(CAR_PICK_TEXT + n), modelType="Richtext")
            ET.SubElement(cg, "button", id=str(CAR_BTN + n), action=str(CAR_PICK + n), text="", model=str(CAR_PICK_TEXT + n))
            names.append("%d\t%s\t%s" % (n, text, english(n, text)))
    add_fullscreen.car_names = "\n".join(names) + "\n"     # 플러그인이 읽는 글자 표(fs_car_names.txt): 번호, 한글, 영어
    # 1.0.4: 우리가 그리는 타이어 설정 화면(부모 = 타이어 화면: 뒤로 버튼이 그리로 돌아간다). 버튼은 눈에 보이는 순서의 거꾸로 적는다.
    if len(paints) != OPT_PAINTS:
        raise SystemExit("fs_xml: 차체 색이 %d개(기대 %d개) — OPT_PAINTS, 플러그인의 OP 줄, fs_scenes.c 를 맞출 것" % (len(paints), OPT_PAINTS))
    opt = ET.SubElement(states, "hmiState", id=str(TYOPT), parentId=str(TYRES), text="타이어 설정")
    oc2 = ET.SubElement(opt, "components")
    ob = []
    for k, rect in enumerate(OPT_RECTS):
        ET.SubElement(actions, "raAction", id=str(OPT_FOCUS + k)); ET.SubElement(actions, "raAction", id=str(OPT_PRESS + k))
        ob.append(_button(oc2, OPT_BTN + k, rect, other_model, action=OPT_PRESS + k, select=OPT_FOCUS + k))
    finish(opt, NT + 1, ob)
    rto = ET.SubElement(states, "hmiState", id=str(RTOPT), parentId=str(targets[0]), text="게이지 설정")
    rc = ET.SubElement(rto, "components")
    rb = []
    for k, rect in enumerate(RT_RECTS):
        ET.SubElement(actions, "raAction", id=str(RT_FOCUS + k)); ET.SubElement(actions, "raAction", id=str(RT_PRESS + k))
        rb.append(_button(rc, RT_BTN + k, rect, other_model, action=RT_PRESS + k, select=RT_FOCUS + k))
    finish(rto, NT + 2, rb)
    home = ET.SubElement(states, "hmiState", id=str(HOME), text="MINI APPS")
    comps = ET.SubElement(home, "components")
    # 0.9.48 (실차 로그 12/31: 화면을 바꿀 때마다 우리 그림이 1.05~1.36초 사라졌다가 0.55초 걸려 다시 뜸): 타일도 홈 버튼처럼
    # '플러그인에 알림 + 그 화면으로'의 묶음 동작. 플러그인은 알림을 받으면 iDrive 가 새 화면에 닿을 때까지(2초 안) 지금 그림을
    # 그대로 두고, 닿으면 그림과 커서를 한 번에 바꾼다. GO+0..6 은 정의만 남는다.
    for k, t in enumerate(targets):
        combo = ET.SubElement(actions, "combinedAction", id=str(TILE_COMBO + k))
        ca = ET.SubElement(combo, "actions")
        ET.SubElement(ca, "raAction", id=str(TILE_PRESS + k))
        ET.SubElement(ca, "hmiAction", id=str(TILE_GO2 + k), target=str(t))
    tiles = [_button(comps, HOME_BTN + k, TILE_RECT(k), off_model, action=TILE_COMBO + k, select=HOME_FOCUS + k) for k in range(NT)]
    finish(home, NT, tiles)
    # 12/31 23:49 (실차, 0.9.34: 부모를 시작 화면으로 바꿔도 홈 버튼·토글 왼쪽이 여전히 실시간 화면으로 감 — 사용자: "홈 화면이
    # 제일 상위여야지"): 이 iDrive 는 parentId 가 아니라 **화면 정의에서 맨 앞에 적힌 화면**을 앱의 맨 위로 삼는 것으로 보인다
    # (지금까지 맨 앞은 원본 앱의 실시간 화면). 시작 화면을 맨 앞으로 옮긴다. parentId 는 그대로 둔다.
    states.remove(home); states.insert(0, home)
    add_fullscreen.buttons = ("".join("%d %s\n" % (k, " ".join(str(i) for i in order[k])) for k in sorted(order)))
    # 12/31 22:51 (실차: OPTION → '게이지 구성'·'설정'을 고르면 그림이 안 비켜 아무 반응이 없음): 우리 그림이 없는 화면들의 번호.
    # 플러그인이 이 화면들이 포커스를 받으면 그림을 내린다. 줄 번호 90(옛 플러그인은 모르는 줄을 건너뜀), 한 줄에 16개까지.
    # 12/31 22:54 기록: OPTION 의 '게이지 구성'·'설정'을 고르면 실시간 화면이 포커스를 다시 받고(focus 0 on) 그 뒤로 잃지 않아
    # 그림이 구성 화면을 덮고 있었다(44초 동안 홈 버튼이 안 먹음). 같은 차에서 타이어의 '타이어 설정'(부모가 타이어 화면)은 잘 됨.
    # 다른 점: 실시간의 설정(520)은 부모가 없는 독립 상태(0.8 판에서 미리 보기 때문에 그렇게 함 — 풀스크린에서는 그림이 덮어
    # 미리 보기가 안 보임). → 풀스크린 판에서는 520 을 다시 실시간 화면의 하위 상태로(타이어 설정과 같은 짜임).
    for st in states.iter("hmiState"):
        if st.get("id") == "520" and st.get("parentId") is None:
            st.set("parentId", str(root_deck))
    # 12/31 23:28 (실차, iDrive 2103): 덱에서 뒤로가기를 누르면 시작 화면이 아니라 실시간 화면으로 갔다 — 덱·타이어·정비·테마가
    # 실시간 화면(원본 앱의 뿌리)의 하위 상태라 이 iDrive 의 뒤로가기는 부모로 올라간다. 풀스크린 판의 뿌리는 시작 화면:
    # 실시간 화면과 그 형제들을 모두 시작 화면 아래로.
    for st in states.iter("hmiState"):
        if int(st.get("id")) in set(targets) and st.get("parentId") in (None, root_deck):
            st.set("parentId", str(HOME))
    pictured = set(targets) | {HOME, TYOPT, RTOPT}
    other = sorted(int(st.get("id")) for st in states.iter("hmiState") if int(st.get("id")) not in pictured)
    add_fullscreen.buttons += "".join("90 %s\n" % " ".join(str(i) for i in other[k:k + 16]) for k in range(0, len(other), 16))
    # 앱에 들어오면 시작 화면부터
    entry = app.find("entryButton").get("action")
    ea = next(a for a in actions.iter("hmiAction") if a.get("id") == entry)
    if ea.get("target") != root_deck:
        raise SystemExit("fs_xml: 앱 진입 동작 %s 이 실시간 화면(%s)을 가리키지 않음: %s" % (entry, root_deck, ea.get("target")))
    ea.set("target", str(HOME))
    return root


def check_unique(root):
    seen = {}
    for st in root.iter("hmiState"):
        for c in st.iter():
            if c is not st and c.tag != "property" and c.get("id"):
                seen.setdefault(c.get("id"), []).append(st.get("id"))
    dup = sorted(k for k, v in seen.items() if len(v) > 1)
    if dup:
        raise SystemExit("fs_xml: 부품 번호가 겹침 %d개: %s (화면 %s)" % (len(dup), dup[:8], seen[dup[0]]))


if __name__ == "__main__":
    import os
    import sys
    t = ET.parse(sys.argv[1]); add_fullscreen(t.getroot()); check_unique(t.getroot()); t.write(sys.argv[2], encoding="utf-8", xml_declaration=True)
    open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), "fs_buttons.txt"), "w").write(add_fullscreen.buttons)
    open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), "fs_car_names.txt"), "w", encoding="utf-8").write(add_fullscreen.car_names)
    print("fs_xml: ok ->", sys.argv[2])
