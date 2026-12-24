# The unattended run that began 2026-12-24

The owner went away on 2026-12-24 and asked for a long run through backlog work that is
already decided and that an agent can check alone. Each finished item is committed on
`dev` with its own build and pushed. This file records what was done, what was found and
what was skipped because it needs the owner. To resume after a stopped session: read this
file, then carry on from the first queue item not marked done.

Rules for the run: nothing on the live box; no item that needs a name or a design agreed;
no removal marked breaking; anything needing a decision is written under "For the owner"
and skipped.

## The queue

1. See 2026.12.1-b15 (a sensor's own usual value) on the test VM. **Done, b16.**
2. Admin page UI review at 1280 px and 390 px (asked 2026-10-27). **Done, b17.**
3. Every card side by side, the survey half only (asked 2026-11-29). **Done (a document).**
4. RULE FIVE review (asked 2026-10-12), then its named fixes: Dash-Bored keeping an alert
   that ended while it was disconnected, the WebSocket frames with no lease,
   `cm-refresh.js` after a reconnect. **Done, b19 to b24.**
5. FONA tests flaky on CI (asked 2026-10-10). **Done: not reproducible, item removed.**
6. Small decided fixes: the HA calls that stop working in 2027.8 (**device lookups done,
   b26; the rest needs the owner**), dropping the Intercom talkback check (**done, b25**),
   the label font taken from the system (**done, b18**), `fake_git_host`'s bump check
   (**done**), Sensor Watch's tidying after the move into HA (**done, b27 to b29**) and its
   remaining event-driven work (**looked at; what is left needs the owner**).
7. Screenshots to retake on the VM. **Done.**
8. Dash-Bored's `OWED` parity gaps not marked "ask whether it suits". **The table and the Fridge's
   notepad done (b30); the rest needs the owner.**

## Done

- **Item 1 (2026.12.1-b16, 2026-12-24).** Seen on the test VM in light and dark themes and
  at 390 px: the editor's steps from the usual value, the row's "usual" note and the gauge's
  mark. The usual value was worked out as soon as the watch was saved. Fixed: the band
  rows, and so the new step rows, were unusable at phone width.
- **Item 2 (2026.12.1-b17, 2026-12-24).** All 14 routes of the admin page and every
  dialog a page opens, pictured on the test VM at 1280 px and 390 px, each measured for
  sideways overflow and read. Fixed: the Camera Commander's preview never shrinking (it
  overflowed at 1280 px too) and its list running off a phone; the compositor's gatherer
  table squeezing a failed stream's reason; Kiosk Satellites' Keep row; Auto Dashboards'
  ragged list; Love it or Loathe it's cut-off lines and same-named players; Kiosk mode's
  "HACS". Not reviewed: Swap (developer mode only) and the Firmware server (off on the
  VM, as switching it on downloads four large APKs), the Kiosk Satellites and Guest login
  pages with tablets, logins or endpoints on them (the VM has none), and Sensor Watch's
  and Jukebox's pages beyond what item 1 saw.
- **Item 6, the label font (2026.12.1-b18, 2026-12-24).** A label font whose file is
  missing is now reported in the log; before, a font of the same name on the machine
  could be used with nothing said.
- **Item 3 (2026-12-24, a document, no build).** `docs/design/cards-side-by-side.md`:
  the 24 cards the picker lists, each pictured with its edit dialog at 1280 px and 390 px
  on the test VM, where they differ, and 13 proposed fixes for the owner to agree. No
  card was changed. Not surveyed: Jukebox's cards (not set up on the VM), tap actions,
  loading states, a wall tablet.
- **Item 4, an alert that ended while a page was disconnected (2026.12.1-b19).** Each
  Dash-Bored feed's message now says whether it is the whole of what is held, and a page
  starts again from the whole. Checked by tests only (986 card tests, 325 in Home
  Assistant), not on the VM.
- **Item 4, `cm-refresh.js` (2026.12.1-b20).** It subscribes to `lovelace_updated`
  instead of listening on the socket. Seen on the test VM: with the old script a
  dashboard saved after Home Assistant had restarted under the page reloaded nothing;
  with the new one it reloads.
- **Item 4, frames over the WebSocket (2026.12.1-b21).** 25 s with no frame is a failure,
  said as "Picture failing for …" from the last frame. The notice now lasts 20 s after
  the last failure (was 15 s), so it doesn't go out between retries. Checked by a test of
  the deadline only: a stalled socket wasn't simulated on the VM.
- **Item 4, the review (2026-12-24).** `docs/design/rule-five-review.md` lists what is
  already a lease, and every flag, wait with no deadline and cleanup that depends on a
  path being reached. Ten findings were fixed and are steps 4 to 6 of
  `docs/never-silently-stuck.md`: the app's loops that one fault ended (FONA, guest
  login's expiry, the firmware check, the compositor's generator, the kiosks' tunnel;
  2026.12.1-b22), Sensor Watch's one-loop judging and telling (b23), and the admin
  page's requests with no deadline (b24). All checked by tests, none on a real box.
