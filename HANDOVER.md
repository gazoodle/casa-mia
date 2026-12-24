# Handover: Casa Mia, for agents joining the work

Where the project stands and how the work is done here, as of 2026-11-30 (`dev` at
2026.11.17-b3; 2026.11.16 released 2026-11-29). **Read this at the start of every
session**, then CLAUDE.md in full; where they disagree, CLAUDE.md wins.

**Keep it under 250 lines.** Every session reads it, so it holds only what every session
needs. A module's detail is in its notes, `docs/handover/<module>.md`: read them before
working on that module, keep them current as the work changes, and give this file a line
only when every session needs it. Replace, don't append: compress old history into a line.
Planned work goes in `BACKLOG.md`. The repo is public: no private details here either (RULE
MINUS ONE). Why: by 2026-11-30 this file had grown to 2,171 lines, about 45k tokens read at
the start of every session, and its own limit was 250 (owner asked for it compressed).

## What Casa Mia is

A Home Assistant **app** (never "add-on") and an **integration**, released together under
one version from one public repo (`gazoodle/casa-mia`): the owner's house system,
generalised for others. Modules, each switched on in the app's Configuration tab (option
keys in brackets; some keep older names). Each module's maturity is defined once in
`app/src/casa_mia/maturity.json`; `tools/maturity.py --update` writes it into the option
descriptions and the docs.

- **Tablet Layout:** a custom Lovelace view type on HA's Sections view, locked to the
  screen's size, with edge panels, layers, garnish, the Over layer and an edit mode. Guide:
  `docs/tablet-layout.md`. Also published by itself as a plugin
  (`integration/plugins/casa-mia-tablet-layout.js`).
- **Cameras, Camera Commander, the compositor, Auto Dashboards** (`compositor_enabled`,
  `camera_dashboard_enabled`): notes in `docs/handover/cameras.md`.
- **Sensor Watch** (Beta), **Love it or Loathe it** (Alpha), **Jukebox** (Alpha) and
  **Dash-Bored** (In development): each its own integration, wholly in Home Assistant,
  importing nothing from `casa_mia`, with no app option, and published by itself (below).
  Notes: `docs/handover/sensor-watch.md`, `love-or-loathe.md`, `jukebox.md`,
  `dash-bored.md`.
- **Topology** (inside `casa_mia`, wholly in HA): the house's rooms and how they join, for
  Dash-Bored. Notes: `docs/handover/topology.md`; brief `docs/design/topology.md`.
- **Guest login** (`guest_login_enabled`): below. Security is by limiting what a code is
  worth (closed, signed out), not by locking HA down; the guide says why (xkcd).
