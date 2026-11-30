# What happened, to 2026-11-13: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


- **2026-11-13: Dash-Bored started** (2026.11.8-b1): seventeen mock-ups, then the Gazette
  as a real integration. b2 to b4 the same day made it fit the owner's house and added
  the report on what the house is missing. See its section above.
- **2026-11-13: Love it or Loathe it built** (2026.11.7-b2, reworked to b5 the same day as
  the owner used it; its page in Casa Mia in b6). See its section above. Left for later in
  BACKLOG: the page's song rows and "who would take this", the thumbs card, the fade,
  and the house's own radio station as one of its stations.
- **2026-11-11: the Camera Commander's Responsive layout is specified, not built**
  (`docs/design/commander-responsive-layout.md`, agreed by the owner): a second mode
  beside today's (now called Fixed), in which the layout is worked out for each size from
  the camera list and a few limits. Read the spec before touching the commander's layout;
  its order of work starts with a draggable stage on the editor, for Fixed.
  - **Step 1, the stage, is built in 2026.11.5-b5** (not committed, not on the box):
    `app/web/src/commander/stage.tsx` lays the commander out in the browser with the
    cards' `layout.ts` and the page's thumbnails, at a size dragged by a corner handle;
    `integration/cards/src/measure.ts` gives the facts under it. Seen in headless
    Chromium against a mocked API with an invented commander (the handover's "UI checks
    without the box" recipe; the API's addresses end in a slash, so mock with a regex).
    Not seen with real cameras, by touch on an iPad, or in Safari.
  - **Step 2, the solver, is built in 2026.11.5-b6**: `responsive()` in
    `modules/compositor/responsive.py` and `integration/cards/src/responsive.ts`, whole
    numbers only, checked against `tests/responsive_cases.json` (write it again with
    `PYTHONPATH=app/src:tests .venv/bin/python tests/test_responsive_cases.py`). Its
    options and defaults are `layout.json`'s `responsive`. Nothing calls it yet. Building
    it changed seven points of the spec, which the owner agreed; they are listed there
    and hold over the text above them.
  - **Step 3, drawing it, is built in 2026.11.5-b7** (not committed). A commander has
    `mode` (`fixed` or `responsive`) and `responsive` (its `cameras` and limits); both
    modes' settings are kept. **`placed(cmd, main)`** (`compositor/drawing.py`, and
    `integration/cards/src/placed.ts`) says where everything is in either mode, and the
    picture, the channel choice, the camera dashboard's zones, the card and the page's
    stage all read it: use it, not `commander_layout`, for anything new. Nothing on the
    page sets the mode yet (step 4), so it was seen only on the stage against a mocked
    API with `mode` set by hand, and in tests. The card over a Responsive picture has not
    been seen in a browser.
  - **Step 4, the editor, is built in 2026.11.5-b8** (not committed):
    `app/web/src/commander/responsive.tsx` (the cameras, the limits, the edges as chips,
    Reset to defaults), the Layout switch in `editor.tsx`, and the stage saying which
    limits gave way and which cameras have no room. Driven in headless Chromium against
    a mocked API: switch, slider, edges, reset, save, and back to Fixed. Not seen with
    real cameras. Step 5 is what a tap on "+n more" does.
  - **2026.11.5-b9** (owner, 2026-11-11, after seeing b8 on the test tablet): a cell
    where two edges meet is the *later* edge's (`_cells` and its twin), so spare cells
    are in the picture's corner, not between the strips. The owner turned down corners
    as items in the edge list (YAGNI). The stage lists the sizes on screens now
    (`drawnAt` in `stage.tsx`, from the compositor's status, read once on opening).
  - **2026.11.5-b10** (not committed): each commander's `labels` (options once, in
    `labels.json`, not `layout.json`, which Sensor Watch's cards bundle): font, sizes, colours, bar/pill/none, and where
    the card's Talk chips go. `compositor/labels.py` draws the names; the card and the
    stage draw theirs from `cards/src/labels.ts`. The three DejaVu fonts live once, in
    `casa_mia/www/fonts` (the compositor reads them from the bundled component, the
    card from HA, the page from `api/compositor/font/<file>`). Seen in headless
    Chromium against a mocked API; **the card's caption and Talk chips are not seen in
    a browser**, and nothing is seen on the box. Lesson: b9's "On screens now" asked
    for `status` where the status is the API's root, and the mock had the same wrong
    address, so it passed; check a mocked address against the app's own routes.
  - **2026.11.5-b11** (not committed; the owner's notes on b10): pills have rounded
    ends and one height for their size (`labels.py` `name`, the card's `.caption.pill`,
    the stage's CSS); `talk_status_x/_y` and `talk_buttons_x/_y` nudge the Talk chips
    (`labels.ts` `nudge`); and the stage had an older `.main span` rule holding the
    main name at 14 px. Lesson: measure each setting in the browser at more than one
    value; b10's check only looked at one.
    Also in b11: the stage names the camera cropped the most (`lostBy`, `shapeName` in
    `measure.ts`), says when Show whole changes nothing, and lays the compositor's
    picture of the main camera's medium or high channel over its thumbnail.
  - **Looked into and not a fault (2026-11-11):** the owner saw no change between Crop
    to fill and Show whole with one camera as the main one. Read from the live box's
    state: that camera's recorded shape matches every one of its channels, so the
    recorded shape is right. The stage shows the commander's main camera *at start*, not the one now
    chosen on a tablet, so a 16:9 start camera shows no change; the stage now says so
    by name. Not seen failing on a tablet. Also in b11: the stage takes its first
    camera when none is set at start (empty main area since b5), and the Camera
    compositor page's sections fold (`compositor/fold.tsx`, kept per browser).
  - **2026.11.5-b12** (not committed): a commander's `main_keep` (one of nine places,
    the Over layer's anchor names; `labels.json` `picture`) is where a cropped main
    camera is cropped about: `labels.py` `keep` (Pillow's centering), `labels.ts`
    `keepPosition` (object-position) for the card's live video and the stage. One
    value for all modes, tiles stay centred; per-camera alignment was talked of and
    left (owner, 2026-11-11). "Re-lay out for its shape" is now "Fit the layout to
    it", which changes `layout.json` and so Sensor Watch's card bundle and version.
    `NinePoint` is new chrome (`controls.tsx`), not yet on the chrome cheat sheet.
  - **2026.11.5-b13** (not committed; the owner's phone showed tiles on all four
    sides and "+6 more" top right): the solver's fallback no longer keeps edges that
    found no fit (both engines; `STRIP` and the "phone's strip" cases in
    `tests/test_responsive_cases.py`), and a Responsive card in a column under 500 px
    takes the room below it (`columnHeight` in `commander/common.ts`). Still open: at
    a boundary the same CSS space lays out differently at 1x and 3x (the "phone's
    strip, 3x" case fits where 1x gives way), as the arithmetic is in device pixels.
  - **2026.11.5-b14** (not committed): the stage's sharper main picture asked for the
    medium channel, whose cache entry is the "(Waiting …)" placeholder unless a watched
    commander has fetched it. It now asks `thumb/<camera>?largest=1` (`cache.largest`:
    the biggest channel that has really come, else 404 and the thumbnail stays).
- **Camera Commander's guide (2026-11-12, docs only):** reworked for Responsive: Fixed or
  Responsive?, four worked examples, and eight pictures, all taken on the test VM. The
  VM's invented house now has 26 Generic Cameras, each a still served from its own
  `www/cams` (the Swap's AI-generated stand-in pictures and names, by the owner's word),
  three commanders (Whole house, Front of house, Doorbells) and views for them on its
  House dashboard, with Live main camera off there (a still has no live video). The
  Camera Commander integration had to be accepted under Discovered once the module had
  commanders. The scripts that made it were scratch files and are gone; the steps are in
  the saved note on the test VM.
- **Sensor Watch's guide (2026-11-12, docs only):** its first picture is retaken from the
  test VM (the card and four gauges, nothing else), and **How it works** near the top is
  a Mermaid diagram written to match `watch.py` `_consider` (better at once, worse after
  the hold-off, unavailable's longer wait, Stale at once, escalation). Rendered with
  Mermaid 10.9 to check it parses; not yet seen on GitHub.
- **2026.11.5-b3** (2026-11-11; **both seen working by the owner on the live box that day**): two
  Camera Commander faults on the owner's Mac.
  - **Safari over https showed no tiles.** HA's service worker handles every GET on HA's
    address, and Safari drops an endless stream that comes through a worker (shown with a
    stand-in page with no HA or Casa Mia code). The card, when its `<img>` stream fails
    on a page a worker controls, takes the picture as frames over a WebSocket
    (`pictures.py` `.ws`, `base.ts` `followPicture`). A hard refresh does not skip the
    worker in Safari: don't suggest it.
  - **The HA app for the Mac has no WebRTC.** `liveBy` picks WebRTC, else HLS
    (`webrtc.ts` `playHLS`, HA's `camera/stream`), else the drawn main camera; Talk needs
    WebRTC. HLS needs an explicit `play()`, a frame callback asked for before it loads
    is dropped, and its first frame took 8.5 s from cold (measured in Safari).
- **2026.11.5-b1** (2026-11-11; b2 is a refactor of the cards' reload offer; committed for the
  owner to try on the live box, where none of it has run yet): Sensor Watch gets Stale, the
  gauge card, the set-up (Set up…, four steps), Needs attention, More filters, the
  editor's Over time block. **A released bug fixed:** since 2026.11.2-b27 `Watcher._held`
  was both the hold-off's method and a dict, so a level that had to wait out its hold-off
  never counted (2026.11.2 to 2026.11.4); the dict is `_unsaid` now. No test had let a
  hold-off's timer fire inside a real HA; `tests_ha` does now. Screenshots of the page,
  group, set-up and gauge are from the test VM's invented house; the editor's is still
  to retake on a box with a month of statistics.
- **2026.11.3** (2026-11-10): released, and Sensor Watch's mirror published for the first
  time (phase 5, step 5).
- **2026-11-10:** phase 4, no build. `tools/mirror.py` generates a published component's
  own repository (the mirror) and publishes it; `release.py` runs it as step 7. Only its
  dry run has been run. Nothing is published and no mirror exists.
- **2026.11.3-b3** (2026-11-10): phase 3. A release gives its version to the components
  its builds changed; the app never puts a published component (`components.PUBLISHED`)
  back to an older version than the one in HA's config.
- **2026.11.3-b2** (2026-11-10): phase 2. Sensor Watch is its own integration; the app's
  option is retired, and a user who had it on is handed over with the same device,
  entities and records. `tests_ha/` and `.venv-ha` added for tests inside a real HA.
- **2026.11.3-b1** (2026-11-10): phase 1. Sensor Watch runs wholly in HA: records in HA's
  storage (imported once from the app), the page a sidebar panel over websocket commands
  and pushed feeds, the app's module gone.
- **2026-11-10:** agreed with the owner: Sensor Watch becomes its own integration
  (`casa_mia_sensor_watch`), running wholly in HA, published to the Marketplace through a
  generated mirror. Design, decisions and phases in `docs/design/marketplace-mirrors.md`;
  nothing built yet. Phase 0 answered the same day from HA 2026.11.1 and HACS 2.0.5.
- **2026.11.2-b27** (2026-11-10): Tablet Layout adds a small inset inside each panel's
  clipping boundary and includes it when sizing panels to their cards.
- **2026.11.2-b26** (2026-11-10): Commander card motion controls use a single column so
  Home Assistant's sliders and values have room in the editor.
- **2026.11.2-b25** (2026-11-10): orientation setup guarded once per page: a second
  bundle load had added duplicate controls and query clauses; a retry-load test covers it.
  Commander card editor grouped, with compact colours and conditional settings that retain
  their values while hidden; connection settings start collapsed.
- **2026.11.2-b24** (2026-11-10): screen conditions gain Any / Portrait / Landscape,
  default-on in Settings (`dashboards.screen_orientation`); `cards/src/screen-condition.ts`
  augments HA's shared editor. `docs/augmenting-home-assistant.md` collects the HA patches.
- **To 2026.10.5** (released): the Tablet Layout view; the Commander card with a live main
  picture; the compositor rebuilt as a pipeline and split into a package; the camera split;
  the integration split in three (`casa_mia` and its children, sharing a coordinator via
  `casa_mia/children.py`); maturity ratings; Run everywhere; garnish everywhere; the Over
  layer.
- **2026.10.6** (released): Guest login, all of its backlog (sign-out on close, 2FA,
  rotating addresses, the reach check, the goodbye, passcodes, the sign-in log), and its
  guide; the Pulls badge.
- **2026.10.7** (released): the HA floor lowered to 2026.3, read from HA's history, not
  tested (the test is in the backlog).
- **2026.10.8:** Sensor Watch built (b1), built out on the box (b2–b13) and made whole
  (b14–b28: profiles and the library, groups, the card, live push, attributes, Available,
  the blueprint).
- **2026.10.10:** one look for pills, chips and chrome (b7, b8); Sensor Watch joined the
  `casa_mia` integration (b4).
- **2026-10-12, the stuck-camera investigation** (`docs/never-silently-stuck.md`): "(live)"
  over a frozen picture, and a Save that hung silently. HA 2026.10.0's FFmpeg checked TLS
  against the recorder's self-signed certificate (fixed in HA 2026.10.1). Out of it: the
  purpose at the top of CLAUDE.md and RULE FIVE.
- **2026-10-19 and 2026-11-10, why the wall tablets show no live video:** see "Where things
  stand". 2026.11.2-b22 built the card's camera ladder out of it.
- **2026.10.11** (released; soft launch 2026-10-29): Sensor Watch pushed to the integration
  (b13), accuracy (b14), notifications in words and escalation (b15), the eye in HA's
  entity dialog (b16), the band ladder (b25), readied for launch and rated Beta (b26–b31);
  the Heating Flow card's System view (b20); the README ordered by usefulness.
- **2026.10.12-b1 to b5:** Tablet Layout fills and limits; kiosk screen thumbnails; Remote
  control of the wall tablets (b2), with a VNC check, Android's buttons and a pointer dot
  (b3), and Full window, 1:1 and Android Settings (b4). droidVNC-NG was set up on every
  wall tablet on 2026-10-30. b5: dialogs portalled to `<body>` (a dialog inside another
  closed both) and toasts in the top layer (they were under the backdrop); Sensor Watch's
  group prompt from a new watch and the passed-over callout; the Wall tablet CPU profile;
  the eye's tooltip with the message; a row's last VNC answer; the
  `docs/run-the-house-from-your-desk.md` guide. b6: scripts survive running before
  `window.hassConnection` exists (HA imports them separately; `cards/src/connection.ts`), and
  `#BACK` stays put on the page a visit began on; Heating Flow's scale reaches −15 °C (indigo,
  off-black) and Glass draws the coldest water at full strength.
