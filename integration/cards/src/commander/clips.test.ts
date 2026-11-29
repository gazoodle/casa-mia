// The clips dialog's fetching (clips.ts) against a stand-in of UniFi Protect's media
// library as Home Assistant's websocket gives it (measured 2026-11-27). Invented consoles,
// cameras and plates.
import { mock, test } from "node:test";
import assert from "node:assert/strict";
import { afterFailure, around, before, clipOf, DECODE, dayAt, dayClips, download, EMPTY_STOP, emptyRun, eventOf, Folders, goesOn, guestSince, needsSmaller, nextDay, nothingOn, parts, reason, rememberSmaller, resolve, ROOT, shelfOf, type Shown, SignedIn, smaller, startedSince, startOf, truncated, whenSaid } from "./clips.ts";

const P = `${ROOT}/`;
const folder = (nvr: string, camera: string, entity?: string) => ({
  title: camera,
  media_content_id: `${P}${nvr}:browse:${camera}`,
  thumbnail: entity ? `/api/camera_proxy/${entity}?token=x` : null,
});
// Two consoles: the gate camera (two channels on one device) on one, the yard's on the other.
const LIBRARY: Record<string, { title: string; children: unknown[] }> = {
  [ROOT]: { title: "UniFi Protect", children: [{ title: "Home", media_content_id: `${P}nvr1:browse` }, { title: "Barn", media_content_id: `${P}nvr2:browse` }] },
  [`${P}nvr1:browse`]: { title: "Home", children: [folder("nvr1", "all"), folder("nvr1", "cam1", "camera.gate_high")] },
  [`${P}nvr2:browse`]: { title: "Barn", children: [folder("nvr2", "all"), folder("nvr2", "cam9", "camera.yard")] },
};
const ENTITIES = {
  "camera.gate_high": { device_id: "gate", platform: "unifiprotect" },
  "camera.gate_low": { device_id: "gate", platform: "unifiprotect" },
  "camera.yard": { device_id: "yard", platform: "unifiprotect" },
  "camera.shed": { device_id: "shed", platform: "unifiprotect" },
  "camera.porch": { device_id: "porch", platform: "generic" },
};

/** Home Assistant with the library above (or `answer`), counting what it was asked. */
function ha(answer: (msg: Record<string, any>) => unknown = (msg) => LIBRARY[msg.media_content_id] ?? Promise.reject({ code: "browse_media_failed", message: "Unknown source directory." })) {
  const asked: Record<string, any>[] = [];
  return {
    asked,
    hass: {
      states: {},
      entities: ENTITIES,
      callService: async () => undefined,
      callWS: async (msg: Record<string, any>) => (asked.push(msg), answer(msg)),
    },
  };
}

test("a camera's folder is found by its device, across two consoles, from another channel", async () => {
  const { hass, asked } = ha();
  const folders = new Folders();
  assert.equal(await folders.of(hass, "camera.gate_low"), `${P}nvr1:browse:cam1`);
  assert.equal(await folders.of(hass, "camera.yard"), `${P}nvr2:browse:cam9`);
  assert.equal(await folders.of(hass, "camera.shed"), "");
  assert.equal(asked.length, 3, "the root and each console, once");
});

test("with one console the root is that console, and its cameras are taken straight away", async () => {
  const { hass, asked } = ha(() => ({ title: "Home", media_content_id: `${P}nvr1:browse`, children: LIBRARY[`${P}nvr1:browse`].children }));
  assert.equal(await new Folders().of(hass, "camera.gate_high"), `${P}nvr1:browse:cam1`);
  assert.equal(asked.length, 1);
});

test("a browse that fails is said with Home Assistant's reason, and not kept", async () => {
  let fail = true;
  const { hass } = ha((msg) => (fail ? Promise.reject({ code: "browse_media_failed", message: "Media source unifiprotect not loaded" }) : LIBRARY[msg.media_content_id]));
  const folders = new Folders();
  await assert.rejects(folders.of(hass, "camera.yard"), (err) => reason(err) === "Media source unifiprotect not loaded");
  fail = false;
  assert.equal(await folders.of(hass, "camera.yard"), `${P}nvr2:browse:cam9`);
});

