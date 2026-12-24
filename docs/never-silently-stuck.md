# Never silently stuck

The rule: **nothing on screen looks live, or working, unless it is.** When something
stops, the screen says so, and for how long.

How we get there: one step at a time. Each step is written here before it starts, done,
then recorded here with what changed and what was seen. A step that's done is never done
again; a change to it is a new step. Nothing beyond the current step is planned.

How each step is built: by construction, not by catching failures. A claim of "live" is a
lease that lapses by itself; only proof that it is working (a frame on screen, an answer
received) renews it. Any failure, foreseen or not, stops the renewing, so the claim
lapses. No flag that says "live" is ever stored, so nothing can leave one set.

## What started it (2026-10-12)

- A wall tablet's Camera Commander showed its main camera as **"(live)"** over a picture
  frozen for over 50 minutes. The stream had delivered a few seconds and stopped; the
  WebRTC connection stayed "connected", so the card never noticed.
- Behind it, after a Home Assistant restart, the camera recorder refused most cameras'
  medium channels (the ones the tablets play live). HA logged hundreds of stream errors;
  nothing surfaced them. The card's own live failures went only to the browser's console,
  which nobody sees on a wall tablet.
- Separately, a Sensor Watch Save hung with no message: another window (a camera card
  retrying dead cameras) held all the browser's connections to HA, so the Save waited in
  the queue.

## Steps

### Step 1: the Commander's "(live)" tells the truth (2026.10.11-b11)

- **What:** "(live)" only while frames arrive; when they stop, **"Live lost {time} ago"**
  in red, counting up; "(live)" again when they return.
- **How:** live is worked out, never stored: a frame presented within `LIVE_LEASE_MS`
  (5 s), recorded only by the browser's `requestVideoFrameCallback`. A once-a-second beat,
  tied to the card's time on the page, redraws the caption (`commander/card.ts`;
  `liveClaim` in `common.ts`; `live.test.ts`). A stall can't be simulated honestly, so the
  guarantee is the construction.
- **Seen on the tablet (2026-10-12): failed.** go2rtc handed over one stale frame before
  the beat had attached its frame counting, so no frame was counted, and "no frame yet"
  was a third state that said nothing and could last for ever.

### Step 2: no state a stall can stay in (2026.10.11-b11)

- **What:** a session that never shows a frame, or shows one and stops, says "Live lost …
  ago" too, counted from its start.
- **How:** `liveClaim(startedAt, frameAt, now)`: live only on a frame within the lease;
  with no frame, a lease's grace from the start, then lost since the start; with no start,
  lost. Frame counting attaches when the session starts (`watch()` from `followLive`).
- **Seen on the tablet (2026-10-12): passed.** The frozen camera reads "Live lost … ago"
  in red, counting up.

### Step 3: the first three rungs of the camera ladder (2026.11.2-b22)

- **Why:** wall tablets sometimes had no live main camera, for days at a time. Found in
  the code (2026-11-10): one failed start showed the drawn picture until the main camera
  changed, and two in a row stopped live video until the page was reloaded, so a restart
  of go2rtc or Home Assistant, or a Wi-Fi drop, was enough. A video that stalled stayed
  frozen under "Live lost". The reasons went only to the tablet's console. Found on the
  author's system: cameras send H.265, and go2rtc answers a browser that didn't offer
  H.265 with no video at all while the sound plays, so nothing reported it.
- **What:** rungs 1 to 3 of the ladder below. Live on the channel that fits; when it
  fails, live on another channel, the smaller ones first; when none plays, the drawn
  picture with "Live lost … ago" and the reason in red. A failed channel is marked bad
  for 30 seconds, doubling with each failure in a row up to 10 minutes, then tried again
  out of sight under whatever is showing. Another main camera clears the marks, so a tap
  away and back tries at once. Each loss and return is written to Home Assistant's log.
- **How:** nothing stores "live" or "failed for good". `liveLapsed` replaces `liveClaim`
  (no frame within 10 s of the start, or none for 5 s after one); `liveMark` is the mark
  and its backoff; `liveOrder` and `livePlan` choose what is shown and what is tried
  (`common.ts`, `live.test.ts`). `live.ts` keeps one session per channel, and the
  once-a-second beat ends a lapsed one by the clock alone. `webrtc.ts` reports an answer
  with no video in it. The card sends each loss and return to the
  `casa_mia_commander/live_report` websocket command (`casa_mia_commander/live.py`),
  which logs it with the user and the video formats the device plays.
- **Seen (2026-11-10), in headless Chromium, not yet on a wall tablet:** with simulated
  channels, a stall was taken down after 5 s, a channel that never sent a frame after
  10 s, an unplayable one at once, and all three were tried again once their marks
  lapsed. Against the author's go2rtc, an H.265 stream was reported at once as a format
  the browser can't play. The move to a second channel was seen playing once; it couldn't
  be repeated, because headless Chromium connects only the first pair of peers made in
  one page. The websocket command has no test (the repo's tests can't load Home
  Assistant), so its log line is unseen until the first deploy.

### Step 4: the app's loops outlive a fault nobody foresaw (2026.12.1-b22)

- **Why:** the review of everything for RULE FIVE (`docs/design/rule-five-review.md`,
  2026-12-24) found five threads and tasks that one unexpected exception ended, each
  leaving its last state standing: FONA's serial thread ("connected"), guest login's
  expiry thread, the firmware check ("downloading"), the compositor's generator
  ("running", and the last picture sent again for ever) and the kiosks' websocket tunnel
  (a socket left open).