- **Item 5, FONA tests flaky on CI (2026-12-24, no build).** Not reproducible. Every
  test was read for an assert that races a wait and none was found; 24 runs under heavy
  CPU load on the Mac all passed; of the last 40 CI runs, 9 failed and none of them in
  `test_fona` (a stale web build, a Love it or Loathe it test, the label-font test fixed
  in b18, missing `lit` and `haffmpeg`). The backlog item is removed.
- **Item 6, the Intercom talkback check (2026.12.1-b25).** Intercom and Protect Talkback
  no longer refuse to set up beside the old Intercom talkback integration.
- **Item 6, device lookups (2026.12.1-b26).** One helper, `children.device_of`, uses Home
  Assistant's newer lookup where it exists. Checked by the tests in Home Assistant
  2026.10.4 (327 pass).
- **Item 6, `fake_git_host`'s bump check (2026-12-24, a tool, no build).** It looks at
  everything since the commit it last passed, not at the last commit alone. The copy that
  is running was started before this and runs the old code until it is restarted.
- **Item 6, Sensor Watch's tidying (2026.12.1-b27 to b29).** The levels, the unavailable
  hold and the rounding are defined once (b27); `with_legacy()` is gone (b28); the
  records' comments say "the watcher" (b29). Checked by tests (819, and 327 in Home
  Assistant), not on the VM.
- **Item 6, Sensor Watch's event-driven remainder (2026-12-24, nothing built).** Two of
  its four parts were already done by the move into Home Assistant. The other two are
  under "For the owner".