test("no folder, no press; not Protect's, not even a look", async () => {
  const { hass, asked } = ha();
  const folders = new Folders();
  let redrawn = 0;
  const again = () => redrawn++;
  assert.equal(folders.offered(hass, "camera.porch", again), false);
  assert.equal(asked.length, 0);

  // Not known yet: offered, and looked up once however often the card redraws.
  assert.equal(folders.offered(hass, "camera.shed", again), true);
  assert.equal(folders.offered(hass, "camera.shed", again), true);
  await folders.all(hass);
  assert.equal(redrawn, 1);
  assert.equal(asked.length, 3);
  assert.equal(folders.offered(hass, "camera.shed", again), false);
  assert.equal(folders.offered(hass, "camera.gate_low", again), true);
});

test("while the look has failed the name stays pressable, and a redraw never looks again", async () => {
  const { hass, asked } = ha(() => Promise.reject({ message: "Timed out" }));
  const warn = mock.method(console, "warn", () => undefined);
  try {
    const folders = new Folders();
    assert.equal(folders.offered(hass, "camera.yard", () => undefined), true);
    await new Promise((r) => setTimeout(r));
    assert.equal(folders.offered(hass, "camera.yard", () => undefined), true);
    assert.equal(asked.length, 1);
    assert.match(String(warn.mock.calls[0].arguments[0]), /could not be listed: Timed out/);
  } finally {
    warn.mock.restore();
  }
});

test("today is Home Assistant's, and each day after it the day before, over months and years", () => {
  const late = Date.parse("2026-11-27T23:30:00Z");
  assert.deepEqual(dayAt("Europe/London", late), { y: 2026, m: 11, d: 27 });
  assert.deepEqual(dayAt("Asia/Tokyo", late), { y: 2026, m: 11, d: 28 });
  const first = nextDay([], "Asia/Tokyo", late);
  assert.deepEqual(nextDay([first], "Asia/Tokyo", late), { y: 2026, m: 11, d: 27 });
  assert.deepEqual(before({ y: 2026, m: 12, d: 1 }), { y: 2026, m: 11, d: 30 });
  assert.deepEqual(before({ y: 2027, m: 1, d: 1 }), { y: 2026, m: 12, d: 31 });
  assert.deepEqual(before({ y: 2028, m: 3, d: 1 }), { y: 2028, m: 2, d: 29 });
});

test("Protect's titles: the what, its kind's icon, and the rest as written", () => {
  const forms: [string, string, string, string][] = [
    ["11/27/26 12:04:31 12s Object Detection - Person", "Person", "11/27/26 12:04:31 12s", "mdi:account"],
    ["27/11/2026 12:04:31 1m 3s Object Detection - Black Suv: AB12 CDE", "Black Suv: AB12 CDE", "27/11/2026 12:04:31 1m 3s", ""],
    ["27.11.26 08:00:01 1h 2m 5s Object Detection - Animal, Person", "Animal, Person", "27.11.26 08:00:01 1h 2m 5s", "mdi:paw"],
    ["27/11/2026 08:00:01 5s Ring Event", "Ring Event", "27/11/2026 08:00:01 5s", ""],
    ["27/11/2026 08:00:01 0s Motion Event", "Motion Event", "27/11/2026 08:00:01 0s", ""],
    ["27/11/2026 08:00:01 9s Audio Detection - Smoke", "Smoke", "27/11/2026 08:00:01 9s", ""],
    ["Something else", "Something else", "", ""],
  ];
  for (const [title, what, when, icon] of forms) {
    const clip = clipOf({ title, media_content_id: "e", thumbnail: "/t" });
    assert.deepEqual([clip.what, clip.when, clip.icon], [what, when, icon], title);
  }
});

