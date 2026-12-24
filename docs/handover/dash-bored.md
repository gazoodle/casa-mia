# Dash-Bored: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


Its own integration, `casa_mia_dash_bored`, since 2026.11.8-b1 (2026-11-13; name and
sidebar label agreed with the owner). Standalone like Sensor Watch: nothing imported from
`casa_mia`, no app option, no entities. In development. Guide: `docs/applets/dash-bored.md`.

- **Every family gets every capability** (owner, 2026-11-17). When a capability is built
  for one family, add its row to the table in `docs/design/dash-bored-survey.md` and a
  backlog entry for each family that lacks it, in the same piece of work. Before calling
  a family done, read its column. Why: the Gazette had the weather and who is at home,
  and Aurora and the Console were built without either although both are in `House`,
  which every family is given. Nobody noticed until Aurora was compared with other
  dashboards. `tests/test_dash_bored_parity.py` enforces what it can read from the
  sources (the fields of `House`, a device's optional fields, the feeds): what a family
  lacks is in its `OWED` with the reason. The table's `?` cells were filled in from the
  source on 2026-12-24.
- **A card for one room** (2026.11.9-b19; owner, 2026-11-18: any family should be usable
  on an ordinary page that is about one room). `room.ts` `roomCard(Family, tag)` makes a
  family's `-room` card: it tells the family's element `rooms: [room]` and that it is
  `_alone` (`family.ts`). Each family's `render` then draws the one room without the
  house's furniture, and follows no feed that is about the whole house. The Fridge,
  Aurora, Digs (`digs/world.ts` `cutout`) and Contraption have one; the Console's is
  older (`console/cards.ts`). Their editor is `editor.ts`, which the Console's part cards
  use too. A new family gets one by a branch on `_alone` and a row in `ROOMS` in
  `index.ts`.
  - **The Gazette has none, and is not to** (owner, 2026-11-18). Why: a newspaper is an
    overview and does not fit a page about one room, and its rooms have their own
    headings already. It may be given sections after Topology (BACKLOG).
  - Seen on the test VM's house at 480 and 360 px, by loading the local build into its
    page (nothing copied there). Not seen: Home Assistant's own card picker and editor
    (no picker draws on a headless page), the dark theme, a tablet.
- **The forecast is `Family`'s** (2026.11.9-b15): `_outlook()`, called from a family's
  `_surveyed`, follows Home Assistant's `weather/subscribe_forecast` and fills `_days`.
  The Gazette and the Console use it; the Fridge and Aurora are to.
- **The Console's weather** (2026.11.9-b15; the owner agreed the 1950s mock-up,
  `docs/design/dash-bored/console-weather.html`, and approved the rest on 2026-11-17).
  An era's kit gives `barometer` and `calendar`. Bakelite's are its own
  (`console/bakelite/weather.ts`: a barometer and a desk calendar). The other four eras
  share `console/weather.ts`, dressed by each stylesheet. Its `WEATHER` styles are listed
  after the era's own, so an era overrides them under `.panel`. The Outside air meter is
  not to change (owner, 2026-11-17).
- **Why it exists** (owner, 2026-11-13): dashboards that write themselves from the house,
  in styles people enjoy using; "it must not look cheap". The looks were tried first as
  working mock-ups on an invented house, in `docs/design/dash-bored/` (`index.html` is the
  gallery; `house.js` the house). The owner chose three families to build out: Gazette,
  Bakelite and Fridge, in that order, for the family first and the community after.
  Movement (a watch movement in three.js) is a showpiece, not built.
  Contraption is the sixth family, begun (see below). Its brief,
  with what is decided, measured, dropped and left to do, and which mock-up shows each
  thing, is `docs/design/dash-bored-contraption.md`. Read it before building any of it.
- **Contraption is the sixth family, begun** (2026.11.9-b18; the owner asked on 2026-11-18
  for the renderer, the tiles there are and one room, and has not seen the build).
  `contraption.ts` on `family.ts`, with `contraption/`:
  - A tile is written as SVG with named parts (`data-p`), in `light.ts`, `group.ts`,
    `carriers.ts` and `devices.ts` (the stand-in crate, where each kind's own tile is to
    go). `tile.ts` states the two rules a drawing must keep for the bitmaps: everything
    that moves is inside a named part, and a named element has no transform of its own.
  - `sprites.ts` measures a drawing on an unseen bench in the page and makes the atlas;
    `stage.ts` places it. A bitmap is never turned as it is drawn: `data-ring` says how a
    part is turned ahead of time (`kit.ts` `ringOf`). A bitmap whose words or colour change
    is made again in its slot (`rebake`), through one queue in `run.ts`, so that it never
    lands in an atlas that is being replaced. Such a drawing carries its device's id, which
    is what stops it sharing a bitmap with one that looks the same.
  - `run.ts` is the machine (cells, ducks, covers, the goose), with no Home Assistant in
    it. `layout.ts` is the rule and has the node test, with every tile's edge rule.
  - **A network of loops** (2026.11.9-b20; owner, 2026-11-18, who found the first build
    "too conveyor belt-ish" and then asked for loops "engineered to be clean"). The rule:
    every way in, way out and tunnel carries one duck a period. `flow.ts` is that, with
    no drawing in it, and its node test runs 200 periods. A tile's `io` may name several
    ways ("B>RLT") and a tile may have a hole (`pit`); `layout.ts` `links` throws on a
    layout that does not join up or balance. A change to the layout rule must keep that
    test and `links` passing: they are what "clean" means. `points.ts` has the
    redirector (spares queue up a ramp; on the shaft a board goes through it), the
    roundabout collector, a wing's end and the dumb waiter's foot and top; `climbs.ts`
    the escalator, slide, lift and cutlery; `underground.ts` the tunnels: tubes placed
    to keep apart (`placed`), timed so a duck keeps the sheet's pace (`Way.lead`), and
    the dumb waiter's return, which forks and wanders the empty places (`wander`; a
    tunnel may have several ways, taken in turn, `flow.ts` `beats`). Turns are taken by `tile.ts` `dealt`, in the flow and
    in the tiles alike. Seen on the harness in WebKit (13 and 19 devices) and put on the
    test VM; not seen on the owner's house or the iPad. A device may stand upright where the stream goes
    down or up two rows (2026.11.9-b22: `light.ts` `UPRIGHT`, `devices.ts`; the upright
    light drives have not been looked at). `shows.ts` (b22) has the poop the bot shovels to a compost
    bin and the gantry's tongs: they draw, and never touch the flow. What is left is in
    BACKLOG.
  - The page keeps one `Dev` for each device and changes it in place (`_told`), so a tile
    holds its own. The machine is built once for a survey, never for a state.
  - **My choices, to be told to the owner:** the room is the area with "kitchen" in its
    name, else the first, or a card's `rooms`; lights switched together are a Home
    Assistant light group, whose own entity then has no tile; a guarded device, a camera
    or an alarm opens Home Assistant's dialog, since where they go is not designed; a tile
    is drawn to fit the width but no smaller than 140 px, and the sheet is then scrolled
    sideways (the second family with a box that scrolls, sideways only).
  - Seen on a throw-away harness with an invented kitchen (Chromium and WebKit; 1366, 1024
    and 390 px; all three skins; a press on a light, a lock and a dead device; a device
    coming back; the connection lost): 60 frames a second in both. **Not seen:** the
    owner's kitchen, an iPad, inside Home Assistant, the test VM, the card picker. What
    is owed is in BACKLOG ("Contraption, the sixth family").
