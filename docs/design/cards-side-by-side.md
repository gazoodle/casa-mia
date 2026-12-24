# Every card side by side: the survey

Surveyed on 2026-12-24 on the test VM (Home Assistant 2026.11.1, Casa Mia 2026.12.1-b15 to
b21), for the backlog item "Every card side by side". This is the survey half only. Nothing
in the cards was changed: the fix list at the end is a proposal for the owner to agree,
change or strike.

## What was looked at

Each card that registers itself with Home Assistant's card picker was put on a view of its
own on the VM, made from the configuration its picker entry starts with (its stub). Each
was pictured at 1280 px and at 390 px, and its edit dialog was opened at both widths through
Home Assistant's own dialog.

24 cards were found: 10 named `casa-mia-…` and 14 named `dash-bored-…`.

**Not surveyed:** Jukebox's cards, as Jukebox isn't set up on the VM; the behaviour of each
card when pressed (tap actions were read from the source, not tried); the loading state,
which passes too quickly to picture; the cards on a wall tablet.

## Where the cards differ

### Names

- The type prefix is `casa-mia-` for ten cards and `dash-bored-` for fourteen, though the
  picker names all of them "Casa Mia …".
- Every picker name starts "Casa Mia", and Home Assistant adds "card configuration", so at
  390 px every edit dialog's title is cut off before the part that tells the cards apart
  ("Casa Mia Dash-Bored Console i…", "Casa Mia Dash-Bored Console r…").
- The option that names the card's heading is `title` on Sensor Watch, QR code, Clock and
  Heating Flow, `name` on Love it or Loathe it, the gauge and the Talk tile, and the QR
  code has a `caption` as well.
- Colour is spelt `color` on Sensor Watch (`icon_color`), the Over layer
  (`backdrop_color`) and the Talk tile (`color`, `colors`), and `colour` on the Commander
  (`motion_colour`).
- Switches that show or hide something are named four ways: `show_name`, `hide_state`
  and `hide_snoozed`, `no_background`, and bare adjectives (`compact`, `picture_only`).
- Tap options are Home Assistant's `tap_action`, `hold_action`, `double_tap_action` and
  `icon_tap_action` on most cards, and `tap_main` (a list of four choices) on the
  Commander.
- A Dash-Bored card's look is chosen by "Style" on the Fridge, Aurora and Contraption room
  cards and by "Era" on the Console's cards. The Digs room card has neither.

### The picker entry and the stub

- The Talk tile's stub is `{"entity": ""}`, which its own `setConfig` refuses ("Choose the
  doorbell's call sensor"). Every other stub makes a card that draws.
- No card offers itself when an entity is chosen in the picker (`getEntitySuggestion`).
- Stubs that need an entity take the first of its kind (Love it or Loathe it, the
  Commander, Buttons, the Console instrument); the gauge and Sensor Watch start empty and
  say what to choose.

### Size on the grid

- `rows` is `"auto"` on seven cards, a number on two (Love it or Loathe it 1, Clock 2),
  and left out on all fourteen Dash-Bored cards. The Talk tile gives no grid options at
  all.
- `min_columns` is given by eleven cards and left out by the rest.
- In a 246 px column the cards run from 36 px tall (Buttons) to 1,228 px (the Aurora room
  card). The six whole-house Dash-Bored cards are 512 px to 3,198 px tall at 960 px wide,
  and the Console is 8,337 px tall at 390 px.
- No card was wider than the page at either width.

### The edit dialog

- Six whole-house Dash-Bored cards (Gazette, Console, Fridge, Aurora, Digs, Contraption)
  have no editor, so Home Assistant shows "Visual editor not supported" over a YAML box,
  although each has options (`style`, `era` and more) that their room cards offer as a
  form.
- A field's caption is drawn twice on some forms (a line above the field and the field's
  own floating label: "Media player", "Entity", "Call sensor") and once on others. The
  room cards' area picker has no caption at all.
- Help text sits under almost every field of ours. The Clock's form, which is Home
  Assistant's clock card's, has none, so "No background" has a line of help on Buttons and
  none on the Clock.
- Long forms are folded into sections on the Commander (six, no icons) and Heating Flow
  (seven, each with an icon). The Over layer (about fourteen fields) and the Talk tile
  (about ten) are one long list.
- A YAML-only option shows nowhere in most editors. The Console meter panel is the one
  card that puts one (`limits`) in the form, as a YAML box.