test("a day is asked by kind and date, turned newest first, each thumbnail signed", async () => {
  const day = `${P}nvr1:browse:cam1:smart:range:2026:11:7`;
  const item = (n: number) => ({ title: `27/11/2026 0${n}:00:00 5s Object Detection - Person`, media_content_id: `${P}nvr1:event:e${n}`, thumbnail: `/api/unifiprotect/thumbnail/nvr1/e${n}?width=185&height=185` });
  const { hass, asked } = ha((msg) => (msg.type === "auth/sign_path" ? { path: `${msg.path}&authSig=s` } : msg.media_content_id === day ? { title: "07/11/2026 (2)", children: [item(1), item(2)] } : undefined));
  const clips = await dayClips(hass, `${P}nvr1:browse:cam1`, "smart", { y: 2026, m: 11, d: 7 });
  assert.deepEqual(
    clips.map((c) => c.id),
    [`${P}nvr1:event:e2`, `${P}nvr1:event:e1`],
  );
  assert.equal(clips[0].thumb, "/api/unifiprotect/thumbnail/nvr1/e2?width=185&height=185&authSig=s");
  assert.ok(asked.filter((m) => m.type === "auth/sign_path").every((m) => m.expires >= 3600));
});

// A clip's address as Home Assistant resolves and signs it: its path URL-encoded.
const video = (start: string) => `/api/unifiprotect/video/nvr1/cam1/${encodeURIComponent(start)}/${encodeURIComponent(start)}?authSig=s`;

test("a clip's start is read from its address, encoded or not; an address that doesn't say throws", () => {
  assert.equal(startOf(video("2026-11-27T10:00:00+00:00")), Date.parse("2026-11-27T10:00:00Z"));
  assert.equal(startOf("/api/unifiprotect/video/nvr1/cam1/2026-11-27T10:00:00+00:00/2026-11-27T10:00:09+00:00"), Date.parse("2026-11-27T10:00:00Z"));
  assert.throws(() => startOf("/api/unifiprotect/video/nvr1/event/e1/video.mp4?authSig=s"), /no longer says when it started/);
});

test("a guest's first day: only the clips since they signed in, a resolve each and one more, only those signed", async () => {
  const day = `${P}nvr1:browse:cam1:smart:range:2026:11:7`;
  const item = (n: number) => ({ title: `${n}`, media_content_id: `${P}nvr1:event:e${n}`, thumbnail: `/t/e${n}?w=1` });
  const starts: Record<string, string> = { e1: "08:00", e2: "09:00", e3: "10:00", e4: "11:00" };
  const { hass, asked } = ha((msg) =>
    msg.type === "auth/sign_path"
      ? { path: `${msg.path}&authSig=s` }
      : msg.type === "media_source/resolve_media"
        ? { url: video(`2026-11-07T${starts[msg.media_content_id.split(":").pop()]}:00+00:00`) }
        : msg.media_content_id === day && { title: "07/11/2026 (4)", children: [1, 2, 3, 4].map(item) },
  );
  const clips = await dayClips(hass, `${P}nvr1:browse:cam1`, "smart", { y: 2026, m: 11, d: 7 }, Date.parse("2026-11-07T09:00:00Z"));
  assert.deepEqual(
    clips.map((c) => c.id),
    [`${P}nvr1:event:e4`, `${P}nvr1:event:e3`, `${P}nvr1:event:e2`],
  );
  assert.equal(asked.filter((m) => m.type === "media_source/resolve_media").length, 4);
  assert.deepEqual(
    asked.filter((m) => m.type === "auth/sign_path").map((m) => m.path),
    ["/t/e4?w=1", "/t/e3?w=1", "/t/e2?w=1"],
  );
  // nothing since: none, after the newest is resolved
  assert.deepEqual(await startedSince(hass, clips, Date.parse("2026-11-07T12:00:00Z")), []);
});

