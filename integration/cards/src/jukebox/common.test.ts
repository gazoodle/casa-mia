import assert from "node:assert/strict";
import { test } from "node:test";
import { type Group, type House, average, colours, groupOf, initials, latest, mmss, names, playing, position, reason, standing, wanted } from "./common.ts";

const group = (over: Partial<Group>): Group => ({
  id: "media_player.den", rooms: ["media_player.den"], state: "playing", kind: "queue", quiet: false, title: "Paper Lanterns", artist: "The Marigolds",
  album: "", channel: "", picture: null, duration: 200, position: 10, position_at: "2026-11-23T20:00:00+00:00", shuffle: false, repeat: "off", queue_size: 8, queue_position: 1, ...over,
});
const room = (name: string, volume: number | null) => ({ name, volume, muted: false, available: true });
const den = group({ rooms: ["media_player.den", "media_player.snug"] });
const house: House = { groups: [den], rooms: { "media_player.den": room("Den", 30), "media_player.snug": room("Snug", 21), "media_player.shed": room("Shed", null) } };

test("a group is named by its rooms and its one slider shows their average", () => {
  assert.equal(names(house, den), "Den + Snug");
  assert.equal(average(house, den), 26);
  assert.equal(average(house, group({ rooms: ["media_player.shed"] })), 0);
  assert.equal(groupOf(house, "media_player.snug"), den);
  assert.equal(groupOf(house, "media_player.shed"), undefined);
});

test("a playing song has moved on since the speaker said where it was", () => {
  const then = Date.parse("2026-11-23T20:00:00+00:00");
  assert.equal(position(den, then + 5000), 15);
  assert.equal(position(group({ state: "paused" }), then + 5000), 10);
  // Never past the end, and nothing at all for what has no length (a station).
  assert.equal(position(den, then + 900_000), 200);
  assert.equal(position(group({ duration: null }), then), null);
  assert.equal(mmss(194), "3:14");
});

test("what a player says is playing", () => {
  assert.deepEqual(playing(den), { title: "Paper Lanterns", by: "The Marigolds" });
  assert.deepEqual(playing(group({ kind: "radio", title: "A song", artist: "", channel: "Harbour FM" })), { title: "A song", by: "Harbour FM" });
  assert.deepEqual(playing(group({ kind: "radio", title: "", artist: "", channel: "Harbour FM" })), { title: "Harbour FM", by: "" });
  assert.deepEqual(playing(group({ kind: "tv", title: "", artist: "" })), { title: "Television", by: "" });
  assert.deepEqual(playing(group({ kind: "nothing", title: "", artist: "" })), { title: "Nothing playing", by: "" });
});

test("what a micro player marks on a picture", () => {
  const hushed: House = { ...house, rooms: { ...house.rooms, "media_player.den": { ...room("Den", 30), muted: true }, "media_player.snug": { ...room("Snug", 21), muted: true } } };
  assert.equal(standing(house, den, true), "playing");
  assert.equal(standing(hushed, den, true), "muted");
  // A paused player that is muted is paused: there is no sound to be missing.
  assert.equal(standing(hushed, group({ rooms: den.rooms, state: "paused" }), true), "paused");
  assert.equal(standing(house, group({ quiet: true, kind: "nothing" }), true), "quiet");
  assert.equal(standing(house, group({ kind: "nothing", state: "paused" }), true), "quiet");
  // A house that isn't heard from is never said to be playing, and nor is a player in trouble.
  assert.equal(standing(house, den, false), "trouble");
  assert.equal(standing(house, group({ trouble: "The stream stopped" }), true), "trouble");
});

test("what a dashboard's own button asks of Jukebox", () => {
  const tabs = ["queue", "rooms", "favourites", "search"];
  assert.deepEqual(wanted({ casa_mia_jukebox: { room: "media_player.den" } }, tabs), { room: "media_player.den", tab: undefined });
  assert.deepEqual(wanted({ casa_mia_jukebox: { room: "media_player.den", tab: "favourites" } }, tabs), { room: "media_player.den", tab: "favourites" });
  // Another card's action, or none: not Jukebox's to answer.
  assert.equal(wanted({ casa_mia_commander: { talk: "toggle" } }, tabs), undefined);
  assert.equal(wanted(undefined, tabs), undefined);
  // For Jukebox, but not to be followed: it says why, and nothing opens.
  assert.match(wanted({ casa_mia_jukebox: {} }, tabs) as string, /names no room/);
  assert.match(wanted({ casa_mia_jukebox: null }, tabs) as string, /names no room/);
  assert.match(wanted({ casa_mia_jukebox: { room: "media_player.den", tab: "lyrics" } }, tabs) as string, /"lyrics"/);
});

test("a title's colours and initials are the same every time", () => {
  assert.deepEqual(colours("Paper Lanterns"), colours("Paper Lanterns"));
  assert.notDeepEqual(colours("Paper Lanterns"), colours("Low Tide Motel"));
  assert.equal(initials("paper lanterns on the wall"), "PL");
  assert.equal(initials(""), "");
});

test("a dragged slider sends one value at a time, then the newest", async () => {
  const sent: number[] = [];
  let release = () => {};
  const send = latest<number>((v) => new Promise<void>((done) => ((release = done), sent.push(v))), () => {});
  send(1);
  send(2);
  send(3);
  assert.deepEqual(sent, [1]);
  release();
  await new Promise((r) => setTimeout(r));
  assert.deepEqual(sent, [1, 3]);
});

test("a failure is said in words, however Home Assistant gave it", () => {
  // The websocket not connected (a page hidden 5 minutes, its phone locked), or lost
  // while a request was waiting: never "3" or "[object Object]" (2026-11-29).
  const lost = "the connection to Home Assistant was lost";
  assert.equal(reason(3), lost);
  assert.equal(reason({ type: "result", success: false, error: { code: 3, message: "Connection lost" } }), lost);
  assert.equal(reason(1), "Home Assistant's connection failed (its code 1)");
  // A websocket command refused, an HTTP request refused with Jukebox's reason, or one
  // that never got an answer.
  assert.equal(reason({ code: "failed", message: "There are no songs in it" }), "There are no songs in it");
  assert.equal(reason({ error: "Response error: 400", status_code: 400, body: { message: "Only a library song or a radio station is fetched here" } }), "Only a library song or a radio station is fetched here");
  assert.equal(reason({ error: "Request error", status_code: undefined, body: undefined }), "Request error");
  assert.equal(reason(new Error("Spotify wouldn't play it")), "Spotify wouldn't play it");
});
