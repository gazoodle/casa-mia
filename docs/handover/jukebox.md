# Jukebox: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


Its own integration, `casa_mia_jukebox`, since 2026.11.12-b6 (plan agreed with the owner,
2026-11-22 and 23; the rest of it is in `BACKLOG.md`). Standalone as Love it or Loathe it
is: wholly in Home Assistant, nothing imported from `casa_mia`, no app option, one entry.
Guide: `docs/applets/jukebox.md`. Built: announcements (b6), and the page with its players,
rooms and favourites, and the small card (b9). The owner's brief for the rest (queue,
search, the party lock, sensors) and what was measured for it are in `BACKLOG.md`.

- **It adds no media players** (owner, 2026-11-20): every room stays the Sonos
  integration's own entity.
- **`announce`** (`__init__.py`): chime, then `media`, then `message` as speech, to the
  rooms named or the entry's. It answers with each room's result (`pure.py` has the
  words), fires `casa_mia_jukebox_announced`, and the Last announcement sensor shows it.
- **`announce.py`:** `Jukebox` holds a lock per speaker (`_turn`, 30 s to wait, then
  `too_late`). A clip is `media_player.play_media` with `announce: true` and the room's
  volume in `extra.volume`; a room's volume is its number entity (`number.py`).
- **`speaker.py` listens to the speaker itself**, on port 1443, for the length of a
  clip. Why: Home Assistant's `play_media` answers before a clip has played, and a clip
  sent during another cuts it off (measured 2026-11-23; `pure.py`'s docstring has the
  measurements). The speaker's first report is an old clip, which `pure.Watch` passes over.
- **A clip changes nothing on the entity** (measured), so nothing is saved or restored,
  and Love it or Loathe it never sees an announcement. That stops being true for S1,
  which will need snapshot and restore (BACKLOG).
- **The page** (`page.py`): a panel, `/jukebox`, for every signed-in user, not in a frame,
  and the same bundle (`www/cards.js`, from `integration/cards/src/jukebox`) loaded into
  every HA page for the card. The owner agreed the look from a mock-up
  (`docs/design/jukebox-mockup.html`); it is a page of Jukebox's own and not cards to lay
  out (owner, 2026-11-23).
- **`house.py`** (no HA imports) turns the Sonos entities' states into the page's model:
  groups by coordinator, every room in exactly one, a lone idle room `quiet`.
  **`feed/`** (a package since 2026.11.14-b5: `model`, `doing`, `asks`, `common`) pushes it (`Feed`: one listener on HA's state events while anyone is
  listening, one model for a burst) and carries out what the page asks (`do`, a dict of
  actions). The rooms are every Sonos media player in the entity registry; nothing is
  listed in the options.
- **`upnp/`** (a package since 2026.11.14-b3: `common`, `listing`, `saved` for the Sonos
  playlists, `player`; all imported as `upnp.<name>`, as when it was `upnp.py`) asks a
  speaker itself (UPnP, port 1400). HA's Sonos player clears the
  queue for any favourite whatever `enqueue` says, so "next" and "add" of a favourite
  go through `queue_favourite`; only "play now" and "replace" use HA's `play_media`.
  HA lists the Sonos playlists among the favourites with ids `SQ:n`; a speaker keeps
  those under `SQ:`, apart from the favourites (`FV:2`), and with no `resMD`.
  The queue is read, and a song moved or removed, here too (`queue.ts` on the page);
  jumping to a song is HA's `sonos.play_queue`. The page asks for the queue again when
  the feed's `queue_size` or `queue_position` changes, and after each change of its own.
- **The page's pieces are cards** (owner, 2026-11-24, in place of customising Jukebox's
  own page): `card.ts` (players), `micro.ts` (a room's picture alone, for a sidebar: it shows state
  and has no controls, so no transport glyphs go on it; `common.standing` decides its
  mark; three sizes that are whole rows of a section, one of nine places in its card by
  the shared `../anchor-grid.ts`, HA's `tap_action`, and `picture_only` (the Markdown card's `text_only`: off by default, so it has `ha-card`'s chrome). A room playing nothing is a speaker (`parts.plate`), or the card's `quiet_icon` or `quiet_image`, never initials; its editor is `micro-editor.ts`,
  as a form HA draws can't hold the grid), `pieces.ts` (quiet rooms, shortcut, now playing) and `rooms.ts`. **A new look is not a new option** (owner, 2026-11-25): `opens.ts` lets any card open the big player by a `fire-dom-event` action (`casa_mia_jukebox: {room, tab}`), so a tile or a button is made from HA's own cards. Why: the micro player was gathering words and second pictures. The Now playing card is the big player with `inline`; its wide layout is
  a container query, so it follows its own width and not the screen's. The Shortcut
  card and automations use the `casa_mia_jukebox.play` action (`feed.play`), which goes
  through `do`. Making each piece adapt to the size it is given is still to do.
- **Stop** (`_Doing.stop`, `upnp.rest`) is how a player returns to "quiet": the leader
  is set to play from its own, emptied queue and the followers are unjoined. HA then
  reports no title, which is what `house.kind` calls nothing.
- **The Queue tab's count and list are the speaker's** (`jb-queued`, `stamp`): HA's
  `queue_size` goes stale while a station plays (owner saw "1 song" for an empty queue).
- **The party lock** (`party.py`): nothing can be prevented on a Sonos network, so a
  party keeps a copy of its rooms, volumes, source and queue and puts back what differs
  when the speakers report a change (HA state events, and the leader's own websocket
  report of `queueVersion` for moves: `speaker.watch_queue`). Jukebox's own changes go
  through `feed.do`, which holds the party's lock and renews the copy (`Party.own`);
  the comparison waits `SETTLE` seconds for the speakers' reports of them. Built from
  the agreed mock-up and the 2026-11-23 measurements; not yet run against real
  speakers. Not kept across a restart. Entities: `binary_sensor` party, `sensor`
  put_back; event `casa_mia_jukebox_put_back`.
- **What a speaker is playing from** (`house.kind`, 2026-11-24, from the owner's
  speakers): a speaker that says it is playing is never `nothing`, and a station is
  known by its name or by how its stream is addressed (`_STREAMS`). Why: for one
  speaker (a portable model, alone in its group) Home Assistant had `media_channel` when
  a station started and lost it, with the picture, at the next song, every time; between
  songs there was no title either. It was listed as quiet, then as a queue. Not caused
  by grouping or by a restart (its history, 2026-11-24); why that speaker differs from
  the others on the same station isn't known.
  The speaker still has the name and the logo's address (`upnp.station`, from
  GetMediaInfo), so `Feed._station` asks it once for each stream.