- **Digs is the fifth family** (2026.11.9-b16; name agreed with the owner 2026-11-18, who
  asked for it for his grandson and has not yet seen the build). The house in section,
  built of square blocks in the style of block-building games, after
  `docs/design/dash-bored/digs.html`. `digs.ts` on `family.ts`, with `digs/`:
  - `world.ts` lays the house out as a grid of blocks, and works out the light
    (`shades`). It has no page in it and its own test. The world is built once for a
    `Survey` (by its identity, in `_surveyed`), never for a state: a block must not move
    because a light was switched. A floor is a storey, in the survey's order (lowest
    first, unless the house's `floor_order` says otherwise: then the first named is the
    ground). A room is three blocks high and as wide as its devices need: lamps and
    windows share the ceiling, blocks and doors the floor. An area out of doors by its
    name (`OUTDOORS`, English) is in the garden.
  - `textures.ts` is the texture pack 4² (a block is sixteen texels square; the name is
    shown beside "Digs" in the chooser, `beside` in `shell.ts`, and is no part of the
    name) and the lettering, three texels by five, as pictures. Everything is our own
    and made in code: no name, texture, creature or font from any game, because
    Dash-Bored is published. A new block is a row in `PAINTS`.
  - **A big house, or one not sorted into floors** (owner, 2026-11-18: his has
    outbuildings, three floors and very many lights, and most of its areas are on no
    floor yet). All in `world.ts`:
    - Over `MANY` (8) lights a room has one chandelier (`LAMPS` + the room's id in
      `slots`), and over `MANY` switches, or with scenes of its own, a chest (`CHEST`).
      Either opens the room's list (`digs/chest.ts`): every device's block with its name,
      and the room's scenes. Up to `MANY` lamps are a block each, two deep.
    - Rooms on no floor are a building of their own, wrapped into up to three storeys
      (`wrapped`). One that is an outbuilding by its name (`OUTBUILDING`, English) is a
      building by itself. **Not built:** a setting that says which floors are which
      building (BACKLOG); it is no use until the areas have floors.
    - A storey is as wide as its own rooms, and at least as wide as any over it; the
      roof covers what has nothing above. Three storeys have one row of sky and no
      pitched roof, so the world is 16 rows and a block 48 px on a 768 px screen.
    - A board in the garden counts `house.gaps` (`floorless`, `loose`). A room's name is
      a button for its lights (`_lights`, now in `family.ts` and shared with the Fridge).
      The bar holds `house.scenes` only. The map (`.map`, 3 px a block, drawn from the
      two canvases in `updated`) is shown while the world is wider than the screen.
    - Measured on an invented house of 33 rooms, 29 of them on no floor: 112 blocks
      wide, 5.3 screens of a 1024 px tablet at 48 px. Before these changes a like house
      had 32 px blocks and one storey.
  - **The first press chooses, the next switches** (owner, 2026-11-18: the blocks can't
    all be lettered, and finding out what one is must not change the house). `_sel` is
    the chosen device, or `ROOM` and a room's id for its name; it lapses `CHOSEN` (8 s)
    after the last press (`_point`), so that a block chosen long ago does not switch at
    one press beside one that takes two. The chosen block has a tag: a white edge and
    its name, over the dark. A guarded block's crack comes after the choosing, so
    unlocking is three presses. One press still does it where nothing is in doubt or
    nothing changes: a scene, the level's stack, a chandelier or chest, a camera, an
    alarm, and a block in a room's list (`named` in `_press`). Choosing a thermostat
    brings its stack up without switching it.
  - **The imp's prank** (2026.11.9-b18; owner, 2026-11-18: "a bit more crazy", for his
    grandson). `digs/prank.ts`: `plan` (no page in it, tested) picks a free place on a
    room's floor or the grass among the columns on the screen, where the imp runs to,
    and the blocks broken, never a device's, a sign's or a post's. `Prank` runs it as
    dates coming due through the element's `_after`: the first after 20 s, then 3 to 6
    minutes apart. **It is a show only**, as Aurora's decorations are: no press, no
    device hidden, nothing called. None in the card picker, while a room's list is open,
    or where less movement is asked for. The imp, the crate and the bot are our own
    drawings (the crate is a red bundle of sticks with a paper band lettered TNT, drawn
    from nothing; the owner asked on 2026-11-18 about a game's own TNT block with a
    credit, and its maker's terms do not allow its textures in other software). **Not
    built:** a way to turn it off. Seen on the harness in WebKit; `el._prank._begin()`
    in the console starts one at once.
    **The board "Follow the imp"** (2026.11.11-b10; owner, 2026-11-20): `world.chase`,
    two blocks after the forecast's signs, with free grass beside it. `Prank.chase` gives
    `GOES` (5) pranks `SOON` (3 s) apart, anywhere in the house; the last goes down at
    `chase.x + 2`, and `blown` hides the board from the bang until the bot has gone, which
    ends the chase. One wait for the next prank at a time (`_next`, a turn number), so the
    press can bring it forward. `spot` stays on the last crate between goes, so the view
    doesn't swing back to someone in between. `boards(world)` is every board's blocks, for
    the prank and the shading. Tested with a clock of the test's own (`digs.test.ts`).
  - **The household walks all over, and the view follows them** (2026.11.10-b1; owner,
    2026-11-20). `digs/walk.ts`: `route` is a breadth-first search over the blocks (floor
    rows, ladders, and since then a doorway in each end wall of the ground storey);
    `corners` cuts a way into straight legs, each one CSS transition (`--ms`), so Lit
    draws once a leg, not once a frame. `Walks` keeps each walker; `sync` in `willUpdate`
    (only when the house or world is new) walks a newcomer in from x = -1 and one who has
    gone off it. Each stays 10–40 s where they get to (since b4; at 20–90 s nobody walked 60% of the time, measured on the VM). Most trips end in `_lived`'s rooms; out of doors only by day and dry.
    `digs/follow.ts` `Tour`: after `IDLE` (1 min since 2026.11.10-b3) with no
    `pointerdown`, `wheel` or `keydown` (capture listeners on the element), a
    `requestAnimationFrame` loop eases `.scroll` toward the walker (or `Prank.spot`) and
    stops itself when there is nothing to catch up with; `updated` kicks it again. It goes
    over to whoever sets off while the one followed stands (`setOff`), and `pick` never
    swaps a still walker for another still one: in b1 it did, and the view sat on someone
    standing while others walked. The tip says "Following …" while touring. A prank
    starting (`Prank` host `began`) turns the tour on at once, touched or not (`Tour.imp`,
    owner 2026-11-20). `_household` walks every person in the survey who is `about`
    (walk.ts): at home, or not to be placed at all (`unknown`, `unavailable`); away or in
    a zone, out (owner, 2026-11-20, 2026.11.11-b3; it replaced b2's whole household when
    nobody was home, because an empty house should look empty). On the page
    only. The view pans sideways only: the page fits the world's height. Options for all
    of it are in BACKLOG.
  - **Ages from Casa Mia's People** (2026.11.11-b6; owner, 2026-11-20). The integration's
    `household.py` asks `casa_mia.people` at start, when the action registers, on
    `casa_mia_people_changed` (People's `on_change`, fired by `__main__` after every
    `_commit`) and at 00:00:05, and feeds `casa_mia_dash_bored/household`: per person
    entity only a band (`baby` under 2, `toddler` under 5, `child` under 13) and
    `birthday`, never the date or age. Digs' `_shape` picks a `BUILDS` entry
    (`textures.ts`: grown 32 texels tall, child 24, toddler 20, drawn at the same texel
    size, never scaled); a toddler walks at 1.5× (`pace`); a birthday adds the `hat`.
    A baby (b7) sits or crawls (`sitting`, `crawling` in the same seven-frame strip),
    at pace 2.5, on `graph(world, true)`: floors only, no rung, no cell `out`, so it keeps
    to its floor indoors; it is placed and removed, never walked in or out.
  - A figure is a strip of seven frames (`textures.ts` `person`: standing front-on, four
    of a side-on stride, two of a climb from behind) drawn in `.who::before`, which flips
    for `.left` so that the name does not; `.walking` and `.climbing` step through it.
  - **A light is drawn by its name** (`world.ts` `lamp`, English, since b5): a standing
    lamp (`standing`, a shape of its own laid out from the right like a door, two blocks
    tall on the floor), a spotlight, a strip, or a pendant; out of doors always a lantern
    on a post. Only the standing lamp changes the layout. A lit one has `.lamp`, its kind
    and `--lit` (its level) for its pool of light.
  - **A camera is a picture on the wall** (owner, 2026-11-18: "artistic licence", since
    one camera's block was like another's). Its slot is `PICTURE` (3) blocks wide and two
    tall (`Slot.w`), on a post out of doors. `digs/shots.ts` draws its `picture` into a
    canvas of 44 by 22 texels when the address changes, cut to fill, over its name. No
    still is the camera block in the frame; a still that fails is the cracked grey block
    and a line in the console (the address without its token). Not in a room's list,
    where it is the plain camera block. A room of many cameras is three blocks wide for
    each: nothing gathers them.
  - Each device is a real button over one canvas of the blocks, with a second canvas of
    the dark over them (a pixel to a block). A block's size is a multiple of 8 px (half
    texels) from 16 to 64, fitted to the screen's height as the page, and 32 px as a card.
  - **Agreed with the owner on 2026-11-18:** a house wider than the screen is walked
    along sideways (`.scroll`, the one family with a box that scrolls: sideways only);
    a heart is lost for each unlocked door, each Sensor Watch alert and each device not
    answering; a thermostat is a stove and a switch a lever (one whose `device_class`
    is `outlet` is a machine: `Device` does not say which switches are appliances); the
    forecast is signs in the garden; and a signpost in the garden fires `CHOOSE`.
  - My choices, told to the owner: a camera or an alarm opens Home Assistant's dialog;
    every guarded kind cracks, not only a lock; a device not answering is a cracked grey
    block that takes no press; the level's stack is at the screen's right edge and is
    there only for a device whose level can be set; a fault is said in plain type so
    that it wraps.
  - Seen on a throw-away harness with an invented house (Chromium and WebKit; 1344,
    1024 and 390 px; day, night, rain and snow; as a card; the small house and the big
    one), where each kind of press made the right call. **Not seen:** inside Home Assistant, the test VM, the owner's
    house, a tablet, the card picker, a real finger's sideways scroll, a house of three
    storeys or of thirty rooms. What is owed is in BACKLOG ("Digs, the fifth family").
