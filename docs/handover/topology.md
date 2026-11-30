# Topology: notes for agents

Moved out of `HANDOVER.md` word for word on 2026-11-30, so that it is read only when working on this part; HANDOVER keeps a short entry pointing here. Keep it current as the work changes, and compress old history as HANDOVER's own rule says.


Inside `casa_mia`, wholly in Home Assistant (owner, 2026-11-18). Begun 2026.11.9-b23. The
brief, with the agreed contract and the order of building, is `docs/design/topology.md`.

- **The rules** are `casa_mia/topology/model.py`, with no Home Assistant in it: `check`
  (a save), `view` (the feed: `exits` and `broken` worked out once per change),
  `direction` (any spelling to one form, "sse"). **The glue** is `topology/__init__.py`:
  its Store, the `rev` check, the registry events that resend the feed.
- **Set up by `casa_mia`'s `async_setup`, not its entry**, so it answers while the app is
  down (the entry's first refresh fails then).
- **One invented house is the contract**, `tests/topology_cases.json`: the model
  (`tests/test_topology.py`) and the real storage and registries
  (`tests_ha/test_topology.py`) both pass it, and Dash-Bored's tests are to read it.
- **A save tells every page before it answers**, so a page's own feed has the new rev
  before its save's result.
- **The editor** is the admin page `app/web/src/topology/` (2026.11.9-b24), talking to
  Home Assistant through `homeConnection` as Love it or Loathe it's does; the Home page
  follows the same feed for its tile. A save sends the whole record, rebuilt from the
  feed (`savedOf`), so what is broken is dropped by the next save: it couldn't be saved.
  Room and floor names come from Home Assistant's registry lists, listed again on its
  registry events. Mermaid 12 is loaded only for the picture and has ELK built in (no
  `@mermaid-js/layout-elk`); it adds ~5 MB of chunks to the committed build, of which a
  flowchart fetches only its own.
- Next: Digs (step 3), then the guide, maturity and README (step 6).