- **The party lock, after its first real use** (2026-11-24, b19): it waits `BURST`
  seconds for reports to stop before comparing (another app replaces a queue in
  several steps); after a queue is put back it returns to `Party.song` and plays, when
  `Party.playing` and the music didn't carry on; `upnp._described` writes a song's
  description with the speaker's own XML names (`dc:`, `upnp:`, `r:`), because a
  description with the standard library's made-up names lost a streamed song its title.
- **The party's copy is the speaker's** (b20, owner 2026-11-24): `Party._keep` saves the
  queue as a Sonos playlist (`upnp.COPY` and the room's name) at the start and after
  each of Jukebox's own changes to the music; when songs are missing, `_reload` empties
  the queue and has the speaker load that playlist, then goes back to the song. Why: a
  song put back by `upnp.insert` from the queue's listing lost its length, and a
  streamed one its title. Songs only added or moved are still undone one at a time.
  `Party.queue` is kept for comparing, and for putting back when there is no copy.
- **A playlist's songs** (b20): the big player's queue element (`queue.ts`) lists a
  Sonos playlist when given `playlist`, and its move and take-out become
  `playlist_move` and `playlist_remove`; `feed.queue` and the `/queue` request take
  the playlist's id. Changing a playlist (`upnp.playlist_*`, tried on a real speaker
  2026-11-24) needs its change number read first (`_changes`); a Spotify thing is
  named to the speaker as SoCo's share links name it (`upnp.spotify`), and the speaker
  picks the account. `_adding` in `big.ts` says Search was opened to add to the queue
  or to the playlist looked at (`_viewing`), and sends the player back afterwards.
- **Saving the queue over a playlist** (b21, owner 2026-11-24): `queue_save` with
  `playlist` has the speaker save in place of that playlist's songs (`upnp.save`'s
  `over`; the id stays). The speaker accepts only the playlist's own name with it
  (error 402 otherwise; tried on a real speaker the same day), so the feed looks the
  name up. `Feed.sources` is the playlist each group's queue was loaded from or last
  saved as, from Jukebox, sent to the page as the group's `source`; it is in memory
  only, and a queue replaced from another app isn't noticed.
- **A replaced or cleared queue is put back** (2026.11.14-b8, owner 2026-11-26;
  `undo.py`). Neither is asked about. `_Doing._in_place` has the speaker keep the queue
  first as a playlist, "Jukebox undo copy (room)" (`upnp.keep`, which the party's copy
  uses too), with the song and place it was at; `queue_back` loads it again, and the
  copy is deleted after `FOR` seconds, when it is used, and when Home Assistant stops.
  If the copy can't be made nothing is done, and if the replacing fails part-way the
  queue is put back at once. The page offers it back only while the model says a queue
  is kept (`group.undo`) and for 15 s on the device that did it (`_undo` in `big.ts`),
  so the offer lapses with the copy and is still there after a put-back that failed.
  The phone's own room keeps its line in memory (`_before` in `phone.ts`). Not yet
  tried on a real speaker; six more requests go to the speaker before a replace or a
  clear, and the wait they add hasn't been measured.
- **What a question's colour means** (owner, 2026-11-26; the `Sure` tones and `asking`
  in `pick.ts`, one sheet for the player and the editor): red for what can't be got
  back (a playlist deleted, saved over, or rid of repeated songs), amber (`caution`)
  for what has to be put together again by hand (Stop), and plain (`ask`) where
  nothing is lost. What Jukebox can put back isn't asked about. The playlist questions
  lose their red once a playlist can be put back from the copy below (BACKLOG).
