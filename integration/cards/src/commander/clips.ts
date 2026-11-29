// The Camera Commander card's clips (clips-dialog.ts): a camera's recordings in UniFi
// Protect's media library, one kind and one day at a time, and a clip's address to play
// (docs/design/commander-detections.md, step 3). Only Home Assistant's public websocket
// commands: media_source/browse_media, media_source/resolve_media and auth/sign_path;
// and Casa Mia's casa_mia_commander/clip_copy, for a clip made smaller for a screen that
// couldn't decode it (`smaller`), and casa_mia_commander/incident, for the recordings on
// every camera around a clip's time (`around`). Nothing fetches on a timer (RULE FOUR): the cameras' folders are looked up once per page
// load, and the rest when the dialog is opened or the end of its list comes into view
// (owner, 2026-11-27), stopping by itself after EMPTY_STOP empty days in a row.
import type { Hass } from "../ha.ts";
import { KINDS, kindOf } from "./detect.ts";

export const ROOT = "media-source://unifiprotect";

/** How long a signed thumbnail's address works: as long as Home Assistant signs a resolved
 * clip's (a day), so one loaded late (lazily, scrolled to) still loads. */
const SIGNED_S = 24 * 3600;

/** One entry in Home Assistant's media browser. */
export type Media = { title: string; media_content_id: string; thumbnail?: string | null; children?: Media[] };

/** What went wrong, as Home Assistant (or the browser) said it, without a full stop of its
 * own ("Unknown command."), as the dialog puts it in a sentence of its own. */
export const reason = (err: unknown): string => ((err as { message?: string })?.message ?? String(err)).replace(/\.$/, "");

const browse = (hass: Hass, id: string): Promise<Media> => hass.callWS({ type: "media_source/browse_media", media_content_id: id });
const deviceOf = (hass: Hass, entity: string): string => hass.entities?.[entity]?.device_id ?? "";

/** Every camera's folder, by device. A folder names its camera only in its thumbnail
 * (/api/camera_proxy/<entity id>), and the commander's camera may be another channel of
 * it, so they are matched on the device, never the entity id or the name. The root lists
 * the consoles (<nvr>:browse), or, with one, is that console and lists its cameras. */
async function browseFolders(hass: Hass): Promise<Map<string, string>> {
  const found = new Map<string, string>();
  const take = (folders: Media[]) => {
    for (const f of folders) {
      const device = deviceOf(hass, f.thumbnail?.match(/\/api\/camera_proxy\/([^/?]+)/)?.[1] ?? "");
      if (device) found.set(device, f.media_content_id);
    }
  };

  const root = await browse(hass, ROOT);
  take(root.children ?? []);
  const consoles = (root.children ?? []).filter((c) => c.media_content_id.endsWith(":browse"));
  for (const nvr of await Promise.all(consoles.map((c) => browse(hass, c.media_content_id)))) take(nvr.children ?? []);
  return found;
}

/** Which cameras have recordings. Looked up once per page load (FOLDERS); a failure is not
 * kept, so the next opening of the dialog asks again. */
export class Folders {
  /** Device id → its camera's folder, once looked up. */
  known?: Map<string, string>;
  private asked?: Promise<Map<string, string>>;
  private tried = false;

  all(hass: Hass): Promise<Map<string, string>> {
    this.asked ??= browseFolders(hass).then(
      (found) => (this.known = found),
      (err) => {
        this.asked = undefined;
        throw err;
      },
    );
    return this.asked;
  }

  /** The camera's folder, "" for none. */
  async of(hass: Hass, camera: string): Promise<string> {
    return (await this.all(hass)).get(deviceOf(hass, camera)) ?? "";
  }

  /** Whether a press on the camera's name opens its recordings: never for a camera that
   * isn't Protect's (only its media library is handled), nor one known to have no folder.
   * Until it is known, yes: the first call looks (`again` redraws with the answer), and
   * while the answer is a failure the dialog says so, and looks again. A redraw never
   * does: that would be a poll. */
  offered(hass: Hass, camera: string, again: () => void): boolean {
    if (hass.entities?.[camera]?.platform !== "unifiprotect") return false;
    if (this.known) return this.known.has(deviceOf(hass, camera));
    if (!this.tried) {
      this.tried = true;
      this.all(hass).then(again, (err) => console.warn(`casa-mia: UniFi Protect's recordings could not be listed: ${reason(err)}`));
    }
    return true;
  }
}