test("when this browser signed in: its current session's start, asked once; a failure is not kept", async () => {
  let answer: unknown = Promise.reject({ message: "Timed out" });
  const { hass, asked } = ha(() => answer);
  const signedIn = new SignedIn();
  await assert.rejects(signedIn.of(hass), (err) => reason(err) === "Timed out");
  answer = [
    { is_current: false, created_at: "2026-11-01T09:00:00+00:00" },
    { is_current: true, created_at: "2026-11-28T15:04:05.123456+00:00" },
  ];
  assert.equal(await signedIn.of(hass), Date.parse("2026-11-28T15:04:05.123Z"));
  assert.equal(await signedIn.of(hass), Date.parse("2026-11-28T15:04:05.123Z"));
  assert.deepEqual(
    asked.map((m) => m.type),
    ["auth/refresh_tokens", "auth/refresh_tokens"],
  );
  // a session list without the current one: said, not taken as "always"
  answer = [{ is_current: false, created_at: "2026-11-01T09:00:00+00:00" }];
  await assert.rejects(new SignedIn().of(hass), /didn't say when this browser signed in/);
});

test("a guest's recordings start at their sign-in, or 24 hours ago if that is later", () => {
  const now = Date.parse("2026-11-29T12:00:00Z");
  assert.equal(guestSince(Date.parse("2026-11-29T09:00:00Z"), now), Date.parse("2026-11-29T09:00:00Z"));
  // a phone kept signed in since a stay two days ago: the last day only
  assert.equal(guestSince(Date.parse("2026-11-27T09:00:00Z"), now), Date.parse("2026-11-28T12:00:00Z"));
});

test("the caption asks when this browser signed in once, however often it redraws", async () => {
  const { hass, asked } = ha(() => [{ is_current: true, created_at: "2026-11-28T15:04:05+00:00" }]);
  const signedIn = new SignedIn();
  let redrawn = 0;
  assert.equal(signedIn.known(hass, () => redrawn++), undefined);
  assert.equal(signedIn.known(hass, () => redrawn++), undefined);
  await signedIn.of(hass);
  assert.equal(redrawn, 1);
  assert.equal(signedIn.known(hass, () => redrawn++), Date.parse("2026-11-28T15:04:05Z"));
  assert.equal(asked.length, 1);
});

test("the list is said to be cut short only when the console's all-cameras folder says so", async () => {
  const titles: Record<string, string> = {
    [`${P}nvr1:browse:all:smart:range:2026:11:27`]: "Home > Object Detections > November 2026 > 27/11/2026 (1000 TRUNCATED)",
    [`${P}nvr1:browse:all:smart:range:2026:11:26`]: "Home > Object Detections > November 2026 > 26/11/2026 (37)",
  };
  const { hass } = ha((msg) => ({ title: titles[msg.media_content_id] }));
  const cam = `${P}nvr1:browse:cam1`;
  assert.equal(await truncated(hass, cam, "smart", { y: 2026, m: 11, d: 27 }), true);
  assert.equal(await truncated(hass, cam, "smart", { y: 2026, m: 11, d: 26 }), false);
});

test("a clip resolves to the address Home Assistant signed", async () => {
  const { hass, asked } = ha(() => ({ url: "/api/unifiprotect/video/nvr1/event/e1/video.mp4?authSig=s", mime_type: "video/mp4" }));
  assert.equal(await resolve(hass, `${P}nvr1:event:e1`), "/api/unifiprotect/video/nvr1/event/e1/video.mp4?authSig=s");
  assert.deepEqual(asked[0], { type: "media_source/resolve_media", media_content_id: `${P}nvr1:event:e1` });
});

test("the fallback fetches a clip whole, telling how much has come; a refusal is said", async () => {
  const body = () =>
    new ReadableStream({
      start(c) {
        c.enqueue(new Uint8Array(3));
        c.enqueue(new Uint8Array(4));
        c.close();
      },
    });
  const fetch = mock.method(globalThis, "fetch", async () => new Response(body(), { headers: { "content-length": "7", "content-type": "video/mp4" } }));
  try {
    const heard: [number, number][] = [];
    const blob = await download("/v.mp4", new AbortController().signal, (got, of) => heard.push([got, of]));
    assert.deepEqual(heard, [
      [3, 7],
      [7, 7],
    ]);
    assert.equal(blob.size, 7);
    assert.equal(blob.type, "video/mp4");

    fetch.mock.mockImplementation(async () => new Response("no", { status: 403, statusText: "Forbidden" }));
    await assert.rejects(download("/v.mp4", new AbortController().signal, () => undefined), /403 Forbidden/);
  } finally {
    fetch.mock.restore();
  }
});

test("after a failure: fetched whole unless the decoder failed, then a smaller copy, then said", () => {
  assert.equal(afterFailure(DECODE, {}), "smaller", "the same bytes would fail the same way");
  assert.equal(afterFailure(4, {}), "whole");
  assert.equal(afterFailure(undefined, {}), "whole");
  assert.equal(afterFailure(4, { whole: true }), "smaller");
  assert.equal(afterFailure(DECODE, { whole: true }), "smaller");
  assert.equal(afterFailure(DECODE, { smaller: true }), "said");
  assert.equal(afterFailure(2, { whole: true, smaller: true }), "said");
});

test("a smaller copy is asked of Home Assistant by the clip's id, never an address", async () => {
  const copy = { url: "/api/casa_mia_commander/clip/k.mp4?authSig=s", width: 1280, height: 720, was: "3840 × 2160 hevc" };
  const { hass, asked } = ha(() => copy);
  assert.deepEqual(await smaller(hass, `${P}nvr1:event:e1`), copy);
  assert.deepEqual(asked[0], { type: "casa_mia_commander/clip_copy", media_content_id: `${P}nvr1:event:e1` });
});

test("the cameras this device couldn't play are kept for its browser as it is, and only that", () => {
  const kept = new Map<string, string>();
  const store = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => void kept.set(k, v) };
  const webview = "Mozilla/5.0 (Linux; Android 15) Chrome/157.0";
  assert.equal(needsSmaller("camera.gate", store, webview), false);

  rememberSmaller("camera.gate", store, webview);
  rememberSmaller("camera.gate", store, webview); // once
  rememberSmaller("camera.yard", store, webview);
  assert.equal(needsSmaller("camera.gate", store, webview), true);
  assert.equal(needsSmaller("camera.shed", store, webview), false, "another camera plays at full size");
  assert.deepEqual(JSON.parse(kept.get("casa-mia-clips-smaller")!).cameras, ["camera.gate", "camera.yard"]);

  // A WebView updated since: the full size is tried again.
  assert.equal(needsSmaller("camera.gate", store, "Mozilla/5.0 (Linux; Android 15) Chrome/158.0"), false);
  kept.set("casa-mia-clips-smaller", "not json");
  assert.equal(needsSmaller("camera.gate", store, webview), false);
});

