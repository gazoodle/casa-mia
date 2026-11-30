# Cameras, Camera Commander, the compositor and Auto Dashboards: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


The old Camera Dashboard was split three ways (2026.10.4). Option keys didn't change;
labels did: `compositor_enabled` is **Camera Commander**, `camera_dashboard_enabled` is
**Auto Dashboards**, and Cameras is on when either is.

- **Cameras** (`modules/cameras.py`, `cameras.json`): each camera's channels, motion sensor,
  motion detection switch, thumbnails and a live view dialog. Saved at once.
- **Camera Commander** (`modules/commander/`: store.Base → live.Live → api.Commander,
  `commanders.json`): saved straight to live; writes `compositor.json`. Track motion has
  **Never takes over** (`motion_ignore`). Arrange… was removed in 2026.11.5-b4 (owner,
  2026-11-11: it didn't work); the panels are set by hand. Its code is in git before then.
- **Compositor** (`modules/compositor/`: Generator → PictureServer → Compositor; gatherer
  Cache → Fetcher → Survey → Monitor → Gatherer): draws each commander as one picture from
  go2rtc streams. **Memory** (2026.11.17-b4, `compositor/budget.py`): every decoder
  (reader, the survey's decode of a camera's own channel, a clip made smaller) holds its
  share from one budget (a quarter of the box, a tenth kept free) through a `with`; one
  that doesn't fit fails with a MemoryError, its channel on `_no_stream` (`_short_of`),
  and the monitor sheds the largest reader while the box is under the floor. The survey
  probes the other channels (`streams.probe`, nothing decoded). Why: an ODROID-N2+ (4 GB)
  was killed by its kernel seconds after start (2026-11-30); a 4K H.265 decode measured
  113–217 MB, a probe 3 MB, a 4K clip made smaller 491 MB. `run.sh` sets glibc's
  `MALLOC_ARENA_MAX=2` and `MALLOC_MMAP_THRESHOLD_` so freed frames go back (not measured
  on Linux yet: the log's memory lines will show it).
- **Auto Dashboards** (`modules/auto_dashboards/`: Base → Backups → Deploys →
  AutoDashboards): a draft built from the other pages, deployed as the camera dashboard.
  It makes a live page for each camera and no page for a commander (owner, 2026-11-23,
  b8). Why: a new user took the generated commander page (one picture with a base64 tap
  zone over each tile) for the way to show a commander. A commander goes on a dashboard
  as its card; `docs/how-to/commander-on-your-home-page.md` is the worked example.
- **Checking the patches on each Home Assistant release** (2026.11.14-b20): Casa Mia
  Intercom and Protect Talkback patch HA's go2rtc, camera and Protect code. The releases
  they were checked on are `CHECKED` in `casa_mia/patching.py` (2026.11.0 to 2026.11.3);
  outside it each logs a warning. When HA releases, run `.venv/bin/python
  tools/check_patches.py`: it compares the files they reach into (its `FILES`) with the
  newest checked, records the new release when nothing changed, and otherwise prints the
  diff to read against the two `patches.py` (`--accept` records it). Bump first. The
  test harness lags: `pytest-homeassistant-custom-component` 0.13.375, the newest on
  2026-11-27, pins HA 2026.10.4, so `tests_ha` can't run on 2026.11 yet; raise
  `tests_ha/requirements.txt` when a 2026.11 release of it appears.
- **The card place** (2026.11.14-b19, owner's family asked 2026-11-26; spec: "A place for
  a card, and less important cameras" in `docs/design/commander-responsive-layout.md`).
  A Responsive commander's `card_place` (one option in `layout.json`) keeps the last
  cell: both solvers take it out of the room for tiles and count it as filled, and give
  its place as `card` in their answer and in `placed`. The compositor draws nothing
  there. The card's `card:` (one Lovelace config, YAML in the editor's Last place
  section) is made by HA's card helpers and kept between redraws
  (`commander/place.ts`), and drawn over the cell. Decided by the owner: one card, so
  four buttons are HA's grid card; drawn by the card, not the compositor; cards of our
  own (a clock) go in the same way later.
  - **Seen on the test VM (2026-11-27):** it works; HA's clock card fits the place and a
    grid of four HA button cards is cut off at half its height (figures in BACKLOG).
  - **Casa Mia Clock and Casa Mia Buttons** (b23, `src/clock/`, `src/buttons/`, in
    `cm-cards.js`). Since b25 the clock is HA's own clock card (`createCardElement`, type
    `clock`, the card's config passed through) and its editor HA's clock editor, so it
    has all of HA's options; the card scales it whole into its place with one transform,
    measured by a ResizeObserver (the owner's exception to fixed sizes, CLAUDE.md). b23's
    own drawing had a fraction of HA's options and was replaced the same day.
  - **Clock faces of our own** (2026.11.16-b2): `clock_style: kitchen` is drawn by
    `kitchen.ts` (one static SVG frame; each hand its own element turned by a CSS
    animation, as HA's hands are; shadows as blurred copies in a wrapper that doesn't
    turn), with the shapes in `face.ts`. HA's analogue clock is still made out of sight
    for its grid sizes. The editor (`editor.ts`) draws HA's clock editor out of sight
    (given Kitchen as Analog, since HA's editor rejects other styles) and takes its form:
    the `ha-form`'s `schema`, `computeLabel` and `computeHelper`. It then draws the form
    with the style row as a select, and shows only Kitchen's rows for Kitchen (rules in
    `common.ts`). If a later HA's form can't be taken, it shows HA's editor and says so.
    Seen on the VM (HA 2026.11.1) in light and dark, in a commander's last place, and the
    editor switching styles by real clicks.
  - Buttons are `pills.css` chips in a CSS grid; a tap fires `hass-action`, so
    HA runs it. Its editor is ha-form's object selector with `multiple` and `fields`. Seen
    on the VM in the place at 1280 x 800 and 393 x 852; a real tap on a chip there
    navigated.
  - **A list since b21** (`cards`; b19's `card` read as a list of one, `place.ts:
    cardsOf`): each in HA's `hui-card`, which sets `hidden` by its Visibility or the card's
    own wish, and one CSS rule shows the first not hidden. Edited by
    `cards-editor.ts` (`casa-mia-cards-editor`, any list of cards), with HA's card picker,
    card editor and `hui-card-visibility-editor`, loaded by `ha.ts: haCardEditors`. Three
    traps found on the VM (HA 2026.11.1): the conditional card HA makes is defined later,
    so ask `customElements.get("hui-conditional-card")`, not its element's constructor;
    HA's editors take localize and formatters by Lit context, so anything drawing them
    must be inside `<home-assistant>`; and `hui-card-element-editor` takes `value` by its
    own setter, so draw it only once defined, or its config is lost.
  - **Next:** less important cameras (BACKLOG, same spec): the solver run twice.
- **Detections and their clips** (spec agreed 2026-11-27:
  `docs/design/commander-detections.md`, built a step at a time, stopping after each).
  Step 1 in b22: the Main camera select's `detections` (`casa_mia_commander/detections.py`),
  found by the motion tracker's `refresh`, which since b22 also runs on the entity
  registry's events, so a new motion sensor is found at once too. Step 2 in b24: the
  chips (`commander/detect.ts`) in the main camera's caption (`live.ts`), which the card
  now always draws, over the tap zones; the picture is asked with `?main=card` and leaves
  the main name and clock out, and the card's clock is `caption-clock.ts` (owner's
  decision, in the spec). The owner saw a chip on the box (2026-11-27). Step 3 in b27:
  the recordings dialog (`clips.ts` fetching, `clips-dialog.ts` the element), opened by
  the name or a chip where `FOLDERS.offered` (a Protect camera whose device has a folder,
  looked up once per page load); otherwise a chip passes the main tap on. b30, after the
  owner used it (spec, "After use on the box"): not for guests (`isGuest`), a latest
  chip while nothing is current, and the dialog one size filling the screen, list beside
  the preview in landscape, tiles or rows (`clips-styles.ts`), fetching on at the list's
  end until 7 empty days. b33 and b35: the preview at the camera's shape, the dialog's
  landscape height worked out from its width and that shape, clear of an iPhone's safe
  areas, tiles 96 px. b35: `casa_mia_commander/fired.py` gives the card the times
  Protect's entities lose in a restart (fixed upstream in HA 2026.12; remove then,
  BACKLOG). Dialog sizes were checked in Playwright's Chromium and WebKit against a
  stand-in page, which missed both the phone's status bar and the b33 collapse on the
  owner's Mac (never reproduced): check a dialog on a phone in the iOS app before calling
  it done. Seven hand-rolled card dialogs: BACKLOG, "One dialog for the cards".
  2026.11.16-b1: **a smaller copy** for a device that can't decode a clip (the wall
  tablets can't take Protect's full-size H.265: settled by the owner, 2026-11-27, don't
  re-diagnose; only after the error, with a callout, owner 2026-11-28). Card:
  `clips.ts` `afterFailure`, `smaller`, `needsSmaller` (per camera, with the user agent);
  integration `casa_mia_commander/clips.py` (websocket `clip_copy`, guest check
  `guest_login/guest.py: is_guest`, relay view with Range); app
  `compositor/clips.py` (read `/compositor/clip`, PyAV to 720p H.264, served at the
  compositor's `/clips/<key>.mp4`). Spec: commander-detections.md, "A smaller copy".
  **Worked on the box and a wall tablet** (owner, 2026-11-28: "worked perfectly"), so the
  Linux PyAV wheel's x264 and the Supervisor proxy passing
  `/core/api/unifiprotect/video/…` are proven. How long a 4K clip takes on the N150 is
  not recorded yet (each copy logs it).
  b6: a guest's own recordings (since sign-in, at most 24 h, while a code is open).
  b8: **Around then** (owner chose Casa Mia's own log over Protect's internals,
  2026-11-29): `casa_mia_commander/incidents.py` notes each Protect event entity fire
  (`.storage/casa_mia_commander_incidents`, a week; ws `casa_mia_commander/incident`,
  not for guests), and `clips.ts` `around` plus the dialog's line. Not yet seen on the
  box; spec section "Around then" in commander-detections.md.
- **A closer look at the full screen** (b29, `docs/design/commander-zoom.md`):
  `commander/closer.ts` (`Closer`, on the card) enlarges the `.closer` element inside
  `_full`'s `.seen`, writing its transform directly; the card redraws only when the chip's
  text changes. The maths is `src/zoom.ts`, shared with Dash-Bored's photograph. The
  enlargement is a lease (`CLOSER_MS`, 60 s), and `asked` scales the place given to
  `liveNow`, so a larger channel is chosen. "Zoom" stays the lens's word. The owner tried
  it on 2026-11-27: a pinch in Safari on an iPhone and the wheel on a trackpad work, and an
  old tablet with the largest channel seems fine.
- **A live stream belongs to its channel, not its `<video>`** (b31, `live.ts:
  followLive`). The main area and the full screen draw their own `<video>`s, so opening
  full screen used to end the playing stream and start one from nothing: 5 to 10 s of
  black on the box. A WebRTC session with frames now moves its `MediaStream` to the new
  element (`Session.move`), so `livePlan` keeps it shown while a better channel starts
  hidden. HLS still starts afresh. Every first frame is in HA's log with how long it took
  (`live_report` "started").
- **The caption says live with pills, not words** (b37, owner's design, 2026-11-27): the
  name alone, then a LIVE pill (DELAYED over HLS) and the channel as rising bars
  (`pills.ts: tierBars`, `.cm-bars` in `pills.css`; cheatsheet `cam-live`, `cam-tier`).
  Since b38 every pill and chip in the caption is as tall as the name as a pill
  (`--cm-label-size` × 1.4) and in the controls' colours at the camera's
  `controls_at.opacity` (`--cm-chip-alpha`, default 45 since b38, was 60; owner: "more
  transparency"), in `styles.ts`, which must out-rank `pills.css` as the card loads
  PILLS after its own styles. The wrapper is `.playing`, as
  `.live` is the `<video>`'s class. The bars are whole-pixel paths with `crispEdges`
  (outlines are the inner box cut out, never a stroke), seen sharp at 1, 1.0625 and 2.
- **The card's controls bar** (`integration/cards/src/commander/full.ts`, 2026.11.14-b8):
  the card's own buttons, the camera's controls, then its PTZ presets (each the call the
  app built, `cameras.py` `preset_calls`, in the card's data as `cameras[e].presets`). Up
  to `PRESETS_INLINE` (3) are buttons; more are behind a PTZ button that opens a second
  `.controls-line` on the picture's side of the bar. The pills are the style guide's chip
  at the height set: the proportions are once, in `app/web/src/cameras/controls.ts`
  (`PILL`, `controlsStyle`), for the card and the Cameras page's preview.
- **Sizes over a camera are fixed** (2026.11.14-b16; owner, 2026-11-26; the rule is in
  CLAUDE.md, "Sizes are fixed CSS px"). b8 to b15 worked them out (a share of the place,
  clamps, a square root, a mouse case, then power curves fitted to 23 tuning records).
  The fitted exponents were 0.12 to 0.39, close to a constant, and the owner pointed at
  KNX Pi's copy of `pills.css`, right on every device with no sizing code. Don't bring a
  worked-out size back.
  - **Names:** `labels.json` `name`: tiles 11 px, main 14 px (`nameSize`/`name_px`, the
    same sum twice); `labels.tile_scale` and `main_scale` are a % of them (older
    `tile_size`, `tile_share`, `main_size`, `main_share` converted in `commanders_of`).
    The numbers are mine, from the records' small-tile and mid-range choices; the owner
    has not seen them.
  - **Controls** have the style guide's `cm-chip` size, font and shape (`full.ts`) in
    their own colours: white on black at the camera's `controls_at.opacity`, the active
    colour at it while on (owner, b17: "just the size, font and shape"). They always keep
    their names (owner: a name is more to hit than an icon). Only the PTZ presets give
    way (`foldPresets` in `controls.ts`, from estimated widths); the bar is one line and
    the presets or the zoom's stepper one more, as before b16. `CHIP` and `ROOM` in
    `controls.ts` are the chip and the room round it in numbers, for `foldPresets` and
    the Cameras page's preview only. Room: 5 px between chips (tap areas meet half-way,
    44 px across the bar, but half-way to a line opened beside it:
    `tests/test_commander_tap_areas.py` checks every chip's face is its own), 22 px at each end of the edge (owner: Full at the top of a
    wall tablet's frame was missed for the button under it). The card's Full screen
    button is named Full (owner: not the longest name). A saved `size` is dropped by
    `controlsAt`. Down a side on a phone, seven chips run past the place's foot: not
    handled.
  - **Two taps** (b18; owner, 2026-11-26): a control's `confirm` from the Cameras page,
    else `guardedKind` (`controls.ts`, the one rule Dash-Bored's `house.ts` uses too).
    The first tap arms (`card.ts` `_armed`, a lease of `ARMED_MS`, keyed by `armKey`:
    entity and state); a capture-phase window click anywhere but on that button
    disarms. The camera dashboard's tiles and Dash-Bored's camera clippings don't read
    the tick yet. **Not seen** on a device.
  - **The motion dot** is half the tile names (`dotSize`); the editor's Size is gone.
  - **Zoom** (b9; owner: always one Zoom button and a stepper, not a slider): a second
    line (Out, level, In, Reset) as PTZ has. `zoomOf`/`zoomStep`: a tap is a tenth of
    the range; a level asked for is a lease (`ZOOM_PENDING_MS`). **Not seen** with a
    real zoom entity.
  - **The clock** is drawn beside the main name only while the main camera is not live
    video: by the card since b24 (`caption-clock.ts`), by the compositor for anything
    that doesn't ask `?main=card`. It has no settings of its own.
  - **The debug box** (`debug.ts` `debugBox`): with a commander's debug on, the card
    gives where it is, the picture asked for, the places and each size in use. Its EDIT
    and RECORD (b12 to b14), which set sizes by hand on a device and logged them, and
    the `&tile=&name=` picture parameters they used, were taken out in 2026.11.17-b3
    (review of 2026-11-30): fixed sizes left them nothing to do. Don't bring them back.
  - **A kiosk's page zoom** (2026.11.14-b18): the large wall tablet's kiosk zooms pages
    1.6x, which shrinks the window and leaves devicePixelRatio at 1.0625, and the
    browser's full screen drops it. `ha.ts: pageZoom` sees it as a window the screen's
    shape but smaller. `screenRatio()` (ratio × zoom) sizes the picture and the live
    channel, so both are sharp. Where zoomed, Full fills the window (`card.ts: toScreen`,
    `:host([filled])`) instead of asking the browser, so the zoom stays. Not seen: a
    kiosk that keeps a status bar (another shape). Since b19 it fills the window too
    wherever `canFill()` is false: the HA Companion app on iOS (iPad included) has no
    page full screen. The iPhone's video-player fallback (`playFull`) is gone.
  - The docs' screenshots (`cameras-controls.webp`, `commander-controls.webp`,
    `commander-names-settings.webp`, `commander-full-screen.webp`) show the old look.
- **A stale picture gives way** (`Cache.pick(camera, channel, stale)`, 2026.11.14-b8): one
  older than the commander's `stale` seconds is replaced by the camera's newest channel
  (its tile's), so a camera chosen as main doesn't start with last night's picture. No
  extra fetching: RULE FOUR.
- **Responsive solver:** `BLOCK_OVER` (5 per mille) lets a block of cells shortened to
  the crop limit pass (2026.11.14-b8). Trying more cell shapes was measured and made
  layouts emptier: don't.
- **Integration:** each commander is a device with a Main camera select and a Track motion
  switch (`motion.py`). The device keeps its old identifier (`DEVICE_KEYS` in
  `sensor.py`); the old `/camera-dashboard/` paths still route to `/commander/`.
- **The card** draws the motion dot in CSS (`motion.ts`). Its editor strips defaults, so a
  saved card holds only what was changed. After an app restart it starts a fresh stream by
  itself (each view carries `run`, and the app fires `casa_mia_settings_changed` 2 s after
  starting).


## Where things stood on 2026-11-30 (from HANDOVER)

- **Never silently stuck: go one step at a time** (2026-10-12). The owner wants it slow and
  methodical: one agreed step, built, recorded in `docs/never-silently-stuck.md`, seen on
  the test tablet, never redone; nothing planned beyond it; analyse before code, change
  nothing while investigating. Steps 1–3 done. Step 3 (2026.11.2-b22, 2026-11-10) is the
  first three rungs of the camera ladder for the Commander's main camera, built on the
  owner's "get on with it" and not as a step agreed beforehand. Its card bundle was copied
  to the live box that day; **what the wall tablets show hasn't been reported yet**, and
  its `live_report` websocket command has never run on HA. The next step is the owner's.
- **Talk from the Commander card** (2026.11.2-b2, 2026-11-05): `commander/talk.ts`, a
  layer over `live.ts`; the card was split into base → live → talk → card. Built and
  unit-tested, **not yet tried on hardware**: the owner's six acceptance checks (two
  tablets and the iPhone) are still to do, with measured talk-to-audible delays.
- **Intercom and Protect Talkback moved in** (2026.11.2-b20, 2026-11-09) from the owner's
  separate intercom repo (its `intercom_talkback`, up to 2026.11.1-b11; that repo's app
  was only an installer, so nothing of it came over). Split in two children, each
  following an integration-only app module as `alarm` does:
  - `casa_mia_intercom` (module `intercom`): the calls and the WebRTC offer/close
    patches. A doorbell is any device with a doorbell event entity and a camera, found
    in the entity registry (reloads when one comes or goes), so it no longer knows about
    Protect. Entities are keyed by HA device id. Its `call` websocket command (the
    timer) has **never run on HA**.
  - `casa_mia_protect_talkback` (module `protect_talkback`): one entry per console, the
    go2rtc config and stream patches, the two-way flag, `talk.py` (must stay
    executable; a test checks). Delete it when go2rtc PR #2340 and HA's UniFi Protect
    two-way audio land (BACKLOG).
  - Shared: `casa_mia/patching.py` (Patches: apply, put back, Repair on failure; and the
    refusal to set up beside an enabled `intercom_talkback` entry). Brands from
    `tools/brand_children.py`.
  - **Cutover on the live box:** leave the old app and integration installed with its
    entry disabled until these are proven, then remove them.
