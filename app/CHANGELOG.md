# Changelog

## 2026.12.1-b35

- Sensor Watch: a hold-off now lasts through a restart of Home Assistant. A sensor that was
  nominal before the restart and reads worse after it waits out its hold-off, as it would
  while running. Before, the level counted at once, so a Wi-Fi signal with a 3-hour
  hold-off raised a warning after any restart that met it in a dip. A sensor that was
  already at a fault is still found at once. The first start after this update behaves as
  before, because no levels were kept yet.

## 2026.12.1-b34

- **Ready for Home Assistant 2027.12: the admin page reads the new ingress header.**
  Home Assistant 2026.12 tells an app where its page is served with `X-Forwarded-Prefix`,
  and will stop sending `X-Ingress-Path` in 2027.12. Casa Mia reads the new one and falls
  back to the old, so it works on both.

## 2026.12.1-b33

- **Camera streams: the log says how each read went.** A stream's first frame is logged
  with how long it took to come. When a stream is lost, or is no longer read, the line
  says how many frames it gave and for how long, or that it never gave one.

## 2026.12.1-b32

- **Tablet Layout: the main panel's Fit help no longer describes Own shape.** A view
  doesn't offer that choice, but the help under Fit still explained it.

## 2026.12.1-b31

- **Sensor Watch: the eye and the gauge card say when a watch is snoozed.** The eye in an
  entity's dialog shows a sleep icon, and its tooltip says until when and by whom. The
  gauge card has a line under it: "Snoozed until 14:30 by Ann." Before, both showed the
  level as if it still counted.

## 2026.12.1-b30

- **Dash-Bored, the Fridge: more on the notepad.** It now says which devices are not
  answering and which appliances are running (up to two names each, then how many
  more), the next day's weather where your weather entity gives a forecast, and a count
  of what Home Assistant hasn't been told about the house, such as things with no room.
  The Gazette and Digs already said these; the Fridge did not.

## 2026.12.1-b29

- **Sensor Watch, inside only: comments brought up to date.** Its records' code still
  described the watcher as "the integration", from when the app kept the records.

## 2026.12.1-b28

- **Sensor Watch, inside only: an on/off watch is given to the watcher in one form.**
  It was also given in the form used before 2026.10.8, for an integration that hadn't
  been restarted since. The records now live in that integration, so there is no such
  integration to serve. Nothing you see changes.

## 2026.12.1-b27

- **Sensor Watch, inside only: the levels' names are written down once.** The levels,
  the five minutes a sensor may be unavailable and the rounding of a reading were each
  defined twice, from when the records were kept by the app. Nothing you see changes.

## 2026.12.1-b26

- **Ready for Home Assistant 2027.8: devices are looked up the new way.** Casa Mia,
  Camera Commander and Guest Login found their own devices with a call that Home
  Assistant has deprecated and will remove in 2027.8. They use its replacement where
  Home Assistant has it.

## 2026.12.1-b25

- **Intercom and Protect Talkback no longer look for the old Intercom talkback
  integration.** They refused to set up while an entry of the separate integration they
  replaced was enabled. Nobody used that integration, so the check is gone.

## 2026.12.1-b24

- **Admin page: no request waits for ever.** A Save or any other request the app never
  answered left the page waiting with nothing said. After 60 seconds the page now says
  the app didn't answer, and keeps what was typed. The page's check of the app's health
  has a deadline too (10 seconds), so "Can't reach the Casa Mia app" shows when the app
  stops answering as well as when it refuses.

## 2026.12.1-b23

- **Sensor Watch: one watch that can't be judged doesn't stop the others.** A fault
  while working out one sensor's level left every watch after it with no level, and the
  entities and pages untold. Each is now judged by itself, and the one that failed is
  named in Home Assistant's log. The same holds for telling the entities and pages: one
  that fails no longer costs the others the change.

## 2026.12.1-b22

From a review of the whole of Casa Mia for things that can stop without saying so
(`docs/design/rule-five-review.md`):

