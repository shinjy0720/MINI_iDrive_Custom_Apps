#!/usr/bin/env python3
"""The two settings screens drawn by us (tyres 1.0.4, realtime 1.0.5), checked in a built package: each page, a button for
every place with a cursor notice and a press of its own, the way in from its screen, and the plugin's list of its buttons.

    python3 check_tyopt.py <MINI-iDrive-Gauges-KO.zip>
"""
import sys, zipfile, xml.etree.ElementTree as ET
import fs_xml as X

z = zipfile.ZipFile(sys.argv[1])
xmls = [n for n in z.namelist() if n.lower().endswith(".xml") and ('id="%d"' % X.TYOPT).encode() in z.read(n)]
if len(xmls) != 1: raise SystemExit("check_tyopt: the settings page %d is in %d screen definitions" % (X.TYOPT, len(xmls)))
root = ET.fromstring(z.read(xmls[0]))
acts = {a.get("id"): a for a in root.iter() if a.tag in ("raAction", "hmiAction", "combinedAction")}
states = {s.get("id"): s for s in root.iter("hmiState")}
lines = z.read(next(m for m in z.namelist() if m.endswith("fs_buttons.txt"))).decode().splitlines()
if max(len(l) for l in lines) > 1000: raise SystemExit("check_tyopt: a line of fs_buttons.txt is longer than the plugin reads")
other = [v for l in lines if l.split()[:1] == ["90"] for v in l.split()[1:]]
first = next(iter(states))                      # the start screen stands first; the realtime screen is the page the realtime settings hang under
rt_parent = states[str(X.RTOPT)].get("parentId")
pages = (("tyres", X.TYOPT, str(X.TYRES), X.OPT_RECTS, X.OPT_BTN, X.OPT_PRESS, X.OPT_FOCUS, X.SET_BTN, X.SET_COMBO, X.SET_PRESS, X.OPT_GO, "8", "4"),
         ("realtime", X.RTOPT, rt_parent, X.RT_RECTS, X.RT_BTN, X.RT_PRESS, X.RT_FOCUS, X.RT_SET_BTN, X.RT_SET_COMBO, X.RT_SET_PRESS, X.RT_GO, "9", "0"))
for name, page, parent, rects, btn0, press0, focus0, set_btn, set_combo, set_press, go, slot, pslot in pages:
    n = len(rects); st = states[str(page)]
    if parent not in states or st.get("parentId") != parent: raise SystemExit("check_tyopt: the %s settings page is not under its screen" % name)
    btn = [b for b in st.find("components") if b.tag == "button"]
    if [int(b.get("id")) for b in btn] != [btn0 + k for k in reversed(range(n))]: raise SystemExit("check_tyopt: %s: the buttons are not the %d places, last place first" % (name, n))
    for k, b in zip(reversed(range(n)), btn):
        if b.get("action") != str(press0 + k) or b.get("selectAction") != str(focus0 + k): raise SystemExit("check_tyopt: %s place %d has another press or cursor notice" % (name, k))
        for i in (b.get("action"), b.get("selectAction")):
            if i not in acts or acts[i].tag != "raAction": raise SystemExit("check_tyopt: action %s is not a notice to the plugin" % i)
        pr = {p.get("id"): p.get("value") for p in b.find("properties")}
        if tuple(pr.get(i) for i in ("20", "21", "9", "10")) != tuple(str(v) for v in rects[k]): raise SystemExit("check_tyopt: %s place %d stands at %s, not %s" % (name, k, pr, rects[k]))
    for a in range(n):
        for c in range(a + 1, n):
            (x, y, w, h), (x2, y2, w2, h2) = rects[a], rects[c]
            if x < x2 + w2 and x2 < x + w and y < y2 + h2 and y2 < y + h: raise SystemExit("check_tyopt: %s places %d and %d overlap" % (name, a, c))
    if any(x < 0 or y < 0 or x + w > 1280 or y + h > 480 for x, y, w, h in rects): raise SystemExit("check_tyopt: a %s place is off the screen" % name)
    sb = [b for b in states[parent].find("components") if b.tag == "button" and b.get("id") == str(set_btn)]
    if len(sb) != 1 or sb[0].get("action") != str(set_combo): raise SystemExit("check_tyopt: the %s screen has no settings button" % name)
    inner = [a for a in acts[str(set_combo)].iter() if a.tag in ("raAction", "hmiAction")]
    if [(a.tag, a.get("id")) for a in inner] != [("raAction", str(set_press)), ("hmiAction", str(go))] or inner[1].get("target") != str(page): raise SystemExit("check_tyopt: the %s settings button does not lead to the settings page" % name)
    row = [l.split() for l in lines if l.split()[:1] == [slot]]
    if len(row) != 1 or [int(v) for v in row[0][1:]] != [btn0 + k for k in range(n)]: raise SystemExit("check_tyopt: fs_buttons.txt has no line %s with the %d places in order" % (slot, n))
    tl = [l.split() for l in lines if l.split()[:1] == [pslot]]
    if not tl or tl[0][-1] != str(set_btn): raise SystemExit("check_tyopt: the %s screen's buttons do not end with the settings button: %s" % (name, tl))
    if str(page) in other: raise SystemExit("check_tyopt: the %s settings page is listed as a page without a picture" % name)
    print("check_tyopt: %s ok - %d places" % (name, n))
ids = [e.get("id") for s in root.iter("hmiState") for e in s.iter() if e is not s and e.tag != "property" and e.get("id")]
if len(ids) != len(set(ids)): raise SystemExit("check_tyopt: a part number is used twice")
aid = [a.get("id") for a in root.iter() if a.tag in ("raAction", "hmiAction", "combinedAction")]
dup = sorted(set(i for i in aid if aid.count(i) > 1 and 64000 <= int(i) <= 65599))
if dup: raise SystemExit("check_tyopt: action numbers of ours used twice: %s" % dup[:8])
