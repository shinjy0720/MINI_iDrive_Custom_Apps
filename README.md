**한국어** · [English](README.en.md)

# MINI iDrive Deck

BMW/MINI NBT Evo iDrive 센터 화면용 게이지 앱(ID6 Apps)의 **MINI GP 스타일 한글판** 빌드와 릴리스.
설치는 [MINI Custom App Installer](https://github.com/shinjy0720/MINI_Custom_Installer) 앱의 'iDrive 게이지' 탭에서 합니다(이 레포의 `gauge-*` 릴리스를 받음).

- **지금 릴리스: gauge-v0.9.45-beta.fullscreen** (2027-01-01, 일곱 테마: 메인 메뉴의 앨범아트를 틀 가운데의 '틀 모양 창'(330)에 — 차가 작은 앨범아트를 늘리지 않아 큰 칸에서는 네모 + 회색 판으로 나오던 것. 이전: gauge-v0.9.44-beta.fullscreen (2027-01-01, 여섯 테마(GP 제외): 앨범아트 칸을 498 → 744 로 키움 — 실차에서 앨범아트가 칸의 3분의 2 크기 네모로만 나와서, 틀을 채우는지 보는 시험. 이전: gauge-v0.9.43-beta.fullscreen (2027-01-01, 테일러드 · 핑크 · 아쿠아 · 오렌지 · 아이스 블루 · 코랄: 메인 메뉴의 앨범아트를 각 테마의 틀 모양으로 자르고 어둡게, 가운데에 — GP 는 0.9.42 그대로. 이전: gauge-v0.9.42-beta.fullscreen (2027-01-01, GP 테마: 앨범아트를 카드 모양으로 자르고 어둡게(제목 · 가수가 읽히게), 크기를 카드만큼(498). 이전: gauge-v0.9.41-beta.fullscreen (2027-01-01, GP 테마: 앨범아트 원을 아주 조금 위 · 오른쪽으로(가로 -74 · 세로 -168). 이전: gauge-v0.9.40-beta.fullscreen (2027-01-01, GP 테마: 앨범아트 원의 가로 값 바로잡음 — 0.9.39 는 왼쪽으로 너무 멀리 보냄. 순정 위치 사진으로 다시 잰 값(가로 -80 · 세로 -176). 이전: gauge-v0.9.39-beta.fullscreen (2027-01-01, GP 테마: 앨범아트 원을 틀의 한가운데로 — 0.9.38 실차 사진 두 장으로 방향과 거리를 다시 잼(세로는 값이 커지면 위로 감). 이전: gauge-v0.9.38-beta.fullscreen (2027-01-01, GP 테마: 앨범아트 원을 가운데 틀의 한가운데로 — 실차 사진으로 맞춘 두 번째 시험. 이전: gauge-v0.9.37-beta.fullscreen (2027-01-01, 작은 미리 보기 원의 바탕 · 덮개를 다시 투명으로 — 0.9.36 에서 순정으로 되돌렸던 것을 취소. 이전: gauge-v0.9.36-beta.fullscreen (2027-01-01, 테마를 적용하면 앨범아트가 사라지던 것 복구 · 실시간 화면의 홈 버튼(버튼을 화면 정의 맨 앞으로, 누름 기록) · GP 테마: 앨범아트 원을 가운데 쪽으로 옮기는 첫 시험. 이전: gauge-v0.9.35-beta.fullscreen (2026-12-31, 홈 버튼 · 토글 왼쪽이 여전히 실시간 화면으로 가던 것 — 시작 화면을 화면 정의의 맨 앞(앱의 맨 위)으로. 이전: gauge-v0.9.34-beta.fullscreen (2026-12-31, 시작 화면의 테마 칸이 적용한 테마를 바로 안 보여 주고 다른 화면에 들어갔다 나와야 바뀌던 것. 이전: gauge-v0.9.33-beta.fullscreen (2026-12-31, 덱에서 뒤로가기가 실시간 화면으로 가던 것 — 모든 화면을 시작 화면 아래로 · 기어: MOST(05/00 228)로 먼저 묻고 답이 없으면 iDrive 값 · iDrive 가 기어로 주는 글을 기록. 이전: gauge-v0.9.32-beta.fullscreen (2026-12-31, iDrive 판이 다른 차(색 표 길이가 다른 차)에서도 테마 색 적용 — 그 차의 색 표에서 같은 이름의 색 값만 바꿈 · 옵션의 '게이지 구성' · '설정'이 안 들어가지던 것 · 읽히다 끊긴 실시간 값을 1초 뒤 다시 물어봄 · 고장 코드 읽기에 읽는 중 / 실패 / 완료 표시 · 타이어 값이 없을 때 원인 기록. 이전: gauge-v0.9.31-beta.fullscreen (2026-12-31, 테마가 "이 차의 iDrive 버전에는 맞지 않습니다"로 통째로 거절되던 차: 맞지 않는 파일만 빼고 나머지를 적용 · 기어 값을 안 주는 차에서도 'iDrive 다시 시작'이 정차(속도 0)면 동작 · 정비 화면의 '다음 정비' 큰 숫자가 칸을 넘던 것을 고침 — 다섯 자리 숫자에 맞춘 크기 · 'iDrive 다시 시작' 버튼이 P 에 서 있는데도 거절되던 것을 고침 — P 면 속도 값이 없어도 허용, 거절되면 차가 알려 준 기어 · 속도 값을 보여 줌 · 메인 화면 가운데 틀 뒤의 회색 원과 미리 보기 원의 바탕을 모든 테마에서 투명하게 · 핑크 · 아쿠아 · 아이스 블루의 스포츠 모드 가운데 틀 색을 더 밝고 맑게 · 테마를 새 그림으로 다시 만듦: GP 를 뺀 여섯 테마의 바탕과 메인 화면 가운데 틀이 새 그림 · **코랄** 테마 추가(테마 일곱 개) · 가운데 틀을 모두 순정 틀 크기에 맞춤 · 테마 화면의 카드가 여덟 장 — 코랄은 최신 설치 앱에서 골라야 설치됨 · '순정' 카드에 그 차의 순정 바탕 그림 · 테마 화면에 'iDrive 다시 시작' 버튼 · GP 틀의 제목 아래 선을 뺌 · GP 카드 테두리가 또렷하게 · 틀 뒤 회색 원을 투명하게 해 보는 시험(GP·테일러드) · 설치가 20분 걸리던 차에서도 빨라지게 테마 도구가 파일 체크섬을 계산 · 테마가 iDrive 의 커서 · 패널 · 글자 · 왼쪽 메뉴 바 색도 바꿈, 테마마다 메인 화면 가운데 틀이 제 모양 — GP 카드 · 테일러드 스티치 네모 · 핑크 벚꽃 · 아쿠아 물결 · 오렌지 잔가지 고리 · 아이스 블루 눈송이, GP 는 새 바탕) · 원작 ID6 Apps v0.7.20 바탕 · **MINI APPS 풀스크린 판, 실차 확인 전**
- 그 앞 판: gauge-v0.8.18-beta.miniapps (게이지 4종을 한 앱으로 묶은 MINI APPS, iDrive 위젯 방식)

## MINI APPS 풀스크린 (gauge-v0.9~)
게이지 네 개와 타이어 · 정비 화면을 **앱 하나**로 묶고, iDrive 화면 위에 창을 하나 띄워 **화면 전체를 직접 그립니다**
(iDrive 위젯에 그림을 끼우던 방식의 이미지 묶음 800 kB 한도 · 그림 번호 한도 · 고정 비율이 없어짐).
조작은 그대로 iDrive 가 받습니다: 컨트롤러로 돌려 고르고, 눌러 열고, OPTION 으로 설정, BACK 으로 나감.

| 화면 | |
|---|---|
| 시작 화면 — 여섯 칸 + 오른쪽 테마 칸 | ![](docs/fullscreen/screen-home.png) |
| 실시간 게이지 | ![](docs/fullscreen/screen-boost.png) |
| 변속 (D / S / M + 단수) | ![](docs/fullscreen/screen-shift.png) |
| 런치 / 가속 타이머 | ![](docs/fullscreen/screen-launch.png) |
| 엔진 고장 코드 | ![](docs/fullscreen/screen-codes.png) |
| 타이어 — 바퀴별 공기압 · 온도 | ![](docs/fullscreen/screen-tyres.png) |
| 정비 주기 (보기만) | ![](docs/fullscreen/screen-service.png) |
| 테마 — 차의 iDrive 화면 그림 바꾸기 (0.9.17~) | ![](docs/fullscreen/screen-theme.png) |

사진은 차에 들어가는 그리기 코드(`native/src/fullscreen/`)를 PC 에서 돌려 만든 것이고 값은 예시입니다.

**쓰는 법**
- 앱을 열면 시작 화면. 들어가면 왼쪽 맨 위에 "◀ 홈" 버튼 하나(0.9.19 부터 탭 없음 — 화면끼리는 시작 화면을 거쳐 오감), 그 아래에 차의 실시간 값(기어 · 속도 · RPM · 냉각수 · 오일, 실시간 · 변속 화면은 토크 · 가속 페달). 컨트롤러가 있는 자리는 흰 테두리(시작 화면은 빨간 칸)로 보입니다.
- **OPTION 버튼**: 화면마다 iDrive 기본 옵션 목록이 뜹니다(그 동안 전체 화면 그림은 비킴).
  - 실시간: 게이지 구성(9칸) · 설정(단위, 경고 기준, 엔진 종류 등) — 0.8 판과 같음
  - 변속: 속도 단위 / 런치: 0–100 · 100–200 / 고장 코드: 다음 쪽 · 코드 지우기
  - 타이어: **타이어 설정** — 압력 단위(bar · psi · kPa), 온도 단위(°C · °F), 차종(3도어 · 5도어 · 컨버터블 · 클럽맨 · 컨트리맨),
    차체 색 62종, 보닛 줄무늬, 언더라이트. 값을 골라도 목록에 그대로 있고 BACK 으로 한 단계씩 나갑니다.
    저장: `/var/opt/hmi/data/ID5/MINIApps.car`
- 정비: 차가 가진 정비 주기(엔진 오일, 브레이크 패드 · 액, 차량 점검 등)와 주행 거리를 **읽기만** 합니다. 서비스센터에서 리셋한 뒤
  '다시 읽기'로 확인. 리셋 · 이력 쓰기는 없습니다.
- 변속의 D / S / M 은 CarPlay HUD Wide View 가 없는 차에서도 나옵니다(변속 레버 위치를 직접 읽음).

**안전**
- 그림은 앱 화면이 선택돼 있는 동안만 뜹니다. 다른 메뉴 · 옵션 목록 · 팝업으로 넘어가면 비키고, **후진 기어에서는 띄우지 않습니다.**
- 플러그인의 신호가 1초 끊기면 그림 프로그램이 스스로 숨고, 15초 뒤 끝납니다.
- 차에 쓰는 것은 없습니다: 타이어 · 주행 거리는 MOST 읽기(Get), 정비 주기 · 변속 레버는 UDS 22(읽기)만.

**아직 실차에서 확인 못 한 것** (이 판은 PC 에서 그려 보고 가짜 화면 · 가짜 층 관리자로만 시험함)
- 창이 뜨고 비키는지, 포커스 · 커서 알림이 오는지, 옵션 목록이 보이는지, 화면 터치가 어떻게 되는지
- 타이어 값의 번호 · 자리(MOST 05/00 C02 공기압 · C09 온도 · C01 상태), 정비 주기 형식(22 10 01, 항목 12바이트)
- 바퀴마다 센서가 있는 차에서만 타이어 값이 나옵니다.

**기록** (gauge-v0.9.5 부터 헤드유닛을 껐다 켜도 남음. 설치 앱 iDrive 게이지 탭의 **'풀스크린 기록 받기'** 로 한 파일로 받음)
- `/var/opt/hmi/data/ID5/MINIApps.host.log` 앱이 본 화면 선택 신호 · 그림 프로그램 시작
- `MINIApps.screen.log` 창 · `MINIApps.vehicle.log` 타이어 · 주행 거리 · `MINIApps.carinfo.log` 정비 주기 · D/S/M (같은 폴더)

**첫 실차(12/30, 0.9.4) 뒤 바꾼 것 — 0.9.5**
- 첫 차에서는 그림이 뜨지 않고 화면이 깜빡이다 헤드유닛이 다시 켜졌습니다. 0.9.4 까지는 창을 띄우는 순서를 우리 식으로 했고,
  화면이 '보임'(이벤트 11)일 때도 그림을 띄웠습니다 — iDrive 는 목록 옆 **미리보기**로만 보여 줄 때도 '보임'을 보냅니다.
- 0.9.5: 창 만들기 · 층 관리자 순서를 원작 풀스크린 앱(이 헤드유닛에서 도는 방식)과 같게 — 창 묶음, 첫 그림을 보낸 뒤
  층 관리자가 창을 잡으면 설정, **입력은 받지 않음**(조작은 iDrive 에), 층 순서에서 **iDrive 바로 앞**에만(카메라 · 팝업은 그 앞 그대로).
  그림은 **선택됨(이벤트 1)일 때만**. 한 단계라도 실패하거나 20초에 12번 넘게 띄우고 숨기면 그 뒤로 비켜 있음.

**구성** (코드는 `fullscreen-gp` 브랜치 — PR #37, 실차 확인 뒤 main 에 합침)
- `native/src/plugins/mini_apps.cpp`(+ `fs_link.h`) — 앱. 값과 조작을 맡고 그림 프로그램에 넘김(UDP 127.0.0.1:42951, `native/src/fullscreen/fs_state.h`)
- `native/src/tools/miniapps_screen.c` → `mini-apps-screen-qnx` — QNX Screen 창 하나에 그림만 그림(`fs_scenes.c`, `fs_draw.h`)
- `native/src/tools/most_vehicle.c` → `mini-most-vehicle-qnx`(타이어 · 주행 거리), `car_info.c` → `mini-car-info-qnx`(정비 주기 · D/S/M)
- `tools/fullscreen/` — 그림: `pack.py`(차용 묶음 `pack/fs_pack.bin`), `cars.py`(차 그림), `sim/index.html`(PC 시뮬레이터)
- `tools/gauge/fs_xml.py` — 풀스크린 판 패키지의 화면 정의에 시작 · 타이어 · 정비 화면, 탭, 커서 알림, 타이어 설정 목록을 더함
- 릴리스: 태그에 `fullscreen` 이 들어 있으면 한글판 zip 이 이 판. **정식 릴리스로 올려야** 설치 앱에 나옵니다(앱은 정식 중 최신 1개만 보여 줌).
- 이 판에는 엠비언트 조명 앱이 들어 있지 않습니다.

다른 프로젝트(CalgonDD/Custom-ID6-Apps, PolyForm Strict)의 코드 · 그림은 쓰지 않았습니다 — 헤드유닛에 대한 사실(번호 · 형식)만 참고.

## iDrive 화면 테마 (gauge-v0.9.17~, 실차 미확인)

MINI APPS 의 '테마' 화면에서 차의 **iDrive 화면 그림**(바탕 2장, 상태 줄 2장, 아이콘, 색 세계 미리 보기)을 테마로 바꿉니다.
테마는 여섯: GP, 테일러드, 핑크, 아쿠아, 오렌지, 아이스 블루(뒤의 넷은 봄·여름·가을·겨울 그림). 계기판은 바꾸지 않습니다.
설치 앱에서 **고른 테마만** 차에 올라가고, 차의 테마 화면에는 설치된 테마만 카드로 보입니다.

- 카드를 눌러 고르고 **'이 테마 적용'** 을 누르면 바뀝니다. 다시 시동하면 보입니다. **'순정으로 되돌리기'** 로 원래대로.
- 바꾸는 일은 `mini-theme-qnx`(`native/src/tools/mini_theme.c`)가 합니다: 차의 원래 그림을 처음 한 번
  `/var/opt/hmi/data/ID5/MINITheme/factory/` 에 보관 → 임시 파일에 쓰고 다시 읽어 비교 → 하나라도 실패하면 전부 되돌림.
  테마를 바꾼 뒤 iDrive 시작이 세 번 잇달아 1분을 못 버티면 스스로 순정으로 되돌립니다(방식은 원작 ID6 Apps 의 deck-accent-qnx, MIT).
- 차에 있는 그림과 크기·종류가 다르면 아무것도 바꾸지 않습니다(다른 iDrive 버전은 파일 이름이 달라 여기에 걸립니다).
  받는 바뀜은 하나: 순정이 회색+알파인 아이콘 자리에 같은 크기의 RGBA 그림(색을 담으려면 필요).
- 테마 하나 = 파일 둘(`themes/<테마>.mth` 바탕·상태 줄, `themes/<테마>.icons.mth` 아이콘·미리 보기; `tools/theme/make_themes.py`).
  릴리스마다 같은 바이트라 설치 앱은 바뀐 파일만 올립니다. 바탕·상태 줄은 직접 그린 그림(`tools/theme/drawn/`),
  아이콘·미리 보기는 순정 그림을 바탕으로 만든 것(`tools/theme/derived/`, 만든 방법 `tools/theme/icons/README.md`).
- 시험: `sh native/tests/test_mini_theme.sh`

## 0.8 판까지의 앱 (게이지 4종 + 엠비언트, iDrive 위젯 방식)
- 실시간 게이지 (BoostDeck)
- 변속 게이지 (ShiftDeck)
- 런치/가속 타이머 (LaunchDeck)
- 엔진 고장 코드 (EngineCodes)
- 엠비언트 조명 (MINIAmbient) — gauge-v33 부터, 우리가 새로 만든 플러그인(아래)

화면 바탕과 칸 안은 투명이라 iDrive 테마 바탕이 그대로 비칩니다(테마 하나) — 릴리스 파일 `MINI-iDrive-Gauges-KO.zip`.
`MINI-iDrive-ID6Apps-EN.zip` 은 원작 전체(영문, 무변경).

### 화면 (gauge-v17, 값은 예시 — 바탕·칸 투명이라 iDrive 테마 바탕이 비침)

| 화면 | |
|---|---|
| 실시간 게이지 — 막대 | ![](docs/screenshots/boost-bars.png) |
| 실시간 게이지 — 원형 | ![](docs/screenshots/boost-dials.png) |
| 변속 게이지 | ![](docs/screenshots/shift.png) |
| 변속 게이지 — 변속 알림 | ![](docs/screenshots/shift-alert.png) |
| 런치/가속 타이머 — 준비 | ![](docs/screenshots/launch-ready.png) |
| 런치/가속 타이머 — 신기록 | ![](docs/screenshots/launch-best.png) |
| 엔진 고장 코드 | ![](docs/screenshots/codes.png) |
| 엠비언트 조명 (gauge-v35) | ![](docs/screenshots/ambient.png) |

사진은 `tools/gauge/preview.py` 가 릴리스 패키지의 실제 화면 XML·그림으로 만든 것(제목줄·글자는 iDrive 를 흉내 냄).

## 엠비언트 조명 (MINIAmbient)
F56 LCI(2021~) 엠비언트 12색 — **라운지 6색(MID·GREEN)** 과 **스포츠 6색(SPORT)**, 천장 토글로 고름 — 의 토글 칸마다 RGB 를 고르는 화면.

- 위: 라운지 / 스포츠 묶음. 오른쪽 위에 지금 고른 칸("라운지 · 천장 토글 1번째 색").
- 왼쪽: 가운데 원형 디스플레이 링 미리보기 + 색상 코드(HEX)·RGB 숫자.
- 오른쪽: 빨강·초록·파랑 — **−5 · − · + · +5**(1씩·5씩, 컨트롤러·터치), 막대는 지금 값을 보여 줌. gauge-v48 에서 막대 터치(투명 버튼 156개)를 뺌 — 한 화면 버튼 수 한도를 넘어 그 뒤 버튼이 전부 안 눌렸음(12/22 실차).
- 아래: 이 묶음의 토글 1~6번 칸(순정 색), '원래대로'(이 칸 순정 색으로), '적용'.
- 고른 색이 링·선택된 묶음 버튼·'적용'·제목 줄 색이 됨(밝은 색이면 글자 검게). iDrive 는 실행 중 그림을 못 그려서 색 그림은 채널 4단계 64색으로 미리 그림(그림 묶음은 800 kB 아래여야 실차에서 나옴, gauge-v40) — 가장 가까운 색으로 보이고, 숫자는 정확한 값.
- 조사 도구 `ambient-bdc-qnx`(같은 패키지, 읽기만): 설치 앱의 'BDC·헤드유닛 읽기'와 '천장 토글 시험'이 헤드유닛에서 돌리던 것(12/30 설치 앱에서 이 조사 버튼들을 뺌) — 헤드유닛 MOST 진단 통로로 BDC 코딩을 UDS 22 로 읽거나(`ambient-bdc-qnx`), MOST C0.0A 값 변화를 기록(`ambient-bdc-qnx watch`). 코드 `native/src/tools/ambient_bdc.c`, 통로 `native/src/most/`(ID6 Apps, MIT).
- 저장: `/var/opt/hmi/data/ID5/MINIAmbient.prefs` (다음에 열어도 그대로).

**지금 상태 (12/22)**
- '적용'은 아직 차 조명에 쓰지 않음: `/var/opt/hmi/data/ID5/MINIAmbient.apply` 요청 파일만 남김.
- **BDC 색 표 위치 확인**(F56 BDC, CAFD 000017BE v083·085 — 사용자 실차 코딩과 [OpenCAFDMap](https://github.com/shamair28/OpenCAFDMap)(MIT) 이름 표로 맞춤):
  - `AMBIENTE_MODUS` = 3070 바이트 107 (출고 06 RGB mit Toggle → 07 RGB Layering mit Toggel 이면 표의 RGB 로 토글)
  - 3076 LciMasterColor = 토글 칸 12개의 RGB: 칸 1~10 은 `(n−1)×21` 부터 GROUP_0, LAYER_1~6 (각 3바이트), 칸 11·12 는 GROUP_0 210·216, LAYER_1 228·240
  - BimmerUtility 로 MODUS 05 + 9번 칸 RGB 를 넣어 실제로 색이 바뀌는 것 확인
- gauge-v45: 조사 도구가 3070~3076 을 먼저 읽음 — 헤드유닛 MOST 진단 통로로 BDC 가 읽히는지 확인 중.

**다음 단계**
1. 설치 앱 'BDC·헤드유닛 읽기'로 3070·3076 이 헤드유닛에서 읽히는지 확인.
2. 읽히면 '적용' = 원래 값 백업 → 고른 12칸 RGB + MODUS 07 쓰기 → 다시 읽어 확인, '원래대로' = 백업 쓰기. 어댑터 없이 iDrive 화면에서.
3. 화면을 라운지·스포츠 묶음 대신 토글 칸 1~12 로(07 에서 몇 칸을 도는지 실차 확인 뒤).

구성: `tools/ambient/ambient_layout.py`(배치·그림 번호), `ambient_art.py`(그림 → `MINIAmbient_Pics.zip`, 로컬에서 돌려 커밋), `ambient_app.py`(manifest·화면 XML, CI), `native/src/plugins/ambient.cpp`(프로그램).

## 구성
- `tools/gauge/build.py` — 원작 릴리스 zip 들을 받아 패키지를 만듦(CI)
- `tools/gauge/gp_xml.py` — 화면 XML 을 MINI 용으로 바꿈(화면 버튼, MINI 게이지 목록, 설정 정리)
- `tools/gauge/gp_art.py` — GP 이미지 생성(로컬에서 돌려 `tools/gauge/art/` 에 커밋)
- `tools/gauge/translations.json` — 화면 글자 한글
- `tools/gauge/check.py` — 만든 패키지 점검(동작·모델·그림 번호, 이미지 크기, 한글판 프로그램 포함) — CI 에서 릴리스 전에
- `tools/gauge/preview.py` — 화면 사진(README) 만들기
- `native/` — 한글판 게이지 프로그램(원작 소스를 고쳐 clang 으로 빌드, `native/README.md`)
- `.github/workflows/gauge-release.yml` — 수동 실행, 태그 `gauge-v<번호>`(태그에 `fullscreen` 이 있으면 한글판 zip = 풀스크린 판). PR 이면 빌드·검사만(릴리스 없음) — 초록이면 합침
- `tools/preflight.sh` — 로컬 사전 점검(native 빌드, 원작을 받을 수 있으면 패키지 빌드·검사)

## 크레딧
원작: [ID6 Apps](https://github.com/inotbarnacle/ID6_apps_prerelease) (inotbarnacle), MIT. 네 앱의 프로그램(.so)은 원작 소스를 고쳐 다시 빌드하고(`native/`),
진단 작업 프로그램(-qnx)은 원작 그대로 씁니다.
BDC 코딩 항목 이름·위치: OpenCAFDMap(shamair28, MIT)의 사실만 참고 — BMW CAFD 파일·내용은 레포에 넣지 않습니다.