- **The copy of the Sonos playlists** (`kept.py`, b6 of 2026.11.16, owner 2026-11-29):
  in HA's storage (`casa_mia_jukebox.playlists`) for HA's backups, not the component's
  folder, which the app rewrites. `SQ:`'s UpdateID is one change number for every
  playlist (0.1 s to read; every playlist took 2.5 s, as the speaker answers one at a
  time): read with each search, after each playlist action that ran (`asks._copy`),
  and the whole copy is read daily at 04:00 and at HA start (the owner approved the
  daily pull). 5 earlier versions per playlist (`EARLIER`), a deleted one kept as
  `gone`. Searched songs get `in` by `upnp.same` (library addresses unquoted: one real
  playlist entry differed from the index in encoding only), or `playlists_unknown`
  says why not. Playlist tiles come from the copy too (`kept.tiles`, b7), their
  pictures through the room the copy was read from (`Kept.room`, b9: the house's, not
  each room's, owner 2026-11-29). Undo's copies of a queue are made and deleted inside
  `Kept.own`, which keeps the copy current across the change number they move (each
  favourite played had cost two full readings). The party lock's copy isn't (two
  readings a party).
- **Spotify's limit** (b7, owner 2026-11-29: a 429 for minutes on end): since 2026-07
  Spotify counts all of one developer account's apps together, so HA's Spotify
  integration (a 30 s poll) counted against Jukebox. b8 dropped Jukebox's use of it and
  the guide says it can be removed (the owner installed it for Jukebox alone). Covers'
  answers are kept in `casa_mia_jukebox.covers` ("only do it once": each restart had
  asked again). Since 2026.11.17-b2 every Web API request goes through
  `spotify.asked`, counted by kind (`KINDS`) in `spotify.Use`, which also holds the
  waits; both are kept in `.storage/casa_mia_jukebox.spotify` (a restart had forgotten
  the wait). A QUOTA_EXCEEDED holds back only the kind refused (`_TOGETHER`: search and
  cover share `/search`): the same evening Spotify refused searches for the quota while
  an iPad's player went on playing Spotify songs. A 429 with no reason holds back all. The Spotify device shows them (owner: entities, not the log, which is too
  busy to search). A phone's play goes through Jukebox (`phone.py` `Asked`, `play`), never from the browser.
  Spotify publishes no quota figures: Last refusal's attributes from the first refusal
  after b2 are how to learn them (the owner's box hit QUOTA_EXCEEDED on 2026-11-29,
  wait until 09:08 the next day).
