#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
만든 한글판 패키지(zip) 점검 — CI 에서 릴리스 전에 돌림. 표준 라이브러리만.

  python3 tools/gauge/check.py dist/MINI-iDrive-Gauges-KO.zip

KO 패키지 구조(12/23 이후): 게이지 4종은 **MINIApps** 한 앱으로 병합(좌측 스트립 전환), 엠비언트는 **MINIAmbient** 별도 앱.
- 화면 XML 의 모든 action / model / imageModel / previewModel / textModel 이 정의돼 있는지
- imageIdModel 이 가리키는 그림이 이미지 묶음에 있는지, 그림 id 가 55000~65535 안인지(실차 제약)
- 이미지 묶음 크기 ~800KB 아래인지(실차 제약 — 넘으면 그림이 하나도 안 뜸)
- 한 화면(state) 안에서 부품 번호 안 겹치는지
- 한글판 프로그램(.so)이 들어 있는지
- MINIApps: 커버(64800) 딱 하나, 스트립 내비 4개가 유효한 진입 상태를 가리키는지
- MINIAmbient: 메인 화면 버튼
"""
import collections
import io
import re
import sys, struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile

APPS = ("MINIApps",)   # 엠비언트는 게이지 패키지에서 제외(12/23 — 코딩으로 선회)
DEFAULTS = ("BoostDeck.prefs", "BoostDeck.signals", "ShiftDeck.v3.prefs", "LaunchDeck.prefs")
AMBIENT_BUTTONS = {"30", "31", "40", "41", "45", "50", "55", "60", "61"}
STRIP_ICONS = set(range(60020, 60024)) | set(range(60030, 60034))   # 탭 그림(merge_apps STRIP_ICON_IMG / _ON)
STRUCT_ATTRS = ("action", "selectAction", "target", "model", "textModel", "imageModel", "previewModel", "parentId")


def image_db_name(z, app):
    try:
        m = re.search(r"<ImageDBFile>\{pluginDir\}/([^<]+)</ImageDBFile>", z.read(f"{app}/{app}.manifest").decode("utf-8"))
        if m:
            return m.group(1)
    except KeyError:
        pass
    return f"{app}_ALL_Images.zip"


def check_app(z, app):
    bad = []
    root = ET.fromstring(z.read(f"{app}/{app}.xml"))
    a = root.find("pluginApp")
    acts = {e.get("id") for e in a.find("actions").iter() if e.get("id")}
    models = {m.get("id"): m for m in a.find("models")}
    images_zip = z.read(f"{app}/{image_db_name(z, app)}")
    if len(images_zip) > 800 * 1024:
        bad.append(f"그림 묶음 {len(images_zip)//1024}KB — 800KB 넘으면 실차에서 그림이 하나도 안 뜰 수 있음")
    with ZipFile(io.BytesIO(images_zip)) as iz:
        imgs = {n[:-4] for n in iz.namelist() if n.endswith(".png")}
        out = sorted(n for n in imgs if n.isdigit() and not (55000 <= int(n) <= 65535))
        if out:
            bad.append(f"그림 번호 {out[0]} 등 {len(out)}개가 55000~65535 밖(실차에서 안 뜸)")
    for e in a.iter():
        if e.get("action") and e.get("action") not in acts:
            bad.append(f"{e.tag} {e.get('id')}: 없는 동작 {e.get('action')}")
        if e.get("selectAction") and e.get("selectAction") not in acts:
            bad.append(f"{e.tag} {e.get('id')}: 없는 커서 동작 {e.get('selectAction')}")
        for k in ("model", "imageModel", "previewModel", "textModel"):
            if e.get(k) and e.get(k) not in models:
                bad.append(f"{e.tag} {e.get('id')}: 없는 모델 {k}={e.get(k)}")
    for m in models.values():
        if m.tag == "imageIdModel":
            iid = m.get("imageId")
            if not (55000 <= int(iid) <= 65535):
                bad.append(f"모델 {m.get('id')}: 그림 번호 {iid} 가 55000~65535 밖")
            if iid not in imgs:
                bad.append(f"모델 {m.get('id')}: 그림 {iid} 없음")
    for st in a.iter("hmiState"):
        ids = [e.get("id") for e in st.iter() if e is not st and e.tag != "property" and e.get("id")]
        dup = [k for k, v in collections.Counter(ids).items() if v > 1]
        if dup:
            bad.append(f"화면 {st.get('id')}: 부품 번호 겹침 {dup}")
    if b"MINI_iDrive_Deck native build" not in z.read(f"{app}/lib{app}.so"):
        bad.append(f"lib{app}.so 가 한글판 프로그램이 아님")

    states = {st.get("id") for st in a.iter("hmiState")}
    # 12/24 실차: 65535 넘는 구조 번호가 있으면 앱이 메뉴에 아예 안 뜸(RHMI 번호 16비트)
    big = sorted({int(e.get(k)) for e in a.iter() for k in STRUCT_ATTRS + ("id",)
                  if (k != "id" or e.tag not in ("property", "pluginApp")) and (e.get(k) or "").isdigit() and int(e.get(k)) > 65535})
    if big:
        bad.append(f"65535 넘는 번호 {len(big)}개(예 {big[0]}) — 실차에서 앱이 안 뜸")
    for kind, els in (("화면", list(a.iter("hmiState"))), ("동작", [e for e in a.find("actions").iter() if e.get("id")]),
                      ("모델", list(a.find("models")))):
        dup = [k for k, v in collections.Counter(e.get("id") for e in els).items() if v > 1]
        if dup:
            bad.append(f"{kind} 번호 겹침 {dup[:5]}")
    # 플러그인이 일으키는 이벤트(actionEvent: 게이지 모양 9910/9911, 0.9.49 부터 터치)는 있는 동작을 가리켜야 한다
    acts = {e.get("id") for e in a.find("actions").iter() if e.tag in ("raAction", "hmiAction", "combinedAction")}
    for e in a.iter("actionEvent"):
        if e.get("action") not in acts:
            bad.append(f"이벤트 {e.get('id')}: 없는 동작 {e.get('action')}")
    if app == "MINIApps":
        covers = [st for st in a.iter("hmiState") if st.get("id") == "64800"]
        if len(covers) != 1:
            bad.append(f"커버(64800) 상태 {len(covers)}개 — 1개여야 함")
        # 탭: 탭 그림 모델을 쓰는 버튼 → 그 동작이 화면을 가리키고, 4개 화면 각각에 탭 4개
        hmi = {h.get("id"): h.get("target") for h in a.find("actions").iter("hmiAction")}
        for c in a.find("actions").iter("combinedAction"):   # 1/1: 홈 버튼은 '알림 + 이동' 묶음 동작 — 그 안의 이동이 가리키는 화면
            inner = [h.get("target") for h in c.iter("hmiAction")]
            if len(inner) == 1: hmi.setdefault(c.get("id"), inner[0])
        tab_models = {m.get("id") for m in models.values() if m.tag == "imageIdModel" and int(m.get("imageId")) in STRIP_ICONS}
        per_state, targets = collections.Counter(), set()
        for st in a.iter("hmiState"):
            for b in st.iter("button"):
                if b.get("imageModel") in tab_models:
                    per_state[st.get("id")] += 1
                    if b.get("action") is None:   # 지금 탭: 동작 없음, 맨 앞
                        if "64000" not in states and st.find("components")[0] is not b:   # 풀스크린(0.9.11~): 버튼은 거꾸로 순서, 커서는 플러그인이 놓음
                            bad.append(f"탭 버튼 {b.get('id')}: 지금 탭이 맨 앞이 아님(포커스)")
                        targets.add(st.get("id"))
                        continue
                    t = hmi.get(b.get("action"))
                    if t == st.get("id"):
                        bad.append(f"탭 버튼 {b.get('id')}: 자기 화면을 또 엶(화면 쌓임)")
                    if t not in states:
                        bad.append(f"탭 버튼 {b.get('id')}: 동작 {b.get('action')} → 없는 화면 {t}")
                    targets.add(t)
        if "64000" in states:
            # 풀스크린 시험판(tools/gauge/fs_xml.py): 일곱 화면에 탭 8칸(일곱 탭 + 홈), 시작 화면에 칸 일곱(12/31 테마). 커서 알림(selectAction)이 전부 있어야 함
            # 부품 번호는 앱 전체에서 하나씩(0.9.0~0.9.7: 탭 번호를 여섯 화면이 같이 써서 실차에서 화면을 넘어갈 때 재부팅)
            seen_ids = {}
            for st in a.iter("hmiState"):
                for c in st.iter():
                    if c is not st and c.tag != "property" and c.get("id"):
                        seen_ids.setdefault(c.get("id"), []).append(st.get("id"))
            dup_ids = sorted(k for k, v in seen_ids.items() if len(v) > 1)
            if dup_ids:
                bad.append(f"부품 번호 중복 {len(dup_ids)}개: {dup_ids[:8]} (화면 {seen_ids[dup_ids[0]]})")
            want = {"64000": 7}
            want.update({k: 1 for k in per_state if k != "64000"})      # 12/31: 화면마다 홈 버튼 하나(탭 없음)
            sel_missing = [b.get("id") for st in a.iter("hmiState") for b in st.iter("button") if b.get("imageModel") in tab_models and not b.get("selectAction")]
            if len(per_state) != 8 or dict(per_state) != want or sel_missing or not (set(per_state) <= targets | {"64000"}):
                bad.append(f"풀스크린 탭: 화면 {dict(per_state)} / 가는 곳 {sorted(t for t in targets if t)} / 커서 알림 없는 버튼 {sel_missing[:5]}")
            # 12/31 테마: 도구와 테마 파일 일곱 개(첫 줄 MINITHEME1, 경로는 mini/ 아래 .png 그림 또는 .pbc 색 표만)
            names = set(z.namelist())
            if "MINIApps/mini-theme-qnx" not in names:
                bad.append("테마: mini-theme-qnx 가 없음")
            for k in [x + y for x in ("gp", "tailored", "spring", "summer", "autumn", "winter", "coral") for y in ("", ".icons")]:
                n = "MINIApps/themes/%s.mth" % k
                if n not in names:
                    if not k.endswith(".icons"): bad.append("테마: %s 가 없음" % n)
                    continue
                d = z.read(n); pos = d.find(b"\n") + 1; count = 0
                if not d.startswith(b"MINITHEME1\n"):
                    bad.append("테마: %s 의 첫 줄이 다름" % n); continue
                while pos < len(d):
                    e1 = d.find(b"\n", pos); e2 = d.find(b"\n", e1 + 1)
                    rel = d[pos:e1].decode("ascii", "replace"); size = int(d[e1 + 1:e2]) if e1 > 0 and e2 > 0 and d[e1 + 1:e2].isdigit() else -1
                    pic = d[e2 + 1:e2 + 1 + size]
                    table = rel.endswith(".pbc") or rel == "mini/id6l/widget/MainMenuGraphicSlot.pbw"
                    if size <= 0 or not rel.startswith("mini/") or not (rel.endswith(".png") or table) or ".." in rel or (not table and pic[:4] != b"\x89PNG") or (table and size > 65536) or d[e2 + 1 + size:e2 + 2 + size] != b"\n":
                        bad.append("테마: %s 의 %d번째 그림이 이상함(%s)" % (n, count + 1, rel[:60])); break
                    pos = e2 + 2 + size; count += 1
                if not k.endswith(".icons") and d.count(b"colorregistry.pbc\n") != 2:
                    bad.append("테마: %s 에 색 표 두 개가 없음" % n)
                if count < (1 if k.endswith(".icons") else 4):
                    bad.append("테마: %s 에 그림이 %d개뿐" % (n, count))
            entry = a.find("entryButton").get("action")
            if hmi.get(entry) != "64000":
                bad.append(f"풀스크린: 앱 진입 동작 {entry} 이 시작 화면(64000)을 가리키지 않음")
        elif len(per_state) != 4 or any(v != 4 for v in per_state.values()) or targets != set(per_state):
            bad.append(f"탭: 화면 {dict(per_state)} / 가는 곳 {sorted(targets)} — 4개 화면에 탭 4개씩, 서로 가리켜야 함")
    elif app == "MINIAmbient":
        main = next((st for st in a.iter("hmiState") if st.get("id") == "100"), None)
        comps = main.find("components") if main is not None else None
        have = {b.get("action") for b in comps.findall("button")} if comps is not None else set()
        for comb in a.find("actions").iter("combinedAction"):
            if comb.get("id") in have:
                have |= {h.get("target") for h in comb.iter("hmiAction")}
        if AMBIENT_BUTTONS - have:
            bad.append(f"엠비언트 화면 버튼 없음: {sorted(AMBIENT_BUTTONS - have)}")
    return bad


def main(paths):
    failed = False
    for p in paths:
        with ZipFile(p) as z:
            names = set(z.namelist())
            problems = [f"_defaults/{d} 없음" for d in DEFAULTS if f"_defaults/{d}" not in names]
            for app in APPS:
                if f"{app}/{app}.xml" not in names:
                    problems.append(f"{app} 앱 폴더 없음")
                    continue
                problems += [f"{app}: {m}" for m in check_app(z, app)]
            # 풀스크린 그림 묶음의 글꼴표에 한글이 들어 있는지(0.9.51: 묶음을 소스 폴더 없이 만들어 한글이 통째로 빠진 채 나갔다)
            for n in names:
                if n.endswith("/fs_pack.bin"):
                    b = z.read(n); nf, gl = struct.unpack_from("<II", b, 12); g0 = 20 + 24 * struct.unpack_from("<I", b, 8)[0] + 20 * nf
                    ko = sum(1 for i in range(gl // 12) if 0xAC00 <= struct.unpack_from("<I", b, g0 + 12 * i)[0] <= 0xD7A3)
                    if b[:4] != b"MFSP" or ko < 600:
                        problems.append(f"{n}: 글꼴표의 한글이 {ko}자뿐 — pack.py 를 소스 폴더(native/src)를 보게 해서 다시 만들 것")
        print(("문제 %d개" % len(problems)) if problems else "OK", p)
        for m in problems:
            print("  -", m)
        failed |= bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
