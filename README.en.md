[한국어](README.md) · **English**

# MINI iDrive Deck

A **Korean, MINI GP-style** build and release of the gauge apps (ID6 Apps) for the BMW / MINI NBT Evo iDrive centre screen.
Install it from the 'iDrive gauges' tab of the [MINI Custom App Installer](https://github.com/shinjy0720/MINI_Custom_Installer) app (it downloads this repo's `gauge-*` releases).

- **Current release: gauge-v1.0.5** (2027-01-02, a 'gauge settings' button on the realtime screen opens a settings screen drawn by us: eight lines - units, warnings, engine type - the nine cells and the 32 values; not yet seen on a car. 1.0.4: a 'tyre settings' button on the tyre screen opens a settings screen drawn by us: five lines - units, model, bonnet stripes, light under the car - and the 62 body colours, chosen with the controller; the old OPTION lists stay. Not yet seen on a car - 67 cursor places on one screen is new. 1.0.3: the MINI APPS start screen shows the car's live values on its top line - gear, speed, revs, coolant, oil - from iDrive's own car data, nothing more is asked of the engine; not yet seen on a car. 1.0.2: touch taken out of MINI APPS - it is worked with the controller. 1.0.1: the themes' globe on the map card fixed; MINI APPS touch switched off until its cause is found. 1.0.0: the first regular version - the same as 0.9.56, only the version changed. 0.9.56: the faint picture in the frame of the themes' MINI Connected card is now fully see-through. 0.9.55: the themes carry the cards' large pictures (CarPlay, MINI Connected, navigation) and the left bar's cursor plate - apply the theme again to see them. 0.9.54: the themes' communication icon is the handset alone, without the speech bubble. 0.9.53: the themes now carry the main menu's seven card icons and the left bar's five - apply the theme again to see them). The release before, gauge-v0.9.52-beta.fullscreen (fixes 0.9.51, where part of the Korean text on the MINI APPS screens did not show. 0.9.51: the themes' sport mode stands apart: a sport background of its own for every theme, a new frame shape for GP, orange and ice blue, a frame colour for each mode - apply the theme again to see it). The release before, gauge-v0.9.50-beta.fullscreen: what is picked in the options shows. Earlier releases: see the [release list](https://github.com/shinjy0720/MINI_iDrive_Custom_Apps/releases).
- Before it: gauge-v0.8.18-beta.miniapps (the four gauges as one app, MINI APPS, drawn with iDrive widgets)

## MINI APPS full screen (gauge-v0.9 and later)
The four gauges plus a tyre screen and a service screen as **one app** that puts one window over the iDrive picture and **draws the whole
screen itself** (no 800 kB image-set limit, no image-number limit, no fixed aspect). iDrive still takes the input: turn to choose, press to
open, OPTION for settings, BACK to leave. Screenshots (made on a PC from the on-car drawing code, example values) are in the Korean README
and in `docs/fullscreen/`.

- Start screen with six tiles and a tall theme tile; inside, one "home" button at the top left (no tabs since 0.9.19: screens are reached through the start screen) with the car's live values under it. The controller's position is drawn as a white frame.
- OPTION: iDrive's own option list per screen (the picture steps aside meanwhile). Tyres: pressure unit (bar / psi / kPa), temperature unit
  (°C / °F), car model, 62 body colours, bonnet stripes, light under the car — saved in `/var/opt/hmi/data/ID5/MINIApps.car`.
- Service: the car's service intervals and the odometer, **read only**; "read again" after a workshop reset.
- Safety: the picture is up only while the app's page has the focus, never in reverse gear; it hides itself after 1 s without the plugin's
  signal. Nothing is written to the car (MOST Get and UDS 22 only).
- Not yet seen on a car: the window itself, focus / cursor events, the option list, touch, the tyre function numbers and layout, the service
  interval layout.
- Logs (kept across a head-unit restart since 0.9.5; the installer's "full-screen logs" button collects them):
  `/var/opt/hmi/data/ID5/MINIApps.host.log`, `.screen.log`, `.vehicle.log`, `.carinfo.log`.
- 0.9.5, after the first car (no picture, a flickering screen, a head-unit restart): the window and layer-manager steps now follow the
  original full-screen apps' sequence (window group, set up once the layer manager has the surface, no input, placed directly in front
  of the iDrive picture only); the picture comes up on focus only (iDrive also reports a page as visible when it is merely a preview).
- Code (on the `fullscreen-gp` branch, PR #37, until it has been verified on a car): `native/src/plugins/mini_apps.cpp`, `native/src/tools/miniapps_screen.c`, `most_vehicle.c`, `car_info.c`, `native/src/fullscreen/`,
  `tools/fullscreen/`, `tools/gauge/fs_xml.py`. No code or art from other projects' restricted-licence apps was used — facts about the head unit only.

## iDrive screen themes (gauge-v0.9.17 and later, not verified on a car)

The MINI APPS "theme" screen replaces the car's own iDrive pictures (two backgrounds, two status-bar strips, icons, the
colour-world previews) with one of six themes: GP, tailored, pink, aqua, orange, ice blue (the last four are the spring, summer, autumn and winter pictures); the installer puts only the chosen themes on the car and the screen shows only those. The instrument cluster is not touched.
`mini-theme-qnx` (`native/src/tools/mini_theme.c`) does the writing: the factory picture is saved once, every write goes
through a temporary file and is read back, any failure puts everything back, and three iDrive starts in a row that do not
last a minute after a change restore the factory pictures by themselves (the method of ID6 Apps' deck-accent-qnx, MIT).
A picture of another size or kind than the car's is refused before anything is written. One theme is one file
(`themes/<theme>.mth` and `themes/<theme>.icons.mth`, made by `tools/theme/make_themes.py`, the same bytes every release so the installer sends only a file that changed). Test: `sh native/tests/test_mini_theme.sh`.

## Apps up to 0.8 (4 gauges + ambient, iDrive widgets)
- Live gauges (BoostDeck)
- Shift gauge (ShiftDeck)
- Launch / acceleration timer (LaunchDeck)
- Engine fault codes (EngineCodes)
- Ambient lighting (MINIAmbient) — since gauge-v33, a plugin of our own (below)

The screen background and the boxes are transparent, so the iDrive theme background shows through (one theme) — release file `MINI-iDrive-Gauges-KO.zip`.
`MINI-iDrive-ID6Apps-EN.zip` is the whole original, in English, unchanged.

## Screens (gauge-v17, example values — transparent, so the iDrive theme background shows)

| Screen | |
|---|---|
| Live gauges — bars | ![](docs/screenshots/boost-bars.png) |
| Live gauges — dials | ![](docs/screenshots/boost-dials.png) |
| Shift gauge | ![](docs/screenshots/shift.png) |
| Shift gauge — shift alert | ![](docs/screenshots/shift-alert.png) |
| Launch timer — ready | ![](docs/screenshots/launch-ready.png) |
| Launch timer — new best | ![](docs/screenshots/launch-best.png) |
| Engine fault codes | ![](docs/screenshots/codes.png) |
| Ambient lighting (gauge-v35) | ![](docs/screenshots/ambient.png) |

The pictures are made by `tools/gauge/preview.py` from the release package's real screen XML and images (the title bar and text imitate the iDrive). The screens are in Korean.

## Ambient lighting (MINIAmbient)
A screen to pick an RGB colour for each slot of the F56 LCI (2021+) ambient light's 12 colours — **6 lounge colours (MID, GREEN)** and **6 sport colours (SPORT)**, chosen with the roof toggle.

- Top: lounge / sport groups. Top right: the slot picked now.
- Left: a preview of the round centre-display ring + colour code (HEX) and RGB numbers.
- Right: red, green and blue — **−5 · − · + · +5** (steps of 1 and 5, controller or touch); the bars show the value. gauge-v48 removed touching the bars (156 invisible buttons) — over the per-screen button limit, every button after them stopped working (car, 12/22).
- Bottom: toggle slots 1–6 of this group, 'original' (this slot's stock colour), 'apply'.
- The picked colour tints the ring, the selected group button, 'apply' and the title line (dark text on light colours). The iDrive cannot draw at run time, so colour images are pre-drawn with 4 levels per channel (64 colours; the image pack must stay under 800 kB to show in a car, gauge-v40) — you see the nearest colour, the numbers are exact.
- Probe `ambient-bdc-qnx` (same package, read only): run on the head unit by the installer's 'Read BDC and head unit' and 'roof toggle test' — reads BDC coding with UDS 22 through the head unit's MOST diagnosis tunnel (`ambient-bdc-qnx`), or logs MOST C0.0A changes (`ambient-bdc-qnx watch`). Code `native/src/tools/ambient_bdc.c`, tunnel `native/src/most/` (ID6 Apps, MIT).
- Saved in `/var/opt/hmi/data/ID5/MINIAmbient.prefs` (kept for next time).

**Status (12/22)**
- 'Apply' does not write to the car's lights yet: it only leaves a request file `/var/opt/hmi/data/ID5/MINIAmbient.apply`.
- **The BDC colour table is located** (F56 BDC, CAFD 000017BE v083/085 — matched against a user's real coding and the [OpenCAFDMap](https://github.com/shamair28/OpenCAFDMap) (MIT) name table):
  - `AMBIENTE_MODUS` = block 3070 byte 107 (factory 06 RGB mit Toggle → with 07 RGB Layering mit Toggel the toggle uses the table's RGB)
  - 3076 LciMasterColor = RGB of the 12 toggle slots: slots 1–10 start at `(n−1)×21` with GROUP_0, then LAYER_1–6 (3 bytes each); slots 11 and 12 have GROUP_0 at 210 / 216 and LAYER_1 at 228 / 240
  - Confirmed in a car with BimmerUtility: MODUS 05 + RGB in slot 9 changes the light
- gauge-v45: the probe reads 3070–3076 first — checking whether the BDC can be read through the head unit's MOST diagnosis tunnel.

**Next steps**
1. Check with the installer's 'Read BDC and head unit' that 3070 and 3076 can be read from the head unit.
2. If so, 'apply' = back up the original values → write the 12 slots' RGB + MODUS 07 → read back to confirm; 'original' = write the backup. From the iDrive screen, no adapter.
3. Lay the screen out as toggle slots 1–12 instead of lounge / sport groups (once a car shows how many slots 07 cycles through).

Parts: `tools/ambient/ambient_layout.py` (layout, image numbers), `ambient_art.py` (images → `MINIAmbient_Pics.zip`, run locally and committed), `ambient_app.py` (manifest and screen XML, CI), `native/src/plugins/ambient.cpp` (the program).

## Parts
- `tools/gauge/build.py` — builds the package from the original release zips (CI)
- `tools/gauge/gp_xml.py` — turns the screen XML into the MINI version (screen buttons, MINI gauge list, tidied settings)
- `tools/gauge/gp_art.py` — makes the GP images (run locally, committed to `tools/gauge/art/`)
- `tools/gauge/translations.json` — Korean screen text
- `tools/gauge/check.py` — checks the package (actions, models, image numbers, image sizes, the Korean programs included) — in CI before a release
- `tools/gauge/preview.py` — README screen pictures
- `native/` — the Korean gauge programs (original source changed, built with clang, `native/README.md`)
- `.github/workflows/gauge-release.yml` — manual run, tag `gauge-v<number>`. On a pull request it only builds and checks (no release) — merged when green
- `tools/preflight.sh` — local check (native build; package build and check when the original can be downloaded)

## Credits
Original: [ID6 Apps](https://github.com/inotbarnacle/ID6_apps_prerelease) (inotbarnacle), MIT. The four apps' programs (.so) are rebuilt from changed original source (`native/`);
the diagnostic job programs (-qnx) are used as they are.
BDC coding item names and positions: facts only from OpenCAFDMap (shamair28, MIT) — no BMW CAFD files or contents are kept in this repo.