- **What:** each loop catches anything, logs it with its traceback, says so in its
  state where it has one, and carries on (findings F1, F5, G1, GP1, C1, K2). The
  tunnel's socket is closed by a `with`, with TCP keep-alive on both ends.
- **Seen:** by tests that raise a fault inside each loop and check that the next call,
  closing, check or picture still happens (`test_fona.py`, `test_guest_login.py`,
  `test_gitproxy.py`, `test_compositor_flush.py`). Not seen on a real box.

### Step 5: one Sensor Watch record can't stop the rest (2026.12.1-b23)

- **Why:** the same review. Every record was judged in one loop, and every listener told
  in another, so one that raised left the rest unjudged or untold (findings S1, S2).
- **What:** each record is judged, and each listener told, inside its own guard, and
  the one that failed is named in Home Assistant's log (`watch.py`: `_consider_each`,
  `_told`).
- **Seen:** by a test inside Home Assistant with one record and one listener made to
  fail (`tests_ha/test_sensor_watch.py`).

### Step 6: no request from the admin page waits for ever (2026.12.1-b24)

- **Why:** the Save that hung on 2026-10-12, and the same review (findings W1, W2).
- **What:** every request made through `api.ts` has a 60 second deadline and says "The
  app didn't answer" when it passes; the health poll's is 10 seconds, so polls that hang
  show "Can't reach the Casa Mia app" as refused ones do.
- **Seen:** by a test of `api.ts` in node (`tests/test_web_api.py`). A request held
  open for 60 seconds was not tried in a browser.

## Findings (investigation, not fixes)

- **Nothing in Casa Mia knew** about the stuck camera: the compositor was "fine" (its own
  channels worked; it never sees the tablet's live stream, and its warm-up dropped every
  refusal unlogged); the Commander told only its own screen; Sensor Watch watched no
  cameras. HA's entities said `unavailable`, and nobody was told.
- **Two parts saw the same fact and neither said it:** the Cameras page's live view left
  out a channel with no access token without a word; the Commander card was given all
  three channels with no word of their availability, and played the dead medium one.
- **Sensor Watch scored:** a group of every camera (Available) listed the 31 dead
  channels at once. Its 0 hold-off is the owner's, for testing; its level is to be
  revisited.
- **The cause:** HA 2026.10.0's stream component (FFmpeg 9) checks TLS certificates, and
  the recorder's `rtsps` certificate is self-signed, so every stream HA opens itself fails
  and its camera entity flaps unavailable (core #184775, fixed in 2026.10.1). Only channels
  HA streams itself flapped (the compositor's medium warm-up, the advanced-camera-card's
  cameras); go2rtc kept giving frames. The box has since moved past it.
- **It took an evening to find**, by hand, across the recorder's history, logbook,
  registry, both logs, the tablet over adb, Kiosk Satellite's API and upstream issues.
  None of it was gathered anywhere.

## Ideas (not plans)

None is a step until it's chosen as the next one.

- **The goal (the owner, 2026-10-12):** anyone using Casa Mia knows at once that a stream
  has a problem, and that we tried to fix it and failed. The evidence is gathered and
  summarised in one place, because users can't chase this down and nobody should
  rediscover it: each channel's state history, the errors HA logged for it, what Casa Mia
  tried and what came of it, what changed just before (an update), and known upstream
  issues.
- **The camera ladder: always degrade, never die** (agreed with the owner, 2026-10-12).
  Rungs 1 to 3 are built for the main camera (step 3); the rest, and the pills, are not.
  The best picture however we can, best first:
  1. Live, the channel that fits the main area best (WebRTC).
  2. Live, another channel, down the resolutions. A channel HA says is unavailable is
     never chosen; one that stalls loses its lease and is marked bad, a mark that itself
     lapses so it is tried again later.
  3. The compositor's drawn picture from streams, from any channel still giving frames.
  4. The compositor from snapshots, from any channel that answers.
  5. The last picture we have, static, with a 2 px blur on the picture (not the pills).
  6. Never had a picture: blank, the only time it is.
  Every rung is a lease. The status is a row of pills, one fact each: the rung (HIGH),
  (MED), (LOW), (STATIC); a time, e.g. (19:32) for a static picture; a problem, e.g.
  (LIVE LOST 4 MIN AGO), (STALE). Tiles follow the same ladder (never live), with a small
  (!) for a problem; a tile chosen as main shows its pills in full.
- **Escalation, and acting on it** (discussed 2026-10-12). Sensor Watch watches and
  escalates but doesn't act. Escalation times on a profile are built (2026.10.11-b15).
  Still ideas:
  - **An Escalation handler blueprint:** choose a watch or group; actions for each level
    and for recovery (reload an integration, restart a device, call a script, press a
    button), `mode: queued`, so when the first reload fixes them all the rest find them
    back.
  - **Remedy tools from the applets:** the Cameras applet offers what helps a camera
    recover, for any provider (reload its integration, restart the device, re-open its
    stream).
  - **The record** is HA's own logbook and history, enriched where we can ("Barn medium:
    warning, unavailable for 15 min"). The owner is the last resort.
- The drawn picture (MJPEG) frozen without a sign: the same lease, renewed by frames
  arriving. Done for the frames over a WebSocket (2026.12.1-b21, `FRAME_LEASE_MS`); the
  stream in an `<img>` gives the page no sign of each frame, so it still has none.
- Casa Mia pages: the four requests made outside `api.ts` (a kiosk backup's download,
  Remote control's launch, the Commander's preview, Auto Dashboards' YAML) have no
  deadline yet (step 6 did the rest).
- The compositor's stream warm-up reports its failures instead of dropping them.
- Sensor Watch watching Casa Mia's own parts (the compositor's health), so a stuck system
  raises a notification.
