# Sensor Watch: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


Its own integration, `casa_mia_sensor_watch`, since 2026.11.3-b2 (phase 2 of
`docs/design/marketplace-mirrors.md`). It runs wholly in Home Assistant, imports nothing
from `casa_mia` and works with no app. No app option: a user adds the integration.

- **Records** (`records/`: store → scans → groups → api, no HA imports): kept in HA's
  storage (key `casa_mia_sensor_watch`), profiles (`profiles.py`; followers stored as
  pointers, sent resolved), the shipped library (`library.json`; `tools/library_table.py`
  writes the guide's table), groups (saved filters, synced on HA's registry events),
  suggestions from recorder statistics, Scan my house. `source.py` answers what the
  records ask of HA.
- **`admin.py`** starts it and serves the page: one websocket command carrying the
  records' routes (`casa_mia_sensor_watch/api`), and pushed feeds (levels, summary, one
  entity's watch). A feed outlives the watcher: it says "not running" when Sensor Watch
  stops and sends everything when it starts again. All admin-only but the one entity's
  feed, which any signed-in user may have (the gauge card is on dashboards) and which
  carries the watch's bands. `records/setup.py` offers the set-up's groups (the page's
  `wizard.tsx` makes them with the ordinary routes).
- **Watching:** `levels.py` holds the one evaluator, with no HA imports (accuracy,
  escalation); `stale.py` holds one deadline per entity with a stale rule, set from its
  last report and looked at when due (a restart re-stamps every entity, so the message
  then says only "since Home Assistant started"); `watch.py` tracks states, hold-offs and timers, fires
  `casa_mia_sensor_watch`; status, counts and problem entities; the `list`, `refresh`,
  `snooze` and `unsnooze` services; device triggers; `blueprint.py` installs and keeps up **Notify on Sensor
  Watch** (still at `blueprints/automation/casa_mia/`, so automations made from it carry
  on).
- **Against a sensor's own usual value** (owner, 2026-12-11; 2026.12.1-b15; brief
  `docs/design/sensor-watch-own-history-bands.md`). Why: Wi-Fi devices near and far from
  an access point each have their own normal, so one set of bands fits none of them.
  - **Stored** on a numeric record or profile as `usual` {worse, steps: [{by, level,
    message}]}, checked by `records/common._usual`; refused with an attribute or a date.
  - **Judged** in `levels.from_usual`, worse way only; `level_of` gives the worse of it
    and the bands. With no usual value only the bands apply.
  - **The usual value** (`usual.py`): the mean of 30 days of hourly long-term statistics,
    leaving out the last 24 hours; worked out at 03:17 each day, at Home Assistant's
    start for those with none from the last day, and when such a watch is made. Kept in
    `kept.py` (`usual`: value, at, why) and put on the row, so no reading works anything
    out. A failed calculation keeps the old value with its date, and logs why.
  - **Noise is the hold-off's job, not the evaluator's** (owner, 2026-12-23). A week of
    the devices' hourly readings replayed gave 379 changes of level with the steps alone
    and 17 with a 3-hour hold-off; a width from each sensor's own spread and a median of
    recent readings did less, and are not to be built.
  - **The hold-off waits for "at least this bad"** (`watch._Wait`): a reading that moves
    between two worse levels keeps the wait, which ends at the least bad level seen.
    Before, each move started it again, so a long hold-off on a noisy sensor never
    ended.
- **A failed integration is one problem** (owner, 2026-11-22; 2026.11.12-b1). Why: one
  cloud's outage took every row of every card and of Status's list, and the newer, real
  fault sorted below all of them. `rollup.py` owns HA's own rows and puts unavailable
  sensors `under` their failed integration. All that counts, lists or tells leaves those
  with `under` out, so anything new that reads `watcher.now` must do the same.
  - **Never rolled up:** critical, a bad reading, or one already said until the
    integration's row stands in for it.
  - **Only `loaded` ends a failure** (`levels.track_failures`): a retry passes through
    setup in progress.
  - **`initial` means known before,** by what `kept.py` saved (storage key
    `casa_mia_sensor_watch_kept`), not "has no row yet". Why: new failures never reached
    a phone, and old ones did at every restart.
  - **Never fire nominal for anything that isn't proved well.** What no longer stands is
    `casa_mia_sensor_watch_withdrawn`, and whatever keeps a copy of the alerts drops it on
    that (Dash-Bored's `alerts.py`).
  - **Groups:** the integration's event is fired again per group (`for_group`), so a
    group's automations still hear.
- **Snooze** (owner, 2026-11-23; 2026.11.12-b2; `snooze.py`). Why: the roll-up made one
  cloud one row, but that row still held Status at error, so a fault after it changed
  nothing anyone could see. A snoozed row is marked `snoozed` ({until, by}) and, like
  `under`, is left out by all that counts, lists or tells.
  - **One control, until a time.** No Acknowledge and no Mute. Why: either can hide a
    fault for ever, and Ignore already says "never". Heads Up's Acknowledge (looked at
    2026-11-23) leaves the banner at its severity, which is the masking this removes.
  - **Any row below critical,** a sensor's as well as an integration's; never one rolled
    up (snooze its integration).
  - **A card may leave it off** (`hide_snoozed`, owner, 2026-11-23: the line was "in my
    face" on a dashboard). Off by default; the page and Status always show it.
  - **Never out of sight:** the card's line (the card doesn't hide while there is one),
    the page's Snoozed section, the Home tile, Status's `snoozed` and `snoozed_list`.
  - **It ends by itself** (`Snooze.judge`): at its time, said as "still failing, down 16
    days" and as a change; on a worse real level (not escalation, which is time alone, or
    every snooze would wake itself); on another kind of fault (`levels.fault`; "not
    loaded" is no kind, as every reload passes through it); and once the fault has been
    gone 15 minutes, so a flapping cloud doesn't cancel it and next month's isn't hidden.
  - **Automations go quiet unedited:** `watch._fire` withholds every event for a snoozed
    key, its recovery included, and what was said is withdrawn, never said to be back.
  - **Safe by construction:** every row set passes `watch._Rows`, which has `judge` mark
    it, so no path sets a row unjudged; and a row set after its time ends the snooze even
    if the timer was lost. Kept across restarts in `kept.py`.
  - **An action** (`snooze`, `unsnooze`), called as the signed-in user, so the row says
    who. The card offers it only with its `snooze` option, off by default: a dashboard is
    often a wall tablet anyone can reach.
- **Page:** a custom panel in HA's sidebar (`panel.py`, `/sensor-watch`, in an iframe),
  built by `tools/build_web` from `app/web/src/sensor-watch/` (entry `panel.tsx`, config
  `vite.panel.config.ts`) into its `www/`. It stays through a reload and leaves when the
  entry is deleted. `ha.ts` is its transport, `live.ts` the levels feed plus values from
  HA's `subscribe_entities`, redrawn at most once a second. The band editor holds a
  numeric record's bands as a ladder out from nominal (`ladder.ts`, run in node by
  `tests/test_sensor_watch_ladder.py`); the stored format is bands, and
  `records/common.py` `_ladder` refuses anything else on save.