- **Item 7, the Commander's four pictures (2026-12-24, docs only).** `cameras-controls`,
  `commander-controls`, `commander-names-settings` and `commander-full-screen` retaken
  on the test VM at 2026.12.1-b21, with their alt text. The two of the card are now
  1600 x 1000 (a tablet's shape), not the whole window's 1600 x 1188.
- **Item 7, Sensor Watch's editor picture (2026-12-24, docs only).** Retaken on the test
  VM, whose Hot water temperature now has a month of invented hourly statistics.
- **Seen on the VM while there (2026-12-24):** the Shed Wi-Fi row is at Task with "Wi-Fi
  weaker than usual", so the own-history profile's 3-hour hold-off does end in the
  level. Whether it covers a device's first reading after a restart is still not checked.
- **Item 7, Love it or Loathe it's pictures (2026-12-24, docs only).** The page, its
  detail and What happened retaken on the test VM from one staged moment, and a new one
  of Songs played too often in the Settings dialog and one of Home Assistant's Activity
  page, both new in the guide.
- **Item 8, the first step (2026-12-24, docs only).** The capability table's eleven `?`
  cells are filled in from the source (`docs/design/dash-bored-survey.md`).
- **Item 8, the Fridge's notepad (2026.12.1-b30).** It says which devices are not
  answering, which appliances are running, the next day's weather and a count of what the
  house is missing. Seen on the test VM at 1400 px and 390 px with the young family's
  household (the forecast and the counts; nothing there was not answering or running,
  so those two lines are checked by the test only). The other two households were not
  looked at.
- **After the queue: the new login's Show/Hide (2026-12-24, no build).** The backlog's
  bug from 2026-10-10 doesn't happen in 2026.12.1-b30: on the test VM the button shows
  and hides the password in Chromium and in WebKit, by mouse and by keyboard. The
  backlog item is removed.
- **After the queue: the eye and the gauge say a watch is snoozed (2026.12.1-b31).** Seen
  on the test VM with the Shed Wi-Fi watch snoozed: the eye's sleep icon and tooltip, and
  the gauge's line at 1280 px and 390 px.
- **After the queue: Tablet Layout's Fit help (2026.12.1-b32).** It no longer describes
  Own shape, which a view doesn't offer. Checked by a test, not in the editor.
- **After the queue: logs that say how a stream read went (2026.12.1-b33).** The first
  frame and how long it took; at a loss or a stop, the frames it gave and for how long.
  A channel going up or down was logged already. Checked by tests on a file's stream;
  the VM's cameras are stills, so no real stream was read.
- **After the queue: the new ingress header (2026.12.1-b34).** The admin page reads
  `X-Forwarded-Prefix` (Home Assistant 2026.12) and falls back to `X-Ingress-Path`, which
  goes in 2027.12. Checked by tests; the test VM is on Home Assistant 2026.11.1, which
  sends only the old header, so the new one was not seen from a real Supervisor.

## For the owner

- **A long hold-off does not outlast a restart** (checked on the test VM, 2026-12-24). The
  Shed's Wi-Fi watch has the library's 3-hour hold-off. With its level at -75 against a
  usual -62 when Home Assistant started, the row was at warning 25 seconds later, as
  "found". `watch.py` does this on purpose: a level found at the start counts at once and
  the hold-off is only for changes. For a noisy Wi-Fi signal it means each restart can
  put up a warning that clears at the next better reading. My recommendation: at the
  start, a watch whose last level was kept and is better than the reading waits out its
  hold-off as it would while running. Not built, because it changes a deliberate rule.
- **A waiting level is not said anywhere** (seen 2026-12-24). During a hold-off the row and
  the gauge show the old level with nothing about the worse one that is waiting. With the
  own-history profile's 3-hour hold-off that is a long time to say nothing. Proposed: the
  row says "Task in 2 h 40 min unless it recovers". Not built: it changes what the feed
  carries.
- **The gauge's arc is coloured by the bands only.** The steps from the usual value are not
  drawn as zones, so a reading well into Task sits on green beside the mark. The brief
  asked for the mark alone. Say if the steps should colour the arc too.
- **Topology's tile has no maturity badge** on the home page, as its backlog entry says
  (it needs its level in `maturity.json`, which is yours to choose).
- **The cards' fix list** (`docs/design/cards-side-by-side.md`, 13 items) waits for you
  to agree, change or strike each one. Number 8 (shorter names in the card picker) needs
  your wording.
- **A long Sensor Watch message isn't shortened anywhere** (seen 2026-12-24): an
  integration's whole error text filled about eleven lines of a row at 390 px, a Console
  lamp's plate and a Fridge note. It is number 12 in that list.
- **From the RULE FIVE review:** should a text queued while the modem is down still be
  sent when it comes back hours later (F2)? Should a Talk call hang up after some seconds
  of a "disconnected" connection (T1)? Both are in the backlog.
- **The lowest Home Assistant we say we support is wrong.** `via_device_id` and the newer
  device lookup first exist in Home Assistant 2026.8.0 (not in 2026.3.0, 2026.5.0 or
  2026.7.0), and `casa_mia` has passed `via_device_id` since 2026-10-09, so it can't have
  worked on 2026.3 since then. Recommended: say 2026.8. It is in the backlog with the
  2027.8 calls.
- **A half-finished move:** `docs/handover/cameras.md` still says the old intercom app and
  integration stay installed and switched off on the live box "until these are proven,
  then remove them". The check for the old integration went in b25. Are they proven, and
  can the old ones come off the box?
- **Three Sensor Watch backlog entries I recommend striking** (reasons in `BACKLOG.md`):
  a websocket command per route, forgetting the candidates cache on registry changes,
  and a feed of changes for the card in place of its `list` call.
- **The rest of Dash-Bored's parity gaps need a drawing from you first**: who is at home
  on the Console, the weather, forecast and people on Aurora's home screen, the players'
  history and the ratings anywhere but the Gazette, a camera's presets on the Fridge.
  Each is a new part of a family's picture, so none was built. Say which you would like
  mocked up first.
- **`addon_config` in `app/config.yaml`:** the new name, `app_config`, needs Supervisor
  2026.07.1 or later. Say whether Casa Mia may require that, and I'll change it.
- **The compositor's gatherer table is still a wide table on a phone**: it scrolls
  sideways inside its box. A phone layout for it would be a redesign, so it is left.

## The test VM, as the run changed it

- Sensor Watch had no config entry (its records were still in storage); set up again
  through its own flow on 2026-12-24.
- Added a stand-in `sensor.shed_wi_fi_signal` (a template sensor fed by
  `input_number.shed_wi_fi_level`) with a month of invented hourly statistics, watched with
  the library's "Wi-Fi signal, own history (dBm)" profile, and a gauge for it on the House
  dashboard's Sensor Watch view.
- The `cm-probe` dashboard gained a view for each card the picker lists (`c-<type>`), each
  holding that one card made from its stub.
- The app (`4e358812_casa_mia`) was updated to 2026.12.1-b15, then to b21, b30 and b31, and left running, with Guest
  login, Kiosk Satellites, the camera dashboard and Phone and SMS switched on for the
  review (Phone and SMS shows as offline: the VM has no modem).
- Entrance and Forecourt have their page controls again on the Cameras page (lost with
  the app's data on 2026-11-27): Front door and Hall light, Garage door and Garden lights.
- `sensor.hot_water_temperature` was given a month of invented hourly statistics (44.6 to
  53.6 °C), in place of its flat 46.8, for the editor's picture.
- Two update entities there are unavailable (`update.casa_mia_update_2`,
  `update.sensor_watch`), left from earlier installs, and the VM's Anthropic integration
  fails to set up (its key is refused). Sensor Watch reports all three, correctly.
