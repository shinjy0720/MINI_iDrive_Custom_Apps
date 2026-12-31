[한국어](README.md) · **English**

# MINI iDrive Deck

A **Korean, MINI GP-style** build and release of the gauge apps (ID6 Apps) for the BMW / MINI NBT Evo iDrive centre screen.
Install it from the 'iDrive gauges' tab of the [MINI Custom App Installer](https://github.com/shinjy0720/MINI_Custom_Installer) app (it downloads this repo's `gauge-*` releases).

- **Current release: gauge-v0.9.45-beta.fullscreen** (2027-01-01, all seven themes: the main menu's album cover in a window of the frame's own shape, 330 across, in the frame's middle - the car does not enlarge a small cover, so a larger box showed a square on a grey plate. Before: gauge-v0.9.44-beta.fullscreen (2027-01-01, the six themes other than GP: the album cover's box 498 -> 744; on the car the cover stood as a square two thirds of the box - a trial whether it now fills the frame. Before: gauge-v0.9.43-beta.fullscreen (2027-01-01, the six other themes: the main menu's album cover cut to each theme's own frame, shaded, in the middle; GP as in 0.9.42. Before: gauge-v0.9.42-beta.fullscreen (2027-01-01, GP theme: the album cover cut to the card and shaded so the title and the artist read, as large as the card (498). Before: gauge-v0.9.41-beta.fullscreen (2027-01-01, GP theme: the album cover a touch up and to the right (x -74, z -168). Before: gauge-v0.9.40-beta.fullscreen (2027-01-01, GP theme: the album cover's sideways number put right - 0.9.39 sent it far too much to the left. Measured again with a photo of the factory place (x -80, z -176). Before: gauge-v0.9.39-beta.fullscreen (2027-01-01, GP theme: the album cover to the middle of the frame, direction and distance measured again from two car photos of 0.9.38 (a larger vertical number moves it up). Before: gauge-v0.9.38-beta.fullscreen (2027-01-01, GP theme: the round album cover to the middle of the frame, a second trial set from a car photo. Before: gauge-v0.9.37-beta.fullscreen (2027-01-01, the small preview's round ground and cover are see-through again: 0.9.36's return to the car's own pictures is undone. Before: gauge-v0.9.36-beta.fullscreen (2027-01-01, the album cover that vanished with a theme applied is back; the realtime screen's home button (buttons first in the screen definition, presses logged); GP theme: a first trial moving the round album cover towards the middle. Before: gauge-v0.9.35-beta.fullscreen (2026-12-31, the home button and tilt-left still went to the realtime screen: the start screen is now the first screen of the definition (the top of the app). Before: gauge-v0.9.34-beta.fullscreen (2026-12-31, the start screen's theme tile showed the applied theme only after a screen was opened and left. Before: gauge-v0.9.33-beta.fullscreen (2026-12-31, back from a deck went to the realtime screen: every screen now hangs under the start screen; gear: asked on MOST (05/00 228) first, iDrive's own value when that gives nothing; what iDrive says for the gear is logged. Before: gauge-v0.9.32-beta.fullscreen (2026-12-31, theme colours also on a car with another iDrive version (colour tables of another length): that car's own table takes the theme's colours by name; the option entries 'gauge layout' and 'settings' open again; a realtime value that stopped answering is asked again after a second; reading fault codes shows reading / failed / read; a record of why tyre values are missing. Before: gauge-v0.9.31-beta.fullscreen (2026-12-31, a car that refused a whole theme ("not for this iDrive version") now gets the theme without the files that do not fit it; 'restart iDrive' also works on a car that tells no gear, when it stands still; the service screen's large 'next service' number no longer runs past its cell - sized for five digits; the 'restart iDrive' button no longer refuses a car standing in P: P alone is enough when the car has not told its speed; a refusal shows the car's gear and speed values; the grey disc behind the main menu's middle frame and the round ground of the preview made see-through in every theme; sport mode's middle frame colour of pink, aqua and ice blue made lighter and clearer; the themes remade from new pictures: background and middle frame of six themes (all but GP); a new **coral** theme (seven themes); every middle frame fitted to the factory frame's size; eight cards on the theme screen - coral installs only when chosen in the latest installer; the factory card shows the car's own background; a 'restart iDrive' button on the theme screen; GP frame without the line under the title; GP's card outline drawn clearly; a try at making the grey disc behind the frame see-through (GP, tailored); the theme tool computes file checksums so installing is fast on cars without a usable cksum; themes also set iDrive's cursor, panel, text and menu-bar colours; each theme has its own middle frame on the main screen - GP card, tailored stitched square, pink cherry blossom, aqua ripples, orange twig ring, ice-blue snowflake; GP has a new background) · based on the original ID6 Apps v0.7.20 · **MINI APPS full screen, not yet verified on a car**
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