- Opening the view with the Commander on it logs "Invalid hex color" in the browser's
  console. Traced on 2026-12-24: it is thrown by Home Assistant's own state-history
  timeline code when a state's colour comes out empty, not by the editor's two colour
  fields, and was seen only in headless Chromium. Nothing of ours to fix.

### Empty and failed states

Four cards say the same kind of thing four ways:

- QR code: a red paragraph in the card ("Casa Mia isn't answering (Unknown command.): is
  Guest login switched on in the app, and the Casa Mia Guest Login integration set up?").
- Love it or Loathe it: one grey line under the player's name, cut off with an ellipsis,
  so the reason can't be read ("person.… is not one of the people who may ra…").
- The gauge: a centred grey sentence ("Choose an entity that Sensor Watch watches.").
- The Console meter panel: a plate in the Console's own lettering ("Choose a meter's
  device in the card's options").

The Talk tile with an entity that doesn't exist draws as if it were working ("Talk,
Problem"); only its editor says "Unknown entity selected".

### Things that are drawn wrongly

These are faults more than differences, found on the way:

- The Aurora room card's heading breaks in the middle of a word in a narrow column
  ("Kitche" / "n" at 246 px and 183 px).
- The Console instrument's name plate does the same at 88 px ("Main bed bedsi" / "de
  light").
- A long Sensor Watch message isn't shortened anywhere. An integration's whole error text
  filled about eleven lines of a Sensor Watch row at 390 px, a Console lamp's plate and a
  Fridge note.
- The Dash-Bored room cards draw no card background of their own (no `ha-card`), so
  beside ours they have no border or corner radius. This looks deliberate for the
  families, but it is a difference.

## Proposed fix list

For the owner to agree. Each keeps an old option name working where one is renamed.

1. **One spelling: `colour` in ours.** Rename `icon_color`, `backdrop_color`, `color` and
   `colors` to `…colour…`, reading the old keys. Home Assistant's own option names inside
   an action or a selector stay as they are.
2. **One heading option: `title`.** `name` stays only where it replaces an entity's name
   (the gauge, Love it or Loathe it, the Talk tile's button), and the help text says so.
3. **Switches read as what is shown.** New ones are `show_…`, on by default where the
   thing is shown today. The existing `hide_…`, `no_background`, `compact` and
   `picture_only` are left alone unless the owner wants them renamed, as each rename is a
   line in every user's YAML.
4. **The Talk tile's stub** starts with the first Casa Mia Intercom call sensor, and with
   none it draws the same "choose" sentence as the gauge.
5. **One empty or failed state**, from one shared helper: a short sentence in the card's
   text colour for "choose something", and the same with the error tone for a failure,
   wrapping and never cut off. The Console's own plate may stay, as a family's look.
6. **Grid options on every card:** `rows: "auto"` unless the card has a fixed height, and
   a `min_columns` wherever a card is unreadable below a width. The Talk tile gets grid
   options.
7. **An editor for the six whole-house Dash-Bored cards**, built from the room cards'
   form (Style or Era, and whatever else each takes).
8. **Shorter names in the picker**, so a dialog's title can be read on a phone: "Console
   instrument (Dash-Bored)" in place of "Casa Mia Dash-Bored Console instrument". This
   needs the owner's wording.
9. **One caption per field**, and one for the room cards' area picker.
10. **Sections in the Over layer's and the Talk tile's editors**, as the Commander and
    Heating Flow have, with icons on all four or on none.
11. **Words don't break mid-word** on the Aurora room card and the Console instrument;
    a long name is shortened with an ellipsis, or the plate is given two lines.
12. **A long Sensor Watch message is shortened** to a few lines on every card that shows
    it, with the whole of it in the row's dialog.
13. **`getEntitySuggestion`** on the cards made for one entity (the gauge, Love it or
    Loathe it, the Console instrument, the Talk tile), so the picker offers them when that
    kind of entity is chosen. The backlog's design session on the Console's pieces asks
    for the same.

Left for their own backlog items, as the item says it takes them in: One dialog for the
cards, the Commander's card picker preview, renaming the Commander card's Security look,
and the design session on the Console's pieces. The `casa-mia-` and `dash-bored-` type
prefixes are best left alone: a type is in every dashboard that uses the card.

## To finish the survey

- Set Jukebox up on the VM and add its cards.
- Try each card's tap, hold and double-tap by hand, and on a wall tablet.
- Picture the loading state with the connection held back.
