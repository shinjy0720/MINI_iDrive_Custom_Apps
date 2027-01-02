#!/usr/bin/env python3
"""The tyre settings screen drawn by us (1.0.4), checked in a built package: its page, a button for every place with a
cursor notice and a press of its own, the way in from the tyre screen, and the plugin's list of its buttons.

    python3 check_tyopt.py <MINI-iDrive-Gauges-KO.zip>
"""
import sys, zipfile, xml.etree.ElementTree as ET
import fs_xml as X

z = zipfile.ZipFile(sys.argv[1])
xmls = [n for n in z.namelist() if n.lower().endswith(".xml") and ('id="%d"' % X.TYOPT).encode() in z.read(n)]
if len(xmls) != 1: raise SystemExit("check_tyopt: the settings page %d is in %d screen definitions" % (X.TYOPT, len(xmls)))
root = ET.fromstring(z.read(xmls[0])); n = len(X.OPT_RECTS)
acts = {a.get("id"): a for a in root.iter() if a.tag in ("raAction", "hmiAction", "combinedAction")}
st = next(s for s in root.iter("hmiState") if s.get("id") == str(X.TYOPT))
tyres = next(s for s in root.iter("hmiState") if s.get("id") == str(X.TYRES))
if st.get("parentId") != str(X.TYRES): raise SystemExit("check_tyopt: the settings page is not under the tyre screen")
btn = [b for b in st.find("components") if b.tag == "button"]
if [int(b.get("id")) for b in btn] != [X.OPT_BTN + k for k in reversed(range(n))]: raise SystemExit("check_tyopt: the buttons are not the %d places, last place first" % n)
for k, b in zip(reversed(range(n)), btn):
    if b.get("action") != str(X.OPT_PRESS + k) or b.get("selectAction") != str(X.OPT_FOCUS + k): raise SystemExit("check_tyopt: place %d has another press or cursor notice" % k)
    for i in (b.get("action"), b.get("selectAction")):
        if i not in acts or acts[i].tag != "raAction": raise SystemExit("check_tyopt: action %s is not a notice to the plugin" % i)
    pr = {p.get("id"): p.get("value") for p in b.find("properties")}
    if tuple(pr.get(i) for i in ("20", "21", "9", "10")) != tuple(str(v) for v in X.OPT_RECTS[k]): raise SystemExit("check_tyopt: place %d stands at %s, not %s" % (k, pr, X.OPT_RECTS[k]))
sb = [b for b in tyres.find("components") if b.tag == "button" and b.get("id") == str(X.SET_BTN)]
if len(sb) != 1 or sb[0].get("action") != str(X.SET_COMBO): raise SystemExit("check_tyopt: the tyre screen has no settings button")
inner = [a for a in acts[str(X.SET_COMBO)].iter() if a.tag in ("raAction", "hmiAction")]
if [(a.tag, a.get("id")) for a in inner] != [("raAction", str(X.SET_PRESS)), ("hmiAction", str(X.OPT_GO))] or inner[1].get("target") != str(X.TYOPT): raise SystemExit("check_tyopt: the settings button does not lead to the settings page")
ids = [e.get("id") for s in root.iter("hmiState") for e in s.iter() if e is not s and e.tag != "property" and e.get("id")]
if len(ids) != len(set(ids)): raise SystemExit("check_tyopt: a part number is used twice")
lines = z.read(next(m for m in z.namelist() if m.endswith("fs_buttons.txt"))).decode().splitlines()
row = [l.split() for l in lines if l.split()[:1] == ["8"]]
if len(row) != 1 or [int(v) for v in row[0][1:]] != [X.OPT_BTN + k for k in range(n)]: raise SystemExit("check_tyopt: fs_buttons.txt has no line 8 with the %d places in order" % n)
if max(len(l) for l in lines) > 1000: raise SystemExit("check_tyopt: a line of fs_buttons.txt is longer than the plugin reads")
tl = [l.split() for l in lines if l.split()[:1] == ["4"]]
if not tl or tl[0][-1] != str(X.SET_BTN): raise SystemExit("check_tyopt: the tyre screen's buttons do not end with the settings button: %s" % tl)
other = [v for l in lines if l.split()[:1] == ["90"] for v in l.split()[1:]]
if str(X.TYOPT) in other: raise SystemExit("check_tyopt: the settings page is listed as a page without a picture")
print("check_tyopt: ok - %d places, %s" % (n, xmls[0]))