- **Published by itself** (2026.11.9-b1; owner, 2026-11-15): in `components.PUBLISHED`,
  mirror `gazoodle/casa-mia-dash-bored`, made by `tools/mirror.py` at a release
  (`docs/design/marketplace-mirrors.md`). The dry run passes; nothing is published yet.
  So the "no downgrade" rule covers it, and its guide is the mirror's README: keep the
  guide's links and pictures ones the mirror can carry.
- **The Gazette's agent's column is written by a model** (2026.11.9-b14;
  `docs/design/dash-bored-column.md`). The integration's `column.py` follows ZenOS's Kata
  cabinet (found by the label `zen_kata_cabinet`) and, on each newer `zen_summary`, makes
  one `ai_task.generate_data` call with the model in `input_text.zenos_ai_task_entity`.
  `katas.py` picks the Katas and writes the brief. The column is kept in a Store and fed
  as `casa_mia_dash_bored/column`; `column.ts` turns it into the desk. It is read-only
  towards ZenOS (owner, 2026-11-15). On the test VM's local model one call took 61 s
  (2026-11-17), inside the 120 s limit. The test VM runs ZenOS, with its summarisers on a
  local model on the owner's network.
- **The Fridge is the third family** (2026.11.8-b37; the owner asked for it on 2026-11-15
  and it was built while he slept, so he has not seen it). `fridge.ts` on `family.ts`;
  `fridge/magnets.ts` draws the button magnets (a picture for each kind) and the novelty
  ones, `fridge/skins.ts` is the three households as data (young family, yuppies,
  grandparents; a fourth is another entry there and a block in `fridge/styles.ts`).
  Everything is turned by `tilt(id)`, the same each time. A guarded device takes two
  presses to unlock, open or sound, as in the Gazette, not the Console's rule. It does
  not hold to the Console's rule that controls never move for their lettering.
  Bakelite is the 1950s of a family of control panels, the **Console**, a decade each
  to the 1990s: Bakelite, Nixie, Silverface, Bargraph, Beige (names agreed with the
  owner, 2026-11-14). `console/host.ts` is the family's element and its era switch
  (`ERAS`); an era is an element on `console/panel.ts`, shown in the host with the
  switch in its `era` slot. Silverface (1970s) is built to the design agreed that day (`console/silverface.ts`
  with `console/silverface/`); it takes `tv`, `wheels` and `swing` from Bakelite's kit,
  where the markup is the same and only the stylesheet differs. Why: they are the same panel in different skins, as
  the Gazette's papers are. Bargraph (1980s, 2026.11.9-b2: `console/bargraph.ts` with
  `console/bargraph/`) is built to the mock-up the owner chose from on 2026-11-15
  (`docs/design/dash-bored/bargraph.html`). Its levels are faders: a kit's control with
  the class `slide` is slid, not cranked, by `_dial` in `console/panel.ts`, which moves
  the level by how far the finger went along the element's height. Its needle is a layer
  of its own over a still face, and it has no CSS filter: the pattern for the other eras
  if the iPad's sluggishness (reported 2026-11-15, not yet measured) is the meters. Seen
  on a throw-away harness with an invented house, in WebKit and Chromium, and on the
  test VM; it has no screenshot in the guide. Nixie (1960s, 2026.11.9-b3:
  `console/nixie.ts` with `console/nixie/`) is built the same way, from
  `docs/design/dash-bored/nixie.html`. What the rectangular eras share is in the Console's
  own files: `console/needle.ts` (the layered needle meter: Nixie's two top meters and
  Bargraph's), `console/scope.ts` (the oscilloscope recorder, made with an era's `label`
  and `push`: Nixie's and Silverface's), `BEATS` in `console/kit.ts`, and `panel` and
  `plate` in `console/figures.ts` (a display's fixed cells, and a knob's plate taken apart).
  Beige (1990s, 2026.11.9-b4: `console/beige.ts` with `console/beige/`) completes the five,
  from `docs/design/dash-bored/beige.html`. `console/figures.ts` also has what Bargraph's
  fluorescent displays and Beige's LCDs share: the figures of seven bars (`figs`, with
  the stylesheet fragment `FIGURES`, whose sizes are whole pixels: the owner saw bars of
  different sizes when they were fractions of the type size), the meter that is a display
  and the alarm's code as figures with keys (`keyed`). Beige's chart is `scope.ts`'s
  oscilloscope dressed by its stylesheet, through the class names on the scope's parts. Bakelite is completed first and keeps its name.
  - **The meter panel** (2026.11.9-b23, asked 2026-11-18; plan in
    `docs/design/console-meter-panel.md`): `dash-bored-console-meters`, a fifth view,
    `meters`. It is for ordinary dashboards and is not on the Console's page. A chassis
    for each device in `devices`: `console/meters.ts` (no Lit, tested in node) says what
    is on it from each sensor's device class and the phase in its name, with the limits
    of each scale; `console/metered.ts` draws it, and holds `register`, which every era's
    kit now has (its figures; Bakelite's is `counter`). It reads no house: `_shown` in
    `family.ts` says when to draw again. Each meter's sensor is followed with Sensor
    Watch's own `follow` (`_consult` in `panel.ts`; the feeds are in the family's `_feeds`,
    so leaving the page stops them): its bands give the scale, its level a `jewel` under
    the meter, and a watch that Sensor Watch can no longer give is kept and said to be
    lapsed (`_lapsed`). A chassis's works are laid out at their natural width and
    zoomed to fit (b24: `fit` in `meters.ts` chooses the form and the zoom, `sized` in
    `metered.ts` applies them, and `_fit` in `panel.ts` watches each chassis's width). That
    is a stopgap the owner chose on 2026-11-18 to get the card working on a phone; BACKLOG
    has sizing every control properly. Steps 1 and 2 of the plan are built. Steps 3 and 4 (zones on the
    scales, a picture for the guide) are in BACKLOG. Seen in all five eras in a scratch harness
    with a fake Home Assistant, not yet in a real one. The owner agreed the name
    (2026-11-18).
  - **Part cards** (2026.11.9-b5, names agreed with the owner 2026-11-16):
    `dash-bored-console-instrument`, `-room` and `-lamps` (`console/cards.ts`). Each is
    the host without its switch, telling the era's element a `view` (`Config` in
    `panel.ts`). The element gets its options as a `.config` property in the host's
    template, before it is on the page, so that each view follows only the feeds it shows.
    One entity is surveyed alone by `entity` in `house.ts` (it is shown even if it is
    hidden or in no room). A room uses the existing `rooms` option, and the lamps read no
    house at all (`_reads` in `family.ts`). Their layout and `backing: false` are in
    `console/views.ts`, which each era takes before its own styles. Checked on the test VM
    in all five eras, in Chromium and WebKit, on the light and dark themes. The editors'
    entity and room pickers could not be seen there: no picker drew on that headless page,
    even a plain one, so they are unchecked in HA's own card editor.
  - **In HA's card picker a family draws a specimen** (2026.11.9-b8; owner, 2026-11-16:
    the previews were "too big to be useful"). Each whole-house card was 3,200 to 7,500 px
    tall there. `picked` in `family.ts` sees that the element is in `hui-card-picker` (HA
    tells a card nothing), `survey` then cuts the house to one room and four devices
    (`specimen` in `house.ts`, by the internal `sample` option), no feed is followed, and
    the element is a 400 px window. The Console host tells its era's element `sample`.
    The part cards are left whole: they are small. Bakelite's own card is no longer
    registered for the picker; its element stays for dashboards that have it. Measured in
    the test VM's picker (Chromium): 400 px each. Not checked in WebKit.
  - **A panel's controls never move for their lettering** (owner, 2026-11-15: "it's
    drilled into the panel"; true of the Console's eras, perhaps not of other families).
    Each hangs from the top of its row with a fixed height and room for a two-line
    plate; a display has fixed cells (`panel` in `silverface/kit.ts`). Check a change
    by measuring, not by eye: record every control's box, change a label, compare.
  - **Test the Console in WebKit as well as Chromium.** Why: on 2026-11-15 a camera's
    screen (an aspect ratio with a picture as tall as its box, in a column flexbox) grew
    without end in WebKit only, and a cover folded to nothing still took taps there, so
    on the owner's iPad a guarded switch could not be thrown. Playwright's WebKit is in
    `~/Library/Caches/ms-playwright/webkit-2359` (pass its `pw_run.sh` as the executable).
  - **A family's page is scrolled by the document, never by a box of its own**
    (2026.11.9-b6; `PAGE` in `family.ts`). Why: on the owner's iPad a family one screen
    tall with `overflow-y: auto` stopped for over a second at a time while scrolling.
    Don't give the Console's rooms `content-visibility: auto`: it was tried the same day,
    and each room swapping its stand-in height for its real one moved the page under
    the owner's finger (Safari on iOS does not hold the page steady).
    A full-page screenshot's time is not a paint time: most of it is compressing the
    picture, which depends on what is drawn. Headless WebKit never showed the stutter;
    it was found on the iPad with a test page of switches (the Console, 100 invented
    rooms), which is the way to look for the next one.