test("a chip's time: today's, yesterday's, the weekday's within the week, else the date", () => {
  const now = Date.parse("2026-11-27T15:00:00Z"); // a Friday
  const at = (iso: string) => whenSaid(Date.parse(iso), "Europe/London", now, "en-GB");
  assert.equal(at("2026-11-27T12:04:00Z"), "12:04");
  assert.equal(at("2026-11-26T18:02:00Z"), "yesterday 18:02");
  assert.equal(at("2026-11-24T09:15:00Z"), "Tue 09:15");
  assert.equal(at("2026-11-20T09:15:00Z"), "20 Nov");
  // Home Assistant's day, not UTC's: 23:30 UTC on the 27th is the 28th in Tokyo.
  assert.equal(whenSaid(Date.parse("2026-11-27T23:30:00Z"), "Asia/Tokyo", Date.parse("2026-11-28T01:00:00Z"), "en-GB"), "08:30");
});

test("a chip opens the dialog on its kind's recordings", () => {
  assert.deepEqual(
    ["ring", "glass_break", "baby_cry", "person", "vehicle", "package", "scanned", "", "garden_gnome"].map(shelfOf),
    ["ring", "audio", "audio", "smart", "smart", "smart", "smart", "smart", "smart"],
  );
});

/** A day of the list: listed with `clips` clips, still loading (undefined), or failed. */
const day = (d: number, clips?: number, failed?: string): Shown => ({
  day: { y: 2026, m: 11, d },
  clips: clips === undefined ? undefined : Array.from({ length: clips }, (_, i) => clipOf({ title: "x", media_content_id: `e${d}.${i}` })),
  failed,
});