- **Kiosk Satellites** (`kiosks_enabled`): the wall tablets running Kiosk Satellite (REST
  API at kiosksatellite.com/docs/remote-api/): login, backups, proxied admin pages (the
  proxy at `/kiosk/<id>/` adds the app's token), screen thumbnails, **Run everywhere**
  (KS's Quick Controls on every tablet; icons and words are the KS author's, credited),
  and **Remote control** (`modules/kiosks/vnc.py`: the app logs in to droidVNC-NG on the
  tablet and relays it to noVNC in the page, so the VNC password never reaches the
  browser). The tablets themselves: `docs/handover/wall-tablets.md`.
- **Heating Flow card** (`cards/src/heating-flow/`): an animated diagram of a heating
  system. Guide `docs/heating-flow.md`; design `docs/design/heating-flow.html`.
- **Phone and SMS** (`fona_enabled`, FONA GSM gateway, mission critical), **git proxy**,
  **alarm panel** (integration only), **Intercom** and **Protect Talkback** (integration
  only; cameras notes), **kiosk mode**, **firmware server**, **people**, **dashboard
  helpers**.

| Path | What it holds |
|---|---|
| `app/src/casa_mia/` | The app (Python 3.11); `modules/` one package per module. |
| `app/web/` | The admin UI (React), built into `app/src/casa_mia/web/`. |
| `integration/custom_components/` | `casa_mia`, its children and the standalone integrations. |
| `integration/cards/` | Lit cards and the Tablet Layout view, built into `www/cm-cards.js`. |
| `docs/` | User docs: `README.md`, `applets/` (one page per module), `architecture.md` (charter). |
| `docs/handover/` | Agents' notes per module, and `history.md` (what happened to 2026-11-13). |
| `BACKLOG.md` | Planned work, each item dated "asked <date>". |
| `BACKSTORY.md` | The owner's own notes on why this exists. Theirs to edit. |

## The shapes to know before touching code

- **Camera Commander:** app `modules/commander/` (store.Base → live.Live → api.Commander),
  compositor `modules/compositor/` (Generator → PictureServer → Compositor; gatherer Cache →
  Fetcher → Survey → Monitor → Gatherer), card `cards/src/commander/` (base → live → talk →
  card), child integration `casa_mia_commander`. **`placed(cmd, main)`** says where
  everything is in either layout mode: use it, not `commander_layout`, for anything new.
  The Responsive layout's spec is `docs/design/commander-responsive-layout.md`; read it
  before touching the layout.
- **Patches on HA's code** (Intercom, Protect Talkback): on each HA release run
  `.venv/bin/python tools/check_patches.py` (bump first); `CHECKED` in
  `casa_mia/patching.py` lists the releases checked. The Velux startup trial is confined
  to HA 2026.12.0. Check the startup log for patch installation, the setup timing and
  the first rain readings. Remove the trial when HA ships the fix.
- **Jukebox:** adds no media players; every room stays the Sonos entity. Everything the
  page does goes through `feed.do`. Every Spotify Web API request goes through
  `spotify.asked`, which counts it and honours Spotify's waits (kept across restarts).
- **Dash-Bored:** every family gets every capability (owner, 2026-11-17): when one is built
  for a family, add its row to `docs/design/dash-bored-survey.md` and a backlog entry for
  each family that lacks it.
- **Guest login** (`modules/guest_login/`, layered): `common.py` → `signin.py` (HA's login
  flow, 2FA, sessions) → `login.py` (the guest port's pages, opening and closing, the
  audit's `_note`); `codes.py` → `api.py` (`_closed`: rotate, then sign out after
  `GOODBYE_GRACE` 8 s); `reach.py`, `audit.py`, `printing.py`, `page.py`, `supervisor.py`.
  - **Sign-out:** `HA.sign_out` deactivates then reactivates the user (removes its refresh
    tokens, closes its sockets). It follows the login, never an admin.
  - **The goodbye:** `guest-goodbye.ts` (in every page) reads the Access switch's
    attributes and moves the page before the sign-out.
  - **What a guest may ask of HA** is decided in the integration by
    `casa_mia_guest_login/guest.py: is_guest`, never by what a card hides.
  - **Never stored in the audit:** passcodes, codes, secret addresses.
- **One "ask me now" event:** `settings.CHANGED_EVENT` (`casa_mia_settings_changed`); the
  integration answers with `async_refresh`. Reuse it; don't add another.

## The rules that bite

CLAUDE.md has them all. What trips agents here:

- **RULE MINUS ONE:** invent Oak Tree, Barn, 07700 900xxx, 192.0.2.x; "Rosa Place" is the
  screenshot stand-in for the house. Addresses, passwords and tablet details the owner
  gives in chat stay in the scratchpad. Scan the staged diff and the message first.
- **RULE ZERO:** bump first, and only when HEAD holds the current version.
- **Git:** commit only when asked, gated
  (`if .venv/bin/pytest -q > $SCRATCH/pt.txt; then git commit ...`); push only when asked.
- **The live HA box:** read its logs and config shares freely; change nothing without
  agreement. Never print tokens from `kiosks.json` or the VNC password.

## Lessons learned (working practice not in CLAUDE.md)

- **Look for what exists before building** (2026-11-30 review of 2026-11-26 to 29). About
  half of that week's code was written and then replaced: sizes worked out before fixed
  ones (b8 to b15), a clock of our own replaced by HA's 84 minutes later (b23 to b25), one
  card in the last place made a list the same morning. Check HA's own cards and helpers,
  the repo's shared pieces and the owner's rules first; delete what a change leaves unused.
- **A home address is not proof of reach** (2026-11-12). A guest network's firewall passed
  HA's port and not the compositor's 8099, so the Commander's direct picture was never
  answered: a blank card, no error. Since 2026.11.6-b4 no frame in 10 s is a failure
  (`common.ts` `NO_FRAME_MS`), and `route: auto` gives a silent direct address up for HA's
  route (`givesUpDirect`). Both logs name every stream's client address.
- **No filter or opacity on an SVG `<g>` of many shapes** (2026-11-12): the wall tablets'
  GPU paints square black blocks beside its shapes. `views.test.ts` refuses either on a
  `<g>`; on one shape it is fine. How to measure on a tablet: wall-tablets notes.
- **HA's `ha-card` animates everything** (`transition: all 0.3s ease-out`): a size set on it
  from JavaScript is grown into, and a ResizeObserver reports every step. The Commander
  has `transition: none` on its `ha-card` (2026.11.14-b32). When something moves and our
  code doesn't move it, `el.getAnimations()` on each frame names the property.
- **Codex shares this checkout.** Before bumping, check `git status`: don't bump over
  Codex's uncommitted bump; stage only your own files when it has work in progress.
- **Confirm a feature before building** when the owner says so: restate it with your
  choices, and wait. They review UI on the box before the next iteration; change nothing
  while they look.
- **Rename labels, not keys.** Option keys, store keys and device identifiers outlive their
  names. Likewise **don't recreate entity ids**.
- **The restart Repair** reads the loaded version at import, so an entry reload can't clear
  it; it can need a page reload to appear.
- **A page open across an update runs the old cards** until it is reloaded. `connection.ts`
  `offerReload` shows HA's toast; with `unattended` (Dash-Bored) it reloads by itself after
  a minute with no touch.
- **Don't rewrite JSON or YAML through a parser** (`en.json`, `maturity.json`): it reformats
  them. Edit as text, and check the diff of any regex edit.
- **Default-stripping editors:** a saved card keeps old values, so a changed default doesn't
  reach it. The owner's two commander cards still hold `tap_main: live`.
- **`Field` is a `<label>`:** a click on anything non-interactive inside it clicks its first
  button. A field holding several controls takes `group` and is a `div`; a menu's choice
  inside a label prevents its click, as `Select` does.
- **HA's visibility is decided in core since 2026.9:** read a section's `hidden` attribute
  and `section-visibility-changed`, not private methods.
- **`clip-path` makes an element a backdrop root:** a `backdrop-filter` inside it sees
  nothing behind. Clip the blurred element itself.
- **Safari allows about six connections to HA:** another window holding them makes a Save
  hang silently. Read in the Companion app and edit in Safari to keep them apart.
- **Mid-release fixes stay out of `app/` and `integration/`:** `fake_git_host.py` would
  bump on top of the release commit. CI fixes go in `tests/` and `.github/`.
- **Cards copied to the box last until the app restarts** (it restores its bundled
  `cm-cards.js`). Check with `cmp`.
- **Screenshot swap replaces text, not pictures:** swap before drawing a QR code, and turn
  swap off to scan one.
- **Screenshots:** capture the HA app window with `screencapture -l <window id> -o -x` (the
  id from a CGWindowList Swift snippet; it changes when the app restarts), then
  `cwebp -q 82 -alpha_q 100 -resize 1600 0`. Phone shots go in an iPhone frame by a Pillow
  script (rewrite it, or ask to keep it in `tools/`). Check each for real names, and `webpinfo` for
  EXIF or XMP. Decode a QR in a shot with macOS Vision to prove where it points.
- **UI checks without the box:** serve the built page with `make_server` and drive it with
  the Playwright in `../advanced-camera-card/node_modules` (the cached Chromium), mocking
  the API with `page.route`; check a mocked address against the app's own routes.
- **A dialog's size is checked on a phone in the iOS app** before it is called done:
  Playwright's WebKit missed the status bar (the recordings dialog took four builds).
- **A reinstalled app can lose HA's update entity** until the Supervisor integration is
  reloaded or HA restarts: HA's doing.
- **Before claiming something is new,** search HA's frontend (issues, PRs, discussions) and
  HACS's default `plugin` list; the owner asks.

## How to work with the owner

- An expert who works fast. Act, then report briefly; recommend rather than survey. Build
  only what was asked; ideas go into `BACKLOG.md`.
- "App", not "add-on". Nothing only on hover (pages are used on an iPad). Safari hard
  refresh is ⌘⌥R.
- They edit the README and docs alongside you: read a section before replacing it.
- Screenshots: the whole HA window, WebP at 1600 px, into `docs/screenshots/`; for a set-up
  shot give only the steps for it, then stop.
- Reliability work goes one agreed step at a time (`docs/never-silently-stuck.md`).

## The dev loop

- **Deploy:** commit with a bump and keep `tools/fake_git_host.py` running; the owner
  installs the offered update. An integration change needs an HA restart.
- **Cards with no restart:** copy the built `cm-cards.js` to
  `/Volumes/config/custom_components/casa_mia/www/`, hard refresh; `tools/dev_cards` does
  it on every save.
- **Tests inside a real HA lag HA:** `pytest-homeassistant-custom-component` 0.13.375 pins
  HA 2026.10.4, so `tests_ha` can't run on 2026.11 yet; raise `tests_ha/requirements.txt`
  when a 2026.11 release of it appears.
- **The test VM:** a HAOS VM (HA 2026.11.1) that installs Casa Mia from GitHub like a new
  user (ask the owner for its address; token in `~/.config/casa-mia/vm-token`, never
  printed). Drive it with Playwright, logging in by setting `hassTokens` in localStorage
  via `addInitScript`. It holds **an invented house the owner asked to keep**: Sensor
  Watch's helpers and groups, 26 stand-in cameras and three commanders, ZenOS-AI for
  Dash-Bored's agent column. The docs' screenshots come from it: don't clear it. The
  owner has tested the GitHub install there end to end: don't offer it again.
- **The wall tablets:** adb over Wireless debugging from the Mac only, with the owner's
  go-ahead; never online updates or the Play Store. Details in the wall-tablets notes.
- **The Pulls badge** reads `ghcr-stats.json` on the `stats` branch, written daily by
  `.github/workflows/ghcr-stats.yml`. One install is about 5 pulls; each release's
  "Verify public pull" adds 2.

## Where things stand

- **Releases:** 2026.11.16 on 2026-11-29; what each build changed is in
  `app/CHANGELOG.md`, and what happened before 2026-11-13 in `docs/handover/history.md`.
- **Published by itself** through generated mirrors (`tools/mirror.py`, run by
  `release.py`; `docs/design/marketplace-mirrors.md`): Sensor Watch, Love it or Loathe it,
  Dash-Bored, Tablet Layout and Jukebox, all in HACS's default list (merged 2026-11-26;
  Jukebox 2026-11-28). Sensor Watch's phase 5 steps 6 to 8 (testers, clean installs) are
  open. Installing 2026.11.2 or earlier removes Sensor Watch's folder: restore a backup.