- **Rooms stand in rows chosen by `pack.ts`** (2026.11.9-b9; owner, 2026-11-16: the
  Console had "too much open space" on his house). `rows` takes how tall each room is at
  each width and the number of columns, and gives each a width and a row for the least
  height, order kept. Each family tells it its own sizes: the Console's exact ones in
  `console/balance.ts` (`laid`), the Fridge's estimates in `fridge/rows.ts`. The columns
  come from the element's width (`_resized` in `family.ts`, a ResizeObserver), and the
  rows are kept until the rooms or the columns change. The grid itself is CSS, once for
  all five eras in `console/views.ts` (it was copied in each era's stylesheet), and in
  `fridge/styles.ts`, where the rows are left ragged on purpose.
  - **Small rooms stack, floors run on, and nothing is stretched** (owner, 2026-11-16:
    floors may share a row, with a separator; and the test VM "must look great", since
    his video is shot there). A row is columns (`bays` in `pack.ts`), and a column holds
    up to three small rooms (`STACK`), never across a floor (`apart`). A floor's plate is
    in a lane over the row it begins in, and each bay is placed by its own grid row and
    column, so a floor begins wherever the one before ends, with `.bar` to its left (brass
    in Bakelite; a plain line in the other four eras, to be decided with him). On the
    Console a chassis keeps its own height, and `racks` in `balance.ts` fits a blanking
    plate (`.blank`, the era's chassis with a vent) under a bay with 96 px or more to
    spare. Why: stretched to its row, a room of two switches was a tenth full. The plate
    is where the back pocket's sensors are to go.
  - Measured on the owner's house at 1024 px before the change: Console 25,655 px tall
    and about 30% controls, Fridge 31,274 px. Sorting rooms by height within a floor was
    simulated and saved 2% to 4% more, so the order is kept (his call was that rooms
    could move within a floor; he asked for guidance, and that was it).
  - The survey (`house.ts`) keeps one camera for each device, and gives each scene to its
    room (by area, or by its name beginning with the room's), its floor (by name) or the
    house. `scenes(house)` is all of them, for a family that lists them (the Gazette).
    A new family that reads `house.scenes` alone shows only the house's and the floors'.
  - A room's scenes on the Console are `console/selector.ts`, the same in every era and
    not in the kits. Its pointer is the scene last set (a scene's state is that time).
  - What's left is in BACKLOG. Checked on a throw-away harness with an invented house of
    22 rooms, in all five eras, at 390 and 1024 px, in Chromium and WebKit: no control
    outside its chassis. Bakelite also seen on the test VM (the bundle copied to its
    share; 2,918 px before the stacks and plates, 2,605 after). Not seen on the owner's
    house or a tablet, and the Fridge not on the VM.
- **Aurora is the fourth family** (2026.11.9-b9; the owner asked for it on 2026-11-16).
  `aurora.ts` on `family.ts`, after `docs/design/dash-bored/aurora.html`. In `aurora/`:
  `bento.ts` packs tiles into screens, `pages.ts` says what the screens are, `words.ts`
  is what it says (the hero's sentence, the power's line) and `styles.ts` the look.
  - **It is screens, each full** (owner, 2026-11-16: the first build had "loads of space
    around"; he expected none free, as in the mock-up). `bento` puts each tile where it
    first fits at the size it wants, then grows the tiles into the cells left. Tall
    tiles can box a free cell in (about one screen in fifty): that screen is laid out
    again with every tile one row tall, which can't. A sweep of 12,600 cases left no
    cell free. Sizes come from the survey alone (how many devices a room has), never
    from how the house stands: a tile must not move because a light was switched.
    `_lay` works the screens out again only when the survey or the element's size change.
  - **The grid is chosen for the tiles, not for the window** (owner, 2026-11-16, of a
    Mac's window: "soo bad"). A window that could hold 8×6 cells gave seven tiles 48
    cells to share, and they grew into empty slabs. `fitted` in `pages.ts` now picks,
    per screen, the grid with the fewest cells to spare and cells near 1.3:1; small
    sets next to each other share a screen while they fit one (`FULL`); and a tile's
    contents are enlarged with its cell by CSS `zoom` (`zoom`, at most 1.6). Test any
    change at 2560×1300 as well as at a tablet's and a phone's size.
  - **Skins are varieties of colour** (owner, 2026-11-16, after HA Dial's themes), built
    2026.11.9-b12 as data in `aurora/skins.ts`: a skin is the sky's three hues, how far
    each turns as lights come on, the warm light's hue, a strength and the rooms' glow
    hues, given to the stylesheet as custom properties (`paint`). A skin must change no
    size or place. Chosen from the bar, kept in the browser, or named by a card's
    `style`. **Not built:** the choice being open to automation (BACKLOG).
  - **Season and holiday skins** (owner, 2026-11-16: "be creative"), built
    2026.11.9-b12: nine in `SEASONAL` (`skins.ts`), each with decorations of the same
    name in `DECORS` (`aurora/seasons.ts`); the drawings are in `aurora/art.ts`, by
    hand, and `aurora/season-styles.ts` moves them. **A decoration never moves a tile
    or takes a press:** it drifts over the page, runs along the foot either side of the
    bar, stands in the greeting's top right corner (at the foot it stood on the
    sentence), or is along the top. `almanac` picks the skin for a date. Seen on
    the test VM in Chromium and WebKit at 1340 px, light theme. **Fireworks and Halloween
    are always dark** (`Skin.dark`; owner, 2026-11-17), because on a light page they came
    out pastel. **Not seen:** Home Assistant's dark theme, a phone, a tablet's frame rate
    with 26 flakes falling.
  - **What drifts is a simulation** (owner, 2026-11-17: leaves "flutter side to side",
    look irregular, "settle on the ground", a robot collects them and a blower the
    snow; then piles on tile tops, knocked off by a hover), built 2026.11.9-b13.
    `aurora/drift.ts` is the model, with no page in it and its own test: each thing is
    a van der Pol oscillator (it keeps swinging) and the wind is one Lorenz system (it
    never repeats). A new thing that drifts is a row in `MOVES`. `aurora/drifting.ts`
    places the drawings each frame. Owner's rulings, all 2026-11-17:
    - **Artistic licence over physics:** each thing takes its own share of the wind,
      some against it, and has its own speed, because everything going one way at once
      "looks odd".
    - **Ledges:** things land on the tops of the showing screen's tiles, the bar and
      the ground. The bar hides the foot of the page, which is why it is one. Ledges
      are measured when Aurora draws itself and by a ResizeObserver, not each frame. A
      tile within 56 px of the page's top is no ledge: the machine could not stand there.
    - **Heaps, not a blizzard:** a thing lies about for some seconds and then joins its
      ledge's heap, one path however much is in it (`outline`), so at most `PILE`
      things lie about.
    - **Shaking:** a hover, a press, or a ledge that is gone (a swipe) drops what was
      on it.
    - **The machine flies** to each ledge with something on it, every 5 to 8 minutes.
    - **Not built:** things lying on a room's sheet or on buttons. The sheet is a modal
      dialog in the browser's top layer, so it would need a layer of its own inside it.
    Fireworks still burst by CSS alone. Seen on the test VM at 60 frames a second in
    Chromium and WebKit on a Mac. **Not seen:** a tablet's frame rate, a phone, a real
    swipe, a machine's whole visit at its own time.
  - **The device controls are a layer of their own**, `aurora/controls.ts`
    (`Controls extends Family`), which `Aurora` extends: split out verbatim on
    2026-11-17 when `aurora.ts` reached 569 lines.
  - **A set of rooms is not a floor** (owner, 2026-11-16: "arbitrary splits" was to stop
    floor or area being built in; the other way is not yet specified). `splits` in
    `pages.ts` is the one place that knows a set is a floor today. A set takes no more
    screens than the fewest it can (`fewest`).
  - **The way round** (owner, 2026-11-16): a tab at the left and the right edge that
    names its neighbour, and a bar that floats at the foot with a drop shadow, which
    also has the search and a button for the choice of family. That button fires
    `CHOOSE` (`shell.ts`), since a full screen leaves the shell's corner no free place
    to press. The screens stand side by side in a box the browser snaps sideways
    (`.pages`); no script moves them. `updated` puts the pager back in place only when
    the layout changed, or it would fight a swipe.
  - **A tile that has the room holds the room's controls** (`holds` in `pages.ts`, by
    the tile's size in px, down to 170 px tall each): my addition, after the first
    packed screens had big tiles that were mostly empty glass. Its columns must stay the
    sheet's (`.controls`), which is what `holds` counts by.
  - **Where it leaves the mock-up, for a tablet's sake** (my choices, told to the owner):
    the sky is gradients moved by transform, with no blur filter; a tile has no
    `backdrop-filter` (only the sky is behind it); and the tile grows into the sheet by
    an animation of the dialog's transform, since a view transition can't be styled from
    a shadow root.
  - A guarded device's dot opens the sheet, where its key takes two presses; a camera or
    an alarm opens Home Assistant's dialog, with the sheet shut first (a modal dialog is
    over anything Home Assistant opens). The ring is the first thermostat in the house's
    order of rooms: the owner has not said which it should be.
  - The power's line is asked from history once per sensor and then grows by what is
    pushed, a point at most every 30 s (`thinned`, `GAP`).
  - Shared with the Fridge: `_after` and `_instead` are now in `family.ts`; `STANDS` and
    `AGAIN` are exported from `fridge.ts`, and `picture` from `fridge/magnets.ts` (the
    white line pictures, coloured by Aurora's stylesheet).
  - **What the browsers taught:** a `<dialog>` given a class with `position: relative`
    is placed from the top of the document, not of the screen (`.sheet` is fixed by
    name). Headless WebKit paints no `backdrop-filter`, so anything that needs the blur
    to be read can't be judged there: the sheet, the bar and the edge tabs are nearly
    opaque by themselves. A dot's class must not be a device's kind: `climate` is also
    the thermostat tile's class (a light's dot is `lamp`).
  - Seen on a throw-away harness with an invented house (Chromium and WebKit; tablet,
    desktop and phone sizes; 8 and 48 rooms; light and dark), and on the test VM's page
    in Home Assistant (2026-11-16, both browsers, wide and phone, light theme,
    hand-copied `cards.js`). **Not seen:** a finger's swipe on any real device, the
    dark theme in Home Assistant, the card and the card picker since the screens, an
    iPad or a wall tablet. On the VM there were no alerts (Sensor Watch was not loaded
    there that day), no scenes and no power sensor: those three were seen on the harness
    only.
- **Casa Mia's own data on every family** (owner, 2026-11-16: every view is to take what
  Casa Mia and its other integrations have, where they are installed). Dash-Bored still
  stands alone: each source is found through Home Assistant by name, lands in `House`
  (`house.ts`), and the families draw from that. Three steps, agreed in this order:
  - **Cameras, built for the Console and the Gazette** (2026.11.9-b11). The app's
    cameras ride `/health` (`cameras.py` `for_pages`, as `modules.cameras.list`; each
    PTZ preset is the call that goes to it, built once with the dashboard's by
    `preset_data`). `casa_mia/cameras/subscribe` feeds them to any user (`_follow` in
    the integration's `__init__.py`, shared with the settings feed). `family.ts`
    follows it only where `casa_mia` is among `hass.config.components`; a Casa Mia too
    old to have the feed is said once in the console and is no fault on the page
    (`newer` in `_follow`). **A camera Casa Mia lists replaces the one found** (owner,
    2026-11-16): its title, and a `Device`'s `zoom`, `presets` and `controls`. The
    entity kept is still the photographed stream where there is one, since sightings
    are told by that entity (`rank` in `survey`), then Casa Mia's. A control that is a
    kind a room shows is a `Device` (guarded as any); another is only pressed
    (`pressing` in `stories.ts`: the page is no dashboard, so Lovelace's toggle action
    is not there to use). On the Console (`_lenses` in `panel.ts`) a zoom is a knob, a
    button or script a knife switch, a device a dolly, and the presets a selector with
    a head line (`presets` in `balance.ts`'s `Load`); the controls stand in the order
    `tall` counts them, so change the two together. Seen on a throw-away harness with
    an invented house (Chromium and WebKit, 1024 and 390 px, Bakelite and Bargraph: no
    control outside its chassis, and each press made the right call). **Not seen:** a
    real PTZ camera, the feed from a real app, the test VM, Nixie, Silverface or
    Beige, a tablet.
  - **Aurora, built 2026.11.9-b12:** a camera's picture behind its room's tile, a tile
    of every camera on the home screen, and on the room's sheet the picture with its
    presets, zoom and controls (`aurora/cameras.ts`). A still is not live: it says what
    the camera last saw, or when the still was fetched (`shot`). The sightings feed is
    followed by `_watch` and `_sighted` in `family.ts`; the Console and the Fridge
    still have their own copies of both, to be moved onto it in a refactor commit.
    Seen on the test VM (Chromium and WebKit, 2560, 1340 and 390 px). **Not seen:** a
    sighting (the VM's cameras report none), presets, zoom or controls (the VM has no
    Casa Mia app), a real camera.
  - **A device's choices** (2026.11.9-b12): `Device.choices` holds every setting that
    is a choice from a list, from one table in `choices.ts` (a new one is a row).
    Only Aurora's sheet shows them (`aurora/settings.ts`).
  - **Not built:** the Fridge (it shows the title only), the Console's
    one-entity card, and steps 2 (Guest Login) and 3 (Sensor Watch's bands). BACKLOG
    has them.
- **The page and the families** (2026.11.8-b23). The sidebar's page (`panel_custom`, not in
  a frame, for every user) is `dash-bored-page` (`shell.ts`). It shows one family's
  element and holds the choice between them: two presses within `TWICE` in its top right
  corner, on nothing in `PRESSED`, open a dialog; the choice is in the browser's storage
  (`dash-bored-family`). Since 2026.11.9-b20 a browser with nothing stored is shown the
  dialog first, and every family has a thing of its own on the page (never on a card)
  that fires `CHOOSE`: the Gazette's ear, the Console's maker's plate (`host.ts`), the
  Fridge's takeaway menu, Aurora's bar button, Digs' signboard, Contraption's lever. A new
  family needs one, and says it in its entry's `back`, which the dialog's last line lists.
  The dialog is three families across in landscape and two in portrait.
  A new family is an entry in `FAMILIES` there, an element defined
  in `index.ts`, and a class on `family.ts`, which holds what they all need: the house
  (`survey`/`read`, with `_surveyed` and `_moved` to override), the settings feed,
  `_follow` for a feed, `_call`, `_ask`, `_fault` and `_lost`. Each family's element is
  also a dashboard card.
- **Bakelite is the second family, begun** (owner, 2026-11-14: Bakelite now, the
  newspapers' work to the backlog). `console/panel.ts` is the panel, the same in every era; an era is a kit to the shape
  in `console/kit.ts` and a stylesheet (`console/bakelite.ts` with `console/bakelite/`),
  after `docs/design/dash-bored/bakelite.html`.
  It has lights, switches, covers, the guarded kinds (a guard is shut only at rest; two
  presses leave rest and one returns, `_guarded`; owner, 2026-11-15) and alarms (`_alarm`: thumbwheels for a code in digits,
  which is held only in `_code` and never logged); what's left is in BACKLOG. Knobs
  are cranked round their middle (`bearing`). Sensor Watch's alerts are pilot lamps
  along the top (`_alerts`, straight from the feed, so in seconds). A meter is lit only
  while the connection is up. Since b30 every kind is on it: `_dial` works in a device's
  own span (per cent or degrees), a camera is a `tv` that shows its last sighting for
  half an hour (`_seen`), and Chart opens a room's day (`console/plot.ts`, drawn by the era's `recorder`). Needles
  swing by a CSS easing and waver smoothly by a CSS animation (owner, 2026-11-14: smooth, not in steps, and each
  meter's period from a prime so that none are in step: `BEATS` in kit.ts).
  A chassis is one to three widths across (`console/balance.ts`, `widths`): its sizes
  are a model of `styles.ts`, so change the two together.
  Seen on the test VM at desktop and phone widths, and by the owner on an iPad
  (2026-11-14), not yet on a wall tablet.
- **Gazette is the first family.** Its element is
  `dash-bored-gazette` (`integration/cards/src/dash-bored/`, its own `www/cards.js`).
  Three layers, kept apart on purpose:
  - `house.ts`: `survey` reads the registries (areas, shown entities) once per registry
    change; `read` reads only those entities' states.
  - `stories.ts`: what is worth saying, ranked. No wording.
  - `voices.ts`: each paper as **data** (text with `{placeholders}`, pools of headlines).
    The owner wants the jokes and sentences configurable later (2026-11-13): keep voices
    as data so that stays possible. Nothing configures them yet.
  - `styles.ts` is the look; a new paper is a voice and a block of CSS.
- **A big house** (2026.11.8-b2, found on the owner's own). Over 30 devices (`BIG` in `gazette.ts`) the report is by
  exception, a room's many lit lights are one pressable count (`MANY`), and the
  switchboard goes across the foot in columns. Floors are the crossheads. Test any
  change to the page at that size as well as on four rooms.
- **What the house is missing** (owner's idea, 2026-11-13; b3 and b4): `survey` also
  returns `gaps` (no area, suspected plumbing, shared names, no floor, no thermometer),
  shown as Corrections and clarifications. Suspected plumbing is a guess from English
  names (`PLUMBING` in `house.ts`), grouped by integration, because an entity's category
  is set at its source (ESPHome and KNX YAML). The label **Dash-Bored hide**
  (`HIDE_LABEL` in `const.py`, id `HIDE` in `house.ts`; a tests_ha test ties the two) is
  for the rest. The page changes nothing in the registries: the owner was told so.
- **A light in no area still counts** (2026.11.9-b8; found when ZenOS's summary said 8
  lights were on and the Gazette 7). `survey` keeps such lights as `strays`: on no room's
  card, but in `lights(house)`, which the Gazette's lights story (and its turn-off button)
  and the Fridge's notepad count with. A card of chosen floors or rooms leaves them out.
  Other kinds in no area (a lock, a cover) are still in no story.
- **Guarded devices** (my ruling for a live house, told to the owner): a lock, or a cover
  whose class is garage, gate or door, is never operated by a press on a sentence or a
  chip; that opens Home Assistant's dialog. The story's own remedy button may lock.
- **Sensor Watch's alerts come through `alerts.py`, not straight to the page.** Home
  Assistant lets only admins subscribe to a custom bus event, and a wall tablet's login
  is not one. `alerts.py` listens for `casa_mia_sensor_watch`, keeps the latest per
  sensor for this run (Sensor Watch says them all again at each start), and feeds any
  signed-in page (`casa_mia_dash_bored/alerts`). It drops an alert on
  `casa_mia_sensor_watch_withdrawn` (not a recovery, so no story). The two integrations
  name each other's events and nothing else.
- **Seen on the test VM** (2026-11-13, Home Assistant 2026.11.1): set up through its
  flow, the page in the sidebar at tablet and phone widths, and Sensor Watch's real alerts
  from the invented house as breaking news, ranked. **Not seen:** rooms and devices from
  real areas (the VM's lights and locks have no areas), a press reaching a real device,
  Safari, a wall tablet. Its folder is still on the VM, copied by hand.
- **Photographs** (owner's idea, 2026-11-13; 2026.11.8-b6, option 2 of three: a still
  at the moment of detection, any brand). `image.py` gives each device with a camera and
  a detection worth a photograph one image entity, "Last sighting", joined to the
  camera's device the way a helper's entity is (`device_entry`; device info with another
  integration's identifiers makes a second device in current Home Assistant). `kind_of`
  tells the sort from English words in the detection's translation key or name. The
  page finds the entities by platform (`OURS` in `house.ts`); `SEEN` in `stories.ts`
  ranks them. The still goes through `image.still`, which tests replace: the test Home
  Assistant can't import the camera integration (no turbojpeg). **Not seen:** any of it
  on a real camera. **With the app** (owner's idea, 2026-11-13; 2026.11.8-b7): the
  compositor's cache is asked first, through Home Assistant only, since Dash-Bored
  stands alone: `Cache.recent` → the read `/compositor/picture` (`compositor/api.py`
  `picture`) → the service `casa_mia.camera_picture` → `image.cached`, which falls
  back to `from_camera`. The cache is new only for cameras a watched commander shows,
  and UniFi Protect's own snapshot is 640 x 360 (the cache's `keep` says so), which is
  the gain. **UniFi Protect's thumbnail** (2026.11.8-b8): a Protect detection's state
  carries `event_id`; `protect_thumbnail` fetches that event's thumbnail through
  Protect's own config entry (`runtime_data.api`, as its view does: another
  integration's insides, so any failure leaves the first photograph). It follows in a
  background task, never awaited; the entity's state is then the photograph's time and
  `seen` the sighting's. Not known: how soon Protect has a thumbnail, its size, and
  whether it beats the compositor's frame. The log gives both sizes. **The half hour's log** (2026.11.8-b9, from the box's log: sightings come many to the
  minute, and "animal" a moment after "person" took the person's photograph away):
  every sighting is its own item with its own photograph in `sightings.py` (`Log`, 30
  minutes, 40 at most), fed to the pages by the `sightings` websocket command and served
  at `/api/casa_mia_dash_bored/photo/<id>` (no sign-in: the id is random). The page no
  longer reads sightings from the image entities, only which cameras there are
  (`sighted` in `house.ts`); `stories` tells one per camera, and the column Thirty
  minutes ago lists the rest. Protect names its event on the camera's **event entity**,
  not on the detection sensor, so event entities are triggers too, their kind told by
  `event_type` at each firing (`BY_EVENT`). The box's core log is read at
  `/api/hassio/core/logs`. Still unknown: how often the owner's cameras report a person
  (is ten minutes right?) and how fast a still comes back. Not done: cameras added after set-up.
- **The masthead's font** (2026.11.8-b8, the owner's iPhone; changed in b13): Manufacturing
  Consent, a textura (the English blackletter of a Victorian nameplate; UnifrakturCook
  before it was a Fraktur, the German kind, which the owner questioned 2026-11-14), is
  bundled in `www/fonts` with its licence and given to the document by `masthead()` in
  `gazette.ts` (a shadow root can't declare a font). Never name a generic family such
  as `fantasy` in a stack: each platform maps it to something different.
- **Brand** (2026.11.8-b5): a bored face on a tile, drawn by `tools/brand_children.py`.
- **Levels** (2026.11.8-b10): `read` marks a device `dims` (a light with a colour mode
  beyond on/off, a cover with SET_POSITION; never a guarded one). `clause` in `voices.ts`
  gives a device's wording in three pieces so the level is its own press; a voice's
  `percent` says a level and is every clause's `{level}`. One scale is open at a time
  (`_scale` in `gazette.ts`), a native range input inside the room's paragraph (so it
  stays in its column) or in the device's clipping. `_ask` sends one call when the
  level has been still for `SETTLE`: an arrow key reports a change at every step. Over
  the scale is a readers' poll (owner's idea, 2026-11-13, to sit beside the scale, not
  replace it): a voice's `polls` by kind, each vote `VOTE` per cent from `want`. The
  figure is the device's own, and `want` shows beside it until the device's state
  changes. A story can carry a gentler remedy too (`Story.vote`, an entry's `vote`,
  2026.11.8-b21): the lights' stories dim the lit lights that are brighter than `DIMMED`.
- **The clipping** (2026.11.8-b11): one device's story in a native `<dialog>`, in
  place of Home Assistant's dialog (`clipping.ts` draws it; `_open` in `gazette.ts` is
  the one that is open). It opens from the tab beside every chip, from a late-news line
  about a device, and from a press on a guarded or unanswering device. `record.ts`
  asks `history/history_during_period` once on opening (no admin needed;
  `significant_changes_only: false`, or a cover's changes of position are left out;
  Home Assistant does not record a light's brightness at all, found on the VM); the page's own
  `hass` updates add to the record after that. `standing` in `house.ts` reads a state
  for both `read` and the record. `flip` in `stories.ts` is the one call that puts a
  device the other way. Unlocking, or opening a guarded cover, takes two presses
  (`_flip`, armed for `ARMED`); my ruling again, and no looser than Home Assistant's
  dialog, which does it in one. A voice's `acts` and `clipping` are its words.
  Cameras, photographs and the gaps' entities still open Home Assistant's dialog.
  Its edges are torn and it carries scraps of the neighbouring stories (owner, 2026-11-14,
  so it feels less like a computer's dialog): `ragged` gives a clip-path worked out from
  the device's id, so it never changes between draws, and `scraps` are the paper's own
  other stories. The shadow is a `drop-shadow` on the dialog, since a clip-path cuts a
  box's own shadow off.
- **Thermostats, media players and cameras** (2026.11.8-b14) are kinds like the first
  four. Each kind's ways are tables: `ON`, `LEVEL`, `DIMS` and `span` in `house.ts`
  (a thermostat's level is its target in degrees, a player's its volume), `FLIP` and
  `SET` in `stories.ts`. A device carries its `span` (ends, step, and what a vote moves
  it by), so the scale and poll need know nothing of kinds. A new kind is a row in each
  table, its words in each voice (`kind.on`, `.off`, `.plain` if it has a level, a poll,
  two `acts`) and, in `gazette.ts`, whether a press opens its clipping (`OPENS`: my
  ruling for heating and music, as for locks) and whether it is news (`UNREMARKABLE`,
  `reportable`). A thermostat is still the source of its room's temperature and target.
  **The rest** (2026.11.8-b15, built while the owner slept, so these rulings are mine
  and are his to overturn): fan and humidifier toggle like a light; water heater is a
  thermostat by another name (`DEGREES`); valve and siren are guarded
  (`GUARDED_KINDS`: two presses to open or sound, and a valve's position is told, not
  set); vacuum and lawn mower open their clipping; an alarm panel has no `acts`, so no
  button, because the page is every user's and has no keypad. `phase` is a state
  between on and off that a voice words (`PHASES`: a robot docked, returning, paused or
  in error; an alarm arming, pending or triggered). A triggered alarm is the story
  `triggered`, rank 110. Not kinds: `input_boolean`, `remote`, `button`, `script`.
- **The Personal column** (owner's idea, 2026-11-14; 2026.11.8-b14): `personal` in
  `stories.ts` joins each person's latest move (`House.people`, read from the person
  entities, which are in `watched`) with the songs rated, for twelve hours. The songs
  come by a third feed: Love it or Loathe it fires `casa_mia_love_or_loathe_rated`
  (`rating.py` `told`), Dash-Bored's `personal.py` keeps the latest 20 for this run and
  feeds them (`casa_mia_dash_bored/personal`). `feed.py` `follow` is the subscription
  all four feeds make (`alerts.py` and `sightings.py` moved to it in 2026.11.8-b17). A voice's `personal` words it. Known: after a restart every person's
  `last_changed` is the restart's time, so each "arrives" then. The owner was told the
  column shows guests who is at home.
- **The house's settings** (2026.11.8-b19; owner, 2026-11-14: they must serve every
  family of dashboard, not the Gazette alone). The config entry's options
  (`config_flow.py` `DashBoredOptions`: `floor_order`, `room_order`) are fed whole to
  every page by `settings.py` (`casa_mia_dash_bored/settings`), at subscribing and at
  each save, with no reload. `survey` in `house.ts` does the ordering, so a later
  family gets it for nothing; a card's `floors` and `rooms` show only those and come
  before the house's. A setting of one family (a masthead's name) is not to go in
  `settings.py`'s house settings without a section of its own. Leaving out is still
  the hide label only: a second way to hide was not added. Seen on the VM: an order
  saved through the options flow's API reordering an open page at once, and cleared
  again. Not seen: the dialog itself in a browser (its fields and their wording), a
  card with `floors` or `rooms`.
- **The weather column** (owner, 2026-11-14: "All papers cover that too"; in
  2026.11.8-b19). `House.outside` now has the sky and whether its entity gives a daily
  forecast; the page follows Home Assistant's own `weather/subscribe_forecast`
  (`_outlook` in `gazette.ts`, pushed, any user's) and `days` in `house.ts` keeps the
  first four. A voice's `skies` words Home Assistant's fifteen conditions and
  `forecast` the rest. Seen on the VM with the demo's weather, in all three papers.
  Not seen: an entity with no daily forecast, the forecast failing.
- **The third paper, Rolling news** (asked 2026-11-13; 2026.11.8-b18): the voice
  `rolling` ("The Thermostat") in `voices.ts` and the block `[data-style="rolling"]` in
  `styles.ts`. It needed one thing the page did not have, a ticker of the headlines:
  a voice's `ticker` is its label, and empty in a paper without one. Its clipping is a
  card (the torn outline is switched off in CSS, the scraps hidden). Its colour is blue (`--site`; owner, 2026-11-14: red was "too similar to the red-top"),
  and red (`--flash`) is kept there for what is wrong. The wording did
  prove to be all data: no code names a paper. The owner saw the Gazette on a wall
  tablet on 2026-11-14 ("It looks fantastic"), before this paper. Split in 2026.11.8-b20 (a
  refactor, code moved as it was): each voice is `voices/<name>.ts` to the shape in
  `voices/voice.ts`, with `voices.ts` keeping the functions and `VOICES`; and the page
  is three layers, `gazette/page.ts` (state, `hass`, the feeds) under `gazette/acts.ts`
  (what a press does) under `gazette.ts` (`render`). Members shared between layers
  are `protected`. A new feed goes in page.ts, a new press in acts.ts.
- **A photograph's clipping, and the Amusements column** (owner's ideas, 2026-11-14;
  2026.11.8-b16). A press on a photograph (a story's, the archive's, a camera
  clipping's still) opens it as a clipping (`photograph` in `clipping.ts`, `_shot` in
  the page); "See the camera as it is now" goes on to Home Assistant's dialog.
  `zoom.ts` does the pinch, drag, wheel and double tap itself, because Home
  Assistant's page turns the browser's zoom off; `zoomed` is the tested arithmetic.
  The column: `playing.py` keeps the last 30 titles the media players began and feeds
  them (`casa_mia_dash_bored/playing`); `billing` in `stories.ts` makes the lines and
  `verdicts` is each person's latest word on a song, which the Personal column now
  uses too (`personal.py` feeds `clear`). **Lesson:** `async_track_state_change_filtered`
  by domain does not report an entity's first state, so what was playing at start-up
  was missed, and a test that set the state twice hid it; the feed listens to
  `EVENT_STATE_CHANGED` with an `event_filter`. My rulings: the enlarged photograph
  is in colour in both papers (it is for looking closely), and nothing is rated from
  the page.
- **Seen on the test VM, 2026-11-14** (it now has Home Assistant's demo devices in rooms
  on four floors, and a dimmable Pendant and a Blind as template helpers): floors as
  crossheads, votes and the scale moving a light and a blind, a clipping's record from
  real history growing by push, Escape closing it, and the demo garage door staying
  closed after one press and opening on the second (a sprinkler valve the same), a vote
  moving a fan's speed and a water heater's target, a vacuum started and sent home, the
  alarm's clipping with no button, the big-house report with every kind (42 devices), a vote moving a thermostat's target
  and a player's volume, a player pausing, a camera's picture, and two songs rated through
  Love it or Loathe it's action reaching the Personal column. **Not seen:** a humidifier or a siren (the demo's are in no registry), an alarm
  sounding, a person
  truly coming or going (the VM's people have no trackers; their states were set by hand), a real dimmer, blind
  or lock, touch on a tablet, Safari, a history failure (the path is written, not run).
  **b16, seen:** the column filled from what was playing at start-up, four speakers on
  one line, a rating and its taking away changing the line and the Personal column at
  once, a camera's still opened large, zoomed by the wheel, dragged, reset by a double
  click, and its link opening Home Assistant's dialog, at desktop and phone widths.
  **b16, not seen:** a pinch by real fingers (only the arithmetic is tested, and the
  wheel in a browser), a sighting's photograph opened (the VM had no sighting; it is
  the same code as a camera's still), a television's programme.
- **Not done:** publishing by itself, other languages. BACKLOG has the list.
- **Tests:** `src/dash-bored/stories.test.ts` (house, ranking, every voice tells every
  story), `tests_ha/test_dash_bored.py` (set-up, the panel, the alerts feed).

## Contraption's trials and the owner's asks (from BACKLOG)

Moved out of `BACKLOG.md` word for word on 2026-11-30, when the backlog was cut down to what is still open. Reference, not a list of work: `BACKLOG.md` says what is open.

- **The showpieces** (owner, 2026-11-13: "we're not leaving it behind"): Contraption, and
  Movement, which ran at 60 fps on the owner's iPad.
  - **Contraption's second mock-up** (2026-11-16; the owner wants it "absolutely crazy",
    mocked up before it is built): `docs/design/dash-bored/contraption.html` with
    `contraption/`. It has a mechanism for each of the fifteen kinds, and its header
    comments say how a cell is driven (`contraption/machine.js`). What it settles for the
    build: the lever shows what was asked and the mechanism shows the state; a linkage
    is theatre between the two and nothing ever waits for it or for the bot; the line
    shaft turns only while data is fresh. Not yet seen on a tablet: the wobble filter is
    the likely cost (`?plain` draws without it, to compare).
  - **Contraption by water, a trial of one room** (2026-11-17): `waterworks.html` with
    `waterworks/`. The owner found the second mock-up "not quite right": a grid of
    same-sized gadgets with tricks that were too short. What the owner decided, and the
    trial shows for the Kitchen:
    - A room is one machine, with set pieces of different sizes and long chains.
    - It is driven by water: a petal valve lets water into a device's machine, and water
      runs for as long as the device is on. Steam stays in the engine house only.
    - It is primarily for a laugh. A quick route is allowed, but fun and quirkiness are
      not to be traded for usability, "otherwise the overall joke gets lost".
    - Always something moving, movement when the house changes, and something silly now
      and then.
    - Skins from one drawing: parts are named by material, never by how they are drawn.
      Patent engraving, blueprint and tin toy so far.
    - The wobble filter must never be live. WebKit runs it again on every frame in which
      anything moves (4.5 frames a second, measured), so the still parts are baked
      through it into bitmaps once (`waterworks/bake.js`). Measure in WebKit, not only
      Chromium: Chromium hid this.
    - Still to do: laying a room out by rule from tiles of several sizes that each
      declare a way in, a way out and a behaviour. The Kitchen is placed by hand. The
      navigation page became the whole house, below.
  - **Contraption, the whole house on one sheet** (2026-11-17): `whole-house.html` with
    `whole-house/`. The owner's idea: draw the house and grounds on one page fitted to
    the screen, where a tap on an area zooms in as you watch and more detail opens up.
    It replaces a separate navigation page. What the trial settles:
    - One river, laid out by rule (`whole-house/plan.js`). Rooms go in rows in the
      house's order, each 60 lower than the one before, so one trough falls 1 in 20
      through a whole row at the height every room's machines expect. A chute under the
      row brings the water back to the next row, the last one empties into the pond,
      and the lift raises it to the tank. Rooms out of doors come last.
    - Two distances, one drawing. The view is the SVG's viewBox. Far off, a room is a
      glyph for each device, switched by a class when the device changes, with CSS doing
      the moving. Close up, a room drawn in full fades in over its glyphs, and it is the
      only room worked frame by frame.
    - A tap sends the duck round the water to the room and the view follows it; a second
      tap gets there at once. The show comes first, as the owner asked.
    - A room with a device out of order flies a flag that can be read from far off, with
      what and since when. Stale data dries the whole river.
    - The patent skin bakes like map tiles: the whole house once, and the room in view
      on arrival, dropped on leaving. The house's bitmap is stretched during the zoom.
    - Measured in headless WebKit on the Mac, 2026-11-17: 61 frames a second far off, 56
      to 62 during the zoom and 58 to 61 in the Kitchen, in all three skins. Not yet
      seen on the iPad or in Safari itself.
    - Still to do: the other five rooms in full, which is the tiles work above; a
      place for scenes and guarded devices; a phone held sideways leaves the sheet about
      300 px wide under the header; a house too big for one far view may need a third
      distance.
  - **Contraption, by duck** (2026-11-18): the design the owner settled on, and it
    supersedes the two trials above. It is in `duck-run.html` with `duck-run/` (the
    Kitchen, a Long Gallery of eight lights laid out by rule, and a Big House of 300
    tiles) and `sprite-trial.html` (drawn by placing bitmaps: 5,000 tiles at 26 frames a
    second on the owner's iPad). What is decided, what was measured, what was dropped
    and what is left are in `docs/design/dash-bored-contraption.md`, which is the brief
    for building it.
    - **Contraption, the sixth family, what's left** (first build 2026.11.9-b18: the
      renderer, the tiles there were, a stand-in tile, and one room read from Home
      Assistant). From the brief's "What is left to do": left-to-right tiles for the
      other kinds of device, more plain bends and a better drawing for the
      redirector and the collector, setting a level, a crew of bots, one stream
      through the house, and a place for scenes and guarded devices.
    - **Asked by the owner on 2026-11-18 after seeing 2026.11.9-b19 on the test VM.** Built
      in 2026.11.9-b20: the network of loops, merge in turn, the roundabout, the dumb
      waiter in the centre, the layers underground and the toaster's hose. Machinery on
      the y-axis was built in 2026.11.9-b22 (the two upright light drives are to be
      looked at). Lanes with
      anything on them, holes that feed another's, the poop, the compost bin and the
      tongs were built in b22 too. **Left of them:** a hole feeds another only within
      its own band; and most of the shows have not been watched (the brief lists
      which). All of it
      as he asked for it:
      - *A network of loops, engineered to be clean.* The main stream is a loop again,
        closed by a dumb waiter up the side ("I like the normal return line on the
        dumb-waiter"), and the two end holes go. Holes stay beside redirectors and
        collectors, joined underground by "dim dashed" tunnels "with dashed ducks too",
        made of horizontal, vertical and 45 degree runs. A tunnel is real track: one duck
        a period, on the beat. A collector's hole may feed any redirector's, so the
        tunnels cross. The test to write: ducks in equal ducks out at every hole.
      - *Merge in turn.* The spares "are always colliding at the entry and stuttering at
        the exits". They are to walk a drawn path from the hole to the tile's entry and
        pass the arrow one after another. The collector is to be "a little roundabout
        affair" that carries up to three ducks round: one steps off at the exit, the
        rest drop into the hole. The redirector's arrow stays as it is.
      - *Lanes with anything on them:* "no need to limit the branches to single items".
        Lanes still have to meet at the collector, so a shorter one is made up with
        carriers.
      - *Machinery on the y-axis:* device tiles that go top to bottom or bottom to top,
        drawn anew, since gravity points down (a falling duck turns a paddle wheel; a
        climbing one works a ladder treadmill). This overturns "device tiles go left to
        right only" in the brief. A crate first, then two light drives with a train of
        their own. Lights switched together stay horizontal.
      - *Lazy tongs on a gantry along the top,* which "whips along and plucks occasional
        ducks from their collector" and takes them to an entry hole. With real tunnel
        ducks it must deliver to that tunnel's far hole when the gap arrives, or a
        redirector is a spare short.
      - *A poop for the bot to clean* ("the bot needs a shovel and a nose peg"): left by
        a duck where it stands, hopped over by the ducks behind, one at a time and only
        in view. Open: into a bucket, or down the nearest hole.
      - *The bot may chuck it down a tunnel* (owner, later the same day), "but would then
        have to collect it at the other end", and "ultimately it needs to dispose of it
        somewhere, a compostor or something". Proposed: a compost bin at the foot of the
        bot's pole, which needs no layout work.
      - *Several layers underground* (owner: "so you don't have to have complex network
        layout algorithms and clash detection"). Tunnels cross freely, each on a layer.
      - *The toaster:* "the duck ought to come out sweating and then get a quick cooldown
        from a hose spurt nearby". One tile's drawing, no change to the engine.
      - *Machines for the other kinds of device* (owner, 2026-11-18, asked whether more
        is planned "for other domains, e.g. say we have a sauna heater and thermostat
        control", and wanted it on this list; nothing is scheduled). Everything but a
        light is a crate today. A kind keeps the lights' rules: the duck is the engine,
        on is the clutch being in, a level is how long the duck works. Proposed for a
        heater with a thermostat, as one tile: heating, the duck works a bellows on a
        stove; at temperature, it ladles water on the stones and walks out sweating;
        off, a cold stove; a thermometer on the wall with the mercury at the room's
        temperature and a marker at the target. Open: how any level is set (one design
        for every kind), what a press on a heater does (proposed: Home Assistant's own
        dialog, not a switch), and telling a sauna from a room thermostat (proposed: by
        its name, as a light's fitting is).
      - *Follow a duck or the bot* (owner, 2026-11-18): "selecting a duck or the bot and
        then if we're zoomed, the selected sprite stays kind of centred, not exactly,
        but enough so that the picture pans around the view following the path of the
        selected thing". Not built. It is no more than that (owner, the same day:
        "Don't confuse this with anything else, it's literally piggy-backed off
        whatever safari does for scrolling a view larger than the viewport"): when the
        sheet is drawn bigger than the screen it already scrolls, and following is
        moving that scroll so the chosen sprite stays near the middle. No view or zoom
        of Contraption's own.
      - *Asked after seeing b20's first tunnels, and built in b20* (the brief has how):
        "Could tunnels be a tube rather than just a single dotted line? And we ought to
        try to keep them away from each other. And we could also have a pointless tunnel
        system to fill blank spaces, driven from the top exit of the dumb waiter?"; "The
        duck doesn't travel at the same speed as the dumb waiter, either it must or the
        waiter goes in favour of stairs or escalator"; "The water shower should just run
        its water downwards, not track the duck, and it can be a tipping bucket"; and
        "no problem with the underground tunnels having Y-junctions, T-junctions or
        anything else". **Left of these:** the ways of the long way round fork and do
        not join again before the foot; joining needs lengths exact to the tile. To
        look at on the owner's screen: the hop at a shaft arrow, and the tubes' cost on
        the iPad.
      - *Ready for Topology* (`docs/design/topology.md`): a room's layout is a block the
        machine places, the loop's closure is one replaceable piece, and no setting of
        Contraption's own says which rooms adjoin. East and west would be the sheet's
        sides, up and down the lift and the slide, north and south the tunnels.
      - *The dumb waiter in the centre* (owner, later still: "no reason why the dumb
        waiter has to be at the left edge, it could be in the centre and feed both left
        and right with a director"). Proposed in answer: a central shaft with a
        redirector at each band sending one duck left, one right and one on up; each
        wing runs outwards and ends at a hole whose tunnel feeds that redirector. This
        replaces the left-edge return in the plan, and needs no even number of bands.
    - Owed to the capability table (`tests/test_dash_bored_parity.py` `OWED`): everything
      but a room's devices. People, the weather and forecast, scenes, power, appliances,
      what the house is missing, Sensor Watch's alerts, the cameras' pictures and
      sightings, Casa Mia's camera controls, a device's choices, what is playing, the
      ratings and the agent's column.
    - Not seen yet: the owner's kitchen, the iPad, inside Home Assistant, the test VM,
      the card picker, the bot pulling a sheet off, the engraving's grain (left out for
      a tablet's sake).