test("the list goes on by itself until EMPTY_STOP empty days in a row, never past a day loading or failed", () => {
  assert.equal(goesOn([], 0), true);
  assert.equal(goesOn([day(27, 3), day(26)], 0), false, "one loading");
  assert.equal(goesOn([day(27, 3), day(26, undefined, "Timed out")], 0), false, "one failed");
  const quiet = [day(27, 3), ...Array.from({ length: EMPTY_STOP }, (_, i) => day(26 - i, 0))];
  assert.equal(emptyRun(quiet, 0), EMPTY_STOP);
  assert.equal(goesOn(quiet, 0), false);
  assert.equal(goesOn(quiet.slice(0, -1), 0), true);
  assert.equal(goesOn(quiet, quiet.length), true, "Look further back counts again from there");
  assert.equal(emptyRun([day(27, 0), day(26, 2), day(25, 0)], 0), 1, "only the run at the end");
});

test("a run of empty days is one line; a day with clips, loading or failed has its heading", () => {
  const list = [day(27, 2), day(26, 0), day(25, 0), day(24, 0), day(23, 1), day(22, 0), day(21), day(20, undefined, "Timed out")];
  assert.deepEqual(
    parts(list).map((p) => ("empty" in p ? p.empty.map((d) => d.d) : p.shown.day.d)),
    [27, [26, 25, 24], 23, [22], 21, 20],
  );
  const run = (parts(list)[1] as { empty: { y: number; m: number; d: number }[] }).empty;
  assert.match(nothingOn(run), /^Nothing recorded from .*24.* to .*26/);
  assert.match(nothingOn([run[0]]), /^Nothing recorded on .*26/);
});

test("a clip's event id is read from its id", () => {
  assert.equal(eventOf(`${P}nvr1:event:65a1b2c3`), "65a1b2c3");
  assert.equal(eventOf(`${P}nvr1:browse:cam1`), "");
});

test("an incident's events are clips on their camera's console, named by its device, in Home Assistant's time zone", async () => {
  const at = Date.UTC(2026, 10, 27, 14, 2, 10);
  const events = [
    { at, entity: "event.gate_vehicle", event_id: "v1", kind: "vehicle" },
    { at: at + 40_000, entity: "event.shed_object", event_id: "p1", kind: "person" }, // a camera with no recordings
    { at: at + 70_000, entity: "event.yard_sound", event_id: "s1", kind: "bark" },
  ];
  const { hass, asked } = ha((msg) => (msg.type === "casa_mia_commander/incident" ? { events, since: at - 1000 } : LIBRARY[msg.media_content_id]));
  Object.assign(hass, {
    entities: { ...ENTITIES, "event.gate_vehicle": { device_id: "gate" }, "event.shed_object": { device_id: "shed" }, "event.yard_sound": { device_id: "yard" } },
    devices: { gate: { name: "G4 Bullet", name_by_user: "Gate" }, yard: { name: "Yard" } },
    config: { time_zone: "Asia/Tokyo" },
  });

  const found = await around(hass, `${P}nvr1:event:v1`, new Folders());
  assert.deepEqual(asked[0], { type: "casa_mia_commander/incident", event_id: "v1" });
  assert.equal(found.since, at - 1000);
  assert.deepEqual(
    found.clips.map((c) => [c.id, c.what, c.icon]),
    [
      [`${P}nvr1:event:v1`, "Gate: Vehicle", "mdi:car"],
      [`${P}nvr2:event:s1`, "Yard: Barking", "mdi:dog"],
    ],
  );
  assert.match(found.clips[0].when, /^(23|11):02:10/, "nine hours on, in this browser's language");
});

test("a reason is said without a full stop of its own, as the dialog ends the sentence", () => {
  assert.equal(reason({ code: "unknown_command", message: "Unknown command." }), "Unknown command");
  assert.equal(reason(new Error("Timed out")), "Timed out");
});