- **Cards:** a bundle of its own, `www/cards.js` (`integration/cards/src/sensor-watch/`,
  `vite.sensor-watch.config.ts`): `custom:casa-mia-sensor-watch` (hides when clear),
  `custom:casa-mia-sensor-watch-gauge` (its arc is the watch's bands, pushed; `gauge.ts`,
  the maths in `common.ts`), and
  the eye in HA's entity dialog (`eye.ts` patches `ha-more-info-dialog`; a tap navigates
  to `/sensor-watch?watch=<entity>&at=<ms>`, which the panel reads off HA's address).
- **Where it meets Casa Mia**, only through Home Assistant:
  - **Handover** of a user who had it in `casa_mia` (to 2026.11.3-b1):
    `casa_mia/sensor_watch.py` `hand_over` finds the old device, fetches the app's
    `GET /sensor-watch/export` and starts this integration's import flow; its
    `migrate.take_over` then moves the device and entities, ids unchanged. A failure is a
    Repair, retried when `casa_mia` reloads.
  - The old service names and `casa_mia`-domain device triggers are passed on
    (`sensor_watch.old_services`, `casa_mia/device_trigger.py`); BACKLOG has their removal.
  - The screenshot swap's rule arrives by dispatcher signal (`casa_mia_swap`, asked for
    with `casa_mia_swap_ask`).
  - The app fires `casa_mia_components_installed` after writing newer files, which is when
    it checks for its restart Repair.
  - Casa Mia's Home tile follows the summary feed over `window.parent.hassConnection`, and
    shows only when Sensor Watch answers.
- **Tests:** `tests/test_sensor_watch_*.py` (no HA), and `tests_ha/` inside a real Home
  Assistant: added by hand, the handover, the old names.


## Where things stood on 2026-11-30 (from HANDOVER)

- **Next: Sensor Watch's testers and clean installs** (phase 5, steps 6 to 8 of
  `docs/design/marketplace-mirrors.md`). Casa Mia 2026.11.3 was released on 2026-11-10,
  and Sensor Watch is published by itself at `gazoodle/casa-mia-sensor-watch` (2026.11.3;
  HACS's action and hassfest pass; 2026.11.4 added its code owner). It is in HACS's
  default list (hacs/default#13883, merged 2026-11-26), so a search finds it; before
  that, the test VM installed and updated it as a custom repository from the
  Marketplace on 2026-11-11.
  Love it or Loathe it is published the same way at `gazoodle/casa-mia-love-or-loathe`
  (2026.11.7, released 2026-11-13); hacs/default#14085 was merged on 2026-11-26, as
  were Dash-Bored's and Tablet Layout's, and Jukebox's on 2026-11-28.
  2026.11.8-b38 made songs played too often the entry's strike (owner, 2026-11-15: "a
  repetition is a strike", whatever a group says of the song), with a Repeats switch;
  `__init__._repeats_to_entry` moves 2026.11.7's group settings once. **Screenshots to
  take again on the test VM once it runs b38:** the page (`love-or-loathe.webp`,
  `-detail`: a Settings button, the Songs played too often row, no "Heard too often"
  group), the Settings dialog's strike (the guide's section has no picture yet), and
  the Activity page (`love-or-loathe-logbook.webp`, uncommitted: its return line now
  names the station), which then goes into the guide under "What happened".
  The live box handed Sensor Watch over correctly on a b3 build. Installing
  2026.11.2 or earlier now removes Sensor Watch's folder: restore a backup instead.
- **Sensor Watch's roll-up (2026.11.12-b1) has run on the box since 2026-11-22:** a
  failed cloud's sensors as one row and one notification.
- **Sensor Watch's Snooze (2026.11.12-b2) is built, not yet run on the box.** Seen in a
  local Home Assistant with an invented house: the card, the page at desk and phone
  widths, both actions. After it is installed and Home Assistant restarted, snooze the
  failed integration from the page: Status should drop to the next worst, the card keep
  its "1 snoozed" line, and the sidebar's notification go. Not yet seen: the Home tile's
  Snoozed line, Dash-Bored's alert leaving, a wall tablet.
- **Sensor Watch** is Beta and released, in daily use on the box. A camera group watches
  every camera channel (Available, a task) with a 0 hold-off the owner set for testing; the
  level is to be revisited. Confirm b31's `…` fix after an HA restart.