export const FOLDERS = new Folders();

/** A day as Protect's media library names one: in Home Assistant's time zone, unpadded. */
export type Day = { y: number; m: number; d: number };

/** The day it is at `at` where Home Assistant is, not where this browser is. */
export function dayAt(zone: string | undefined, at = Date.now()): Day {
  const parts = new Intl.DateTimeFormat("en-GB", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(at);
  const n = (type: string) => Number(parts.find((p) => p.type === type)?.value);
  return { y: n("year"), m: n("month"), d: n("day") };
}

/** A day as a number that orders days: its midnight in UTC, ms. */
export const dayMs = ({ y, m, d }: Day): number => Date.UTC(y, m - 1, d);

export function before({ y, m, d }: Day): Day {
  const t = new Date(Date.UTC(y, m - 1, d - 1));
  return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate() };
}

/** The next day the list shows: today, then each time the day before the last. */
export const nextDay = (shown: Day[], zone: string | undefined, now = Date.now()): Day =>
  shown.length ? before(shown[shown.length - 1]) : dayAt(zone, now);

/** A day as its heading says it, in this browser's language. */
export const dayName = ({ y, m, d }: Day): string =>
  new Date(Date.UTC(y, m - 1, d)).toLocaleDateString([], { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

/** When something was, as a chip says it, where Home Assistant is (as the caption's clock):
 * the time today, "yesterday" and the time, the weekday and time within the week, else
 * the date. `lang`: this browser's language unless given. */
export function whenSaid(at: number, zone: string | undefined, now: number, lang?: string): string {
  const days = Math.round((dayMs(dayAt(zone, now)) - dayMs(dayAt(zone, at))) / 86_400_000);
  const say = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(lang, { timeZone: zone, ...o }).format(at);
  const time = say({ hour: "2-digit", minute: "2-digit" });
  if (days <= 0) return time;
  if (days === 1) return `yesterday ${time}`;
  if (days < 7) return `${say({ weekday: "short" })} ${time}`;
  return say({ day: "numeric", month: "short" });
}

/** The kinds of recording, one shown at a time (decided: the items carry no time a merged
 * list could be sorted on). Never Protect's `all`: one console passed its 1,000 events of
 * all kinds in a day. Doorbell only for a camera with a doorbell event entity. */
export const SHELVES = [
  { kind: "smart", label: "Detections", icon: "mdi:account-eye" },
  { kind: "ring", label: "Doorbell", icon: KINDS.ring.icon },
  { kind: "audio", label: "Sounds", icon: "mdi:volume-high" },
  { kind: "motion", label: "Motion", icon: "mdi:motion-sensor" },
] as const;
export type Shelf = (typeof SHELVES)[number]["kind"];

/** The kind of recording a detection is found under (KINDS' shelf; objects and anything
 * not known under Detections), for a chip to open the dialog on. */
export const shelfOf = (kind: string): Shelf => KINDS[kind]?.shelf ?? "smart";

/** One day of the list: its clips once listed, or why they couldn't be, and whether
 * Protect's list of it was cut short. */
export type Shown = { day: Day; clips?: Clip[]; failed?: string; cut?: boolean };

/** How many empty days in a row the list goes back by itself before it stops: a quiet
 * camera would otherwise be fetched back to its first day. Look further back goes on. */
export const EMPTY_STOP = 7;

/** The empty days at the end of the list, counted from `from` (where Look further back
 * was pressed). */
export function emptyRun(days: Shown[], from: number): number {
  let run = 0;
  for (let i = days.length - 1; i >= from && days[i].clips?.length === 0; i--) run++;
  return run;
}

/** Whether the list fetches the day before by itself: none still loading, none failed
 * (that one waits for Try again), and fewer than EMPTY_STOP empty days in a row. */
export const goesOn = (days: Shown[], from: number): boolean =>
  days.every((s) => s.clips && !s.failed) && emptyRun(days, from) < EMPTY_STOP;

/** The list as drawn: each day with clips (or loading, or failed) under its heading, and
 * each run of empty days as one line. */
export type Part = { shown: Shown } | { empty: Day[] };
export function parts(days: Shown[]): Part[] {
  const out: Part[] = [];
  for (const shown of days) {
    const last = out[out.length - 1];
    if (shown.clips?.length !== 0) out.push({ shown });
    else if (last && "empty" in last) last.empty.push(shown.day);
    else out.push({ empty: [shown.day] });
  }
  return out;
}

/** A run of empty days (newest first), said in one line. */
export const nothingOn = (days: Day[]): string =>
  days.length === 1 ? `Nothing recorded on ${dayName(days[0])}` : `Nothing recorded from ${dayName(days[days.length - 1])} to ${dayName(days[0])}`;

export const dayId = (folder: string, kind: Shelf, { y, m, d }: Day): string => `${folder}:${kind}:range:${y}:${m}:${d}`;

/** One recording: what its tile says, and the icon of a kind it starts with ("" for none). */
export type Clip = { id: string; thumb: string; what: string; when: string; icon: string };

/** Protect titles an event `<date> <time> <length> <what>`, the date and time in the
 * server's locale, so they are shown as written and never read. `<what>` is one of these. */
const WHAT = /(Ring Event|Motion Event|(?:Object|Audio) Detection - .*)$/;

export function clipOf(item: Media): Clip {
  const found = item.title.match(WHAT);
  const what = found ? found[1].replace(/^(?:Object|Audio) Detection - /, "") : item.title;
  const known = Object.values(KINDS).find((k) => what.toLowerCase().startsWith(k.label.toLowerCase()));
  return { id: item.media_content_id, thumb: item.thumbnail ?? "", what, when: found ? item.title.slice(0, found.index).trim() : "", icon: known?.icon ?? "" };
}

/** A camera's recordings of one kind on one day, newest first (Protect lists a day oldest
 * first), each thumbnail's address signed, so an <img> loads it with no login. `since`, on
 * the day a guest signed in: only those that started then or later (startedSince). */
export async function dayClips(hass: Hass, folder: string, kind: Shelf, day: Day, since?: number): Promise<Clip[]> {
  const listed = await browse(hass, dayId(folder, kind, day));
  const all = (listed.children ?? []).map(clipOf).reverse();
  const clips = since === undefined ? all : await startedSince(hass, all, since);
  return Promise.all(
    clips.map(async (c) => (c.thumb ? { ...c, thumb: (await hass.callWS({ type: "auth/sign_path", path: c.thumb, expires: SIGNED_S })).path } : c)),
  );
}

/** Whether Protect's list of the day was cut short. Its integration asks the console for at
 * most its "max media" events (1,000 unless changed) across all the console's cameras, and
 * only then keeps the one camera's, so only the all-cameras folder's title can say so
 * (`… (1000 TRUNCATED)`). It counts what it lists, so for Motion, whose events paired with
 * a detection it leaves out, a list cut short can go unsaid. */
export async function truncated(hass: Hass, folder: string, kind: Shelf, day: Day): Promise<boolean> {
  const all = folder.replace(/:[^:]+$/, ":all");
  return (await browse(hass, dayId(all, kind, day))).title.includes("TRUNCATED");
}

/** A clip's address to play, signed by Home Assistant, so a <video> loads it with no login. */
export async function resolve(hass: Hass, id: string): Promise<string> {
  return (await hass.callWS({ type: "media_source/resolve_media", media_content_id: id })).url;
}

/** When a clip started, ms, from the address it resolves to: Home Assistant's UniFi Protect
 * integration names a clip by its camera and times (/api/unifiprotect/video/<console>/
 * <camera>/<start>/<end>, URL-encoded once signed), as Protect's titles are never read. An
 * address that doesn't say throws, so a guest's first day says why rather than showing
 * what came before them. */
export function startOf(url: string): number {
  const at = Date.parse(decodeURIComponent(url.match(/\/api\/unifiprotect\/video\/[^/]+\/[^/]+\/([^/?]+)\//)?.[1] ?? ""));
  if (Number.isNaN(at)) throw new Error("Home Assistant's address for a recording no longer says when it started");
  return at;
}

/** The clips (newest first) that started at `since` (ms) or later: each resolved in turn,
 * newest first, until one started before it. Only for the day a guest signed in, so it
 * costs a resolve per clip of their first day, and one more. */
export async function startedSince(hass: Hass, clips: Clip[], since: number): Promise<Clip[]> {
  let kept = 0;
  while (kept < clips.length && startOf(await resolve(hass, clips[kept].id)) >= since) kept++;
  return clips.slice(0, kept);
}

/** An event the integration noted (casa_mia_commander/incidents.py): when its entity fired
 * (ms), which entity, Protect's event id and its kind. */
export type Noted = { at: number; entity: string; event_id: string; kind: string };

/** The Protect event a clip is (…<console>:event:<id>), "" for none. */
export const eventOf = (clip: string): string => clip.match(/:event:([^:/]+)$/)?.[1] ?? "";

/** An incident: its clips, oldest first, the one asked about among them, from every
 * camera with recordings; and since when events are noted (ms; null for none yet). */
export type Incident = { clips: Clip[]; since: number | null };

/** The incident a clip is in (owner, 2026-11-29): the events on every camera chained to its
 * own, as the integration noted them, each made a clip from its camera's folder
 * (<console>:browse:<camera>), which names its console. A camera with no folder is left
 * out. A clip says its camera and kind, and the time to the second, as an incident's are
 * minutes apart; it has no picture, as only Protect's own list has their addresses. */
export async function around(hass: Hass, clip: string, folders: Folders = FOLDERS): Promise<Incident> {
  const got: { events: Noted[]; since: number | null } = await hass.callWS({ type: "casa_mia_commander/incident", event_id: eventOf(clip) });
  const known = await folders.all(hass);
  const time = new Intl.DateTimeFormat(undefined, { timeZone: hass.config?.time_zone, hour: "2-digit", minute: "2-digit", second: "2-digit" });

  const clips: Clip[] = [];
  for (const e of got.events) {
    const device = deviceOf(hass, e.entity);
    const nvr = known.get(device)?.slice(ROOT.length + 1).split(":")[0];
    if (!nvr) continue;
    const d = hass.devices?.[device];
    const kind = kindOf(e.kind);
    clips.push({ id: `${ROOT}/${nvr}:event:${e.event_id}`, thumb: "", what: `${d?.name_by_user || d?.name || e.entity}: ${kind.label}`, when: time.format(e.at), icon: kind.icon });
  }
  return { clips, since: got.since };
}

/** When this browser signed in, ms: Home Assistant's own record of it, the start of its
 * session (auth/refresh_tokens: the current one's created_at), asked once per page load; a
 * failure is not kept, so the next opening of the dialog asks again. A guest's recordings
 * start there (owner, 2026-11-29). Asked only for a guest. */
export class SignedIn {
  at?: number;
  private asked?: Promise<number>;
  private tried = false;

  of(hass: Hass): Promise<number> {
    return (this.asked ??= this.ask(hass));
  }

  private async ask(hass: Hass): Promise<number> {
    try {
      const sessions: { is_current?: boolean; created_at?: string }[] = await hass.callWS({ type: "auth/refresh_tokens" });
      const at = Date.parse(sessions.find((s) => s.is_current)?.created_at ?? "");
      if (Number.isNaN(at)) throw new Error("Home Assistant didn't say when this browser signed in");
      return (this.at = at);
    } catch (err) {
      this.asked = undefined;
      throw err;
    }
  }

  /** When, once known; the first call looks (`again` redraws with the answer), a redraw
   * never does, as that would be a poll. */
  known(hass: Hass, again: () => void): number | undefined {
    if (!this.tried) {
      this.tried = true;
      this.of(hass).then(again, (err) => console.warn(`casa-mia: when this browser signed in could not be found: ${reason(err)}`));
    }
    return this.at;
  }
}

export const SIGNED_IN = new SignedIn();

/** How far back a guest's recordings go at most (owner, 2026-11-29): the codes stay open,
 * so a phone kept signed in after a stay, or opened again without a scan, sees only the
 * last day. clips.py's GUEST_WINDOW is the same. */
export const GUEST_WINDOW_MS = 24 * 3600_000;

/** Where a guest's recordings start: when they signed in, or GUEST_WINDOW_MS ago if that is
 * later. */
export const guestSince = (signedIn: number, now = Date.now()): number => Math.max(signedIn, now - GUEST_WINDOW_MS);

/** A clip made smaller by the app for a screen that couldn't decode it
 * (casa_mia_commander/clips.py): the link to it, signed for this login, its size, and what
 * it was made from ("3840 × 2160 hevc"). Home Assistant's UniFi Protect proxy always gives
 * the camera's best channel, which the wall tablets can't decode (owner, 2026-11-27). */
export type Copy = { url: string; width: number; height: number; was: string };

/** Asked of Home Assistant, which has the app make it: a minute or two for a long 4K clip,
 * and an answer either way (the app gives up after five minutes). */
export const smaller = (hass: Hass, id: string): Promise<Copy> => hass.callWS({ type: "casa_mia_commander/clip_copy", media_content_id: id });

/** MediaError.MEDIA_ERR_DECODE: the player had the clip, and its decoder couldn't take it
 * (Chromium's PIPELINE_ERROR_DECODE). */
export const DECODE = 3;

/** What follows the player's failure (owner, 2026-11-28: a smaller copy only after an
 * error): the clip fetched whole and played from memory (once, for a failure that isn't the
 * decoder's: Safari and the iOS app may not play it from its address, not known); a
 * smaller copy (once, for the decoder's, or when the clip fetched whole failed too); else
 * it is said. The same bytes fetched whole would fail the decoder the same way. */
export function afterFailure(code: number | undefined, tried: { whole?: boolean; smaller?: boolean }): "whole" | "smaller" | "said" {
  if (tried.smaller) return "said";
  return code === DECODE || tried.whole ? "smaller" : "whole";
}

/** The cameras whose recordings this device couldn't play at full size, kept on it with the
 * browser it was then (its user agent), so they go straight to a smaller copy; a browser
 * that has changed since (an updated WebView) tries the full size again. */
const SMALLER = "casa-mia-clips-smaller";
type Store = Pick<Storage, "getItem" | "setItem">;

function keptFor(agent: string, store: Store): string[] {
  try {
    const kept = JSON.parse(store.getItem(SMALLER) ?? "null") as { agent?: string; cameras?: unknown } | null;
    return kept?.agent === agent && Array.isArray(kept.cameras) ? kept.cameras : [];
  } catch {
    return []; // not ours, or damaged: as if nothing were kept
  }
}

export const needsSmaller = (camera: string, store: Store = localStorage, agent = navigator.userAgent): boolean => keptFor(agent, store).includes(camera);

export function rememberSmaller(camera: string, store: Store = localStorage, agent = navigator.userAgent): void {
  const cameras = keptFor(agent, store);
  if (!cameras.includes(camera)) store.setItem(SMALLER, JSON.stringify({ agent, cameras: [...cameras, camera] }));
}

/** A clip fetched whole, for a player that won't play it from its address (Protect's server
 * ignores Range, so it is the whole file either way). `got` hears each piece arrive, with
 * the size when the server says it (else 0). */
export async function download(url: string, signal: AbortSignal, got: (bytes: number, of: number) => void): Promise<Blob> {
  const res = await fetch(url, { signal });
  if (!res.ok || !res.body) throw new Error(`the server answered ${res.status} ${res.statusText}`.trim());
  const of = Number(res.headers.get("content-length")) || 0;
  const parts: Uint8Array[] = [];
  let bytes = 0;
  const reader = res.body.getReader();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    got((bytes += value.length), of);
  }
  return new Blob(parts as BlobPart[], { type: res.headers.get("content-type") || "video/mp4" });
}
