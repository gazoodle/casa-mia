# RULE FIVE review

Asked for on 2026-10-12, done on 2026-12-24 by reading the code. RULE FIVE is "safe by
construction": a claim that something is working is a lease that lapses by itself, and
anything acquired is released by the scope that owns it. This lists every place found
where a claim is a stored flag, or where cleanup or a later step depends on a path being
reached, with how each could get stuck and what would close it.

The steps taken from it are recorded in `docs/never-silently-stuck.md` as they are done.

**How it was done:** a search of the app, the integrations, the cards and the admin page
for stored flags of the "connected, ready, running, online" kind, for every thread and
task that is started, for every timer and listener and where it is cancelled, and for
every request and whether it has a deadline. Then each part named in the backlog item was
read: the Commander's pictures, the compositor's streams, Sensor Watch's levels and
timers, the pages' Save, the health polls, FONA's serial link, the kiosks' checks, guest
login's timed opening and the Over layer.

**Not covered:** Jukebox, Love it or Loathe it, Auto Dashboards, the Intercom and
Topology were only searched, not read. Nothing was tried against real devices.

## What is already right

- **The Commander's live video** is a lease renewed only by frames on screen (steps 1 to
  3 of `never-silently-stuck.md`), and since 2026.12.1-b21 so is its picture when it
  comes as frames over a WebSocket.
- **Guest login's openings** are worked out wherever they are read (`_is_on`: enabled,
  and its time not run out), so a timed opening stops letting people in by itself, with
  no code having to close it.
- **Sensor Watch** works its levels out from Home Assistant's own states. Each hold-off,
  escalation step, stale deadline and snooze is a timer cancelled when the integration
  unloads, and its feeds to the pages say when a message is the whole.
- **The integration's poll of the app** is Home Assistant's own coordinator, with a
  10 second deadline on every request: when the app stops answering, its entities go
  unavailable.
- **The compositor's `_running`** is set and cleared inside one `try … finally`, and a
  stream reader's `alive` is its thread's own state.
- **The Kiosk Satellites scan** survives any exception, and every request to a tablet
  has a deadline.
- **The Over layer** undoes everything it does to the page when it leaves it.

## Findings

Each has a letter and number used in the changelog and in the steps.

### Loops and tasks that end without a word

One exception nobody foresaw ends the thread or task, and whatever it last said of itself
stands for ever. The Kiosk Satellites scan already catches everything and logs it; these
do not.

- **F1. FONA's serial thread** (`modules/fona.py`, `_run`). Only `OSError` is caught
  around a session. Anything else, from a line the Arduino sends or from checking a
  caller's number, ends the thread. The state stays "connected", and calls and texts
  stop arriving. This is the fault the rules name ("the read loop died silently").
  *Close:* catch everything there, go offline with the reason, log it, and try again
  after the usual wait.
- **G1. Guest login's expiry thread** (`guest_login/login.py`, `_ticker`). A timed
  opening still stops letting people in, but signing its visitors out, giving it a new
  address and telling Home Assistant happen only on this thread. If it ends, later
  openings shut without any of that. *Close:* catch and log inside the loop.
- **GP1. The firmware server's check** (`modules/gitproxy.py`, `_mirror_loop`,
  `_mirror`). `_downloading` is set and then cleared only on the path that gets there. A
  download that fails with anything but `OSError`, or the list of releases failing to
  write, ends the thread: "downloading" stays true (and the integration then polls the
  app every 5 seconds for ever), and no check runs again. *Close:* clear it in a
  `finally`, and catch and record anything in the loop.
- **C1. The compositor's generator** (`compositor/generator.py`, `_gather`). Drawing a
  commander catches only `OSError` and `ValueError`. Anything else ends the task, and
  nothing is waiting on it: the app says "running", and every open stream is sent the
  last picture again every 10 seconds, so the card's frame lease is renewed by a picture
  that will never change. *Close:* catch and log anything per commander, so one that
  can't be drawn doesn't stop the others.