- **Songs' pictures** (b21): a speaker lists every playlist song's picture as a path
  on itself (`/getaa?…`), for library, Spotify and other streamed songs alike (read
  from real speakers 2026-11-24, with title and album for all of them). `art.Pictures`
  (b10 of 2026.11.16, owner 2026-11-29: "only gather once") fetches each once for the
  house, keeps it in `<config>/.cache/casa_mia_jukebox/pictures` (`.cache` is in HA's
  backup exclusions; `<id>.none` for no picture; a failure isn't kept) and serves it
  at `/api/casa_mia_jukebox/art/<key>/<id>`, immutable for a year. The id is the album
  by artist (the path carries the index's `&v=`), else the path; a library search or
  browse result (HA's thumbnail: its proxy, per room and start) is known by the thing
  and fetched with the player's `async_get_browse_image` (`browsed`). Fetches of one
  id are shared. The key is in `.storage/casa_mia_jukebox.art`, new only with the
  Fetch the pictures again button (`button.py`, `again`). Tests get a config folder
  each (`hass_config_dir` in `tests_ha/conftest.py`). Not bounded in size (no
  evidence yet of how big a house's covers are).
- **A station's song's cover** (b24, owner 2026-11-24: the cover is the main picture,
  the station's logo a badge on it; both orders of artist and title are tried, since
  one of the owner's stations always sends them swapped): `find.Covers` asks Spotify
  once for each song, with Jukebox's own sign-in (`find.signed_in`), and `cover.py`
  (no Home Assistant in it) decides which song it is. The group's `cover` goes to the
  page beside `picture`; `sleeve` in `parts.ts` draws the two. Three searches for
  each song, pooled (`cover.searches` says why, as measured on the box 2026-11-26:
  plain words with "feat." brought back only karaoke versions). Lesson: the 2026-11-25
  fixes changed the matching only, and no test ran the search; `a_catalogue` in
  `tests_ha/test_jukebox_station.py` is a stand-in Spotify that takes a song through
  both, so a new missed song goes there first. Not seen with a real
  Spotify answer: that a song's pictures are its album's is from memory of the
  library, which isn't installed in the test environment.
- **A playlist's tile** (b24) is four covers: `art.tiled` asks the speaker for each
  playlist's first songs when the favourites are fetched (`upnp.covers`, one for each
  album) and the page draws them two by two (`mosaic` in `parts.ts`). The big player
  fetches the favourites again after a playlist is changed (`_dirty` in `big.ts`),
  once its songs aren't being looked at (2026.11.14-b4).
- **A song into a playlist** (2026.11.14-b4). From the radio: `find.Covers` keeps the
  Spotify song it matched, or why there is none, and the group carries them as `found`
  and `unfound`; the page gives `found.uri` to the `playlist_add` action there already
  was. Between playlists: `playlist_send` and `playlist_copy` (`upnp.playlist_send`)
  read the song from the speaker by its number, refuse if its title isn't the one the
  page showed, add it to the other playlist and then, for a move, take it out. The
  chooser is `pick.ts`, shared by the big player and the editor. Since b7: the
  chooser names a new playlist (`playlist_new`, the speaker's `CreateSavedQueue` with
  nothing to save, as SoCo makes one), which is made empty and then chosen; an add,
  move or copy sent with `again: false` is answered `{already: true}` and left undone
  when the playlist holds the song (`upnp.holds`, by Spotify's id or the address), and
  `put` in `pick.ts` asks before sending it with `again: true`; and `song_find`
  (`Covers.again`) looks a station's song up once more when the button is pressed,
  since a failure is otherwise kept. Not tried on a real
  speaker: a library song goes as `playlist_add` sends one, which was; a streamed
  song goes with the speaker's own description (`_described`), which was only tried
  for putting a song back into the queue. `CreateSavedQueue` hasn't been tried either.
- **Putting the players in order** (b21) is `Arranging` in `page.ts`, which the page
  and the players' card both extend. Until then only the page had it.
- **Who changes playlists** (b24, owner 2026-11-24): hosts at any time, and the
  house's own screens while no party is on anywhere (`may.curates`, sent to each page
  as `curates`). Before b24 it was hosts only. Why: the owners put playlists together
  at a tablet, and a party is when guests are at the tablets. A guest with the Sonos
  app can still change a playlist at any time; the owner will deal with that
  separately.
- **Jukebox is published by itself too** (b22, owner 2026-11-24): in
  `components.PUBLISHED`, mirror `gazoodle/casa-mia-jukebox`, its manifest's links
  naming that repository (`docs/design/marketplace-mirrors.md`, the fourth item). Its
  tile on Casa Mia's page is `app/web/src/jukebox.ts`, following Jukebox's own feed.
- **Tidying a playlist** (b25): `tidy.py` (no Home Assistant in it) works out a sort,
  its inverse and the repeats; `curate.py` carries them out and remembers how to put
  a sort back, by the playlist's change number. A speaker moves many songs in one
  request when they are named in the order wanted with rising places, and takes
  several out in one (both on a real speaker, 2026-11-24, twenty songs; `tidy.EACH`
  at a time, which hasn't been tried at that size). An action may now say what it
  did (`_Doing.result`), which goes back to the page as the request's answer.
- **The editor's chosen song** (b25): `queue.ts` with `picks` says `jb-pick` and
  doesn't play; `editor.ts` keeps the chosen song chosen through moves, removals and
  additions (`_moved`, `_listed`). `Split` in `parts.ts` is the draggable width, kept
  in the browser, used by the editor and the big player.
- **The editor** (b22, `editor.ts`): a full-screen element of its own, opened by the
  big player, with the big player's own list (`queue.ts`) beside its search
  (`find.ts` with `carry`). A row found is lifted by `Hold` (`parts.ts`, shared with
  the players' ordering), and says `jb-lift`, `jb-carry`, `jb-drop`; the editor asks
  the list where that is (`Queue.at`) and shows it (`mark`). A playlist takes a song
  at a place itself (`AddAtIndex`, counted from 0; an album goes in whole: a real
  speaker, 2026-11-24). The queue can't through Home Assistant, which only adds at
  the end, so `queue_add` adds there and moves each song up.
- **Back to the place in the song** (b20): `Party.at` is how far in the music was at the
  last quiet comparison and when; `_since` is when the first report of a burst came,
  taken as when another app cut in; `_where` adds the time between.
- **Who may change what at a party** (`may.py`, owner 2026-11-24): decided in `feed.do`,
  never on the page, because Home Assistant doesn't limit what a login may ask for. A
  host (administrator, a login on the options' `hosts`, or no login at all) runs the
  party; a screen (a login on `screens`) may change the music only while a host has set
  `Party.open`, which starts off at every party; any other login only looks. A host
  is also the only one who may save or delete a playlist, at any time. The page
  is told its part as `me` with each push of the house. Why: a guest could end the
  party at a wall tablet and carry on from the Sonos app.
- **Sonos cuts off a Spotify song reached from a library song** (2026-12-07, owner:
  "work around this horribleness"): 12 of 12 cut at 40 to 44 s, then a skip of one or two
  songs, with nothing in HA asking; every other move played through. Reported to Sonos
  on 2026-12-07. `stumble.py` works round it (2026.12.1-b12): when `pure.stumbled` says
  a coordinator played a library song to its end and went on to a Spotify song, it
  sends `sonos.play_queue` for the song, and sends it once more when the speaker gives
  up on the song and skips on. Measured on a real speaker, 2026-12-08, each after a
  library song played whole (a Spotify song reached 8 s after the library song began
  was not cut, so a trial with a shortened library song proves nothing):
  - Touching the song makes the speaker give up on it within 2.5 s and skip: a
    `play_queue` 0.1 s in (b10, taken out in b11) or 1.3 s in, or a seek 5 s in.
  - The song started again after that skip played on, two times of two (watched for
    65 s and 100 s, on two pairs of songs).
  - A seek in the library song 10 s before its end: the speaker passed over the next
    two Spotify songs at once and played the third. Not understood; not used.
  - The move counts as the speaker's own only when the library song had reached its
    last 3 s (`ENDED_WITHIN`), from the place the entity last reported. A Next pressed
    in the 6 s after the first start (`GIVES_UP_WITHIN`) is undone once.
- **With Love it or Loathe it** (`love.py`): no code is shared. Jukebox reads the
  `players` attribute of its Last match sensors (found in the entity registry by
  platform): what was last done to each player, why, and whether it is in force
  (`now`). The players show it, and a party leaves the volume and the source alone
  while it is in force (`Party._excused`), comparing again when the sensor changes.
  Love it or Loathe it writes `now` before it asks the speaker, so the party never
  sees the change first. The thumbs on the big player are its own element
  (`casa-mia-thumbs`), drawn only where its bundle has defined it.
- **Search and browse** (`find.py`, `find.ts`): the library through HA's
  `media_player.search_media` on a Sonos entity, Spotify with Jukebox's own sign-in
  (`_asked`, b8). Each source answers by itself, with its results or its reason. A
  Spotify result carries Spotify's own name (`spotify:album:…`), which HA's Sonos plays
  as a share link, honouring `enqueue`. An album, playlist or artist is opened by
  `find.opened` (Spotify's dev-mode rules from 2026-03: another account's playlist is
  403, an artist's albums 10 a page, `ARTIST_ALBUMS` 50 shown); an artist can't be
  played (no share link).
- **The actions for an assistant** (`lookup.py`, `feed/asks.py`; 2026.12.1-b13):
  `favourites`, `search`, `open`, `queue`, `play` and `control`. A thing found is
  answered with a short `ref` (`lookup.Refs`: Spotify's own name, or `lib:` and eight
  characters of a hash, remembered in memory only), which `play` and `open` take.
  `open` is `find.browse`, so it opens a library artist or album and a thing of
  Spotify's alike. `control` has `move`, `remove` and `save_queue`, which are the
  page's `queue_move`, `queue_remove` and `queue_save` through `do`. A favourite's
  name is matched by `pure.named`. Tests: `tests_ha/test_jukebox_lookup.py` and
  `test_jukebox_queue_action.py`. Not tried on a real speaker in b13: `open` of a
  library artist, and the three queue changes asked through `control`.
- **The playlists in Favourites are read from the speaker** (`upnp.playlists`), and one
  is played in place of the queue by the speaker too. HA renews its list of Sonos
  playlists only when a favourite changes, so it misses one saved or deleted since
  (owner saw this, 2026-11-23). HA's list is used only for the pictures.
- **The players' order** is the owner's, dragged on the page (rest a finger, then drag;
  an "arrange" mode couldn't reach a player off the screen, owner 2026-11-23): `Feed.order`, a list of
  rooms kept in HA's storage (`casa_mia_jukebox.order`) and applied in `house.house`.
  It is set by its own websocket command (`/order`), not `do`: no speaker is asked.
- **A button waits visibly** (`Busy` in `parts.ts`, the `.busy` class): an arc runs
  round it from the press until Jukebox answers. Owner, 2026-11-23: Sonos lags, and a
  press must be seen to have been taken. It ends with the request, not the feed.
- **Everything the page does goes through `do`,** never straight to a media player: the
  party lock will tell a guest's change from the owners' by that. Keep it so.
- **The big player** (`big.ts`) is appended to the document, not drawn inside the card,
  so a dashboard's layout can't trap it, and it follows the feed by itself.
- **The page was looked at in a browser against a pretend `hass`** (screenshots, phone
  and tablet widths), not in a real Home Assistant.
- **The chime** is `www/chime.wav`, made by `tools/jukebox_chime.py`, served at
  `/casa_mia_jukebox/chime.wav`.
- **Tests:** `tests/test_jukebox.py` (pure), `tests_ha/test_jukebox.py` (the action, with
  stand-ins for the speakers), `tests_ha/test_jukebox_page.py` (the panel, feed and `do`),
  `integration/cards/src/jukebox/common.test.ts`. A test that holds a clip must use plain asyncio tasks and
  its `settle()`: `async_block_till_done` waits for the held clip and hangs.
- **Listening on your own device** (b26, owner 2026-11-24: "this phone" as one more
  room, the page keeping the queue). Home Assistant knows nothing of that room.
  - **On the page:** `phone.ts` is the room, `lineup.ts` its queue's rules (no page in
    it, tested in node) and `sound.ts` the two players: an `<audio>` element for a
    library file or a station, and Spotify's own player frame for a Spotify song.
    **No script of Spotify's is in Home Assistant's page** (b2): `spotify.ts` drives the
    frame (`sdk.scdn.co/embedded/index.html`) with the messages Spotify's script sends,
    as read from its v1.10.0 (its header lists them). If Spotify changes them, the
    player stops connecting: read `sdk.scdn.co/spotify-player.js` again. Why (Frenck,
    hacs/default#14999; owner, 2026-11-27): his sandboxed frame can't play, since
    Chromium refuses encrypted media in an opaque origin (measured), and a copy of
    Spotify's script would be redistributing it.
    `common.ts` puts the room into the house (`follow`) and sends its requests to
    `phone.do` and `phone.queue`, so the players, queue, favourites, search and editor
    needed no change of their own. Its id is `PHONE` (`this_device`). Favourites,
    search and a playlist's songs are asked through any Sonos room that answers.
  - **In the integration:** `phone.py` answers `phone/songs` over the websocket (a
    thing's songs, as a phone can play them), and over HTTP, at
    `/api/casa_mia_jukebox/phone/<asked>` (`Asked`, table `_ASKED`), `address` (where
    one is fetched from, asked as each song starts), `token` (Spotify's player) and
    `play` (Spotify's player told to play, through `spotify.asked`). Those three are
    HTTP (2026.11.17-b5) because HA's page closes its websocket 5 minutes after it is
    hidden (`_suspendApp`: `window.stop()` and `connection.suspend()`, no reconnect
    until visible), and a message sent meanwhile fails at once with the library's code
    3: on an iPad locked while it played, the next song failed three times and the
    music stopped (2026-11-29). The card sends them with `hass.callApi` (`phone.ts`
    `_ask`). `playable.py` has the rules, with no Home Assistant in it.
  - **A library song** is a signed link to the file among Home Assistant's media.
    `playable.placed` finds where a share is mounted by looking for the song's own path,
    once for each share. **A station** is its own web address, or TuneIn's answer for
    its number; a plain-http one is passed on by `phone.Stream` to an https page,
    which would refuse it, by a link signed with `async_sign_path`. Only sound is
    passed on. **Only a station a speaker named** (`Phone._named`: a room's
    `media_content_id`, or a favourite's address), checked at each start because the
    page keeps its station across restarts. Why (Frenck, hacs/default#14999,
    2026-11-27): the page's address let any login make Home Assistant fetch anything
    on the network.
  - **Spotify needs a sign-in of Jukebox's own** (`config_flow.py`: Reconfigure, with
    Home Assistant's OAuth helper and application credentials). Home Assistant's
    Spotify sign-in has no `streaming` scope. The token is kept in the entry's data and
    renewed there hourly, so **the entry starts again only when its options change**
    (`__init__.py`). The token is given to administrators only (`Who.admin`; Frenck,
    hacs/default#14999, 2026-11-27): it is a key to the house's one account. Search
    and station covers use the same sign-in (`find.signed_in`), never Home Assistant's
    Spotify integration's client (same review); that integration is still needed to
    open and play what is found.
  - **The measured oddities are in `sound.ts`'s header**: sound starts only from a tap
    (`unlock`, called in `phone.do` before anything is awaited: keep it first), a
    Spotify song's end is "paused at 0:00", and Spotify forgets a sleeping page's
    player (404, then connect again).
  - **No wake lock:** the measurement showed a locked phone carries on. No volume
    slider: a page can't set an iPhone's volume.
  - **A room hidden on the house's own screens** (`me === "screen"`): my choice.
  - **Seen:** the built bundle in headless Chromium against a pretend `hass`, playing
    sound files (offered as a room, a playlist played, the next song by itself, the
    queue's end, kept across a reload, a station, a song that fails).
  - **Works on the owners' two iPads** (owner, 2026-11-24, on b26, in the house's own
    Home Assistant: "100% perfect"). The owner didn't say which of Spotify, the
    library and radio were played, or whether locked. **Not seen:** an iPhone or an
    Android phone with this build.
- **Not seen in a real Home Assistant yet** (2026-11-23): the tests and a run of
  `speaker.py` against a real speaker (subscribing only) are all there is. Not checked:
  the config and options dialogs, the chime's address reaching a speaker, a whole
  announcement end to end, and the page: joining rooms, a favourite's address played
  back through `play_media`, and artwork through HA's proxy.

## Rulings, measurements and the first brief (from BACKLOG)

Moved out of `BACKLOG.md` word for word on 2026-11-30, when the backlog was cut down to what is still open. Reference, not a list of work: `BACKLOG.md` says what is open.

The owner's idea, 2026-11-20: one place for both of the owners to manage the house's music
across Sonos, Spotify and the local library, in place of Music Assistant. The name is final
(owner, 2026-11-20).
- **Jukebox adds no media players** (owner, 2026-11-20). Each room stays the single
  entity that Home Assistant's Sonos integration makes. Jukebox's card, its services and
  the Sonos app all drive that one entity. Why: Music Assistant wraps each speaker in a
  player of its own, so a room such as "Den" appeared twice, as "Den" and "Den Sonos", and
  nobody could tell which one was in control. It also brought features nobody asked for.
- **The speakers hold the truth.** Queues, groups and volumes live on the Sonos system,
  not in Jukebox, so the Sonos and Spotify apps always agree with it. Changes reach it as
  state changes from HA's Sonos integration, which subscribes to the speakers' UPnP events
  (RULE FOUR). A Sonos group is the coordinator's entity with its members, shown as one
  tile, never a new "group player".
- **Show who is in control:** each room shows what it is playing from (the Sonos queue,
  Spotify Connect from someone's phone, the TV, line-in), which Sonos reports.
- **A standalone integration that Casa Mia delivers** (owner, 2026-11-23), as Love it or
  Loathe it is: wholly in Home Assistant, nothing imported from `casa_mia`, bundled with
  the app and installed by it at each start. Its domain is `casa_mia_jukebox` and its
  action `casa_mia_jukebox.announce` (owner, 2026-11-23). Its brand is drawn: a 1980s
  boom box in front of the house (`tools/brand_children.py`).
- **S1 systems are to be supported, with less, but later** (owner, 2026-11-22). Why:
  Jukebox is to be useful to everyone, not only this house. The first builds are for S2.
  Until S1 is built, an announcement to an S1 speaker is refused with a message that says
  why, never dropped silently. An S1 speaker has no audioClip, so its announcement will be
  snapshot, play and restore. The owner has no S1 speaker (checked 2026-11-22: every
  speaker reports `swGen` 2 and `AUDIO_CLIP`), so that path can only be tested against a
  stand-in until someone with S1 tries it.
  - **The party lock against the Sonos app, first real use** (owner, 2026-11-24, b19).
    "Play this album now" from the Sonos app replaced the queue. The lock put the
    songs back, but the music stayed stopped at the first song, and the streamed songs
    among them came back with no title, artist or album (read from the speaker afterwards;
    they still played, and the saved playlist still had the details). Fixed in b19:
    the music is started again where it was, and a song is described to the speaker in
    the speaker's own XML names. **Disproved the same day:** the names were not the cause of the lost titles. A
    streamed song has no title straight after its playlist is queued (the speaker
    fetches the details from the service, slowly and not for all), and library songs
    put back one at a time lose their lengths. b20 has the speaker keep and load its
    own copy of the queue instead (HANDOVER); that has not met a real speaker either.
    Left of it: one song taken out reloads the whole queue, so the song playing starts
    again; a party ended by a restart leaves its copy among the Sonos playlists.
    The earlier guess, for the record: that the names were the cause of the
    lost titles. It is the likeliest reading (library songs, which the speaker looks
    up itself, were unharmed), but no streamed song has been put back by b19 on a real
    speaker. If titles are still lost, log what `upnp.songs` read and what `insert`
    sent before guessing again; the saved playlist's own `r:resMD` for a song is the
    known-good description.
    - The playlist changes were tried on a real speaker the same day, on a playlist
      made for the purpose and deleted after: a library song and album added, a
      Spotify song and album added, a song moved up and down, one taken out. Learned:
      each change must carry the playlist's change number as it stands, or it is
      refused (error 1028); a speaker won't describe one library song when asked, but
      fills in its title and artist itself; and a Spotify song is named to the
      speaker with no account, which the speaker picks. So the first reading, that
      Jukebox needed the account's number, was wrong. Not seen: any of it from the
      page itself, against a real speaker.
    - A playlist's listing gives no length for a song from the music library, so
      none is shown for those; streamed songs have theirs.
    - The same way of naming a Spotify song serves the clean-up of the old playlists
      (below): a replacement can be written into a new playlist with no account.
- **The player card: the owner's brief** (2026-11-23). A new media player card of Casa
  Mia's own, for Sonos only, driven through Jukebox. Steps 2 to 5 below are parts of it.
  - A mini player on a page that opens to a big player with the artwork, and lyrics or
    the like over it.
  - The queue edited live at a party: search, browse and add to the queue. A choice that
    would replace the whole queue warns in big letters first.
  - Borrow from the apps people know (Sonos, Spotify, Music Assistant, other well-liked
    jukeboxes). It must look good and be easy to use.
  - It stops other people's changes from the Sonos app sticking.
  - It works with Love it or Loathe it.
  - It offers sensors, so an automation can turn on a disco ball and lights.
  - The mock-up (`docs/design/jukebox-mockup.html`) was agreed as the look and the flow
    (owner, 2026-11-23).
  - **A page of Jukebox's own, plus one small card** (owner, 2026-11-23), as Sensor Watch
    has a page. The page is drawn by Jukebox from top to bottom, finds the Sonos rooms and
    what is playing by itself, and changes none of the owner's dashboards. Its heading has
    a back and a home button, which can be left off: a phone has Home Assistant's top bar,
    but a wall tablet has no top bar and no sidebar. The card is the mini player alone
    (artwork, title, rooms, pause, next, volume) for a dashboard that already exists, and
    opens the big player. Why not cards to lay out: on a dashboard the player took on the
    dashboard's look, and the owner didn't want it built in Lovelace.
  - Turned down the same day: the community Sonos card (too complex for the people who
    will use this), and a lock that leaves the queue to be filled and changed in other
    apps (the owner wants it done in Jukebox's card).
- **Measured for the player, 2026-11-23** (one S2 speaker, paused throughout, nothing
  played):
  - **Search:** Home Assistant's `media_player/search_media` works on a Sonos entity and
    returns songs from the Sonos music library. Browsing gives the Sonos favourites
    (playlists, radio, tracks) and the library. Spotify is linked to the Sonos system as a
    service, and the owner added Home Assistant's Spotify integration for the search
    (2026-11-23). Searching Spotify, and adding a song found that way to a Sonos queue,
    are not measured yet.
  - **The queue can be edited without playing:** adding through `play_media` with
    `enqueue: add`; moving and removing through the speaker's UPnP AVTransport
    (`ReorderTracksInQueue`, `RemoveTrackFromQueue`, `RemoveAllTracksFromQueue`, port
    1400), which Home Assistant has no action for. `sonos.get_queue` reads it back.
  - **A change to the queue is pushed within 0.1 s while the queue is what the speaker
    plays from.** The entity's `queue_size` changes, and the speaker's websocket
    (`playback` namespace) reports a new `queueVersion` for every change, one deep in the
    queue included. `queue_size` alone misses a move or a swap, so the lock watches
    `queueVersion` and then reads the queue.
  - **While a radio station is the source, queue changes are reported by neither.** The
    lock must read the queue again when the source returns to it.
  - Volume changes arrive from both within 0.1 s (`playerVolume`, `groupVolume`: the
    speaker has a group volume of its own).
  - `sonos.snapshot` and `sonos.restore` put the source back after the test.
- **In this order:**
  1. **Announcements** (built; this is the design they were built to): an `announce`
     service over `media_player.play_media` with
     `announce: true`. On S2 speakers Sonos's audioClip ducks the music and restores it by
     itself. Jukebox adds per-room volume, quiet hours, a queue so two announcements never
     overlap, snapshot and restore for speakers without audioClip, and a logged, visible
     failure when a speaker is offline.
     Measured on a real S2 speaker, 2026-11-23 (two clips a second apart, over a radio
     station):
     - **The queue is needed.** The second clip cut the first off (the speaker reported
       it `INTERRUPTED`); Sonos doesn't line clips up.
     - **Home Assistant can't say when a clip ends.** `play_media` answers within 0.1 s,
       before the clip plays. The speaker's own websocket (port 1443, `audioClip`
       namespace) pushes `ACTIVE`, `DONE` and `INTERRUPTED` for each clip.
     - **A clip doesn't touch the entity.** No state change reached Home Assistant and the
       volume was the same afterwards, so Love it or Loathe it never sees one.
     - **The queue waits on the speaker** (owner, 2026-11-23: a chime before the speech
       is wanted, so the queue is there from the start). Sending the second clip when
       the first reported `DONE` played both whole, on an old Play:1 as well.
     - **On subscribing, the speaker first reports its last clip**, already `DONE`, from
       whenever that was. Jukebox must wait for a clip it has not seen before; Home
       Assistant doesn't hand back the id of the one it sent.
     - **`extra.volume` sets the clip's loudness** (the owner heard a clip at 7 play
       quieter than one at 15, 2026-11-23), and a clip plays with the speaker at volume 0.
  2. **A small card for everyday use** (owner, 2026-11-23). The need isn't control of the
     media or a new page: Home Assistant's own page and dialogs do that. It is that joining
     rooms and changing station take a dialog for each speaker. The community Sonos card
     was looked at and turned down as too complex for the people who will use this. The
     card uses only Home Assistant's own actions (`join`, `unjoin`, `select_source`,
     `volume_set`):
     - Agreed: a room is added to what is already playing, and taken out again, with one
       tap. "Also in the garden", not "follow me".
     - Wanted if it is easy (owner, 2026-11-23): each room's own volume in a group, set
       from the one card. Each room is its own entity with its own volume, so it is.
     - Proposed, not yet agreed: a line for each thing playing with its rooms; Sonos
       favourites as pictures, played in the chosen rooms; one volume for the group.
  3. **The party lock** (proposed 2026-11-23, not yet agreed or designed). The owners'
     hard case: guests on the house network all have the Sonos app and change the playlist
     or the rooms, and the network's password is to stay as it is. Sonos has no permissions
     on the network, so Jukebox can only make a change not stick. A party names its rooms,
     a playlist and volume limits; while it runs, Jukebox's copy of the queue is the truth
     and anything it didn't do itself is put back, with a record of what it undid. This is
     a deliberate exception to "the speakers hold the truth", for the length of a party.
     To measure first: how quickly and how completely queue changes reach Home Assistant.
     A party's music comes from all of these (owner, 2026-11-23): playlists saved in
     Sonos, some of which are broken, playlists in Spotify, and songs added on the night.
     So the lock should guard the Sonos queue whatever filled it, and the owners change
     it from Jukebox's card (the brief above). A broken track that Sonos skips must not count as someone's change.  4. **Search and play:** one search across Spotify, the local library and Sonos
     favourites. Spotify plays through Sonos's own Spotify service (SoCo's share links),
     not Spotify Connect, which often can't see a sleeping Sonos.
  5. **Playlists:** editing Spotify playlists and saved tracks through the Web API, with
     Jukebox's own sign-in (`find.signed_in`), never HA's Spotify integration's client
     (hacs/default#14999).
  6. **Sonos versions in Sensor Watch:** each speaker's software version, flagging
     speakers on different versions and speakers that are offline. Updates themselves stay
     with Sonos's overnight auto-update; no supported local way to start one is known.
- **Later, housekeeping** (owner, 2026-11-23): the music library was to be cleaned (broken
  files fixed or downloaded again, the library tidied) and the job was put on hold. The
  broken Sonos playlists come from it. Not part of Jukebox's builds.
- **The local library** stays Sonos's own SMB-indexed library, so the Sonos app can
  browse it too. A library index of Jukebox's own only if Sonos's falls short (its track
  limit, slow rescans, weak artwork).
- **Open questions:**
  - Two Spotify accounts: share-link playback uses one linked account. Check whether both
    owners' accounts are linked to Sonos (Duo or Family).
  - Spotify's 2024 API changes removed recommendations and audio features for new apps, so
    no "smart" features built on them.
  - Love it or Loathe it switches stations on the same Sonos entities. Jukebox must not
    fight it, for example by restoring a snapshot over a station it has just switched to.