- **Built, not yet seen working on real hardware** (try these before building on them):
  - Camera Commander: two taps for a lock or gate (no device), the Zoom stepper (no real
    zoom entity), Around then (not on the box), Talk from the card (the owner's six
    acceptance checks, with talk-to-audible delays), Intercom's `call` command (never ran
    on HA), and how long a 4K clip takes to make smaller on the box (each copy logs it).
  - Jukebox: putting a replaced or cleared queue back, on a real speaker. Replace and
    clear no longer ask first because of it, and the wait its six extra requests add
    hasn't been measured.
  - Guest login: 2FA against a real user, the reach check's fixes, Who's signed in.
  - Sensor Watch's Snooze and Love it or Loathe it's b38 screenshots: see their notes.
- **Never silently stuck** (`docs/never-silently-stuck.md`): one agreed step at a time,
  seen on the test tablet, never redone. Steps 1 to 3 are done; the next is the owner's.
- **Seen often after an update (owner, 2026-11-24):** Jukebox's and Sensor Watch's pages
  and cards stay on "Invalid configuration" until a forced reload. `offerReload` can't help:
  no bundle code is running. Two suspects, unproven: (1) the page loaded while HA was
  starting, before the component added its `cards.js` (the app's kiosk reload, `on_cards`,
  may land a tablet in that window); (2) a new `cards.js` loaded into a page holding the
  old one, where `define` skips existing tags. **Next time** (agreed 2026-11-24): read a
  stuck tablet's console through Kiosk Satellite (`getConsole`) before reloading it,
  against HA's log. If (1), hold the kiosk reload until every component serves its version.
- **Soft launched 2026-10-29** (2026.10.11) to the owner's Gecko integration users: a Share
  your Projects topic
  (https://community.home-assistant.io/t/casa-mia-a-home-assistant-app-that-grew-out-of-my-hot-tubs-reminders/1030841)
  and a reply in the Gecko thread. Feedback comes there and as GitHub issues. The topic
  promises a Heating Flow guide: edit it to link the guide once it's out.
- **Casa Mia is non-commercial, always** (the owner's commitment); the MIT licence stays.
- **Loose ends:** move the card's motion test into the cards' `npm test`; HA warns about
  `via_device` in commanders' DeviceInfo (until 2027.8); the compositor's log lines give
  viewers' addresses only; the Tablet Layout guide's examples.
- **Next:** an unattended run began 2026-12-24: `docs/handover/unattended-run-2026-12.md`
  has its queue and what waits for the owner. Don't build nested sections ahead of HA.
