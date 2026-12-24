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
2. Admin page UI review at 1280 px and 390 px (asked 2026-10-27).
3. Every card side by side, the survey half only (asked 2026-11-29).
4. RULE FIVE review (asked 2026-10-12), then its named fixes: Dash-Bored keeping an alert
   that ended while it was disconnected, the WebSocket frames with no lease,
   `cm-refresh.js` after a reconnect.
5. FONA tests flaky on CI (asked 2026-10-10).
6. Small decided fixes: the HA calls that stop working in 2027.8, dropping the Intercom
   talkback check, the label font taken from the system, Sensor Watch's tidying after the
   move into HA and its remaining event-driven work, `fake_git_host`'s bump check.
7. Screenshots to retake on the VM.
8. Dash-Bored's `OWED` parity gaps not marked "ask whether it suits".

## Done

- **Item 1 (2026.12.1-b16, 2026-12-24).** Seen on the test VM in light and dark themes and
  at 390 px: the editor's steps from the usual value, the row's "usual" note and the gauge's
  mark. The usual value was worked out as soon as the watch was saved. Fixed: the band
  rows, and so the new step rows, were unusable at phone width.

## For the owner

- **A waiting level is not said anywhere** (seen 2026-12-24). During a hold-off the row and
  the gauge show the old level with nothing about the worse one that is waiting. With the
  own-history profile's 3-hour hold-off that is a long time to say nothing. Proposed: the
  row says "Task in 2 h 40 min unless it recovers". Not built: it changes what the feed
  carries.
- **The gauge's arc is coloured by the bands only.** The steps from the usual value are not
  drawn as zones, so a reading well into Task sits on green beside the mark. The brief
  asked for the mark alone. Say if the steps should colour the arc too.

## The test VM, as the run changed it

- Sensor Watch had no config entry (its records were still in storage); set up again
  through its own flow on 2026-12-24.
- Added a stand-in `sensor.shed_wi_fi_signal` (a template sensor fed by
  `input_number.shed_wi_fi_level`) with a month of invented hourly statistics, watched with
  the library's "Wi-Fi signal, own history (dBm)" profile, and a gauge for it on the House
  dashboard's Sensor Watch view.
