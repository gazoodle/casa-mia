/** The page's three dialogs: a group of songs, a station, and an entry's settings. Each
 * hands back what to save; the page sends it, and keeps the dialog open if it is refused. */

import { useState } from "react";
import { Select } from "../controls";
import { Dialog, Field, Segmented, Switch } from "../ui";
import guest from "../guest.module.css";
import ui from "../ui.module.css";
import css from "./love-or-loathe.module.css";
import { ACTIONS, FEELINGS, SOURCE, USUAL, type Act, type Action, type Entry, type Feeling, type Group, type Repeats, type Station, type View } from "./common";

function Buttons({ onClose, onSave, ready }: { onClose: () => void; onSave: () => void; ready: boolean }) {
  return (
    <>
      <button className={ui.button} onClick={onClose}>
        Cancel
      </button>
      <button className={ui.primary} disabled={!ready} onClick={onSave}>
        Save
      </button>
    </>
  );
}

const number = (text: string) => (Number.isFinite(Number(text)) ? Number(text) : 0);

/** What to do while the group is loved, or loathed, or for a strike: only the numbers its
 * action uses. */
function ActEditor<A extends Act>({ title, act, onChange, stations }: { title: string; act: A; onChange: (act: A) => void; stations: number }) {
  return (
    <div className={css.act}>
      <h3>{title}</h3>
      <Select value={act.action} onChange={(action) => onChange({ ...act, action: action as Action })} aria-label={`${title}: when one comes on`}>
        {ACTIONS.map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </Select>
      {act.action === "volume" && (
        <Field label="Volume change, in %" help="A percentage of the volume at the time: 10 turns it up a tenth, -50 halves it. It is put back at the next track.">
          <input type="number" min={-100} max={200} step={5} value={act.amount} onChange={(e) => onChange({ ...act, amount: number(e.target.value) })} />
        </Field>
      )}
      {act.action === "switch" && (
        <Field
          label="Minutes on the other station"
          help={stations ? "The player then goes back to what it was playing." : "There is no station to switch to yet: add one first."}
        >
          <input type="number" min={1} max={120} value={act.minutes} onChange={(e) => onChange({ ...act, minutes: number(e.target.value) })} />
        </Field>
      )}
    </div>
  );
}

export type GroupBody = Omit<Group, "id" | "home">;

export function GroupDialog({
  group,
  entry,
  view,
  onClose,
  onSave,
}: {
  group?: Group;
  entry: Entry;
  view: View;
  onClose: () => void;
  onSave: (body: GroupBody) => void;
}) {
  const [name, setName] = useState(group?.name ?? "");
  const [feeling, setFeeling] = useState<Feeling>(group?.feeling ?? "loathe");
  const [patterns, setPatterns] = useState(group?.patterns ?? "");
  const [person, setPerson] = useState(group?.person ?? "");
  const [love, setLove] = useState<Act>(group?.love ?? USUAL.love);
  const [loathe, setLoathe] = useState<Act>(group?.loathe ?? USUAL.loathe);
  const [shipped, setShipped] = useState("");

  // A shipped list fills the box, and from then on its songs are this group's own.
  const start = (key: string) => {
    setShipped(key);
    const list = view.libraries[key];
    if (!list) return;
    setPatterns(list.patterns.join("\n"));
    if (!name.trim()) setName(list.name);
  };

  return (
    <Dialog
      title={group ? `Change ${group.name}` : "Add a group of songs"}
      wide
      onClose={onClose}
      footer={<Buttons onClose={onClose} ready={!!name.trim()} onSave={() => onSave({ name: name.trim(), feeling, patterns, person, love, loathe })} />}
    >
      {!group && (
        <Field label="Start with" help="A shipped list is put into the Songs box below, and from then on the songs are yours to add to and cut.">
          <Select value={shipped} onChange={start}>
            <option value="">An empty list</option>
            {Object.entries(view.libraries).map(([key, list]) => (
              <option key={key} value={key}>
                {list.name}
              </option>
            ))}
          </Select>
        </Field>
      )}
      <Field label="Name">
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="Right now these songs are" help="Chooses which of the two actions below applies. Ignored, the group does nothing. An automation can change it with the group's select.">
        <Segmented value={feeling} options={FEELINGS} onChange={setFeeling} />
      </Field>
      <Field
        label="Songs"
        help="One per line: a title, or a title and an artist as Title | Artist. Use * for anything, for example *love* or * | Black Lace. Capitals and punctuation don't matter. It can be left empty for a person's list that fills up as they rate songs."
      >
        <textarea className={css.songs} value={patterns} spellCheck={false} onChange={(e) => setPatterns(e.target.value)} />
      </Field>
      <Field label="Belongs to" help="Optional. Rating a song adds it to this person's loved group or loathed group. Give a person one group set to Love and one set to Loathe.">
        <Select value={person} onChange={setPerson}>
          <option value="">Nobody</option>
          {view.people.map((p) => (
            <option key={p.entity_id} value={p.entity_id}>
              {p.name}
            </option>
          ))}
          {person && !view.people.some((p) => p.entity_id === person) && <option value={person}>Unknown ({person})</option>}
        </Select>
      </Field>
      <ActEditor title="While loved" act={love} onChange={setLove} stations={entry.stations.length} />
      <ActEditor title="While loathed" act={loathe} onChange={setLoathe} stations={entry.stations.length} />
    </Dialog>
  );
}

export type StationBody = Omit<Station, "id">;

/** The select's choice that is no favourite: the station is given by its address. */
const ADDRESS = "\0address";

export function StationDialog({
  station,
  from,
  entry,
  onClose,
  onSave,
}: {
  station?: Station;
  /** A new one, started from what a player is playing. */
  from?: StationBody;
  entry: Entry;
  onClose: () => void;
  onSave: (body: StationBody) => void;
}) {
  const [name, setName] = useState(station?.name ?? from?.name ?? "");
  const [id, setId] = useState(station?.media_content_id ?? from?.media_content_id ?? "");
  const [type, setType] = useState(station?.media_content_type ?? from?.media_content_type ?? "music");
  // By name, as one of the players' own sources (a speaker's favourites), which the
  // speaker then plays with the station's name and picture; or by an address, typed.
  const [byAddress, setByAddress] = useState((station ?? from) ? type !== SOURCE : !entry.sources.length);
  const choose = (value: string) => {
    setByAddress(value === ADDRESS);
    setId(value === ADDRESS ? "" : value);
    setType(value === ADDRESS ? "music" : SOURCE);
    if (value !== ADDRESS && !name.trim()) setName(value);
  };

  return (
    <Dialog
      title={station ? `Change ${station.name}` : "Add a station"}
      onClose={onClose}
      footer={<Buttons onClose={onClose} ready={!!name.trim() && !!id.trim() && !!type.trim()} onSave={() => onSave({ name: name.trim(), media_content_id: id.trim(), media_content_type: type.trim() })} />}
    >
      {(entry.sources.length > 0 || !byAddress) && (
        <Field label="Station" help="The favourites of this entry's players. A station chosen here is played as the favourite, so the speaker shows its name and picture.">
          <Select value={byAddress ? ADDRESS : id} onChange={choose} placeholder="Choose a favourite…">
            {entry.sources.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
            {!byAddress && id && !entry.sources.includes(id) && <option value={id}>{`${id} (no player has it now)`}</option>}
            <option value={ADDRESS}>Another station, by its address…</option>
          </Select>
        </Field>
      )}
      <Field label="Name">
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      {byAddress && (
        <>
          <Field
            label="What to play"
            help="The media content id the player is given, as it reports it when the station is on. A player that is on the station has Make it a station beside it under Playing now, which fills this in."
          >
            <input value={id} spellCheck={false} onChange={(e) => setId(e.target.value)} />
          </Field>
          <Field label="Its type" help="The media content type that goes with it. For a radio station this is nearly always music.">
            <input value={type} spellCheck={false} onChange={(e) => setType(e.target.value)} />
          </Field>
        </>
      )}
    </Dialog>
  );
}

export type EntryBody = { name: string; players: string[]; delay: number; back_at_end: boolean; raters: string[]; screens: string[]; repeats: Repeats; repeats_on: boolean };

export function PlayersDialog({ entry, view, onClose, onSave }: { entry: Entry; view: View; onClose: () => void; onSave: (body: EntryBody) => void }) {
  const [name, setName] = useState(entry.title);
  const [players, setPlayers] = useState(entry.players);
  const [delay, setDelay] = useState(entry.delay);
  const [atEnd, setAtEnd] = useState(entry.back_at_end);
  const [raters, setRaters] = useState(entry.raters);
  const [screens, setScreens] = useState(entry.screens);
  const [repeats, setRepeats] = useState(entry.repeats);
  const [on, setOn] = useState(entry.repeats_on);
  const tick = (set: (change: (was: string[]) => string[]) => void, id: string) => (e: { target: { checked: boolean } }) =>
    set((was) => (e.target.checked ? [...was, id] : was.filter((other) => other !== id)));
  // Another entry's players can't be taken: two acting on one would undo each other.
  const elsewhere = new Map(view.entries.filter((e) => e.id !== entry.id).flatMap((e) => e.players.map((p) => [p, e.title] as const)));
  // One that is watched but no longer in Home Assistant is still shown, to be unticked.
  const all = [...view.players, ...players.filter((p) => !view.players.some((n) => n.entity_id === p)).map((p) => ({ entity_id: p, name: p }))];

  return (
    <Dialog
      title={`${entry.title}: its settings`}
      wide
      onClose={onClose}
      footer={<Buttons onClose={onClose} ready={!!name.trim() && players.length > 0} onSave={() => onSave({ name: name.trim(), players, delay, back_at_end: atEnd, raters, screens, repeats, repeats_on: on })} />}
    >
      <Field label="Name" help="Shown on its device and entities in Home Assistant.">
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="Media players to watch" help="Any player that reports the title of what it is playing. For speakers playing as one group, the group's leader acts for all of them: a mute or a volume change is made on every speaker in the group.">
        <div className={css.players}>
          {all.map((p) => (
            <label key={p.entity_id} className={guest.check}>
              <input
                type="checkbox"
                checked={players.includes(p.entity_id)}
                disabled={elsewhere.has(p.entity_id)}
                onChange={(e) => setPlayers((was) => (e.target.checked ? [...was, p.entity_id] : was.filter((id) => id !== p.entity_id)))}
              />
              <span>
                {p.name}
                {/* two players of one name (a room's speaker and its television): told apart by their ids */}
                {all.filter((q) => q.name.toLowerCase() === p.name.toLowerCase()).length > 1 && <span className={guest.checkHelp}>{p.entity_id}</span>}
                {elsewhere.has(p.entity_id) && <span className={guest.checkHelp}>Watched by {elsewhere.get(p.entity_id)}.</span>}
              </span>
            </label>
          ))}
        </div>
      </Field>
      <Field label="Delay, in seconds" help="How long to wait after a player reports a new track before acting. Leave it at 0 unless the title changes before the song does.">
        <input type="number" min={0} max={60} value={delay} onChange={(e) => setDelay(number(e.target.value))} />
      </Field>
      <Field
        label="Switch back at the end of a song"
        help="When a player has been switched to another station, it goes back when the song playing at the end of its minutes ends, not in the middle of it. If no new song comes on within 10 minutes after that, it goes back then."
      >
        <Switch on={atEnd} label="Switch back at the end of a song" onChange={setAtEnd} />
      </Field>
      <Field
        label="Songs played too often"
        help="For a station with a short playlist. Any song played this many times in the last so many hours is struck, even a song you love. A song a loathed group has gets that group's own action instead. At 0 times this is off; its switch turns it off and on and keeps the numbers."
      >
        <span className={css.often}>
          <Switch on={on} label="Songs played too often are struck" onChange={setOn} />
          <input type="number" min={0} max={20} value={repeats.times} aria-label="Times played" onChange={(e) => setRepeats({ ...repeats, times: number(e.target.value) })} />
          times in the last
          <input type="number" min={1} max={48} value={repeats.hours} aria-label="Hours" onChange={(e) => setRepeats({ ...repeats, hours: number(e.target.value) })} />
          hours
        </span>
      </Field>
      <ActEditor title="When one is struck" act={repeats} onChange={setRepeats} stations={entry.stations.length} />
      <Field
        label="Who may rate"
        help="The people whose loves and loathes count here. Only they can rate a song, with the thumbs or the rate action, and only they get loved and loathed groups. With nobody ticked, nobody can."
      >
        <div className={css.players}>
          {view.people.map((p) => (
            <label key={p.entity_id} className={guest.check}>
              <input type="checkbox" checked={raters.includes(p.entity_id)} onChange={tick(setRaters, p.entity_id)} />
              <span>{p.name}</span>
            </label>
          ))}
          {view.people.length === 0 && <span className={guest.checkHelp}>Home Assistant has no people yet (Settings → People).</span>}
        </div>
      </Field>
      <Field
        label="Screens that may rate for them"
        help="The logins that may rate for one of those people by naming them, such as a wall tablet's. Anyone else can only rate as themselves. An administrator may always name a person."
      >
        <div className={css.players}>
          {view.users.map((u) => (
            <label key={u.id} className={guest.check}>
              <input type="checkbox" checked={screens.includes(u.id)} onChange={tick(setScreens, u.id)} />
              <span>{u.name}</span>
            </label>
          ))}
        </div>
      </Field>
    </Dialog>
  );
}