- **Phone and SMS: the serial link recovers from any fault.** A fault nobody foresaw
  (in a line from the Arduino, or in checking a caller's number) ended the part that
  reads the line. The state stayed "connected" and no call or text arrived again until
  the app restarted. It now goes offline with the reason, logs it, and opens the port
  again.
- **Phone and SMS: a command the modem never answers counts as failed.** It was
  dropped with a line in the log, and the count of failures said nothing of it.
- **Guest login: signing visitors out when a timed opening ends can't stop for good.**
  One fault while closing an opening ended the part that closes them, and later
  openings then shut without signing anyone out.
- **Firmware server: a check that fails in an unforeseen way is reported.** It used to
  end the checks for good, and could leave "downloading" on for ever, which made Home
  Assistant ask the app for its health every 5 seconds.
- **Camera compositor: one commander that can't be drawn doesn't stop the rest.** A
  fault while drawing ended all drawing, while the app said "running" and each open
  picture was sent again unchanged.
- **Kiosk Satellites: a tablet's page that drops mid-session is let go.** The
  connection to the tablet could be left open after a failure, or when the tablet
  vanished.

## 2026.12.1-b21

- **Camera Commander: a picture that stalls over a WebSocket says so.** Where the card
  gets its picture as frames over a WebSocket (Safari, usually), a connection that
  stayed open but stopped sending left the last frame on the card with nothing said.
  The app sends the picture again every 10 seconds, so the card now counts 25 seconds
  without a frame as a failure: it shows "Picture failing for …", counted from the last
  frame, and asks for a new picture.
- **Camera Commander: "Picture failing" no longer goes out for a moment between
  retries.** It stays for 20 seconds after the last failure, not 15, which is longer
  than a retry that gets no picture takes to fail.

## 2026.12.1-b20

- **Dashboards reload when saved, after Home Assistant has restarted too.** With "reload
  a dashboard when it is saved" switched on, a page that stayed open while Home
  Assistant restarted (a wall tablet, usually) stopped reloading, and said nothing. The
  helper listened on the connection's socket, which is replaced when the connection
  comes back. It now holds a subscription, which the connection makes again by itself,
  and says so in the browser's console if Home Assistant refuses it.

## 2026.12.1-b19

- **Dash-Bored: an alert that ended while a page was disconnected is no longer shown.**
  When a page's connection came back, it added the alerts Home Assistant holds to the
  ones it already had, so one that had ended in between stayed on the page until it
  was reloaded. Each feed now says when a message is everything it holds, and the page
  starts again from that. The Gazette also no longer writes a second "late news" line
  for an alert it already had.

## 2026.12.1-b18

- **Camera Commander: a label font whose file is missing is reported.** Where the file
  wasn't in the app, the names could be drawn in a font of the same name found on the
  machine, with nothing in the log. The log now says the font can't be read, and the
  names are drawn in the standard font.

## 2026.12.1-b17

From a review of every page and dialog of the admin page at a desktop's and a phone's
width, on the test VM.

- **Camera Commander: a picked commander's preview shrinks to the window.** The Any size
  preview stayed 960 px wide whatever room it had, so in a 1280 px window the page
  scrolled sideways, and on a phone every setting was laid out about 1,000 px wide and
  cut off. It now shrinks, as it was meant to, and says "shown at 33%".
- **Camera Commander: the list of commanders fits a phone.** It ran off the right edge,
  so Delete and the move-down arrow could not be reached. Its button shared a style name
  with the cameras dialog's list and took that list's wide columns.
- **Camera compositor: a failed stream's reason can be read.** In the gatherer's table the
  reason was squeezed into a column the width of its badge, eight lines to a camera, and
  "used every 2 s" broke a few letters to a line. Each now takes the width of its words.
- **Kiosk Satellites: Keep's choices stay on one line on a phone.** The Check now button
  was widening the labels' column.
- **Auto Dashboards: under Live card per camera the choices line up**, whatever the
  length of each camera's name.
- **Love it or Loathe it: long lines wrap instead of being cut off** (a song's title, and
  what "Songs played too often" does). In an entry's settings, two media players of the
  same name show their entity ids, so they can be told apart.
- **Kiosk mode:** the notice names the Marketplace, as HACS is now called.

## 2026.12.1-b16

- **Sensor Watch: the bands editor is usable on a phone.** In a narrow window each band's
  level menu was squeezed to nothing and "Nominal" was hidden under its own box. The
  level and its edge now share one line, with the message and its ✕ on the next. The
  steps from a sensor's usual value, new in b15, had the same fault.

## 2026.12.1-b15

- **Sensor Watch: a sensor can be judged against its own usual value.** A watch by bands
  may also have steps measured from the sensor's usual value (the mean of its last 30
  days in Home Assistant's statistics, worked out once a day): a task at 6 dB below
  usual, a warning at 10 dB below. Only the worse way counts, and the level is the worse
  of the bands' and the steps'. The row shows the usual value, or says the sensor is
  still learning it, and the gauge card marks it on the arc. Before, a group of Wi-Fi
  devices near and far from their access points could only share one set of bands, which
  kept the far ones in warning for ever and missed a near one that dropped 19 dB. The
  library has a new profile for it, **Wi-Fi signal, own history**.
- **Sensor Watch: a reading that moves between two worse levels now counts.** During the
  hold-off, a reading that went from a task to a warning and back started the wait again
  each time, so with a long hold-off and a noisy sensor nothing was ever said. It now
  counts as the better of the levels it kept to when the wait is up.
- Sensor Watch: the hold-off can be set to 3 hours on the page.

## 2026.12.1-b14

- **Kiosk Satellites: the wall tablets reload their page after a power cut.** When Home
  Assistant answers again after more than 90 seconds without checking in, or for the
  first time since the app started, every tablet that is logged in reloads. A tablet
  that comes back online while Home Assistant is answering reloads by itself. Before,
  only new cards reloaded the tablets, and after a power cut they kept a dead page until
  someone used Reload page.

## 2026.12.1-b13

- **Breaking:** Jukebox's `search` action answers each thing found with a `ref` in
  place of `media_content_id` and `media_content_type`. Give the `ref` to `play`. An
  automation that read the two old fields from a search has to change; `play` itself
  still takes them.
- **Jukebox: a favourite is found when you say what kind of thing it is.** "The jazz
  playlist" plays the favourite called "Jazz", and a name said without its apostrophe
  is found too. Before, both were refused with no near names.
- **Jukebox: a new `open` action** lists what an artist, an album or a playlist holds.
  The music library names an artist without saying what the artist made, so a voice
  assistant asked for an artist's albums found none.
- **Jukebox: a thing found has a short `ref`.** A song of the music library was
  answered with the whole network address of its file, which a voice assistant had to
  read every time.
- **Jukebox: an action asked for wrongly says what is wrong.** A request that left a
  field out was answered "400: Bad Request" and nothing more.
- **Jukebox: `control` moves a song in the queue, takes one out, and saves the queue as
  a playlist** (`move`, `remove`, `save_queue`).

## 2026.12.1-b12

- **Jukebox: a Spotify song that Sonos would cut off is started again, twice.** A Sonos
  speaker that plays a song from your music library to its end and goes on by itself to
  a song from Spotify stops the Spotify song about 40 seconds in. Starting the song
  again once, as 2026.12.1-b10 did, makes the speaker give up on it and skip on.
  Starting it a second time after that skip plays it to the end, so Jukebox now does
  both. You hear a few seconds of stumbling, then the song from its start. A song you
  skip to yourself before the library song ends is left alone. Each start is written in
  the log.

## 2026.12.1-b11

- Trial on Home Assistant 2026.12.0: read Velux rain sensors in the background during startup.
- **Jukebox: the restart of a Spotify song that Sonos would cut off is taken out.** It
  came in with 2026.12.1-b10 and made things worse. It couldn't tell a song the speaker
  reached by itself from one you skipped to, and starting a song again in its first
  moment made the speaker give up on it and skip on. The fault in the speaker is still
  there, and the guide's Limits say what it does.

## 2026.12.1-b10

- **Jukebox: a Spotify song that Sonos would cut off is started again.** When a Sonos
  speaker went on by itself from a song in your music library to a song from Spotify,
  it stopped the Spotify song about 44 seconds in and skipped on by one song or two.
  Nothing told it to: it is a fault in the speaker. The same song started by hand played
  to the end every time, so Jukebox now starts it again by hand as soon as the speaker
  reaches it. You hear its first second twice. Each restart is written in the log.

## 2026.12.1-b9

- **Jukebox: the queue can be read and changed by an automation or a voice
  assistant.** A new action, `casa_mia_jukebox.queue`, answers with the song that is
  playing and the songs after it, a few at a time. `casa_mia_jukebox.control` now
  also clears the queue and puts it back, turns shuffle on and off, sets repeat,
  moves within the song, and plays from another song of the queue. Until now an
  assistant asked "what's next?" or "clear the queue" had nothing to call.

## 2026.12.1-b8

- **Jukebox: an action that changes what is already playing.**
  `casa_mia_jukebox.control` pauses, resumes, stops, skips, sets a volume, mutes, and
  brings a room into or out of another room's music. It is for an automation or a
  voice assistant, which until now could only play: asked to turn the music down, an
  assistant had to play it again. Rooms playing together are asked once, so "next"
  skips one song. It goes through Jukebox, as the page's own buttons do.

## 2026.12.1-b7

- **Protect Talkback: a go2rtc config read while go2rtc was rewriting it is read
  again.** go2rtc rewrites its config file each time Home Assistant adds a camera to
  it, and for a moment the file is empty. The check after a restart could read it then,
  and raised the "couldn't patch Home Assistant" Repair although the patch had worked.
- **Protect Talkback: that Repair says what was found.** It said "HA no longer uses
  _create_temp_file()" whatever the cause. It now says whether go2rtc's config was
  empty, was ours for other streams, or was not amended at all, and the log has the
  line that was read.

## 2026.12.1-b6

- **Jukebox: the play action answers with how loud each room is.** `volumes` gives
  each room's volume from 0 to 100, and `muted` lists any room that is muted. An
  assistant can then tell you the music is playing at a volume of 0, where before it
  said only that it was playing. The `volume` this answer carried since b4, when one
  was asked for, is now in `volumes`.

## 2026.12.1-b5

- **Jukebox: a refusal is no longer reported as a server error.** When an action can't
  do what was asked (no favourite of that name, a guest not allowed to do it at a
  party), a caller over Home Assistant's API was answered `500`, as if Jukebox had
  failed. It is now answered `400` with the same words, and Home Assistant's log no
  longer shows it as a fault of Jukebox's. Automations fail on it as before.

## 2026.12.1-b4

- **Jukebox: two actions that answer what there is to play.**
  `casa_mia_jukebox.favourites` lists every favourite, radio station and Sonos
  playlist by name. `casa_mia_jukebox.search` searches the music library and Spotify
  together and answers with a few of each kind. They are for an automation or a voice
  assistant: until now only Jukebox's own page could ask.
- **Jukebox: the play action plays what a search found.** Give it the
  `media_content_id` and `media_content_type` from a search in place of a favourite's
  name.
- **Jukebox: a favourite's name need not be exact.** If one favourite holds every word
  you gave, it is played: `80s` plays "80s Hits" when nothing else fits. When several
  fit or none does, nothing is played and the action fails with the closest names.
  Before, only the whole name was accepted.
- **Jukebox: the play action takes a volume.** `volume: 20` sets each room before the
  music starts.

## 2026.12.1-b3


- **Jukebox: the play action answers with what it played.** `casa_mia_jukebox.play`
  now returns the favourite's name as Sonos has it, whether it is a station, the rooms
  and when it plays (now, next or added), to a caller that asks for a response. An
  assistant that plays music for you can then say what happened. Buttons and
  automations that don't ask for a response work as before.

## 2026.12.1-b2

- **Love it or Loathe it: a playlist's songs are not counted as played too often.** A
  song from a queue (a playlist, an album or one song you chose) is no longer counted
  towards "Songs played too often", and is never struck for it. The count is for a
  station that plays a song too often. A playlist left on repeat was counted before, and
  on its third or fourth time round a song was muted or the player was switched to a
  station. Loathed and loved groups act on a queue's songs as before.
- **Love it or Loathe it: a group set to the feeling it already has writes no line.**
  An automation that sets a group's feeling every few minutes filled **What happened**
  with "set to ignore" lines.

## 2026.12.1-b1

- **Intercom and Protect Talkback: checked against Home Assistant 2026.12.0.** The parts
  of Home Assistant they patch changed in three small ways, none of which affects them,
  so the warning in the log on 2026.12 has gone. Home Assistant 2026.12 adds talking
  through Ring cameras, and still has nothing for UniFi Protect, so both patches stay.
- **Protect Talkback's guide says that Home Assistant's own Talk button needs its
  Two-way audio preview** (Settings → System → Labs). The Camera Commander's Talk button
  doesn't.

## 2026.11.17

- **Jukebox: music on your own device carries on while it is locked.** A playlist on an
  iPad stopped a few minutes after the iPad locked. Home Assistant's page closes its
  connection to Home Assistant 5 minutes after it is hidden, and opens it again only
  once it is seen. The page asked Jukebox for each next song over that connection, so
  the next song couldn't be asked for. Three were skipped as unplayable, with the
  reason "3", and the music stopped. Now each song's start asks Jukebox over ordinary
  web requests, which a page that is playing can still make while the device is
  locked: where a library song or a station is fetched from, Spotify's sign-in for its
  player, and the request that tells Spotify's player what to play. A lost connection
  is now described in words, not as a number.
- **Camera compositor: Casa Mia keeps its video decoding within what the box can spare.**
  On an ODROID-N2+ with 4 GB, the board of a Home Assistant Blue, the kernel killed the
  app seconds after it started, as the survey decoded four 4K streams at once. Now:
  - The survey reads each channel's size and codec from the stream's own description,
    decoding nothing. Only a camera's own (smallest) channel is decoded, for the picture
    on its tile and the Cameras page.
  - Every decoder (a stream being read, the survey's decode, a recording made smaller)
    takes its share of the memory before it starts. Together they may use a quarter of
    the box's memory, and none starts that would leave the box less than a tenth free.
    A stream that doesn't fit isn't read: its camera shows a smaller channel or a
    snapshot, it is tried again every 30 seconds, and the compositor's **Health** (and
    the integration's Health sensor) says **Short of memory**, with the figures. A
    recording that can't be made smaller now says so on the card.
  - If something else on the box grows, the largest stream being read stops first,
    until the box has its tenth free again.
  - The log has the app's memory and the box's at start and after each survey, so a box
    that runs short leaves a trail. The kernel's kill leaves none of its own.
  - The app's allocator is set to give the memory a decoder has finished with back to
    the box.
- **Camera Commander: the debug box no longer has EDIT and RECORD.** They tried other
  sizes for the names and the motion dot on one device and wrote them to the log. Since
  2026.11.14 those sizes are the same on every device, so there is nothing left for them
  to find. The box still gives its figures; to change a size, use the commander's **Tile
  name size** and **Main camera name size**.
- **Camera Commander: a guest's limits hold while Casa Mia hasn't said what guest login
  is doing.** Until the app has said which logins are guests', the recordings around a
  clip's time and a smaller copy of a clip are refused to a login that isn't an
  administrator, where before they were given. With guest login switched off nothing
  changes: the wall tablets' logins still get both.
- **Jukebox: a Spotify device shows what Jukebox asks of Spotify.** On 2026-11-29
  Spotify refused searches until the next morning for its quota, which it counts across
  all of a developer account's Development Mode apps and doesn't publish. The device has
  Requests today and Requests in the last 24 hours. As diagnostics it has the searches,
  radio covers, things opened and songs played on phones since the record began, and
  the requests held back while Spotify asked Jukebox to wait. Asked to wait is a problem
  for as long as Spotify's wait lasts. Last refusal keeps how many requests had been
  made in the 30 seconds, the hour and the 24 hours before each refusal, so the next one
  shows what the quota allows. The record and the wait are kept across restarts: a
  restart had forgotten the wait, and Jukebox asked Spotify again during it, which only
  makes the wait longer. A refusal for the quota holds back only the kind of request
  refused, since Spotify counts its quota by groups of requests: that evening it went
  on playing songs on an iPad while it refused searches. A refusal with no reason, for
  Spotify's limit over 30 seconds, holds back everything. A phone's Spotify player is
  now told what to play by Jukebox, so that request is counted and waits as well.
  Jukebox's entities other than the announcement volumes are no longer taken out and
  made again at every start, so one that is disabled stays disabled.
- **Jukebox's sign-in dialog gives its redirect address as a placeholder**, as Home
  Assistant's check of a component (hassfest) refuses an address in a translation. The
  dialog says the same as before.
- **Camera compositor: a flush is no longer undone by a picture being drawn at that
  moment.** Flush empties the pictures for them to be drawn afresh, but a picture
  already being drawn, from what was there before, was kept once it was done. The same
  happened after a commander's layout was saved, which could show the old layout until
  the next drawing. Found by the tests of release 2026.11.16, which failed on it.

## 2026.11.16

- **Camera Commander card: Around then.** The clips dialog has a line under the chosen
  recording with the recordings from every camera around the same time, oldest first,
  such as the front door's person and then the drive's vehicle a few seconds later.
  Press one to play it, or Play all to play them one after another. A recording counts
  as around then when it started within a minute of the one before it, up to 10 minutes
  either side. For this, the Camera Commander integration keeps a week of UniFi
  Protect's events in Home Assistant's storage, so a recording from before this update
  says it wasn't noted. Plain motion isn't kept, and guests don't get the line, as it
  covers every camera.
- **Camera Commander card: a guest gets the recordings since they signed in, of the last
  24 hours.** Someone staying to look after a pet can watch its clips, but not what
  happened before they came. For a user a Guest Login endpoint signs in as, the main
  camera's name and chips open its recordings again. The list starts at the moment that
  phone or browser signed in (Home Assistant's own record of its session), or 24 hours
  ago if that is later, and its end says which. Each scan of their code is a new
  sign-in, so a guest who comes back and scans again starts from then. A phone kept
  signed in, or opened again without a scan, sees only the last day. The grey chip only
  shows a detection from that time. Nothing is offered while none of their endpoints is
  open, and a smaller copy of a clip from before is refused them. This is the card's
  limit only, as before: Home Assistant's own Media browser still serves any signed-in
  user. Your own logins and the wall tablets see exactly what they did.
- **Camera Commander: a recording that a device can't play is made smaller for it.**
  Home Assistant's UniFi Protect integration always gives a camera's recordings at the
  camera's full size in H.265, which the wall tablets can't decode. A clip played a
  second of sound and noise, was then downloaded whole, and failed with
  PIPELINE_ERROR_DECODE. Now, when a device can't decode a clip, the app makes a copy
  at 720p in H.264, with its sound, and plays that. A notice under the picture says so
  while the copy is made and while it plays. Making one can take a minute or two.
  After that, the same camera's clips go straight to a smaller copy on that device,
  until its browser is updated. Each copy is made once, and kept in the app's cache,
  which its backups leave out.
- **Camera Commander card: no Full button on a camera's full screen.** The camera already
  fills the screen, so the button only changed the commander underneath it, and a tap
  seemed to do nothing. It is still on the commander's own controls.
- **Camera Commander card: the room before the first control is left only at the
  screen's edge.** The controls leave a chip's height of room at each end, so a finger
  can reach the first button past a wall tablet's frame. That room is now left only at
  an end that is at the screen's edge, as on the full screen or a kiosk's Panel view.
  In a Tablet Layout panel, below Home Assistant's header or beside the commander's
  other cameras, the first control stands at the bar's usual 7 px from its end.
- **Camera Commander card: an error from Home Assistant no longer ends in two full
  stops**, as "Unknown command.." did.
- **Jukebox no longer needs Home Assistant's Spotify integration.** Searching Spotify,
  and opening an album, a playlist or an artist it finds, use Jukebox's own sign-in,
  and the speakers play it through the Spotify account added to Sonos. If you installed
  the Spotify integration only for Jukebox, you can remove it: it asks Spotify what is
  playing every 30 seconds, and Spotify counts those requests against the same limit as
  Jukebox's. An artist opens to show its first 50 albums and singles, but can't be
  played itself. Spotify lists the songs only of the account's own playlists and those
  it collaborates on, so anyone else's playlist can be played but not opened.
- **Jukebox waits when Spotify asks it to, and says until when.** When Spotify refuses
  because it has had too many requests, Jukebox asks it nothing until the time Spotify
  gave, where it used to keep asking and so kept being refused. A search says "Spotify
  has asked Jukebox to wait until 21:40", with Spotify's reason, such as
  QUOTA_EXCEEDED, and the wait is written to the log once. Any other refusal shows
  Spotify's own reason beside its number.
- **Jukebox keeps a copy of every Sonos playlist, so Home Assistant's backups hold
  them.** The copy is in Home Assistant's own storage (`casa_mia_jukebox.playlists`),
  with every song's address and what Sonos says of it, which is enough to put a
  playlist back later. Each playlist keeps the 5 versions it had before the current
  one, and a playlist deleted from Sonos stays in the copy with the time it went. The
  copy is brought up to date straight after Jukebox changes a playlist, and at a search
  when Sonos says a playlist has changed, which covers a change made in the Sonos app.
  It is also copied in full every day at 04:00 and when Home Assistant starts. The new
  Playlists copied sensor shows when that last happened, how many playlists and songs
  the copy holds, and any problem; a time more than a day old means the copying has
  stopped. Nothing can be put back from the copy yet.
- **Jukebox: a song a search finds says which playlists it is in.** Under the song's
  name and artist, a line such as "In Garden Party and Rainy Days" names the Sonos
  playlists that hold it, for a song from the music library or from Spotify. A song the
  library holds twice, on an album and on a best-of, shows the playlists of each copy
  on that copy's own row. If the speaker can't be asked, the search says so above its
  results.
- **Jukebox fetches each song's picture once, for the whole house, and keeps it.** Until
  now a song's picture in a queue, a playlist, a search or the phone's list was fetched
  from a speaker each time it was shown, in each room and on each device. Each album's
  cover is now fetched once and kept in Home Assistant's `.cache` folder, which its
  backups leave out. It has one address in every room, on every device and after a
  restart, and the browser keeps it for a year. A song with no picture isn't asked
  about again, and one that couldn't be fetched is tried again when it is next shown. A
  playlist's tile is made of these covers, chosen from the copy of the playlists, so
  showing the favourites no longer asks the speaker about every playlist. The new
  **Fetch the pictures again** button, on Jukebox's device, forgets them all, for a
  cover you have changed in your music library.
- **Jukebox looks up a radio song's cover once.** What Spotify answered for each song,
  its cover or that it has none, is kept in Home Assistant's storage. Each restart used
  to look every song up again, with three searches each.
- **Jukebox: the playlist editor and the queue editor are told apart.** They look
  alike, and a playlist played on a phone fills its queue with the same songs. So each
  title now starts with a **Playlist** or **Queue** label, and the line under it says
  what a change there changes: a playlist's changes are kept in the playlist and don't
  change what is playing, and the queue's change no playlist.
- **Jukebox: Play from here in a playlist.** A song chosen in a playlist's editor can
  be played from: the playlist plays in place of the room's queue from that song, in a
  Sonos room or on a phone or tablet, and the player offers to put the queue back.
- **Jukebox: Let go is now Done.** It unchooses the song in the editor, and it was read
  as "Let's go".
- **Jukebox on a phone or tablet: a song tapped after the music stopped is tried.** The
  music stops when three songs in a row can't be played. The count now starts again
  whenever someone asks for something, so a song tapped straight after that is tried,
  and the songs after it too.
- **Jukebox: a Spotify song paused on an iPhone's lock screen plays again from the lock
  screen.** After about 30 seconds paused with the phone locked, iOS put the page to
  sleep with Spotify's player in it, and play did nothing until the phone was unlocked.
  While a Spotify song is paused, the page now plays silence to stay awake, for up to
  half an hour. If Spotify's player is still slow to answer, the player says so and
  that unlocking the phone carries on, where before it said nothing.
- **Casa Mia Clock: a Kitchen face.** An open-frame iron wall clock: Roman numerals of
  flat bars between two rings, spokes to a black hub, and brass spear hands, the minute
  hand with a leaf-shaped counterweight, casting a soft shadow. It has the analogue
  clock's options: ticks choose which hours have a numeral, the face style gives numbers
  or plain bars in place of Roman numerals, and seconds, the date, a title and the time
  zone work as on Home Assistant's clock. The frame is black on a light theme and light
  on a dark one; the hands are brass on both. Like the other styles, it fills the place
  it is in.
- **Casa Mia Clock: the clock style is a list** of Digital, Analogue and Kitchen, in place
  of Home Assistant's two boxes. The rest of the editor is still Home Assistant's own
  clock form, so options Home Assistant adds later still appear; for Kitchen it shows only
  the options the Kitchen face uses.

## 2026.11.15

- **Breaking:** Jukebox searches Spotify, and looks up the covers of songs on the
  radio, with its own sign-in to Spotify instead of Home Assistant's Spotify
  integration's. If you haven't signed Jukebox in for listening on a phone, do it once:
  **Settings → Devices & services → Jukebox**, **Reconfigure** (the guide's "Songs from
  Spotify" has the steps). Search still needs Home Assistant's Spotify integration,
  which opens and plays what Spotify finds.
- **Breaking:** only administrators can listen to Spotify on a device of their own. A
  login listed under **Who may run a party** no longer can, because the page is given
  the key to the house's Spotify account. Make that login an administrator if it needs
  to.
- **Jukebox: a phone plays only a station that a Sonos speaker named.** A station is
  fetched for a phone only when a Sonos room is playing it or it is one of the Sonos
  favourites. A plain-http station passed on to a page reached over https goes by a link
  signed for the login that asked, where before the link worked without signing in.
  Until now any login could have Home Assistant fetch an address of its choosing,
  including one on the house's own network.
- **Jukebox: Home Assistant's page no longer runs Spotify's script.** Spotify's player
  for web pages plays in Spotify's own frame, kept apart from Home Assistant's page, and
  Jukebox's page tells it what to play with the same messages Spotify's script sends.
  Before, the script was fetched from Spotify into Home Assistant's page, where it could
  have done anything the signed-in person can.
- All four changes were raised in Jukebox's review for the Marketplace
  (hacs/default#14999).

## 2026.11.14

- **New: a camera's recordings, from the Camera Commander card.** A press on the main
  camera's name, or on a detection chip beside it, opens its recordings in UniFi Protect:
  a picture of each, newest first, a day at a time, under Detections, Doorbell, Sounds or
  Motion. The chosen recording plays beside the list on a landscape screen and above it
  on a portrait one, in a dialog that fills the screen up to 1280 px each way and takes
  the camera's shape. The list can be tiles or rows, which each device remembers. It
  fetches the day before by itself when you reach its end, and stops after 7 empty days
  in a row, with **Look further back** to go on. On a day busier than Protect's
  integration lists (its "max media" option), the dialog says the list may be
  incomplete. A guest signed in by Guest Login can't open recordings: for a guest, and
  for a camera without recordings, the name and the chips do what a press on the camera
  does.
- **New: what the main camera reports shows beside its name.** A chip for a person, a
  vehicle (its number plate when the camera read one), an animal, a package, a doorbell
  ring or a sound such as a smoke alarm or glass breaking, for as long as the motion dot
  stays after motion, newest first, at most three and then +n. Point at a chip for what
  it was and when. While the camera reports nothing, a grey chip says its latest
  detection and when, such as "Person 12:04". They come from the event entities on the
  camera's device, which UniFi Protect makes, or any other integration's. Each
  commander's Main camera select lists them in a `detections` attribute. UniFi Protect's
  event entities lose their time when Home Assistant restarts (fixed in Home Assistant
  2026.12), so the Camera Commander integration keeps the time each last fired, and the
  latest detection is still the right one after a restart.
- **New: the main camera says when it is live, and on which channel.** While live video
  arrives, a green LIVE pill follows the camera's name (DELAYED in grey on a device that
  plays it over HLS, some seconds behind). Beside it, three rising bars show the UniFi
  Protect channel playing: one filled for low, two for medium, all three for high, with
  its size when you point at it. A chip after them says what the live video is doing
  when it isn't simply playing its best: starting, a sharper channel getting ready
  behind the one shown, or a channel that wouldn't play, with the reason and when it is
  tried again. These pills and chips are as tall as the name and as see-through as the
  camera's controls.
- **New: a closer look on the main camera's full screen.** Pinch, or turn the mouse
  wheel, to enlarge the live picture, and drag to move it. While it is enlarged, a chip
  beside the camera's name says by how much, and the card asks for a larger channel
  where the camera has one. It goes back to the whole picture a minute after the last
  touch, or at a tap on the picture or the chip. This enlarges the picture on the
  screen; it doesn't move the camera's own zoom.
- **New: a card of your own in a commander's last place.** A Responsive commander has a
  new switch, **Keep the last place for a card**, which keeps the place in the corner of
  the picture clear of cameras (with too many cameras, **+n more** takes the place
  before it). The Camera Commander card's **Last place** holds a list of cards, and the
  first one that is showing fills the place, so an alert can go first and a clock last.
  Its editor adds cards with Home Assistant's card picker, moves and removes them, and
  edits each with Home Assistant's own card and Visibility editors. Each dashboard
  showing the commander can have its own.
- **New card: Casa Mia Clock.** Home Assistant's own clock card, with all its options
  and its editor, scaled whole to fill the place it is in, such as a commander's last
  place or a Tablet Layout panel. A clock card you already have becomes one by changing
  its type. See `docs/clock-and-buttons.md`.
- **New card: Casa Mia Buttons.** A few small buttons as the style guide's chips, four
  of which fit a Camera Commander's last place on a phone. A tap is Home Assistant's own
  action, so a button can toggle, open more-info, go to another page or ask first. Its
  editor is Home Assistant's own list, with its entity, icon and action pickers.
- **New: PTZ presets and zoom with a camera's controls.** A camera's PTZ presets are
  shown wherever its controls are. Up to three presets each have a button; with more,
  one PTZ button opens them out as a line beside the bar. A camera with a zoom has a
  **Zoom** button showing its level, which opens **Out**, the level, **In** and
  **Reset** (all the way out), a tenth of the zoom's range a step. The level is the
  camera's own, so it is right after a preset has moved the lens, and a level on its way
  shows as "40% → 60%". When Home Assistant refuses a preset or a zoom, the reason is
  shown with the controls for ten seconds. A tap elsewhere on the camera puts an opened
  line away. The Cameras page's previews show the presets, and a camera with presets and
  no controls can set where they go.
- **New: a lock, a gate or a garage door takes two taps.** The first tap only gets it
  ready: the button turns amber and says "tap again". A second tap works it, and a tap
  anywhere else, or six seconds without one, lets it be. Each control on the Cameras
  page has **Two taps**, ticked at first for a lock, a valve, a siren, and a garage
  door, gate or door; it can be ticked for any other control, such as a switch that
  opens a gate.
- **Camera Commander card: the controls are the style guide's chips.** The buttons over
  the main camera (Full, Sound, a camera's controls, PTZ, Zoom) are one size on every
  device, in capitals in Home Assistant's font, white on a see-through black and
  coloured while their entity is on, 5 px apart. They always keep their names: when the
  bar is too long the PTZ presets go behind the PTZ button, and a bar still too long
  wraps. The **Size** slider on the Cameras page is gone, and a size set there is no
  longer used. **Background** stays, at 45% by default instead of 60%; a camera whose
  Background was saved keeps it. Controls go down the right edge from the top by
  default, and a camera with its own edge keeps it. **Full screen** is now called
  **Full**, and is shown pressed while the commander has the screen.
- **Camera Commander card: a tap meant for a control lands on it.** A tap that misses a
  control, in the gaps between them or just beside one, no longer opens the camera full
  screen. The bar stands a button's height in from the frame at each end of its edge,
  and the end buttons' tap areas reach across that room: on a wall tablet, a tap meant
  for the button at the top of the frame pressed the one below it.
- **Camera Commander: the names are one size on every device.** A tile's name is 11 px
  and the main camera's 14 px, on a phone, a tablet and a computer alike. **Tile name
  size** and **Main camera name size** are now a % of those, and a commander set larger
  or smaller than the default is still larger or smaller by as much. The motion dot is
  half the size of the tiles' names, and its **Size** setting in the card's editor is no
  longer used. A name too long for its tile is cut short with "…", and the main camera's
  name stops short of the clock. The card always draws the main camera's name, and the
  clock while the main camera isn't live; under the Security look the name keeps its
  own colours.
- **Camera Commander card: Full works in the Home Assistant app on an iPad or an
  iPhone, and in Safari on an iPhone.** It showed only the main camera, in iOS's own
  video player. It now puts the whole commander over the app's window, over Home
  Assistant's header and sidebar. In Safari on an iPhone, Safari's own bars stay.
- **Camera Commander card: in a kiosk app that zooms its pages, Full keeps the zoom and
  the picture is sharp.** The browser's full screen dropped the zoom, so everything
  shrank; Full now fills the kiosk's window instead. The picture and the live channel
  are asked for at the zoomed size, where they were stretched.
- **Camera Commander card: a device only tries the live channels it can play.** The card
  asks the browser whether it can decode each channel's codec at its size, and leaves
  out any it can't decode smoothly. Many wall tablets decode H.265 only up to
  2560 x 1440, so a 4K or 2688 x 1512 high channel never showed a frame there, and
  trying it also stopped the channel already on screen. The app now reads each
  channel's codec along with its size. Android WebView 140 says yes to any size for
  live video, so the card asks about a video file too, which it answers correctly.
- **Camera Commander card: the main camera's full screen opens with its live picture
  straight away.** Opening or leaving it started the stream again from nothing, which
  could leave the screen black for 5 to 10 seconds. The playing stream now carries on,
  and a sharper channel for the new size is made ready behind it. Home Assistant's log
  says when a card's live video starts, and how long its first frame took.
- **Camera Commander card: it no longer grows into its size.** In the card editor's
  preview, and on the dashboard when the window was resized, the card started as a thin
  strip with a squashed picture and grew to its shape over a third of a second.
- **Camera Commander card editor: its options are in sections that start collapsed**
  (View, Behaviour, Intercom, Notifications, Last place, and Connection and
  performance), with the Commander select above them.
- **Camera Commander: a camera chosen as the main camera doesn't start with an old
  picture.** The one kept from the last time it was the main camera could be hours old.
  A picture older than the commander's "stale after" time now gives way to the camera's
  newest until its channel's own arrives.
- **Camera Commander, Responsive layout: fewer empty spaces in a space taller than the
  cameras' shape.** With 4 cameras in 768 x 1024, 5% of the space is empty, where it was
  22%.
- **Camera Commander: a camera's new motion sensor is found as soon as Home Assistant
  adds it,** instead of up to 30 seconds later.
- **Camera Commander: debug.** With a commander's debug on, the card's box of figures
  gives the sizes in use and where the card is, and **EDIT** and **RECORD** try other
  sizes on the device and write them to the Casa Mia log. The debug box that was drawn
  into the picture is gone, as live video covered it.
- **Fixed: Cameras page: the controls' positions went back to Top** after a click on a
  preview, a caption or an entity in a control's list, and an entity's list opened again
  after a choice made with the mouse.
- **Camera compositor page: a camera's channels are listed low, medium, high** when the
  cache is sorted by name.
- **Over layer editor: Home Assistant's card picker and card editor load the way Home
  Assistant 2026.11 needs,** and the editor says so if they haven't loaded within 15
  seconds.
- **Casa Mia Intercom and Casa Mia Protect Talkback: checked against Home Assistant
  2026.11.3.** Each warned in the log on every Home Assistant but 2026.11.0; now it
  warns only outside 2026.11.0 to 2026.11.3.
- **Jukebox: a replaced or cleared queue can be put back.** Playing something in place
  of the queue, or clearing it, no longer asks first, and the player offers to put the
  queue back for 15 seconds, with the same songs, at the song and the place it had
  reached. Before replacing or clearing, the speaker keeps a copy as a playlist called
  "Jukebox undo copy", which Jukebox doesn't list and deletes after two minutes. If the
  copy can't be made, the queue is left as it is and the reason is shown. The phone
  player puts its own queue back too.
- **Jukebox: a song on the radio can be added to a playlist.** **Add to a playlist**
  under the song's title lists the Sonos playlists, with the one last chosen on that
  screen first. The song added is the one found on Spotify for its cover. A song that
  hasn't been found is looked for again when the button is pressed, and says why if it
  still can't be added.
- **Jukebox: a song can be moved or copied to another playlist.** Tap a song in a
  playlist, or choose it in the editor, then **Move to another playlist…** or **Copy to
  another playlist…**. A moved song is taken out of the first playlist only once it is
  in the other, and Jukebox says if it is left in both. Jukebox asks before putting a
  song in a playlist that has it already.
- **Jukebox: a new playlist can be started from a song,** wherever you choose a
  playlist for a song from the radio or for one moved or copied from another playlist.
- **Jukebox: a playlist's tile shows its songs as they are now,** after songs were
  added, moved, taken out or sorted.
- **Jukebox: more songs on the radio get their cover.** A song is no longer missed when
  Spotify lists karaoke and tribute versions of it first: each song is looked for with
  three searches at once, by its title and artist, by the two the other way round, and
  by the plain words without "feat." or a title's bracketed words. A name spelt with an
  accent or a hyphen by one of them and not the other no longer stops a song being
  found. A title with "(Radio Edit)" chooses the song before a remix of it. When no song
  is accepted, the log lists the songs Spotify sent.
- **Jukebox: announcements can have a voice of their own.** After the Configure dialog,
  Jukebox asks for the speech engine's language and then one of its voices; left empty,
  the engine's default is used, as before. The dialog's **Voice** is now called
  **Speech engine**. An announcement's words are made once, before anything plays, so
  the music is no longer dipped while the speech engine works, and an engine that can't
  say them is each room's result, with nothing played.
- **Jukebox: red is kept for what can't be got back.** Deleting a playlist, saving the
  queue over one and taking out repeated songs ask in red. Stopping the music asks in
  amber, and ending the party is no longer red.

## 2026.11.13

- **New: Jukebox's micro player**, a card for a sidebar or any small space. It is the picture of what a room is playing, with no controls. Small bars on it move while music plays and stand still while it is paused, when the picture also loses its colour. A crossed speaker shows a muted room, and a warning sign a room that isn't answering or a Home Assistant that can't be reached. A quiet room is shown as a speaker, or an icon or picture of your choice.
  - Choose a room, or leave it empty for one picture for each thing playing. A new card starts with a room that is playing.
  - The picture comes in three sizes, small (120 px), medium (184 px) and large (248 px), each a whole number of rows of a section, and sits in one of nine places in its card. The card has the look of Home Assistant's own cards; **The picture alone** leaves the card out.
  - A tap opens the big player, or does any of Home Assistant's usual tap actions, such as Navigate to `/jukebox`.
- **Jukebox: any card's button can open the big player**, with a tap action of `fire-dom-event` and `casa_mia_jukebox: {room: media_player.kitchen}`, and optionally `tab`. The guide has the YAML.
- **Fixed: Jukebox: a radio station's song now gets its cover from Spotify.** None was ever found, because the search Jukebox used gave each song without its album. Songs found on Spotify in the search box now have their pictures too.
- **Jukebox: a station's song gets the right cover more often.** It is chosen from all the records Spotify has the song on: the song's own artist before a collection, the song as the station named it before a live or remastered one, the single before the album, then the earliest. A song by two artists joined into one name ("and", "feat.", "x", "with") is found too.
- **Jukebox: Spotify's pictures reach a screen that can't reach the internet**, such as a wall tablet kept on the house's own network. Home Assistant fetches them and passes them on, as it does the speakers' own pictures.
- **Jukebox: the big player's cover grows to fill a large screen**, up to 640 pixels across, where it stopped at 380.
- **Jukebox: signing in to Spotify no longer brings Home Assistant's warning** about an update listener, which Home Assistant 2026.12 would have turned into a failure.
- **Jukebox: the log says when a station's words for its song can't be looked up on Spotify**, at Info. Switch on **Enable debug logging** for Jukebox to see each lookup.
- **Love it or Loathe it: what it did to a player is no longer told once the next song has started.** Jukebox's big player went on saying "Volume 8% to 2% until the next track" under the song after an advert. A skip, and a return from another station, are still told, as they are why the song is playing.
- Jukebox's guide has a picture of the micro player, and its pictures show real songs with their covers.

## 2026.11.12

- **Breaking:** Auto Dashboards no longer makes a page for each commander. A camera dashboard deployed before this release keeps its commander pages until its next **Deploy live**, which removes them. Before you deploy, put each commander on a dashboard of your own with the Camera Commander card, and point any button or kiosk that opened a commander's page at that dashboard.
- **Breaking:** Sensor Watch no longer sends an event for each sensor that is unavailable because its integration failed to set up, and no longer counts each one in Status and the counts. The integration has one event and is counted once. An automation that waits for one of those sensors by its entity should follow the integration's event or the sensor's group, or have that sensor critical when unavailable, which is never rolled up.
- **Breaking:** the Dash-Bored page no longer reloads itself after an update unless you ask it to. For wall tablets, switch on **Reload pages by themselves after an update** in Dash-Bored's Configure dialog.
- **New: Jukebox, for Sonos speakers.** A new integration, added under **Settings → Devices & services → Add integration → Jukebox**, with a page of its own in the sidebar. It shows a player for each thing playing in the house and lists the rooms that are quiet. Tap a player to open it over the whole screen, with play, pause, skip and stop, a volume and a mute button for each room, rooms added or taken out with one tap, and the favourites saved in Sonos. It finds the speakers by itself and changes none of your dashboards. Jukebox is Alpha; its guide is `docs/applets/jukebox.md`.
  - **The queue.** Tap a song to play it, drag it to move it, or take it out. The queue can be cleared, or saved as a Sonos playlist, either as a new one or over one you already have.
  - **Search.** One box searches the Sonos music library and Spotify together, and anything found can be played, played next or added to the queue. With the box empty you can browse both. Spotify needs Home Assistant's Spotify integration.
  - **Playlists.** A Sonos playlist can be opened to see its songs before it is played. The people allowed to change playlists can move songs, take them out, add to them, sort them (with a way back) and remove duplicates. On a wide screen, **Edit side by side** shows the queue or the playlist beside Search, and songs are dragged across to their place.
  - **Radio.** For a station, Jukebox shows the cover of the song playing, found on Spotify from the title and artist the station sends, with the station's picture as a small badge. Each song's title and artist are sent to Spotify as a search from your account.
  - **On the device in your hand.** **This phone** (or tablet, or computer) is listed with the quiet rooms. It plays Sonos playlists and favourites, the music library, Spotify and radio through the device's own speaker or earbuds, with a queue of its own, and the lock screen's and earbuds' buttons work. Library songs need the music share added to Home Assistant under Settings, System, Storage, with Media as its usage. Spotify needs Jukebox signed in under **Reconfigure**, using the Spotify developer app you made for Home Assistant's Spotify integration with Web Playback SDK ticked.
  - **The party lock.** Press **Party** and the queue, the rooms and their volumes can only be changed from Jukebox. A change made any other way, such as from the Sonos app on a guest's phone, is put back within a few seconds and listed on the player. Only the people under **Who may run a party** in Jukebox's Configure dialog (and administrators) can start or end a party. The logins under **The house's own screens** can change the music during a party once someone running it allows that, and can change playlists only while no party is on. During a party the speaker holds a copy of the queue as a playlist named "Jukebox party copy", which you will see in the Sonos app; it is deleted when the party ends.
  - **Announcements.** The action `casa_mia_jukebox.announce` plays a chime, then a sound or a message in the voice you choose, over whatever each speaker is playing, at an announcement volume set for each room. While a quiet-hours entity you choose is on, only an announcement marked `priority` is played. Each room's result is in the action's answer, the `casa_mia_jukebox_announced` event and the **Last announcement** sensor. Sonos S2 speakers only.
  - **For automations.** The action `casa_mia_jukebox.play` plays a favourite or a Sonos playlist by name in one or more rooms. A **Party** binary sensor is on during a party, and **Changes put back** counts what the party lock undid, also told by the event `casa_mia_jukebox_put_back`.
  - **Cards.** **Players**, **Now playing**, **Quiet rooms** and **Shortcut** (one favourite in the rooms you choose), each with a form in the dashboard editor, for a page of your own. **Show Jukebox in the sidebar** in the Configure dialog can be switched off if you use one.
  - **With Love it or Loathe it.** Its thumbs are on the big player and the Now playing card, and the player says what it changed and why.
  - Casa Mia's own page has a Jukebox tile. Jukebox is also published by itself, for a house without Casa Mia, from `gazoodle/casa-mia-jukebox`; the app doesn't put an older Jukebox over a newer one installed from there.
- **Sensor Watch: Snooze.** A fault you know about and can't fix yet, such as a cloud that is down, can be snoozed for 4 hours, 1 day, 1 week, 30 days or until a date. It then leaves Status, Problem, the counts, the card's list and the sidebar's notifications, so a fault that comes after it shows. It stays in sight: the card keeps a line for it (unless **Hide snoozed items** is on), the page lists it dimmed under Snoozed, and Status has `snoozed` and `snoozed_list`, each with who snoozed it and until when. Snooze is on each row that needs attention on the page, and on the card when **Snooze from this card** is on in its options.
- **Sensor Watch: a snooze ends by itself.** At its time the fault is said again, with how long it has lasted, and a phone hears of it. It also ends when the fault gets worse, when it becomes another kind of fault, and once the fault has been gone for 15 minutes. Critical can't be snoozed. The time is kept across restarts.
- **Sensor Watch: new actions `casa_mia_sensor_watch.snooze` and `unsnooze`**, for automations and for a button on a notification. The List action answers those snoozed apart, in `snoozed`. Automations go quiet for a snoozed fault without being changed: what was said is withdrawn (`casa_mia_sensor_watch_withdrawn`, reason `snoozed`), never said to be back to nominal.
- **Sensor Watch: a failed integration is one problem.** Its unavailable watched sensors are rolled up into one row, "not connecting, 4 watched sensors unavailable", on the card, the page, Status and the notifications, so one cloud that is down no longer hides every other fault. Tap the card's row to list them. A sensor at critical stays on its own row, as does one with a bad reading, and one still unavailable five minutes after the integration recovers gets its own row again.
- **Sensor Watch: a failed integration is named by the integration**, with its entry's title after it. Its message's wording changed with it, for an automation that matches the text.
- **Sensor Watch: a retry is no longer a recovery.** An integration that kept retrying was said to be back at each try. It now stays failed until it has loaded.
- **Sensor Watch: a failed integration reaches your phone.** A new failure was marked as found at Home Assistant's start, which the Notify on Sensor Watch blueprint and the device triggers leave out.
- **Sensor Watch: old faults don't tell your phone again** after each restart and each Refresh state; only the sidebar's notification is raised again. How long a fault has lasted now survives a restart.
- **Sensor Watch: Ignore is no longer good news.** It said "Back to nominal". Now the sidebar's notification goes and nothing is said to be back. The same goes for an integration you disable or delete.
- **Sensor Watch: a sensor back with a fault says so.** When it went from unavailable to a bad reading at the same level, it went on saying "unavailable".
- **Auto Dashboards: a live page for each camera, and nothing else.** The commander pages were being mistaken for the way to show a commander. A commander's **Dashboard page** switch has gone with them.
- **New guide: A camera commander on your home page** (`docs/how-to/commander-on-your-home-page.md`), from installing Casa Mia to a commander on a Tablet Layout view.
- **Love it or Loathe it: a station is chosen from the players' favourites, and keeps its name and picture.** **+ Add a station** lists the favourites of the entry's players, and a station chosen there is played as the favourite, so the speaker shows its name and logo after a switch. A station that is no favourite can still be given by its address. Stations you already have are kept as they are: to get the logo, remove one and add it again from the list.
- **Love it or Loathe it skips a loathed song in a queue**, where its group would mute it or switch station. After five skips in a row the next song gets its group's own action.
- **Love it or Loathe it's Last match sensor has a `players` attribute**: for each player, what was last done, why, when, and whether it is still in force. The event's `action` is `skip` for a song that was skipped.
- **Fixed: Love it or Loathe it turned the volume down further for each loathed song or advert straight after another**, and never put it back. The change now starts from the volume that was just put back.
- **Fixed: Love it or Loathe it took a player that reports no address for what it plays to be on the first station in the list.**
- **Dash-Bored: sighting photographs need a login.** Before, anyone with a sighting's id could fetch its photograph. A page is sent an address signed for its own login, so the photographs show as before.
- **Dash-Bored: a UniFi Protect camera's sighting keeps the still taken at the moment of the detection**, no longer replaced by Protect's own thumbnail, which came through Protect's internal client.
- **Dash-Bored: an alert Sensor Watch withdraws leaves the pages** without a "back to normal" story.
- **Fixed: Tablet Layout: a gap line's `color` in a dashboard's YAML could run script** for everyone who opened that dashboard. Any CSS colour still works, but can't become markup. An edge's `size` in the edit mode's labels is always a number too.
- **Fixed: in Safari, a menu in a dialog opened again as soon as something was chosen from it**, on every page of the app and on Sensor Watch's page.

## 2026.11.11

- **People: gender, pronouns and date of birth.** Each person can have them, all optional, so messages can be worded to fit the person. Pronouns are she/her, he/him, they/them, or any others with all five forms typed in; when they aren't set, they/them is used, never a guess from the gender. The date of birth can be the whole date, the year alone, the year and month, or the day and month. A day without its month, or a month on its own, shows a warning saying what is missing.
- **People: a line under each person says their age and birthday, with their pronouns.** For example "She is 42, and turns 43 in 12 days, on 3 December", "It's their 21st birthday today" or "Her birthday is on 5 November". It says only what the date of birth gives: with the year alone, "He turns 43 this year". Without pronouns it uses they/them, as the People action does.
- **People: someone with no phone or car can be added** by linking them to a Home Assistant person.
- **People: the home page's People tile shows whose birthday is next**, and in how many days.
- **New action: People** (`casa_mia.people`). It answers with each person's name, Home Assistant person, gender, pronouns, age and days to their birthday, for everyone or for one person. Phone numbers and plates are not included.
- **People: a change is announced.** After every change saved on the People page, Casa Mia fires the event `casa_mia_people_changed`, so whatever uses the People action can ask again at once.
- **Dash-Bored: Digs shows who is about the house.** Someone Home Assistant tracks is in the house while they are at home and walks out when they leave. Someone it has no way of placing, such as a child or a pet with no phone, is always about.
- **Dash-Bored: Digs draws children by their age.** When Casa Mia's People has someone's date of birth, Digs draws a child of 5 to 12 shorter than a grown-up, and a younger child shorter still, walking more slowly. On a person's birthday they wear a party hat. Only the age band and whether it is their birthday reach the page, never the date. Without Casa Mia everybody is drawn grown, as before.
- **Dash-Bored: Digs' babies crawl.** A baby under two is drawn sitting, or crawling on hands and knees when it moves about. It stays on the floor it is on and indoors, never climbing a ladder or going into the garden, and it is never seen to arrive or leave.
- **Dash-Bored Digs: a board in the garden, "Follow the imp".** Pressing it sets the imp off at once for five goes, one after another and anywhere in the house, with the view following him. His last crate goes down beside the board, which is blown up with it and so switched off, and the repair bot puts it back.
- **Dash-Bored Digs: the people have only their first names over their heads**, so that two standing close together no longer run into each other.
- **Dash-Bored: Digs always shows you the imp.** When he turns up for a prank, the view goes to him even if you touched the page in the last minute. A touch while he is at it gives you the view back.
- **Dash-Bored: Digs no longer goes blank for some people's names.** Each person's clothes are chosen from their name, and for about half of all names the choice fell outside the list of colours. The walking figures then had no colour to draw with, and the whole page stopped drawing.
- **Dash-Bored: a family that fails to draw now says so.** A fault in drawing used to leave a blank page. It now shows a red box with the error and the time it started, and tries again at the next change.
- **Dash-Bored: the page reloads itself after an update** once nobody has touched it for a minute, so a wall tablet stops running the old version with nobody there to press Reload. Dashboard cards still wait for the Reload button.
- **Sensor Watch and Love it or Loathe it: a notify blueprint you have changed is kept.** Each integration installed its blueprint and replaced it whenever it differed from its own copy, so changes you made to it were lost at the next start of Home Assistant (and, for Sensor Watch, whenever its groups or notify actions changed). Now a copy is kept up to date only while nobody has changed it. A changed copy is left as it is, and Home Assistant's log says so; Sensor Watch's then no longer offers new groups and notify actions in its lists, though typing one still works. Delete it to have the current one again.
- **Sensor Watch, Love it or Loathe it, Dash-Bored and Tablet Layout: a card's help link goes to its own repository.** Where you add a card, Home Assistant links each card to its documentation, and every card linked to Casa Mia's repository. Each now links to the repository it is published in; Casa Mia's own cards still link to Casa Mia.
- Sensor Watch, Love it or Loathe it, Dash-Bored and Tablet Layout: the install steps on each one's own repository start with searching for it in HACS or the Marketplace, with adding the repository by hand as the way until it is in HACS's default list.

## 2026.11.10

- **Dash-Bored: Digs' household walks all over the house.** Each person at home walks from room to room, up and down the ladders, and out through a door at each end of the ground floor into the garden and over to the outbuildings. They take steps as they go, face the way they are walking and climb the ladders hand over hand, and stay 10 to 40 seconds where they get to. Most trips end in a room with a light on, and nobody goes out of doors after dark or while it is raining or snowing. Someone who leaves home walks off the left of the garden, and someone who comes home walks in from there.
- **Dash-Bored: Digs shows you round when nobody is using it.** On the page, a minute after the last touch, the view follows one of the household about the house, and goes over to whoever sets off when the one it follows stops. When the imp turns up, it follows the imp until the bot has mended his hole. The line at the foot of the screen says whom it is following. Any touch, scroll wheel or key gives the view back to you at once, and the tour starts again after another minute with nothing pressed. It does not run on a dashboard's card, on a room's card, or where the device asks for less movement.
- **Dash-Bored: Digs' lights look like lamps, of the kind their names say.** A light whose name has "lamp", "floor light" or "uplighter" in it is a standing lamp on the floor. One called a spotlight, spot or downlight is a spotlight in the ceiling, and one called a strip, plinth or under-cupboard light is a strip of light under the ceiling. Any other light is a pendant hanging from the ceiling, and out of doors every light is a lantern on its post. A lit lamp casts a pool of light, brighter the further up it is turned. The names are read in English. A room with a standing lamp is a block wider to make room for it.
- **Tablet Layout by itself: its repository's front page no longer says it isn't published.** That page is made from Tablet Layout's guide, which still said so in 2026.11.9 after the repository was published. A change to the guide now counts as a change to Tablet Layout, so the next release publishes it again with the guide as it is.

## 2026.11.9

- **Topology, begun: how a home's rooms fit together, kept in Home Assistant.** Casa Mia now keeps a record of the buildings and sites above Home Assistant's floors, and of which area leads to which, with an optional direction at each end (any of the sixteen points of the compass, up or down). It has a page of its own in the app, with a tile on the app's home page: each room with its ways out, where adding a way to one room adds it to the other too; the buildings and sites; anything that names a room or floor Home Assistant no longer has; and a picture of it all, drawn by Mermaid, whose text can be copied. Dash-Bored's use of it comes in a later release. Programs can follow it over Home Assistant's websocket (`casa_mia/topology/subscribe`), and it is there even while the app is stopped.
- **Dash-Bored: a fourth family, Aurora.** The house in the current web style: tiles of glass over a sky that turns warmer as lights come on. It is a set of screens, each filled with tiles of different sizes with no space left over. The home screen has a greeting that says how the house stands, Sensor Watch's alerts, the house's scenes, the power being drawn with a line of its last hour (if the card names a power sensor), a thermostat's ring and a tile for each floor. Each floor then has its own screens of room tiles, and floors with few rooms share a screen. A small tile has a round button for each of its first few devices and opens a sheet with the room's scenes, a fader for everything that has a level and a key for the rest; a tile with the room for them has those faders and keys on it. On a big screen the lettering and controls on a tile are up to 1.6 times bigger. Swipe between screens, press the tab at the left or right edge, or use the bar that floats at the foot of the page, which also has a search and a button to choose another style. A lock, a garage door, a valve or a siren takes two presses on its key. It is also a card, **Casa Mia Dash-Bored Aurora** (`custom:dash-bored-aurora`). It has been seen on the test Home Assistant in a desktop browser, not yet on a tablet.
  - **Cameras.** A room with a camera has the camera's picture behind its tile, and the tile is bigger to show it. The home screen has a tile of every camera, those that saw something lately first. A room's sheet has each camera's picture at the top, and under it what Casa Mia's Cameras page set up for the camera, where the Casa Mia app is installed: its presets as buttons, its zoom as a slider and its page controls. Press a picture to see the camera live. A picture says what the camera last saw, or the time the still was fetched, since a still is not a live picture; one that can't be fetched says so.
  - **Modes and sources.** A room's sheet has a row of buttons for each setting that is a choice from a list: a thermostat's mode, preset and fan, a player's source and sound mode, a fan's or a humidifier's mode, a water heater's mode, a vacuum's suction and a light's effect. The one in use is filled in. The other families don't show them yet.
  - **Skins.** Seven sets of colours, after HA Dial's themes: Aurora (the sky that turns from cold to warm as lights come on), Ember, Verdant, Cobalt, Rose, Acid and Alloy. The round button on the bar shows the colours in use; press it and the bar offers all seven. The choice is this browser's own. A card can name its skin with `style:`, and then has no button. A skin changes colours only, so the screens are laid out the same in every one.
  - **Skins for the seasons and the holidays.** Snow, Christmas, Fireworks, Valentine, Spring, Easter, Summer, Autumn and Halloween. Each has its own colours and its own decorations: something that drifts over the page (snowflakes, petals, leaves, hearts, bats, gulls, fireworks), a strip along the foot of the page (a snowdrift, presents, a meadow of daisies, the sea, fallen leaves, a graveyard, a skyline), a drawing in the corner of the greeting (a snowman, a tree with presents, a clock that tells the time, a sandcastle, a hedgehog, a pumpkin and a ghost) and for some a string of fairy lights, a cobweb or the sun along the top. What drifts down swings and is pushed about by the wind, lands on the tiles, the bar and the ground and heaps up there, and every five to eight minutes a machine comes to clear it; hovering over a tile or pressing it tips off what is on it. The decorations move no tile and take no press, and nothing moves if the device asks for less motion. **Almanac** wears the one the date calls for: a holiday's on its days, otherwise the season's, with the seasons the other way round south of the equator. Fireworks and Halloween are always on a dark page, whichever theme Home Assistant is using.
- **Dash-Bored: a fifth family, Digs.** The house cut through from the side and built of square blocks, standing in its garden. Each floor is a storey and each device is a block to press: a lamp that lights the blocks round it, a window with its blind, a door for a lock, a stove for a thermostat and a lever for a switch. The blocks have no names on them, so the first press on one only chooses it and says what it is, and a press on the chosen block switches it. A lock, a garage door, a valve and a siren take one press more, which cracks the block first. Pressing a dimmable light, a blind or a thermostat brings up a stack of ten blocks that sets its level. Hearts are the house's health, one lost for each door left unlocked, each Sensor Watch alert and each device not answering; pressing them says what each is for. There is a bar for the power in use, the scenes along the bottom, the forecast as signs in the garden, a sky that keeps the time and the weather, and a figure for each person at home, walking about in the lit rooms. A camera is a picture on the wall, three blocks wide: its latest still, drawn as coarsely as the blocks are, over its name, and a press opens Home Assistant's own dialog. A house wider than the screen is scrolled sideways, with a map of all of it to press, and a signpost in the garden opens the choice of family. It is also a card, **Casa Mia Dash-Bored Digs**. Not yet in it: what a camera last saw, an alarm's code and a thermostat's modes (an alarm opens Home Assistant's own dialog).
  - **A big house, or one not yet sorted into floors.** A room with more than eight lights has one chandelier, and one with more than eight switches or with scenes of its own has a chest; either opens a list of everything in the room by name. Pressing a room's name switches all its lights. Areas on no floor are a building of their own in up to three storeys, an area named as an outbuilding (a garage, a barn, a workshop) stands by itself, and a board in the garden says how many rooms are on no floor and how many devices are in no area.
  - **An imp.** Every few minutes it turns up with a crate of TNT, blows a hole in the part of the house on the screen, and a repair bot flies in and mends it a block at a time. It is only a show: nothing is switched and nothing takes a press. It does not happen where the browser asks for less movement.
- **Dash-Bored: a sixth family, Contraption, begun.** One room as an absurd machine that ducks go through: the kitchen (the area with "kitchen" in its name, or else the first room). A dumb waiter carries the ducks up a shaft in the middle, arrows send them out along wings that climb and drop by escalators, slides and lifts, and tunnels under the sheet take each duck that goes down a hole to the hole it comes up at, so no duck is ever made or lost. Each device is a tile, and the duck passing through is its engine: a light's duck runs on a belt, jumps on a sprung board or walks in a treadwheel to turn a dynamo, and the light being on is its clutch being in, so a tap on the tile switches it. Where the stream goes up or down past a light, the light stands upright with a paddle wheel or a ladder. Lights in a Home Assistant light group are one machine on a shared shaft. A device that is not a light is a packing crate for now, and a tap on a lock, a garage door, a camera or an alarm opens Home Assistant's own dialog. A device that stops answering goes under a dust sheet with a sign saying since when, and with no connection the ducks go to sleep and the page says since when. A bot on a unicycle comes to mend a rattling bolt or a squeaking bearing, and to shovel up what the ducks leave behind. While a machine is being made ready, a pressure gauge in the middle of the screen shows how far it has got, with each stage named under it and counted as it goes. There are three skins (patent engraving, blueprint and tin toy) and a slider for the size of a tile. It is also a card, **Casa Mia Dash-Bored Contraption**, which takes `rooms` to name another room and `style` to fix its skin. Not yet in it: the rest of the house, scenes and setting a level.
- **Dash-Bored: you no longer have to know about the corner to change family.** The first time a browser opens the page it is shown the choice of family, where it used to open as the Gazette and say nothing of the others. Closing the choice without pressing a family keeps the Gazette. Each family now has something of its own on the page that opens the choice again: the Gazette a ruled box beside its name marked "Other editions", the Console a maker's plate after its era switch, the Fridge a takeaway menu under a magnet beside the three that say whose fridge it is, Contraption a lever marked "Change machine" at the end of its heading, Aurora the four squares on its bar and Digs its signboard. The last line of the choice lists them. They are on the page only, not on a card, and two presses in the page's top right corner still work. The choice is three across and two down on a screen that is wider than it is tall, and two across and three down on an upright one.
- **Dash-Bored: every era of the Console is built.** Turn the era switch to 60, 80 or 90 for the three new ones.
  - **Nixie, the 1960s:** a rack of test instruments. A room's temperature is in nixie tubes, each with all ten figures to be seen in it, one behind another; the two meters at the top have needles. A room's lights are a magic eye, knobs are instrument knobs on a skirt with the heating's setting in tubes, switches are lever keys under a neon lamp, with a red cover where they are guarded, and scenes are round lit pushes. Alerts are on a strip from a teleprinter, and a room's chart is an oscilloscope.
  - **Bargraph, the 1980s:** a panel of black hi-fi separates. A level is set with a fader, which is slid, with a ladder of LEDs beside it; the heating keeps a knob, in a ring of LEDs, with its setting in fluorescent figures. Switches are soft-touch keys with an LED, under a flap of smoked perspex where they are guarded, and scenes are a tuner's numbered presets. The meters have fine orange needles, with a fluorescent display in every third room. Alerts are on a dot-matrix line, and a room's chart is a spectrum analyser.
  - **Beige, the 1990s:** a panel of moulded beige plastic. The meters are LCDs, with the segments that are not lit still to be seen, and nothing on the panel moves unless it is pressed. A level is set with a jog dial, with its setting on an LCD under it. Switches are rockers marked I and O, beside a keylock where they are guarded, and scenes are function keys under a paper strip. Alerts are on a character LCD, and a room's chart is in a window, with a line in its own colour for each device.
- **Dash-Bored: the weather and the forecast on the Console, in every era.** They are beside the Outside air meter, which is as it was, and use the weather entity it reads; one that gives no forecast by the day has the weather now and nothing for tomorrow or the days after.
  - **On the 1950s panel** there is a barometer, lettered Stormy, Rain, Change, Fair and Set fair. Its black hand points at the weather now and its brass hand at tomorrow's, and a slip in its window has Home Assistant's own word for the weather now (Snow, Fog, Thunder). Beside it the forecast is a desk calendar with a card for each of the next four days: the day, a picture, the weather in a word and the high and low.
  - **On the other four panels** the weather is a window with the same five words across it, a row of lamps for now and a row for tomorrow, and Home Assistant's own word beneath. The forecast is a window with a column for each of the next four days. Each era makes them from its own parts: neon lamps and nixie tubes behind dark glass in the 1960s, a tuner's lit dial with pointers and red LED figures in the 1970s, a fluorescent display with a green and an amber LED in the 1980s, and an LCD like a home weather station's in the 1990s.
- **Dash-Bored: three cards that show part of the Console.** The Console instrument card shows one entity as its control: a knob, a switch, a screen, thumbwheels, a knife switch for a scene, or a meter for a temperature, humidity or power sensor. It is drawn on its era's panel, or with that option off on the dashboard's own card. The Console room card shows one room's chassis, and the Console warning lamps card shows Sensor Watch's warnings, with a green lamp when all is well. Each card has an editor, and draws in the era it names, or else in the one last chosen on the Console in that browser.
- **Dash-Bored: a meter panel card, for an electricity meter in the Console's style.** The new card **Casa Mia Dash-Bored Console meter panel** draws a chassis for each device you choose: the era's meter for each voltage, current and power, and a register for each total of energy. A three-phase meter has a column of meters for each phase. The chassis is drawn to fit the width of its card, so the meters fill a wide card and stand side by side in a narrow one; a very narrow card has them in one column. Scales are chosen from the readings, or set with `limits`. Where Sensor Watch watches a sensor, its bands set the scale, its warning lights a lamp under the meter, and a stale sensor's meter goes dark. The guide's "A meter panel" has the options.
- **Dash-Bored: a card for one room, in four more families.** The Fridge, Aurora, Digs and Contraption each have a room card (`dash-bored-fridge-room`, `-aurora-room`, `-digs-room`, `-contraption-room`), as the Console has. It shows one room and nothing of the rest of the house, for a dashboard page that is about that room, and it is the size of an ordinary card. You choose the room in the card's editor, and the style too where the family has styles. The Fridge's is the room's polaroid and magnets on a piece of the door; Aurora's is the room's sheet of faders and keys, always open; Digs' is the room cut out of the house with its walls and roof, its blocks fitted to the card's width; Contraption's is the room's machine without the slider. A room card does not show the weather, the power in use or Sensor Watch's alerts, which are about the whole house. The Gazette has no room card: a newspaper is an overview.
- **Dash-Bored: the Console and the Fridge take far less room.** On a big house the Console was over 25,000 pixels tall with a third of that controls, and the Fridge over 31,000. The rooms now stand on a grid of columns: a room with many controls is as many columns wide as it needs, and the widths and rows are chosen so that the page is as short as it can be. Up to three small rooms stand one under another in one column, and a floor begins in the row where the floor before it ends, with a bar between them on the Console (a brass rod on two saddles, in Bakelite), so that a floor of two small rooms no longer has a row to itself. On the Console a chassis keeps its own height, and a blanking plate with a vent fills the space under one that is shorter than its row. The rooms keep their order. On an invented house of 22 rooms the Console went from 12,884 pixels to 8,505 and the Fridge from 11,559 to 6,338.
- **Dash-Bored: a room's scenes are with the room.** A scene belongs to a room if it is in the room's area or its name begins with the room's name ("Kitchen - Dining" is the kitchen's "Dining"), and to a floor if its name begins with the floor's name. On the Console a room's scenes share a selector switch on its chassis, with a pointer that shows which was turned on last; a room with one scene has a knife switch, and a floor's scenes are push buttons on the floor's plate. On the Fridge they are word magnets under the room. Only the house's own scenes are left at the top. The Gazette's Notices are as before.
- **Dash-Bored: the cameras from Casa Mia's Cameras page.** Where the Casa Mia app is installed, a camera on its Cameras page is shown in place of the one Dash-Bored found in Home Assistant, under the title it has on that page. It also brings what is set up for it there: its PTZ presets, its zoom and its page controls. On the Console the presets are a selector switch under the camera's name, the zoom is a knob, and each page control that the room does not already have is a switch (a button or a script is a knife switch; a lock, a gate or a garage door keeps its guard). In the Gazette they are in the camera's clipping, and on Aurora on the room's sheet. The Fridge shows the camera under its title, and does not have its presets, zoom or controls yet. A change on the Cameras page reaches an open page in a moment. Without the Casa Mia app, Dash-Bored's cameras are as they were.
- **A feed of the cameras for dashboard pages.** The integration has a new subscription, `casa_mia/cameras/subscribe`, that any signed-in page may follow: each camera's title, streams, zoom entity, page controls, and its PTZ presets as ready-made calls.
- **Dash-Bored: a camera with several streams is shown once.** A camera that gives Home Assistant a high, a medium and a low resolution stream was three screens on the Console and three prints on the Fridge. Each camera device now has one, named for the device. If a device really has two lenses that look at different things, only one of them is shown.
- **Dash-Bored: a model writes the agent's column.** Where the house runs ZenOS-AI, the Gazette's column used to print ZenOS's summaries as they were, which read like a machine's log. Now, each time ZenOS writes a new summary of the house, Dash-Bored asks the model ZenOS uses to write the column from it, once, in the style of each paper: a headline, a short article and up to three items about what most needs attention. Every open page is sent it straight away, and it is kept through a restart. If the model fails, the last column stays with a line saying why the next is late. It is one call to the model per summary, about 100 a day; to stop it, switch off **Write the agent's column** in Dash-Bored's Configure dialog. Dash-Bored only reads ZenOS, and never writes to it.
- **Dash-Bored: its cards are a sensible size where you add a card.** Home Assistant previews every card there, and the Gazette, the Fridge and the Console each drew the whole house in a narrow column, thousands of pixels tall. They now preview with one room and a few of its devices, in a window 400 pixels tall, and follow no live feeds there. The card you add still shows the whole house. A card's preview also follows its editor at once, without waiting for something in the house to change.
- **Dash-Bored: scrolling no longer stutters on an iPad.** As its own page, each family (the Gazette, the Console and the Fridge) made itself one screen tall and scrolled inside that box, and Safari on an iPad stopped for over a second at a time to paint it. The page itself scrolls now. Nothing looks different.
- Dash-Bored: the Fridge's notepad and the house's word magnets are across the top of the door, above the rooms. They were a column down the side, which on a big house was bare for most of its length.
- **Fixed: Dash-Bored: the label Dash-Bored hide did nothing on a scene.** It works on a scene now.
- **Fixed: Dash-Bored: a light in no area was not counted with the house's lights.** The Gazette's lights story and the Fridge's notepad left it out, so they could say 7 lights were on when 8 were, and the Gazette's button to turn them all off left that one on. A light in no area is still shown on no room's card, and is still listed among the things to put in an area. A card that shows only chosen floors or rooms counts only the lights in those.
- Dash-Bored: the separate Bakelite card is no longer offered where you add a card, since the Console card shows every era. A dashboard that already has it keeps it.
- Dash-Bored is to be published by itself too, from a repository of its own made at each release, for HACS and Home Assistant's Marketplace. A newer Dash-Bored installed from there is no longer replaced by the one this app bundles.
- **Sensor Watch, Love it or Loathe it and Dash-Bored: the Documentation and Known issues links go to each one's own repository.** Each is also published in a repository of its own for HACS and the Marketplace, and HACS's review asks that these links name that repository, not Casa Mia. So from the next release each repository's front page is the whole guide, not only its opening, and a problem with one of the three is reported in its own repository's issues. Casa Mia's own issues are where they were.
- **Fixed: Love it or Loathe it: a player switched to another station sometimes never went back.** The return was given up if the player wasn't playing at the moment it was due. That happened when Home Assistant was restarting at the time, because the player had not been found again yet, and when the player was paused or between tracks. A switch back that the player refused was not tried again either. The return is now kept until the player has been switched back: it is made when the player next plays, and a failed one is tried again at the next track. A paused player therefore goes back to its station when it is started again, unless someone has put something else on. **What happened** says when a return is waiting and why.
- **Love it or Loathe it: switch back at the end of a song.** A new setting for each entry, with its players and delay. With it on, a player that was switched to another station no longer goes back the moment its minutes are up, which could be in the middle of a song: it waits for that song to end. If no new song comes on within 10 minutes, it goes back then.
- **Love it or Loathe it: a mute or a volume change reaches every speaker in a group.** Sonos mutes each speaker by itself, so muting the group's leader left the speakers grouped with it playing the song. The leader now mutes, turns up or turns down each speaker in its group, and puts back each one at the next track unless someone has changed it since.
- **Love it or Loathe it: a loathed group's own action comes before the strike.** A Christmas song played twice was muted by the strike, when its group said to switch station. Now a song a loathed group has always gets that group's action; the strike comes next, for any other song played too often, loved ones included; then a loved group's action.
- Love it or Loathe it: on its page in Casa Mia, each entry folds away to its heading, so a page of several entries is easier to find your way around. Each browser remembers which entries are folded.
- **Tablet Layout, garnish and the Over layer are also built as a file of their own,** `casa-mia-tablet-layout.js`, to be published as a dashboard plugin for a house without Casa Mia. It isn't published yet. With Casa Mia nothing changes: its own copy in `cm-cards.js` is the one in use, and garnish and the Orientation choice in a Screen condition are still switches on its Settings page; in the file by itself they are always on. Each file names its version in the browser's console when it loads. If both are in a dashboard's resources, the browser uses whichever comes first, which may be the older one, so Casa Mia raises a Repair saying so and how to remove the other, which goes by itself when the file is gone. Resources kept in YAML are looked at only when the integration loads, because Home Assistant says nothing when it reloads those.
- **Two integrations declare what they use.** Casa Mia names the Supervisor and Home Assistant's dashboards, and Camera Commander names Home Assistant's web server, in their manifests. Home Assistant's own checker found them missing; nothing behaved wrongly. Camera Commander asks for a restart of Home Assistant after this update because its manifest changed.

## 2026.11.8

- **Breaking:** Love it or Loathe it: songs played too often are now a setting of each entry, not of a group, and its match has no group (`group` is empty in the event and on the Last match sensor, with `repeats` the times played). An automation that looked for the name of a group like "Heard too often" should look for `repeats` above 0 instead.
- Dash-Bored: in a house that runs ZenOS-AI, the Gazette has a column by the house's own agent, under its name. It prints the agent's summary of the whole house and its short accounts of each part, with when each was written, and says so when the summary is more than an hour old. The hide label on the Kata sensor takes the column off the page. A prototype: the other families don't show it yet.
- **Love it or Loathe it: only songs are struck for being played too often.** What a station puts out between songs (its name, the show's name, an advert) has no artist, and was counted as a song played all day, so a speaker could be muted for a show's title. Now only a track with an artist, or a title such as "Artist - Title", is counted.
- **Love it or Loathe it: songs that arrive with the title and artist swapped are recognised.** Some stations reach a Sonos back to front (the artist as the title). A `Title | Artist` line now matches either way round, and a song is counted as one song whichever way round it comes. A line with only a title still matches only the title.
- **Love it or Loathe it's guide: adverts.** For a station that names its adverts ("Ad 7", "STOP ADBREAK 2"), a loathed group of `Ad *` and `Stop adbreak *` mutes them.
- **Love it or Loathe it: a repetition is a strike.** Any song played the entry's number of times in its hours gets the entry's action, whatever a group says about it, so a song you love is struck too when a station plays it to death. It is set with the entry's other settings (**Configure** in Home Assistant, **Settings** on the page in Casa Mia), and a new **Repeats** switch turns it off and on without losing the numbers. At the first start the settings move from the first group that had them, and a group kept only for them is removed; **What happened** says so.
- **Love it or Loathe it: a return names the station.** "Switched back to Harbour FM", where it said the station's address.
- **Love it or Loathe it: a change from the page is written before what it caused.** **What happened** could show the restart a change caused before the change itself.
- **Love it or Loathe it's page: Players is now Settings**, since it holds songs played too often too, and a song struck for being played too often says "Played 3 times" under Playing now.
- **Dash-Bored: a third family, the Fridge.** The house as what is stuck to a fridge door: a polaroid for each room, a button magnet for each device, a paper strip to slide for a level, the cameras' pictures as photographs held by a butterfly, Sensor Watch's alerts as sticky notes, scenes as word magnets, number magnets for an alarm's code and a notepad of the day. It can be dressed as a young family's, a pair of yuppies' or grandparents', chosen on three magnets in the door's corner. Press twice in the top right corner of the Dash-Bored page to choose it. It is also a card, **Casa Mia Dash-Bored Fridge** (`custom:dash-bored-fridge`).
- **Dash-Bored: Silverface's needles waver half as far as Bakelite's.** A meter's wobble falls with the Console's decade: most in the 1950s, half of that in the 1970s, and none by the 1990s.
- **Dash-Bored: Silverface's thermostat is a dial.** A round white face in a square black housing, with a scale from the thermostat's lowest setting to its highest, green in its cooler half and red in its warmer. A black pointer knob in the middle sets the target, and a thin red hand shows what the thermostat reads now.
- **Dash-Bored: on Silverface each device's name is on a white engraved strip**, as an installer fixes over a control.
- **Dash-Bored: a lifted guard only lets its own switch be thrown.** After the first press has lifted a guard, the second must be on the switch itself. A press anywhere else, on the guard or elsewhere on the panel, drops the guard and changes nothing.
- **Dash-Bored: Silverface's alert lamps are annunciator windows.** Each is a milky lens in a stepped black bezel, with error, warning or task engraved on it and the lamp behind it. What is wrong is still on label tape beside it.
- **Dash-Bored: Silverface's thumbwheels are of their time.** The alarm's code is set on a row of black modules, each with one white figure in a window and a push button above it to step it on and one below to step it back.
- **Dash-Bored: on Silverface the era switch is a machined knob on an aluminium plate**, and a long alert is cut into a strip of label tape for each line.
- **Dash-Bored: the Console's guarded switches take two presses one way and one the other.** A guard is shut only while its device is at rest: locked, shut or silent. Two presses change that, the first lifting the guard and the second throwing the switch. While the device is away from rest its guard stays up, and one press shuts it, which puts the switch back.
- **Dash-Bored: the Console has a second era, Silverface.** The 1970s, after the hi-fi and bench instruments of the time: brushed aluminium faceplates in a teak cabinet, machined knobs with a coloured centre, chrome toggle switches (under a red flip-up cover for a lock, a garage door or a valve), meters with a lit blue-green face, a row of red LEDs for a room's lights, red digits for a setting, illuminated push buttons for scenes, lit tiles for Sensor Watch's alerts, a colour television for a camera and an oscilloscope for a room's day. The names of floors and rooms, and what is wrong with a sensor, are strips of embossed label tape. Turn the era switch to 70.
- **Dash-Bored: Bakelite's alerts are written on cards.** What is wrong with each sensor is handwritten in ink on a card in a brass holder, beside its lamp. The hand is a typeface that comes with Dash-Bored (Homemade Apple, under the Apache Licence 2.0), so it is the same on every screen.
- **Dash-Bored: Bakelite is the first era of a family, the Console.** The Console is the house as a control panel in the style of a decade: Bakelite (1950s), Nixie (1960s), Silverface (1970s), Bargraph (1980s) and Beige (1990s). Only Bakelite is built. A rotary switch at the top right of the panel chooses the era, and an era that is not built yet says so.
- The Console is a card too, **Casa Mia Dash-Bored Console** (`custom:dash-bored-console`). The Bakelite card is unchanged.
- **Dash-Bored: Bakelite's knobs are fluted.** A fluted body shaded from the upper left, a domed cap in a metal ring and a white pointer line. The flutes and the pointer turn; the light on the knob and its shadow on the panel stay where they are.
- **Dash-Bored: Bakelite has every kind of device.** The heating and hot water have a red knob for their target, with a plate for what they read now. A player has an ivory knob for its volume and a plate for what is playing. A fan and a humidifier have a grey-green knob. A vacuum and a mower have a tumbler switch that says where they have got to.
- **Dash-Bored: Bakelite has television screens for the cameras.** Each camera's latest picture, in black and white behind a curved glass. What a camera saw in the last half hour is shown on its screen, with what and when on its plate. Press a screen for Home Assistant's dialog.
- **Dash-Bored: Bakelite has a chart recorder.** The Chart plate at the foot of each room opens a strip of paper for the last day, with a line for each of the room's devices.
- A knob's arrow keys now move it by a step that suits what it sets: ten per cent for a light, half a degree for a thermostat.
- **Dash-Bored: Bakelite's valves are drawn as real ones.** A clear glass envelope with a dark getter flash at its top, and inside it the mica discs, the two anode plates, the grid's winding and the heater, which glows with the room's lights.
- **Dash-Bored: Bakelite's thumbwheels roll.** A wheel's digits are seen to roll round to the next when it is turned. They are engraved into the brass, and no two wheels sit quite in line.
- **Dash-Bored: Bakelite has warning lamps for Sensor Watch's alerts.** A pilot lamp, a glass dome in a ribbed brass bezel, for each sensor above its normal level, the worst first, with a plate saying what is wrong and since when. Red is an error, red and flashing is critical, amber a warning and white a task.
- **Dash-Bored: Bakelite's meters are lit.** A lamp behind the top of each face makes it glow, brightest at the top and amber at the edges. The lamps go out and the faces turn grey when the connection to Home Assistant is lost.
- **Dash-Bored: Bakelite's meters are drawn as the moving-coil meters of its time.** A round black case, a cream face whose lower edge rises over the movement, a ladder scale with its figures above it, and the unit lettered in capitals round the top of the face. The pointer is a pale shaft with a black blob and tip at the scale, and it wavers gently all the time. Each meter wavers at its own pace, so they are never in step.
- **Dash-Bored: Bakelite has alarms, with thumbwheels for the code.** An alarm has a plate saying how it stands and a push button for each way it can be set (Away, Home, Night), or Unset once it is set. One that takes a code in digits has six thumbwheels, like a combination padlock: set the code from the left, leave the rest blank and press a button. The wheels go back to blank when the alarm answers, or after 30 seconds untouched. A wrong or missing code shows Home Assistant's refusal at the top of the panel.
- **Dash-Bored: Bakelite's knobs are turned, not dragged up and down.** Drag round a knob clockwise for more and anticlockwise for less, and it turns with your finger. A press without dragging still switches the light.
- **Dash-Bored: Bakelite has blinds, locks and the other guarded devices.** A blind that takes a position has a brass knob: clockwise opens it, anticlockwise closes it. A blind that only opens and closes has a tumbler switch. A lock, a garage door, a gate, a valve and a siren each have a tumbler switch under a red guard: the first press lifts the guard and the second throws the switch, and a lifted guard drops again after six seconds.
- **Dash-Bored: Bakelite's rooms are one, two or three wide.** A room with many controls has a wider chassis, with its meter, knobs and switches side by side, so that no room is far taller than the others. The widths are chosen together: the room that is tallest at three wide sets the height, and each room takes the narrowest width that fits under it. A house of small rooms keeps them all one wide.
- **Dash-Bored: a second family of dashboard, Bakelite.** The house as a 1950s instrument panel. Each room is a chassis with a valve that glows with the room's lights, a meter for its temperature, a knob for each light that dims and a tumbler switch for each other light and switch. Scenes are knife switches, and there are meters for the outside air and for the house's power. It is also a card, **Casa Mia Dash-Bored Bakelite** (`custom:dash-bored-bakelite`).
- **Dash-Bored: the page can be switched between families.** Press twice quickly in the top right corner of the Dash-Bored page, on a part of it that is not a control, and a choice of the families opens. The choice is remembered by that browser, so each tablet and phone can show a different one. The Gazette's three papers are chosen where they were, on the paper itself.
- **Dash-Bored: the lights' story has a second button, to dim them.** Beside the button that puts the lights out is one that dims them: every lit light that can be dimmed and is brighter than 30 per cent is set to 30 per cent. Lights that only switch are left as they are, and the button is not shown when there is nothing to dim.
- **Dash-Bored: the order of floors and rooms can be set.** Dash-Bored's **Configure** dialog (Settings → Devices & services) takes the floors in the order to show them and the rooms to put first on their floor. It applies to every Dash-Bored page and card, and an open page follows as soon as it is saved. Left empty, the order is as before: floors from the lowest up, rooms by name.
- **Dash-Bored: a weather column.** Each paper says what the sky is doing now and prints the next four days of the forecast, each with its weather and its high and low, in the paper's own words. It needs a weather entity, and the forecast needs one that gives a forecast by the day.
- **Dash-Bored: a card can show only some of the house.** `floors` and `rooms` on a card list what it shows, in that order, for a tablet that should lead with its own floor or show nothing else.
- **Dash-Bored: a third paper, Rolling news.** The Thermostat tells the same stories as a news website does: plain sentences, a ticker of the headlines under the dateline, and clippings as cards. Its colour is blue, and red is kept for what is wrong. Choose it beside Broadsheet and Red-top under the masthead, or with `style: rolling` on a card.
- **Dash-Bored: a photograph opens as a clipping.** Pressing a photograph in a story, in the last half hour's column or in a camera's clipping shows it large, as it was taken. Two fingers pinch it closer, one drags it, and a double tap or the mouse wheel zooms too. The camera as it is now is a press away, in Home Assistant's own dialog.
- **Dash-Bored: a column of what has been played.** **Amusements** (**Showbiz** in the red-top) lists the last six songs and programmes the house's media players played, with the room and whether it is on now. Speakers that began a song together are one line. With Love it or Loathe it, each song shows who loved or loathed it, and changes as they do.
- **Dash-Bored: the rest of the house's devices.** Fans, humidifiers, water heaters, valves, sirens, vacuums, lawn mowers and alarm panels are devices in their rooms.
  - A fan's speed, a humidifier's target and a water heater's temperature are levels, with the scale and a readers' poll.
  - A valve and a siren are guarded as a garage door is: a press opens the clipping, and opening a valve or sounding a siren takes two presses.
  - A vacuum and a mower are started and sent home from their clippings, and are told as docked, on the way home, paused or in trouble.
  - An alarm panel is told but can't be set or unset from the page, which every user can open and which has no keypad. An alarm that is sounding leads the paper.
- **Dash-Bored: a big house's report leaves out what is as it should be.** A water heater at work, an alarm that is set and a robot in its dock are not listed, as a thermostat at work already was not.
- **Dash-Bored: thermostats, media players and cameras are devices in their rooms.** A thermostat is told with its target ("set to 21°") and a media player with its volume, and each has the scale and a readers' poll: "Too warm" or "Too cold" by half a degree, "Too loud" or "Not loud enough" by five per cent. A press on one opens its clipping and switches nothing, so a stray touch doesn't stop the heating or the music. The clipping has a thermostat's own reading and what a player has on, with a button to turn the heating off or pause. A camera has a button on the switchboard and a clipping with its latest picture; it is in the report only when it stops answering.
- **Dash-Bored: a Personal column.** Announcements about the household, each with its time: a person's latest coming or going (arrived home, left the house, arrived at a zone), from Home Assistant's person entities, and each song somebody loved or loathed in Love it or Loathe it. They stay for twelve hours. The page is open to every user, so the column tells whoever can open it who is at home; the label Dash-Bored hide on a person keeps them out of it.
- **Love it or Loathe it: an event when a song is rated.** `casa_mia_love_or_loathe_rated` carries the person, the feeling (`love`, `loathe`, or `clear` for a rating taken away), the song and the player, for automations and for Dash-Bored's column.
- **Dash-Bored: "of no fixed abode" counts every kind of device.** A thermostat, media player or camera in no area is listed with the lights and switches that have none.
- **Dash-Bored: the Casa Courier's masthead is an English blackletter.** The name is set in Manufacturing Consent (Open Font Licence), a textura of the kind a Victorian English paper set its name in.
- **Dash-Bored: a clipping looks cut from the paper.** Its edges are torn, differently for each device, and it brings a little of what was next to it: the last line of the story above, the edge of the next column and the top of the headline below, all taken from the paper's own stories.
- **Dash-Bored: a device's clipping, in place of Home Assistant's dialog.** Every device has a story of its own, laid over the page: how it stands and since when, a button that puts it the other way, its poll and scale if it has a level, and **The record**, a band of the last 24 hours with its latest changes from Home Assistant's history (which keeps a blind's positions, but not a light's brightness). It opens from the tab now beside every device on the switchboard, and from a line about the device in the late news. Home Assistant's own dialog is a link at its foot.
- **Dash-Bored: a lock, a garage door and a gate are worked from their clipping.** Unlocking or opening takes two presses; locking and closing take one.
- **Dash-Bored: dim a light or part-open a blind from the page.** A dimmable light's level, or a positionable cover's, is now a press of its own: in the report it is underlined twice (highlighted in the red-top), and on the switchboard it is a tab beside the device's button. Either opens a scale under the sentence or the row, with a readers' poll over it: a question in the paper's own words and a vote each way, each vote moving the level by 10 per cent. The level is sent once the handle or the voting has been still for a moment, not at every step. The figure shown is the device's own, with the level asked for after an arrow until the device reports that it has moved. A garage door or a gate has no scale.
- **Dash-Bored: a column of the last half hour.** **Thirty minutes ago** (**Rewind** in the red-top) lists the latest ten sightings of the last half hour, each with its time, its camera and a small photograph. Pressing one opens the camera. Up to 40 sightings are kept, in memory.
- **Dash-Bored: UniFi Protect's own picture of each event.** UniFi Protect makes a thumbnail of every detection, choosing the frame itself. A sighting on a Protect camera is still printed at once with the photograph taken at that moment, and Protect's thumbnail replaces it when Protect has it, within 15 seconds. If Protect has none, the first photograph stays. Home Assistant's log says which happened.
- The **Last sighting** entity has a new attribute, `seen`: when the camera saw it. The entity's state is when its photograph last changed.
- **Dash-Bored: photographs from Camera Commander's pictures, where it has them.** Camera Commander is already fetching the cameras that its commanders show, at their streams' full size. When Dash-Bored wants a photograph and Camera Commander has a picture of that camera from the last five seconds, that picture is used and the camera is not asked again. A camera that no commander being watched shows is asked as before. Home Assistant's log says where each photograph came from. Without the Casa Mia app nothing changes.
- **A new action, Camera picture (`casa_mia.camera_picture`).** It answers with a camera's latest picture from Camera Commander, in base64 with its age, or says that it has none new enough. Dash-Bored uses it, and an automation can too.
- **Dash-Bored: photographs from your cameras.** When a camera reports a person, a vehicle, an animal, somebody at the doorbell, or a smoke or carbon monoxide alarm heard, Dash-Bored takes a still from that camera at that moment. The Gazette prints it with a headline for ten minutes: a caller at the door near the top of the page, a person above the lights left on, a vehicle or an animal lower down. Pressing the photograph opens the camera. Plain motion takes no photograph.
- **A new entity on each such camera, Last sighting.** It is an image entity on the camera's own device, holding the latest photograph and what sort of sighting it was, so it can be used on other dashboards too. The photographs are kept in memory only, one for each camera. A camera added later gets its entity when Dash-Bored is next reloaded.
- **Dash-Bored has its own icon and logo.** Home Assistant shows them on the integrations page: the Casa Mia house with a bored face on a dashboard tile in front of it.
- **Dash-Bored: a label that keeps things off its pages.** Dash-Bored makes a label, **Dash-Bored hide**. Put it on an entity, a device or an area, and that entity, the device's entities or everything in the area are left out of Dash-Bored's pages. Unlike hiding an entity in Home Assistant, it changes no other dashboard.
- **Dash-Bored: settings shown as devices.** **Corrections and clarifications** has a new list of lights, switches, covers and locks that by their names are probably settings or indicators, such as a status LED, a relay or a screensaver switch. It is a guess from the name, in English only. They are grouped by the integration they come from, with where each group is best put right: ESPHome and KNX entities in their YAML, the rest with the label.
- **Dash-Bored: what your house is missing.** The Gazette has a new column, **Corrections and clarifications**, that lists what Home Assistant has not been told and the page needs: devices in no area, devices in one room whose names shorten to the same thing, areas on no floor (in a house that has floors), and rooms with neither a temperature sensor nor a thermostat. Each is a count that opens into a list. A device in the list opens its dialog, and a room opens its area's settings. The column is not shown when nothing is missing.
- **Love it or Loathe it and the Camera Commander: their switches are marked as configuration.** An entry's **Watching** switch and a commander's **Track motion** switch are settings, so Home Assistant now lists them under Configuration on the device's page, and automatic dashboards (Dash-Bored among them) leave them out. They work as before in automations and on a dashboard you add them to. An action aimed at a whole area no longer reaches them.
- **Dash-Bored: a large house now fits the page.** A house with more than 30 devices has a report of only what is on, open, unlocked or not answering, with a count of the rooms where nothing is. A room with more than three lights lit has them as one fact, such as "five lights are lit", and a press on it puts those out; more than three switches running are a count that can't be pressed. The switchboard still has every device, and in such a house it is set in columns across the foot of the page.
- **Dash-Bored: floors are headings.** Where your areas are on floors, the report and the switchboard group the rooms under each floor, from the lowest up, with the areas on no floor last.
- **Dash-Bored: shorter device names.** A name loses its room, the punctuation after it and a closing "Light" or "Switch", so "Landing - Left Light" on the landing is "Left". Two devices that would then share a name keep their own.
- **New: Dash-Bored** (In development), an integration of its own. Add it under Settings → Devices & services; it needs neither the app nor the Casa Mia integration. It adds a Dash-Bored page to the sidebar, written from your areas and the lights, switches, covers and locks in them. The first style is the Gazette: the house as a newspaper. What matters most is the headline, such as an unlocked door, devices that have stopped answering or lights left on. Every underlined fact in the report is a switch, and some stories have a button that puts them right. A lock, a garage door or a gate is never operated by a press on a sentence: those open Home Assistant's own dialog. There are two papers, a broadsheet and a red-top, written from the same stories. With Sensor Watch installed, a sensor above its normal level is breaking news. The same page is a dashboard card, Casa Mia Dash-Bored Gazette. [The guide](https://github.com/gazoodle/casa-mia/blob/main/docs/applets/dash-bored.md) says what is not built yet.

## 2026.11.7

- **New: Love it or Loathe it** (Alpha), an integration of its own. Add it under Settings → Devices & services; it needs neither the app nor the Casa Mia integration. It is also published by itself at [gazoodle/casa-mia-love-or-loathe](https://github.com/gazoodle/casa-mia-love-or-loathe), for HACS and Home Assistant's Marketplace. It compares the title and artist your media players report with groups of songs. A loved song can be turned up. A loathed one can be muted, or the player can be sent to another station for some minutes and then back. Each group is loved, loathed or ignored at the moment, with an action for each, so an automation can loathe Christmas songs in November and love them in December. A group can also have any song that has been played a number of times in the last so many hours, for a station with a short playlist. Each person can have loved and loathed groups of their own, filled by a thumbs card, by thumbs in a media player's dialog or by the `rate` action, and you choose who may rate. Casa Mia's page shows what each player is playing, the groups and stations, and what happened, line by line. Each entry has a Watching switch, and a blueprint sends a notification. [The guide](https://github.com/gazoodle/casa-mia/blob/main/docs/applets/love-or-loathe.md) has worked examples.
- **Cameras: the size of a camera's full screen buttons is now a slider.** **Size** under **Controls on a full screen** was a choice of Small, Medium or Large. It is now a slider for the buttons' height, from 24 px to 96 px in steps of 8. Small, Medium and Large were 40, 56 and 72 px, and a camera saved with one of them keeps that height. Under about 44 px a button is hard to hit with a finger.
- **Camera Commander: the Full screen button now works on an iPhone.** Safari on an iPhone can't show a page full screen, only a video, so the button was not shown there. It now puts the main camera's live video in the phone's own player, as the Advanced Camera Card does, and is shown only while that video is playing. The player's own button goes back to the commander.
- **Camera Commander: fixed the full screen commander sitting under an iPad's clock and date.** An iPad keeps its status bar (the time, the date, the battery) on top of a full screen page, and it was drawn over the top of the picture. The commander now leaves a black strip for it.

## 2026.11.6

- **Camera Commander: a main camera can be shown full screen, with its controls.** The card's **A tap on the main camera** has a new choice, **Shows it full screen, with its controls**. A tap then shows that camera live over the whole window, covering Home Assistant's header and sidebar, with its **Page controls** (a gate, a light) as buttons along one edge. A tap on a button toggles it, as on the camera dashboard. A control that is unavailable or not found is greyed and says so. A tap anywhere else on the picture goes back to the commander. Talk carries on through it, so you can answer the door, open the gate and keep talking. The camera stays full screen when another device changes the main camera. Where the camera can't play live (the compositor's **Live main camera** switch off, or a device without WebRTC or HLS) the tap opens its more-info instead, and full screen ends by itself if live stops being possible, such as when the page is hidden.
  - **How the buttons look** is set per camera on the **Cameras** page, under **Controls on a full screen**: the edge they go along, one for a wide screen and one for a tall one; where they sit **Along the edge** (left or top, centre, right or bottom); their **Size** (Small, Medium or Large); and how solid their **Background** is, from clear to solid. They start at the bottom, centred, medium, at 60 %. Two previews show the camera on a 1280 × 800 tablet, one each way round, drawn to scale with the buttons as the card draws them.
- **Camera Commander: buttons over the main camera.** Three new options on the card, under **Main camera**, all off by default:
  - **Its controls over the main camera** puts the main camera's page controls over it on the commander too, not only on its full screen, with the look set on the Cameras page. The wide or the tall edge goes by the shape of the main camera's area, which can be wide on an upright tablet.
  - **Sound button** adds a **Sound** button before the controls, wherever they are shown, to hear the main camera's live video. It goes back to off when the main camera changes, so a camera that Track motion switches to is never heard without a tap. The camera is not heard while you talk, because the visitor is heard through Talk.
  - **Full screen button** adds a button over the main camera that shows the whole commander over the entire screen, without the browser's address bar and tabs or Home Assistant's header and sidebar. A second tap goes back. It works in a browser on a tablet or a computer, Safari on an iPad included. Safari on an iPhone can't show a page full screen, so the button is not shown there. A browser only allows full screen from a tap, so after the page reloads it has to be tapped again. A tap on the main camera that opens its more-info leaves full screen first, because the dialog would open underneath.
- **Camera Commander: fixed a blank card on a network that reaches Home Assistant but not the app's own port.** At a home address the card asks the app directly for its picture, on port 8099. On a guest network whose firewall passes Home Assistant's port and not that one, the request was never answered or refused, so the card stayed blank with nothing on it to say why. A page that has had no picture from the direct address now takes it through Home Assistant instead, until the app next restarts. **Always direct** on the card is kept as chosen.
- **Camera Commander: a picture that shows nothing for 10 seconds now says so.** The card showed **Picture failing** only when the browser reported an error, and a request that is never answered gives none for minutes. No picture after 10 seconds is now a failure like any other: the card says so and asks again. Home Assistant giving no token for the picture is said too, on the card and in the browser's console. Before, it was retried with nothing said.
- **Camera Commander: fixed an error in Home Assistant's log each time a picture sent as frames ended.** Every such stream ended with `ValueError: Reading after EOF` and a traceback, though nothing was wrong.
- **Camera Commander: a lost live video whose reason came as an object** is now logged with its content, not as `[object Object]`.
- **Heating Flow: fixed the square black blocks beside the pipes on Android wall tablets.** On tablets with a Mali GPU, Android's WebView painted small black blocks beside the pipes in the System view: in the borehole, on the cylinder's coil, in the floor boxes and by the softener. The cause was two things the card drew off screen first: the pipes' shadow, and the softener's resin beads. The shadow is now drawn as a darker line under each pipe and the beads are drawn directly, so the card looks the same. Measured on a Lenovo tablet with a Mali-G52 (Android 15, WebView 157): about 5,000 junk pixels on every load before, none after, in all three views with the flow markers moving.

## 2026.11.5

- **Fixed: Sensor Watch never counted a level that had to wait out its hold-off** (in 2026.11.2, 2026.11.3 and 2026.11.4). A worse level, or unavailable, that was still inside its hold-off when it began stayed at its old level when the wait ran out, with `TypeError: 'dict' object is not callable` in Home Assistant's log, and no event was sent. A level found when Home Assistant started, when a watch was saved or at Refresh state still counted, as did a better level and a level with no hold-off, so the page was right after a restart and went out of date afterwards. Nothing needs changing after the update: every sensor is judged again when Sensor Watch starts.
- **Camera Commander: a Responsive layout.** A commander's **Layout** can now be **Responsive** as well as **Fixed** (what it was, with its panels set by hand). A Responsive commander is laid out afresh for whatever space it is given, so it suits a wide tablet, a narrow column and a phone held upright from one set of settings. Existing commanders stay Fixed until you change them, and each keeps both sets of settings, so you can change and change back. The guide has worked examples.
  - **Cameras:** one list, in the order the tiles fill, 32 at most. It starts as the cameras of its panels. The main camera keeps its own tile, so no tile moves when the main camera changes.
  - **The layout:** tiles all one size, held near the **Tile shape** (16:9, 3:2, 4:3 or square), and the main camera a block of them. A tile is cropped about its centre and never squeezed, by no more than **A camera may lose up to**.
  - **The main camera** is kept between its **least** and its **most**, as shares of the biggest it could be in the space. **A main camera of another shape** is cropped to fill its place (**Crop to fill**), shown whole with bars (**Show whole**), or has the layout made for it (**Fit the layout to it**).
  - **Edges, in the order they fill:** the edges the tiles go on. The first cameras go on the first edge. Where two edges meet, the corner belongs to the later one, so any cells with no camera are in the corner of the picture. **Different when the space is taller than wide** gives a second list for tall spaces.
  - **Cameras there is no room for** go into a **+n more** tile, from the end of the list, and the page names them at the preview's size. Motion on one of them marks that tile. Tapping the tile does nothing yet.
  - **When the limits can't all be met:** **Find something that fits** lets the main camera go below its least, then the tiles below their smallest. At each step it tries your own edges first and adds others only when yours find no fit. **Keep to my limits** shows the main camera alone and says why. The preview, and the card's Debug overlay, say which limits gave way.
  - **On a phone:** a Responsive commander's card in a narrow column (under 500 px) takes the height of the screen below it, so a phone held upright is a tall space. A Fixed commander keeps its own shape.
  - The compositor's picture, the camera dashboard's page and the Camera Commander card all work from the one layout, so taps, the highlight and the motion dots line up.
  - **Reset to defaults** puts every Responsive setting back and leaves the cameras as they are.
  - Known: two to four cameras in a tall or very wide space leave room empty, as equal tiles can't fill it. Fixed suits those.
- **Camera Commander: choose which part of a cropped main camera is kept.** **Keep this part of the main camera**, a grid of nine places on the commander's page, says where the main camera is cropped about: the centre (as it was), an edge or a corner. The crop then comes off the opposite side, so **Top left** keeps the date and time many cameras write there. It applies whenever the main camera is cropped, in either layout: **Crop to fill**, the small crop **Show whole** and **Fit the layout to it** make to avoid thin bars, and a Fixed commander's **Crop**. The picture, the card's live video and the preview all follow it. Tiles are still cropped about their centre.
- **Camera Commander: the cameras' names can be set.** Each commander has a new box of settings, **Camera names**, on its page, for either layout:
  - **Font:** Standard (as it was), DejaVu Sans, DejaVu Sans Bold or DejaVu Sans Mono (fixed width). The three DejaVu fonts come with Casa Mia, so the app, the card and the page all draw a name in the same one.
  - **Size** of a tile's name and of the main camera's, in px, still scaled for each screen.
  - **Style**, for the tiles and for the main camera: a bar across the foot, a pill only as wide as the name, or none. A pill has rounded ends, as pills have everywhere else in Casa Mia.
  - **Text colour**, **Background colour** and **Background opacity**.
  - **Reset to defaults**, and the **Any size** preview shows the names as you change them.
  - The main camera's name looks a little different after this update, with nothing set: its pill has rounded ends and is a little lighter (55% where it was 63%), as one opacity now serves the tiles and the main camera.
- **Camera Commander: the Talk chips can be moved.** **Call status at** and **Talk buttons at**, in the same box, put the call's state and the Talk buttons at the top or the foot of the main camera, on the left, in the centre or on the right, so they needn't cover the date and name a camera writes on its own picture. Each has **nudge across** and **nudge down**, in px (below 0 for left and up), to move it a little from that place. **Show where they go** puts a sample of each on the preview.
- **Camera Commander page: try a commander at any size.** The preview is now a stage you can drag by its bottom right corner, with buttons for common spaces (wide, tablet, squarer, banner, tall, a phone upright and on its side). The commander is laid out again as you drag, by the same layout the card uses. Click a tile to make it the main camera in the preview.
  - **On screens now** lists each size the commander is being shown at on a dashboard or tablet at the moment, read when the commander is opened. Click one to see the commander at that size; hover for the device. A screen of two device pixels to a CSS pixel is listed at its CSS size, which is the size its layout is made for.
  - **The line under it** says how much of the space the main camera takes, how much shows no camera, and how many tiles have gone taller than wide. It names the camera that is cropped the most, says whether it is the main camera or a tile, and gives its own shape and the shape of its place.
  - It says when **Crop to fill** and **Show whole** look the same: a main camera within 5% of the shape of its place is cropped by that little whichever is chosen.
  - The main camera is the compositor's largest picture of it, over the small thumbnail the tiles use.
  - **As the app draws it** switches back to the compositor's own picture of the commander, with its labels and marks, at the commander's own size.
- **Removed: Arrange… on the Camera Commander page.** It didn't lay the cameras out well enough to be worth keeping. A commander's panels are set by hand, as before it existed, and commanders already saved are unchanged, including any it arranged.
- **Camera compositor page: its sections fold.** Click a section's heading (Gatherer, Cache, each generator and server) to fold it to that heading, and again to open it. Its pause or purge button stays. Each browser remembers which are folded.
- **Fixed: the Camera Commander card in Safari over https showed no tiles, only the live main camera, and said "Picture failing".** Over https, Home Assistant's service worker handles every request to its address, and Safari drops an endless picture stream that comes through a worker, so the composited picture never arrived after the first load. Home Assistant's own camera streams fail there in the same way. When the card's stream fails on such a page it now takes the picture as frames over a WebSocket, which a worker never sees. Other browsers, and Safari over plain http, keep the stream they had. Home Assistant needs a restart after this update for the new address to exist; until then Safari behaves as before.
- **Fixed: the Camera Commander card in the Home Assistant app for the Mac said "Live lost … ReferenceError: Can't find variable: RTCPeerConnection" over every main camera.** That app's web view has no WebRTC, so the card's live video could never play there. On a device without WebRTC the card now plays the main camera as HLS, through Home Assistant's stream, and its caption says "(live, some seconds behind)". A device that plays neither shows the main camera as the compositor draws it, as with Live main camera off. Talk is offered only on a device with WebRTC, since nothing else sends a microphone to the camera; it couldn't work in the Mac app before either.
- **Sensor Watch: Stale, for a sensor that is there but has gone quiet.** A watch or a profile can say "No report for 6 hours counts as Warning", with a message of its own. Home Assistant shows such a sensor's last value as if it were current, and until now Sensor Watch kept its level.
  - **No report** counts any update from the sensor, even of the same value. **No change** is for a value that ought to move, such as a temperature: the same value sent again doesn't count.
  - It counts only when it is worse than the level the sensor's last reading gives, and ends as soon as the sensor reports (or changes) again. An unavailable sensor is not stale: it has its own rule.
  - The time is from 5 minutes to 30 days. Each sensor is looked at when its own time is up, so nothing polls.
  - Home Assistant restarting looks like a report from every sensor, so a sensor that went quiet before a restart is found one full wait after the start. Its message then says "no report since Home Assistant started", because how long it has really been quiet isn't known.
  - The `casa_mia_sensor_watch` event and the List action's rows carry `stale: true` for such a level. The gauge dims the value, which is the last one sent.
- **Sensor Watch: a gauge card**, `custom:casa-mia-sensor-watch-gauge`. It shows one watched number on a half circle whose coloured parts are that sensor's bands. The bands are not typed into the card: they come from the watch, and the card changes when the watch is edited. The needle and the pill take the level that counts, which a hold-off, an escalation or Stale can make different from the band the needle is in; the message under the value says which.
  - Its options are the entity, a name, and where the arc starts and ends (left empty, they come from the bands, or 0 and 100 for a percentage).
  - An entity that isn't watched says so, with a link to watch it for an admin. One watched by on and off or by its states shows its value and level with no arc.
  - When Sensor Watch or the connection to Home Assistant stops answering, the card says the level is not current, and since when.
  - Any signed-in user sees it, not only admins. It tells them no more than the List action does.
- **Sensor Watch's page: a set-up, from the Set up… button.** Four steps, each of which can be skipped, and what it makes is ordinary groups, profiles and one automation that you can change afterwards.
  - **What's in your house:** the kinds you have several of that aren't watched yet (battery levels, leak sensors, smoke sensors, updates, locks and so on), each as a group to tick, with the levels it would get. An integration's mains voltage and frequency sensors are offered with the library's profile for Home Assistant's country; with no country set, they aren't offered. A voltage sensor that doesn't read like the mains now (a 12 V battery's) is left out of the group.
  - **One of a kind:** Scan my house, as before, for sensors that need levels of their own.
  - **Telling you:** an automation from the Notify on Sensor Watch blueprint, for a notify action and a level you choose. It says if you already have one.
  - **Done:** what was made, each with a way to open it, and how to add the cards to a dashboard.
  - "Where to start" on the page points at it.
- **Sensor Watch's page: the watched list.**
  - **Needs attention** is at the top of the grouped list: every sensor at a level other than nominal, whichever group it is in.
  - A sensor's editor has **Stop watching** in its footer. The list's own button stops the sensors a filter leaves ("Stop watching these 4"), and "Stop watching all" is now a plain button.
  - The filters for area, group and profile stay in the toolbar, and the others are behind **More filters…**.
  - A row under a group's heading no longer repeats the group's name.
  - "Levels from" is the wording everywhere a sensor, a group or a selection takes its levels from a profile.
- **Sensor Watch's editor: an Over time block**, which reads as sentences: "Unavailable for 5 min counts as Error", "A worse level must last 1 min before it counts", "No report for 6 h counts as Warning", "Left at Task for 14 days it shows as Warning". Not a number and Accuracy, with the name and Disabled, are folded under **More**.
- Sensor Watch's cards offer a reload, in Home Assistant's own toast, when a newer build of them has been installed, as Casa Mia's other cards do.
- For developers: `tools/dev_cards` also rebuilds Sensor Watch's bundle onto the box.

## 2026.11.4

- Sensor Watch names its code owner (`@gazoodle`), which the catalog for HACS and Home Assistant's Marketplace looks for. Nothing else changes, but Sensor Watch asks for a restart of Home Assistant after the update.

## 2026.11.3

- **Breaking:** Sensor Watch is now an integration of its own, **Sensor Watch**, beside Casa Mia's, and the app's **Sensor Watch** option is gone. Restart Home Assistant when the Repairs ask. If you had Sensor Watch switched on, Casa Mia then sets the new integration up for you and brings your records over from the app, with the same device, entities and history. If you had it off and want it, add **Sensor Watch** under Settings → Devices & services → Add integration.
- **Breaking:** Sensor Watch's page has moved from the Casa Mia panel to Home Assistant's own sidebar, as **Sensor Watch** (admins only). The Sensor Watch tile on Casa Mia's home page opens it, and so does the eye in an entity's dialog.
- **Breaking:** Sensor Watch's actions are now `casa_mia_sensor_watch.list` and `casa_mia_sensor_watch.refresh`. Change them in your automations and scripts. The old names (`casa_mia.sensor_watch_list` and `casa_mia.sensor_watch_refresh`) still work for now, with a warning in the log, and will be removed.
- **Breaking:** Going back to 2026.11.2 or earlier removes Sensor Watch's integration. Restore a backup made before this update instead.
- **Sensor Watch runs in Home Assistant and needs no Casa Mia app.** Its records, scans, groups and profiles are kept inside Home Assistant, so they are in Home Assistant's backups and Sensor Watch keeps working while the app restarts. It is also published by itself, at [gazoodle/casa-mia-sensor-watch](https://github.com/gazoodle/casa-mia-sensor-watch), for HACS and Home Assistant's Marketplace, for a house without Casa Mia. A house with both has nothing to do: the app keeps Sensor Watch up to date, and leaves it alone if a store has installed a newer version.
  - Nothing else you have made changes: the `casa_mia_sensor_watch` event, the Notify on Sensor Watch blueprint and its automations, the card (`custom:casa-mia-sensor-watch`), the eye in an entity's dialog, and device triggers made on the Sensor Watch device all carry on.
  - If Casa Mia can't hand Sensor Watch over (the app didn't answer, or the new integration isn't installed yet), a Repair says why and nothing is watched until it can. Reload the Casa Mia integration to try again. The app's copy of the records is left where it was.
  - The page's levels and values are pushed to it by Home Assistant. When Sensor Watch isn't running, or the connection to Home Assistant is lost, the page says so instead of showing old levels, and recovers by itself. The page stays in the sidebar while the integration is reloaded, and leaves it when the integration is deleted.
  - Casa Mia's home page shows the Sensor Watch tile when Sensor Watch is installed, and only when the page is opened inside Home Assistant.
  - The eye no longer needs the Casa Mia app's **Show in sidebar**.
  - Sensor Watch has its own restart Repair, like Casa Mia's other integrations.

## 2026.11.2

- **Talking to a doorbell.**
  - New: **Intercom** (in development), as the Casa Mia Intercom integration. Each doorbell has one call that every screen agrees on, with a Call sensor and an End call button. Whoever talks first answers it, and nobody else can talk until it ends. A doorbell is any device with a doorbell event and a camera, so it doesn't need UniFi Protect.
  - New: **UniFi Protect talkback** (alpha), as the Casa Mia Protect Talkback integration. It lets Home Assistant talk through UniFi Protect doorbells and cameras by patching its go2rtc, and will be removed once Home Assistant and go2rtc can do that themselves. It is set up per Protect console with an API key.
  - The Camera Commander card has a Talk button over the doorbell's live video (or use your own button, with a `fire-dom-event` tap action). Every device shows the call's state (Ringing, Answered by …, Missed), and the card hangs up when it goes out of sight. Talk has a sound-only connection of its own, so you can tap other cameras during a call, and the button stays even when the doorbell's live video has failed. "Live to …" shows once your voice is actually going out.
  - **Half duplex:** a new Talking option on the card and the Talk tile. Answering opens the call with the microphone silent, and your voice goes out only while you hold a Hold to talk button, with the visitor muted meanwhile. Lifting your finger anywhere, the browser losing focus, or locking the phone stops your voice.
  - A call hangs up by itself: in half duplex after 2 minutes without a hold (the timer stops while Hold to talk is held, and a single hold counts for at most 2 minutes), in full duplex after 10 minutes, which a touch on the answering device's screen starts again. Every device shows the time left as a pill ("Hangs up in 1:42", or "Held").
  - New card, the **Talk tile** (`custom:casa-mia-talk-tile`): Home Assistant's own tile card on a doorbell's Call sensor, whose name and icon say what a tap does on this tablet (Talk, Hang up, or Answered by whoever has the call). It answers the doorbell even when the Camera Commander is showing another camera. `button: hold` makes it the Hold to talk button. It has a visual editor, with a colour and icon for each state. Your own buttons can answer too, with `call: <the doorbell's Call sensor>`.
  - Camera Commander, Guest Login, Intercom and Protect Talkback each have their own icon and logo in Home Assistant.
  - New how-to guides for talking to a UniFi Protect doorbell, putting talk buttons on a wall tablet, and showing the doorbell on every tablet when it rings (docs/how-to/).
- **Camera Commander card:**
  - It no longer gives up on its live main camera. Before, one failed start showed the drawn picture until the main camera changed, and two in a row stopped live video until the page was reloaded, which on a wall tablet could be weeks later. Now a channel that fails is tried again after 30 seconds, then after longer each time up to 10 minutes. Choosing another main camera and coming back tries at once.
  - When one of a camera's channels won't play on a device, the card plays another of its channels, the smaller ones first, and shows the drawn picture only when none plays. Before, a device that couldn't decode the video showed an empty main area.
  - A live video that stops is taken down after 5 seconds and the next channel or the drawn picture is shown, with "Live lost 3 min ago" and the reason in red. Before, the frozen video stayed on screen.
  - When its picture keeps failing it says so: a red "Picture failing for 3 min: retrying" over the card, until no failure has come for 15 seconds. Before, it retried every few seconds with nothing on screen.
  - The live video stops when the page is hidden or the card is out of sight, and starts again when it is back.
  - The card editor groups its settings into Main camera, Security look, Motion dot, Talking, and a collapsed Connection and performance section. Settings that don't apply are hidden, and keep their saved values.
- **Camera Commander page:**
  - New: **Arrange…** lays a commander's cameras out for you, as tiles around the main camera, over the commander's real picture. Choose the tile shape (16:9, 4:3 or square), the edges the tiles go on and the order they fill (with the same chips as a panel's cameras), then step between **Bigger main** and **Bigger tiles** before you apply it.
  - Arrange's **Tile fit**: **Best fit** keeps the tiles one size and lets each be up to 10% off the tile shape, so that they fill their edges. **Sizes vary** also lets the tiles on one edge be bigger than those on another, which often fills the whole picture. **Exact shape** keeps every tile exactly the tile shape.
  - Arrange shares the cameras for looks: opposite edges differ by at most one camera, with the spacing between tiles as even as it can be. **One row or column per edge**, on by default, keeps to one row or column of tiles on each edge; switch it off to be offered two as well.
  - Two more ways a panel can lay out its cameras: **Same size**, equal tiles grouped in the middle of the panel, and **Same size, spread**, with the spare room shared evenly between them and at both ends. The panel's **Tile shape** is square by default, or 16:9 so the cameras aren't cropped.
  - The live view says when a camera's video is in a format the browser can't play. Before, it showed nothing.
- **Screen orientation conditions:** dashboard screen conditions have an **Orientation** control (**Any**, **Portrait** or **Landscape**) alongside Home Assistant's width choices. Select both to require a matching width and orientation. It is on by default under **Screen orientation conditions** in Casa Mia's Settings; turning it off keeps saved conditions working and editable in YAML.
- **Tablet Layout:**
  - On a phone (narrower than 600 px) the view becomes Home Assistant's own sections view, in one column that scrolls, in the order top, main, left, right, bottom, with garnish cards left out. It switches back as the screen widens. Change the width, or set 0 to keep the Tablet Layout everywhere, with **Phone layout below** in the main panel's options (`narrow_below`).
  - Cards have a little room around them so their edges are not clipped by the panel.
- **Sensor Watch** no longer sends a burst of events when Home Assistant starts. Before, a watch whose entity hadn't loaded yet counted as unavailable, and each one fired "unavailable" and then "back" in the same second (hundreds of events and log lines, and Home Assistant's "logging too frequently" warning). Now each watch whose level changed during the start fires once, at its level after the start. This takes effect after the Home Assistant restart that the Repair asks for.
- The new **Augmenting Home Assistant** guide covers orientation conditions, dashboard helpers, garnish, Sensor Watch's frontend additions, Tablet Layout, the Over layer and UniFi Protect talkback, including what depends on Home Assistant's internals and may change with a Home Assistant release.
- **Fixed:**
  - Entities on an Over layer did nothing when tapped (no toggle, no more-info, no navigation), and some cards on it showed their entities as Unavailable.
  - The admin page's segmented choices wrap onto a second row on a narrow screen.

## 2026.11.1

- **Breaking:** the Casa Mia integration and its cards changed. Restart Home Assistant once after updating (a Repair asks), then reload the browser.
- **Breaking:** the screenshot swap works only in developer mode. Switch on **developer_mode** in the app's options to keep using it.
- **Breaking:** Tablet Layout: the last panel of an edge now fills what the others leave by default, so the edge reaches its end and its corner locks move something you can see. Before, every panel of an edge holding more than one was as long as its cards. To keep the old look, set the last panel to **As its cards**. An edge arranged centre or end is unchanged.
- **Kiosk Satellites: Remote control.** In a tablet's screen picture, **Remote control** shows its live screen and sends it your clicks, drags and keys, from home or away. It needs [droidVNC-NG](https://github.com/bk138/droidVNC-NG) installed beside Kiosk Satellite, and the VNC password entered once under **Remote control** on the page. Casa Mia logs in to the tablet for you, so your browser never sees the password. A session ends with Done, End remote control, or after 10 minutes without a touch or key. The guide [Run the whole house from your desk](https://github.com/Gazoodle/casa-mia/blob/main/docs/run-the-house-from-your-desk.md) covers the one visit each tablet needs.
  - **Back**, **Home** and **Recents** buttons stand in for Android's own (handy on an iPad, which has no Esc or Home key). To open the notifications, drag down from the top of the screen.
  - **Android Settings** opens the tablet's Settings app over the kiosk. Kiosk Satellite keeps running behind it, and **Home** brings it back.
  - **1:1** shows the screen at the tablet's own size and scrolls when it is larger than the window; **Fit** scales it to fit again. **Full window** makes the dialog fill the browser window.
  - Your pointer is shown as a dot, as droidVNC-NG sends no pointer of its own.
  - The dialog checks for a VNC server when it opens. Where there is none, **Remote control** is greyed out with the reason, and the tablet's row says so too, with when it was checked.
- **Kiosk Satellites:** each tablet's row starts with a picture of its screen. Click it for the full size, how old it is, and Refresh. It is taken when the page opens and on Refresh, never on a timer. Commands sent through a tablet's admin page are now logged at INFO.
- **People: number plates.** A person can have number plates as well as, or instead of, a phone number, and a **Gates** tick says whether their cars may open the gates. The new **Check number plate** action (`casa_mia.check_plate`) answers for a plate a camera read, for an automation that opens the gates. O and 0, I and 1, and S and 5 count as the same, since cameras misread them. The People page has a plate checker too, and a person opens by clicking anywhere on their row.
- **Screenshot swap** (developer mode):
  - The rules now live in the app's own folder. The `swap.json` in the integration's folder is converted once on the first start and then left as it is; edits to it no longer do anything.
  - A **Swap** page, opened from the developer section of Settings, adds, edits, switches off, deletes and filters the rules. Rules can match exactly as before, in any case (the replacement takes the case of the text it replaces), or by regular expression.
  - Every browser on Home Assistant now swaps its own page: Home Assistant's pages, dashboards, dialogs and Casa Mia's pages. It follows the page as it changes, and puts the real text back when a rule is changed, switched off or deleted. While a rule is being written, every browser outlines what it matches with a thin red box and shows the replacement as you type.
  - A form field whose text would be swapped is covered by the stand-in while it isn't being edited. Its value is never changed, so saving a form never saves a stand-in.
  - Editable text such as the YAML editor, charts drawn as pictures (history, energy) and text inside camera video keep their real text.
  - The app no longer swaps text on its way out, so Home Assistant's history and a dashboard deployed while the swap is on keep the real names. Pictures (QR codes, guest cards, the Camera Commander's labels) and the public guest welcome and goodbye pages are still swapped by the app.
  - Home Assistant hears of a change at once, instead of looking at the file every 5 seconds, both for the **Swap** sensor and for Sensor Watch's notifications and card.
- **Sensor Watch:**
  - Watching something new offers **Watch them all as a group…**, for one of many alike (every tablet's CPU). It opens a new group with filters to match those like it.
  - When some of a group's matches have no built-in levels and would be passed over, the group dialog says so, and how to give them levels.
  - A new library profile, **Wall tablet CPU use (%)**, for Kiosk Satellite's CPU sensor. It catches a tablet stuck flat out for 15 minutes (a warning above 75%, an error above 90%).
  - The eye in an entity's Home Assistant dialog shows the watch's message when you point at it, not only its level.
  - A profile's **Make it** waits for a name and bands that make sense, and says which is missing when you point at it.
- **Heating Flow card:** the colour scale goes down to −15 °C, for ground-source brine (indigo at −10 and off-black at −15, where everything below −5 used to be the same blue). A new card takes the full width by default, in the Tablet Layout too.
- **Tablet Layout** edit mode adds up to two layers, not four, as an edge's stack and corner locks now do what a third layer was for. A view that already has three or four still shows them.
- **Fixed:**
  - The Back button helper (`#BACK`) sometimes didn't start when a page first loaded, usually just after an update, so Back did nothing until the page was reloaded. The same fault could stop **Reload dashboards when they change**, **Enable garnish on all section dashboards** and the offer to reload after an update. On the page a visit began on, `#BACK` now stays in Home Assistant instead of leaving it.
  - When a Casa Mia page couldn't load, it said "Loading…" for ever. It now says "This page couldn't load", with the reason.
  - A dialog opened from another closed both when a button in it was pressed, and a Save's message could show under a dialog's blurred backdrop.
  - A card on an Over layer was drawn in a serif font instead of Home Assistant's.
  - In the Home Assistant app on a Mac, the Casa Mia panel's messages ran the full height of the window.
  - In Tablet Layout edit mode, a short panel is now tall enough for Home Assistant's Add card button.
  - On a phone, a dialog's buttons wrap onto the next line when there are too many for one.

## 2026.10.11

- **Breaking:** the Casa Mia integrations and their cards changed. Restart Home Assistant once after updating (a Repair asks), then reload the browser.
- **New card: Heating Flow** (`custom:casa-mia-heating-flow`): the heating and hot water as a live diagram, set up entirely in the card editor. Three views, as tabs: **System** (the source, heat pump, diverter, up to three floors of underfloor loops or radiators, the hot water tank, return loop, softener and storage tank), **Heat pump** (a cutaway of the refrigerant cycle, with compressor oil temperature), and **Rooms** (a tile per room with its temperature, target and loop). Colour is temperature, moving chevrons are flow, and a part whose sensor is unavailable says so, with how long. **Enable animations** off (or reduced motion) gives a still picture, for a low-powered tablet. Kudos to slipx06, whose [Sunsynk Power Flow Card](https://github.com/slipx06/sunsynk-power-flow-card) inspired it.
- **Sensor Watch is now Beta.** In daily use, and it has already caught a real fault.
  - **It explains itself on its page:** **How Sensor Watch works**, a fold at the top, says what levels, a watch, a profile and a group are for, how a level reaches you and where to start. With nothing watched, the list shows the three steps to start. The Groups and Profiles sections say when to use each, and a sensor's **Follows** is now **Levels from**.
  - **Bands as a ladder built out from Nominal:** the nominal window in the middle, and each band above or below it with only its far edge ("Warning up to 24", "Critical above 26"), so no edge is typed twice and no value can fall between two bands. Each band out from nominal must be worse than the one inside it. Moving a nominal edge offers to move the bands beyond it by the same amount, or the whole ladder. A watch saved before with a gap between bands opens with the gap as a band at its old level, so it behaves as before. "Outside every band" is now **Not a number**.
  - **Click a row** in the Watched sensors, Profiles or Groups list to open its editor; the Edit buttons are gone.
  - **An eye in Home Assistant's entity dialog**, for admins: a tap watches the entity, or opens its watch; once watched, it shows the level in its colour, live. It needs the app in the sidebar.
  - **Device triggers:** + Add trigger → Device → Sensor Watch offers "reached a level, or worse", "escalated" and "back to nominal", each narrowed to a group if you like. No YAML needed.
  - **Escalation:** a level left standing moves up after a time you set for each of Task, Warning and Error ("escalated from Task (7 days ago)"). A new battery watch escalates to a warning after a fortnight.
  - **Accuracy:** how far a meter may be out, so a reading that close to an edge holds its level instead of flapping. The library's mains voltage profiles come with ±1 %.
  - The library's salt, battery, boiler pressure, pool and hot tub water, disk space and mains voltage profiles gained escalation or accuracy. Take them from the library again to get them on yours.
  - **Unavailable for** (5 minutes by default) has its own wait, so a restart, a reload or a car asleep doesn't raise an error. A better level counts at once; only a worse one waits out its hold-off, which is timed from when the entity changed.
  - The **Status** sensor's icon takes its level's colour on every card. **Problem** stays red for a warning, as Home Assistant colours it.
  - Values are rounded as Home Assistant shows them, everywhere (49.95, not 49.9500007629395), and the event and the List service carry the sensor's `unit`.
  - A sensor found at a level other than nominal (at Home Assistant's start, or when its watch is edited) now fires the event too, with `initial` true, so a problem from before a restart is raised again.
  - A new group asks for its members' levels when none of them has built-in ones (a pressure, most numbers), instead of passing them all over in grey. **New profile…** makes one there and then, and the button says how many will join.
  - The Sensor Watch card can show each row's icon, coloured by its level, and its parts (icon, level, name, message, value, how long) are drag-to-order chips in its editor. Existing cards look as they did.
  - Sensor Watch's own entities can't be watched; that would judge itself.
  - A save reaches Home Assistant at once, carrying only what changed, and Home Assistant's own health is checked the moment an integration's state changes rather than once a minute.
  - The editor's chart labels its top and bottom values the right way up, and sums up outliers ("31 low, down to 216.1 V").
  - **Fixed:** a level that waited out its hold-off changed without telling anyone (no event, no notification, the page and card stuck) until something else changed.
- **Notify on Sensor Watch** (the blueprint):
  - Titles lead with the level as a word ("Warning: Spa pH", "Back to nominal: Spa pH"), and the value carries its unit ("(56.58 Mbit/s)").
  - On a phone with the Home Assistant app, each level shows the phone's own way: on Android a notification channel per level, with its colour and icon; on an iPhone a task arrives quietly and a critical as a critical alert. A sensor's next notification replaces its last.
  - **Fixed:** Home Assistant 2026.10 refused it ("not a valid option at 'default'"). An automation made from it that failed to start: open it and save it again.
  - **Fixed:** Home Assistant could refuse the file ("expected <block end>") when several writes of it ran at once. It's now written whole, one write at a time.
  - Spook and Home Assistant's re-import no longer offer an "update" that would put back an older copy: the integration keeps it up to date itself.
- **New card: QR code.** An open guest login endpoint's QR code on a dashboard, or any page's, with the Wi-Fi's code first, drawn by the app as the printed guest card is. **Show instructions** can hide the steps for a bare code; a closed endpoint shows a grey *Closed* tile; the network's name and password are in a fixed-pitch font, so an l and a 1 can't be mistaken. In an Over layer with the condition *Logins is 0*, the tablets show the code until the guest's first scan.
- **Guest login:**
  - An endpoint's **Logins** counts the sign-ins since it last opened (it counted for ever), and a new **Waiting for first login** binary sensor is on while it's open and no one has signed in. **Logins** and **Last login** change the moment a visitor signs in, not up to 30 seconds later.
  - **QR codes → Words** puts the cards in your guests' language.
- **Camera Commander card:** the live main camera says "(live)" only while its frames reach the screen. When they stop, its caption says "Live lost 12 s ago" in red, counting up. It used to stay "(live)" over a frozen picture.
- Every change on the Casa Mia admin page, and FONA's state, error and signal, reach Home Assistant at once rather than at the next 30-second poll.
- **Docs:** Garnish (Beta) and the Over layer (Alpha) have maturity levels, and the README is ordered by who will find each part useful. Sensor Watch's guide has new screenshots.

## 2026.10.10

- **Breaking:** the Casa Mia integration and its cards changed. Restart Home Assistant once; a Repair asks.
- **Breaking:** Sensor Watch is now part of the Casa Mia integration, not an integration of its own: one device, so one integration. Restart Home Assistant once; Casa Mia moves the old integration's entities onto itself (same entity ids, history kept) and removes it, and the app removes its files. Its list service is now `casa_mia.sensor_watch_list` (was `casa_mia_sensor_watch.list`): rename it in any template or script that calls it. The event (`casa_mia_sensor_watch`), the blueprint and the card carry on as they were.
- No more of the browser's own boxes and drop-downs: every "Are you sure?" (29 of them, on every delete and stop) is now our own dialog with the action named on its button, red when it deletes; Sensor Watch's "Save as a new profile" asks for the name in our own dialog; a band that isn't a number says so under the bands; and every drop-down (19) opens our own menu, with the keyboard as before (arrows, Enter, Escape, typing to jump).
- Every page's chrome has one look, shown in `docs/design/chrome.html`: checkboxes are small switches, radios our own dot, sliders ours (a white lozenge on a filled track; the hold-off and days of history are now stepped sliders, not number boxes); every button, field and switch answers hover and keyboard focus with the same ring; one way to fold (a solid triangle that turns), one menu, one kind of callout, help line and empty box; lists to choose from in a dialog look like Kiosk mode's (bold name, its address dimmed); the Tablet Layout's panel options and its "Remove layer?" are the same dialog in Home Assistant's colours.
- Every pill and chip, in the admin page, the cards and the Tablet Layout editor, now has one look: a status pill (a state) or a chip (something to press), in small uppercase, a chip outlined until pressed and filled when it is, with the Tablet Layout's ring (in the accent, HA's theme colour in the cards) on hover and keyboard focus. Before, there were some thirty hand-made variants in several sizes, weights and shapes. The Tablet Layout's panel, header, footer and line chips keep their look in the new size; its padlocks and sprigs are round chips (the sprig no longer dimmed when off); the Sensor Watch card's levels are tinted pills (critical filled); Sensor Watch's "N following" and Enable are chips.
- Sensor Watch: the header's count of watches with no level yet is a status pill, centred beside the Refresh state button.
- Sensor Watch: a watch whose entity was unavailable when Home Assistant started (a car asleep) got no level until its hold-off had passed after it came back, and again after each change meanwhile, so it showed `…` for as long as its hold-off (ten minutes for a car), and saving it did nothing. Its first real reading now gives it a level at once; the hold-off is for changes from a level it has. The page's header counts any watches with no level yet.
- Sensor Watch: **Refresh state** judges every watch afresh, as at Home Assistant's start, for when a level looks stuck: a button on the page (top right), a button on the Sensor Watch device in Home Assistant, and the `casa_mia.sensor_watch_refresh` action.
- Sensor Watch: a watch's **Follows** also offers the library's profiles that might suit the sensor, best first (by what it is, its unit and its name's words). Choosing one takes it into your profiles and follows it in one go; one you already have by that name is used as it is.
- Sensor Watch: the library adds **Electric cars**, by what each maker advises for everyday charging: an 80% daily limit (Tesla, Volkswagen, Skoda, Audi, Hyundai, Kia, BMW, Mercedes, GM's Equinox EV), a 90% one (Polestar, Ford's Mustang Mach-E), and LFP packs (happy at 100%: a Standard Range Tesla, BYD). Above the daily limit is a trip charge, a warning if it sits there.
- The app's store page and description mention Sensor Watch.
- Sensor Watch: a disabled watch's status pill is an **Enable** chip, which watches it again as it was (its levels or profile, its group).
- Sensor Watch watches **dates**: a date or timestamp is read as the days until it (negative once it's passed), banded in days, and judged again every ten minutes, so a reminder comes due on time though its state doesn't change. A `date` entity starts this way, and the library adds **Reminder due (days)**: a task in the fortnight before, a warning in its week, an error once it's passed, critical a month after. Made for a spa's reminders (the [Gecko integration](https://github.com/gazoodle/gecko-home-assistant)'s Rinse filter, Clean filter, Change water and the rest); the guide has the worked example. The page and the card show the due date.
- Dependencies: vite 8.3.3 and @vitejs/plugin-react 6.1.2 for the admin page (rebuilt); the release and stats workflows on actions/upload-artifact 7, actions/download-artifact 8 and docker/setup-buildx-action 4. Dependabot now proposes its updates to `dev`, so they ship with a release.

## 2026.10.9

- Sensor Watch: in the first minute after the machine started, the page listed no entities to watch (a cache stamped 0 looked fresh, as `time.monotonic()` counts from boot). The guest login audit had the same start.
- Camera Commander: its health reading describes the commanders once, so its two views of them can't disagree.

- **Breaking:** Casa Mia's integration and cards changed, and there's a new one, Casa Mia Sensor Watch. Restart Home Assistant once after updating; a Repair asks.
- **New: Sensor Watch** (Alpha). Tell it once what normal looks like, for every sensor in the house, and it tells you only when something isn't. Each watched entity gets a level: nominal, a task (top up the salt), a warning, an error or critical. Switch it on in the app's Configuration tab, then add the **Casa Mia Sensor Watch** integration (Settings → Devices & services, under Discovered). The guide starts with half an hour to a watched house.
  - **Any entity, watched as it suggests:** a number by bands (suggested from its history or statistics, outliers set aside), on/off with a level and message for each state, exact states (with states of their own level: a lock jammed), **Available** (only whether it's there, either way round), or one of its **attributes** (a thermostat's `current_temperature`, not its mode). A hold-off stops a blip counting; unavailable counts too.
  - **What things mean, built in:** leaks, smoke, gas and carbon monoxide critical at once; doors, windows, covers, locks, updates, low batteries, vacuums and alarm panels set up by what they are.
  - **Groups that keep themselves up to date:** saved filters and a profile (or the defaults, by what each thing is). Everything matching is watched, a new plug joins by itself, one stopped by hand stays out. The dialog previews what it takes.
  - **Profiles,** said once for many sensors: made, edited, duplicated, applied in bulk, and shared (Export and Import… as a file). **A library of 80**, each with where its numbers come from: mains voltage and frequency for the UK (today's law and the ENA's 2026 proposal), the US, the EU, Japan, China and Australia; UK inverter trips (G98/G99); batteries; broadband against your plan; pool and hot tub chemistry; indoor air; freezers, heating and hot water; the garden; computers; availability; a security light on too long.
  - **The page:** every watch with its live level and value under one toolbar: a search (a word with a minus rules out: `voltage -vcc`), level chips with counts, filter chips (domain, area, floor, label, integration, maker, model, device, device class, category, kind, profile, group), grouped under folding headings, with a status pill on each row. **Scan my house** suggests levels for everything not yet watched. A watch can be **Disabled** without losing it.
  - **Home Assistant itself:** the Recorder or History not running is critical; an integration that fails to set up is an error (Ignore for any you don't care about).
  - **Telling you:** a status, a count per level and a problem sensor; an event on each change of level (with its message, value, area and group); a `list` service; the **Casa Mia Sensor Watch** card (what needs looking at, worst first, values live, hidden when all is well, so a Tablet Layout panel appears only when needed); and a blueprint, **Notify on Sensor Watch** (your phone and Home Assistant's notifications, at a level or worse, colour-coded, cleared when it's back).
- **Cards in the card picker** look as they will in use: the Camera Commander's picture without the editing hatch, the Over layer as a picture of what it does (it no longer puts its layer up from the picker), and the Sensor Watch card as an example of a bad day.
- **Kiosk Satellites:** a tablet with a newer release waiting shows both versions on its chip (`2026.8.40 → 2026.8.49 ↗`), and the latest release at the top of the page is a chip; each opens that release's notes on GitHub.
- **Docs:** Sensor Watch in the README and its guide, with worked examples, a table of every library profile, and screenshots.

## 2026.10.7

- **Home Assistant 2026.3 or later** is now enough (it was 2026.9): the oldest release with
  everything the Tablet Layout and garnish use from HA's dashboards.

## 2026.10.6

- **Breaking:** Casa Mia now needs Home Assistant 2026.9 or later, and the update isn't
  offered to an older one. Update Home Assistant first.

After updating, restart Home Assistant when the Repair asks: the integration has changed.

### New features

- **Guest login, made for holiday lets and visiting engineers.** Everything below is on
  the Guest login page and explained in its guide, which now also says how far a
  visitor's session can be narrowed and why it works the way it does.
  - **A passcode on an endpoint:** after the scan, the visitor types a code you gave them
    (with the booking, say) before they're signed in. It never expires: change it between
    guests. All digits gives them a number pad.
  - **Two-factor sign-in:** a login whose user has an authenticator app now asks the
    visitor for its code after the scan, instead of failing. Such a login shows a **2FA**
    badge.
  - **Sign its visitors out when it closes:** a new option on each endpoint. Closing it, by
    hand, from an automation or when its time runs out, signs out everyone its login let
    in. Endpoints sharing a login sign out when the last of them closes. On for new
    endpoints; existing ones work as before until you tick it.
  - **A goodbye:** a guest whose page is open when their endpoint closes is taken to a
    goodbye page (your house photo, with a title and message you set) or to an address you
    choose, a few seconds before being signed out.
  - **House rules** before signing in, for endpoints with *Show the house info first*;
    the guest presses **Continue**. A new **Photo height** setting moves the welcome card
    higher or lower, so the rules can be read at once.
  - **Engineer endpoints** get a plain *Maintenance access* page that signs in at once.
  - **New secret address each time it closes**, for an engineer's code handed out per
    visit, so an old code is no good.
  - **Who's signed in** and **Sign everyone out** on each login.
  - **What each login can reach:** a check that lists the dashboards each login's user can
    open and flags what's probably open by mistake, with buttons to fix it (*Local only*,
    *Hide them for this user*, *Admin only*). Each asks before it changes Home Assistant.
  - **A sign-in log** of every scan and what came of it, and every sign-out: the phone's
    address, browser and, when a device tracker knows the address, its person. Filter it,
    or download it as CSV. It survives restarts, and you choose how long it's kept.
    Passcodes, codes and secret addresses are never recorded.
  - **QR codes:** a printable **guest card** with your Wi-Fi's code beside an endpoint's
    (*1. Join the Wi-Fi*, *2. Scan to sign in*), your **Wi-Fi**'s own code, and a code for
    any dashboard or view.

### Improvements

- **No more install count:** the app no longer fetches anything from GitHub to be counted,
  and the **Count this install** option is gone. Casa Mia sends nothing to anyone for
  counting; the project page's Pulls badge comes from GitHub's own figures.
- A page's buttons beside its title move below it on a narrow screen, instead of
  squeezing the title.
- The Over layer's guide says how far along it is: Alpha.

### Bug fixes

- **No more blank Camera Commander pictures after an app update:** every card showing a
  commander's picture starts a fresh stream within a second or two of the app restarting.
  Before, it often stayed blank until the page was reloaded.
- Dialogs no longer open a drop-down list by themselves when they open (Safari and the
  Home Assistant app), where it then got in the way of the next click.

## 2026.10.5

- **New card: the Over layer.** One card, or a whole panel of them, shown over your
  dashboard while its Visibility conditions hold: the alarm's disarm panel over every wall
  tablet while the alarm is set, a look-but-don't-touch screen for a visiting engineer, a
  warning that floats up until it's dealt with. Its backdrop dims or blurs what's beneath
  and can take every tap, so the dashboard can be seen but not touched.
  - Covers the view (sidebar and header still usable) or the whole window.
  - Floats where you place it (nine positions, with offsets from the edges), fills the
    screen, or scrolls with the page. Floated in a corner with taps passing through, it
    makes a pop-over that goes away once you act on it.
  - **Show its whole panel:** in place of a card of its own, it lifts the panel it's in,
    headings and all; that panel stays out of its usual place.
  - Its card is picked and edited with Home Assistant's own editors; while you edit the
    dashboard it's an ordinary card with a badge.
  - The way out is for admins only: a small pulsing lid over Home Assistant's edit button
    (hover over it, or tap it, then tap the button), or `?edit=1` on the dashboard's
    address. Everyone else gets the wall.
- **Garnish on every Sections dashboard:** a new switch on the Settings page, **Enable
  garnish on all section dashboards** (off by default). Home Assistant already hides a
  section whose cards are all hidden; with this on, a section left with only garnish (a
  heading, say) hides too, on any Sections dashboard.
- **Tablet Layout edit mode:** every chip, sprig, padlock and dimension label now lights up
  under the pointer, so you can see what can be tapped.

## 2026.10.4

- **Breaking:** Guest login and Camera Commander have their own integrations now, **Casa
  Mia Guest Login** and **Casa Mia Camera Commander**. What to do: restart Home Assistant;
  under Settings → Devices & services → Casa Mia, delete the old **Guest login** device, each
  **Guest: …** and **Engineer: …** device and each **Camera Commander** device (do this
  first, or the new entities get ids ending `_2`); then add the two new integrations, which
  Casa Mia offers under **Discovered** while their module is on.
- **Breaking:** the `casa_mia.enable_for` action is now `casa_mia_guest_login.enable_for`.
  What to do: change it in your automations and scripts.

### Cameras, Camera Commander and Auto Dashboards

- **The Camera Dashboard is split in three**, each with its own page in the Casa Mia panel:
  **Cameras** (the house's cameras, their channels and controls), **Camera Commander** (the
  commanders) and **Auto Dashboards** (the generated camera dashboard). Your settings keep
  their keys under new names: *Compose camera groups* is now **Camera Commander**, *Camera
  Dashboard* is now **Auto Dashboards**. Your cameras and commanders move over by themselves
  on the first start.
- **Camera Commander page:** pick a commander from a list; its preview stays in view while
  its settings scroll beneath. **Save shows it live at once** on every Camera Commander
  card: no draft, no deploy. A commander with a problem (no cameras, a bad size) is refused
  on Save, with what to fix.
- **Track motion: Never takes over.** Pick the cameras (a busy road, a tree in the wind)
  that mark their motion on the card but never become the main camera by themselves.
- **Cameras page:** each camera's motion sensor, and its own motion detection switch (UniFi
  Protect's Motion, say). While that switch is off the camera never sees motion, and the
  page says so, with the switch to turn it back on. A camera's live view follows both.
- **Camera Commander card:**
  - motion is a pulsing dot the card draws on a camera's tile (the main camera's too) the
    moment its sensor sees motion, with options for its colour, size, pulse, how long it
    stays and its corner;
  - a tap on the main camera opens Home Assistant's camera dialog by default;
  - in a Tablet Layout it takes its panel's full width, and the card picker shows a preview;
  - *Show the draft* is gone: a card saved with it shows the live commander;
  - the editor saves only what you change, so a card follows later changes of a default.
    Cards saved before keep what they have: if a tap on the main camera still opens the
    dashboard page, choose more-info in its editor.
- **Camera compositor:** one compositor now draws everything, the cards, the dashboards and
  the pages' previews. Port 8098 and the integration's preview switches are gone. Its page
  names each viewer that is a wall tablet, from Kiosk Satellites.
- **Auto Dashboards:** a camera's live card is now a dashboard setting, **Live card per
  camera**.

### Tablet Layout

- **Garnish:** in edit mode, tap the sprig on a card's corner to make it garnish (a heading,
  say): it dresses its panel but never holds it open, so the panel hides when only garnish
  is left.
- Only cards made to fill a panel (Camera Commander, pictures, maps, iframes, camera cards)
  fill it when alone; a lone tile or button keeps its own size. `view_layout: {fill: true}`
  or `{fill: false}` overrules it.
- Edit mode: a short top or bottom panel keeps room for its toolbar and Add card button.
- The Casa Mia Section card is removed: use Home Assistant's own sections in a Tablet
  Layout. The guide says how to move a view that used it.

### Kiosk Satellites

- **Run everywhere:** Kiosk Satellite's own Quick controls (reload, clear cache, screen off
  and on, screensaver, check for updates, restarts), sent to every tablet in turn, with each
  tablet's result as it comes. Words, icons and colours by Xavier Larrea, the author of
  Kiosk Satellite.

### Working together

- **Pages keep up with updates:** a page left open through an update offers a **Reload** in
  Home Assistant's own toast once Home Assistant has restarted.
- **Wall tablets reload themselves:** when Home Assistant starts serving new cards, Kiosk
  Satellites asks every tablet it looks after to reload.

### Updates and the integration

- An update that needs Home Assistant restarted also posts a notification (the bell), which
  shows at once; the Repair could wait for a page reload.
- Fixed: an update could leave Home Assistant running the old integration with no Restart
  Repair, if the integration reloaded in between (a module switched on or off).
- Devices Casa Mia no longer provides can be deleted from it.

### Every module

- Each module says how far along it is (Skeleton, In development, Alpha, Beta or Released),
  on its page, its tile, its option and its guide, so you know what to expect before
  switching it on.
- The documentation is complete: the app's Documentation tab, and a guide for every module,
  with screenshots.

## 2026.10.3

A big one: 86 builds and 146 commits in five days, with more than 170 changes. Here are the highlights.

**Tablet Layout, a new view type.** Pick **Tablet (Casa Mia)** as a view's type and it fits the screen exactly, on any tablet, phone or desktop, with no scrolling. It is Home Assistant's own Sections view, so every card, editor and visibility condition works as before; its sections become panels round a main area.
- Panels in stacks, layers inside layers (up to four), edges as big as their cards, and panels that appear and close up as cards show and hide.
- Spacing like HTML's box model: margins, gaps and padding, with optional lines in the gaps.
- Edit mode is a technical drawing: every panel, gap, margin and size measured, and every chip and label clickable to change it.
- The full guide is in [docs/tablet-layout.md](https://github.com/gazoodle/casa-mia/blob/main/docs/tablet-layout.md).

**Camera Commander card.**
- The main camera plays as live video over the picture, labelled "(live)".
- It works away from home, through Home Assistant's login.
- It is drawn at exactly the card's size, in the screen's own pixels.
- The Security look is now the card's own option, and reaches the live video too.
- It streams only while it is on screen, and recovers by itself after a restart or a failed stream.

**Camera compositor, rebuilt as a pipeline.**
- A gatherer, a cache, generators and servers, each paused, run and paced on its own.
- One gatherer serves both the live and preview compositors. Each camera is read from its real stream through Home Assistant's go2rtc, decoding only the keyframes it needs.
- A survey learns every channel's size and whether it streams.
- A health verdict, with graphs of CPU, memory, network and bottleneck on its page and as a sensor to automate on.
- Streams come back by themselves after Home Assistant or go2rtc restarts.

**Integration.** Switches, numbers and buttons to run the compositor's pipeline from automations, a compositor health sensor, and a Swap sensor for screenshot layouts.

**Admin pages.**
- A Settings page.
- A Kiosk mode page, which edits kiosk-mode's settings for each dashboard without YAML.
- A Developer mode option.
- A much richer Camera compositor page.

**Fixes.** Kiosk Satellite's Open logs in again. The screenshot swap covers the camera pictures and never touches addresses.

**Under the hood.**
- The compositor (3,600 lines) and guest login are split into packages.
- A new rule keeps every source file under 800 lines.
- The app's image keeps PyAV in a layer of its own, so updates are smaller.

**When upgrading, check:**
- The old **Tablet layout card** is gone: use the Tablet Layout view type. Its YAML type, `custom:casa-mia-tablet-layout`, now names the view.
- The **Security look** switches on the Camera Dashboard are gone. Set it on each Camera Commander card, and update any automations that flipped those switches.
- A **Camera Commander card** without its own width is now half width, like Home Assistant's cards. Set the width in its Layout tab if you want it wider.
- The **dashboard helpers** have moved from the integration's options to the Casa Mia panel's Settings page.

## 2026.10.2

- Screenshot swap: the Kiosk Satellite page (proxied) shows the stand-ins in its text too, as it is drawn; its form fields keep the real values.
- Screenshot swap: a dashboard deployed while it is on shows the stand-in names on its camera pages too (their addresses keep the real ones).
- Adding the Casa Mia integration fills in the app's address again: it had stopped finding the app on current Home Assistant (a function it uses had moved), so the field came up empty. Leaving the field empty now also means the app found here.
- The integration setup dialog no longer shows a made-up example address, and a pasted address with a trailing full stop or spaces is accepted.
- The panel's Copy buttons now work in the Home Assistant companion app and say whether the copy worked (they did nothing there before).

## 2026.10.1

- First public release. See the README for what Casa Mia does and how to set it up.