- **S1. Sensor Watch judging its records** (`casa_mia_sensor_watch/watch.py`, `_apply`,
  `afresh`). Every record is judged in one loop. One that raises stops the rest from
  being judged and the entities from being told. Home Assistant logs the exception, but
  every watch after it has no level. *Close:* guard each record and log which one.
- **S2. Sensor Watch telling its listeners** (`watch.py`, `_told`). The rows that moved
  are handed to each listener in turn. One that raises loses them for the listeners
  after it, whose pages keep old rows until the next whole message. *Close:* guard each
  listener.
- **Low: the guest login audit's worker** restarts itself, but an event whose writing
  raises is lost with only the thread's own traceback.

### Waits with no deadline

- **W1. Every request the admin page makes** (`app/web/src/api.ts`, `send`). There is no
  deadline, so a request that is never answered leaves Save waiting with nothing said.
  This is the Save that hung on 2026-10-12. *Close:* a deadline in the one `send`; the
  error says the app didn't answer, and the edits stay.
- **W2. The admin page's health poll** (`health.ts`, `useHealth`). Each poll has no
  deadline. When polls hang without failing, no error is ever set, and the last answer
  stands as current with no age. *Close:* the same deadline, so a poll that hangs is an
  error the page shows.
- **Low: four other requests** made without `send` have none either: a kiosk backup's
  download, Remote control's "launch app", the Commander's preview and Auto Dashboards'
  YAML.
- **F2. FONA's queue of texts to send** has no deadline. A text queued while the modem
  is down goes whenever it comes back, which may be hours later. Whether an old text
  should still go is the owner's to say.

### Released only on the path that gets there

- **K2. The kiosks' websocket tunnel** (`kiosks/kiosks.py`, `_tunnel`). The socket to
  the tablet is closed by the function's last line. A failure sending the opening lines
  leaves it open, and with no keep-alive a tablet that vanishes mid-session leaves two
  threads and two sockets until the app restarts. *Close:* `with` the socket, and TCP
  keep-alive on both.
- **Low: the firmware check's lock** is taken and released in a `try … finally`, which
  holds, though the rule asks for a `with`. FONA's port is closed the same way.

### Flags that are renewed, but stored

- **F5. A command the FONA never answers** is dropped after a wait with a line in the
  log, but not counted as failed, so the app's own count says nothing of a text lost.
  *Close:* count it.
- **F3. FONA's "connected"** can be five minutes old: a quiet line is probed only after
  `QUIET_SECONDS`. The app's health carries no "last heard" time.
- **K1. A kiosk's "online"** is as of the last scan, a minute at most. The page is given
  the time of the last scan.
- **C2. A picture sent again carries no age**, so a scene that hasn't changed and a
  generator that has stopped look the same to the card. This is the backlog's "The
  picture's facts as pills" (STALE), which needs the age in the stream.
- **The picture in an `<img>`** (the usual way, outside Safari) has no lease: the
  browser gives the page no sign of each frame.
- **Guest login's "running"** is true while the server object exists, whether or not
  its thread is serving.
- **T1. A Talk call's "connected"** is set when the visitor's voice starts playing and
  cleared only by hanging up. WebRTC reports "failed", which hangs up, but a connection
  that goes "disconnected" and stays there does not. The call's own time limit ends it.

## What was fixed at once

Recorded as steps in `docs/never-silently-stuck.md`: F1, F5, G1, GP1, C1 and K2 in the
app, S1 and S2 in Sensor Watch, W1 and W2 in the admin page.

## Left for the owner

- F2: should a queued text still be sent when the modem comes back long after?
- F3, K1 and guest login's "running": small, and each wants an age shown rather than a
  fix in the code.
- C2 and the `<img>` picture: both need the picture's age to travel with it, which is
  the backlog's pills item.
- T1: whether a call should hang up after some seconds of "disconnected".
