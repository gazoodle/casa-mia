// The live main camera's rules (common.ts): the lease, the mark on a channel that failed,
// and which channels are played. Fail-safe: live only on a recent frame; no state a stall
// can stay in, and no failure that stops the tries for good.
import { test } from "node:test";
import assert from "node:assert/strict";
import { FRAME_LEASE_MS, LIVE_LEASE_MS, LIVE_RETRY_MAX_MS, LIVE_RETRY_MS, LIVE_WAIT_HLS_MS, LIVE_WAIT_MS, NARROW_COLUMN, NO_FRAME_MS, PICTURE_DOWN_MS, ago, channelTier, columnHeight, deadline, framesAddress, liveBy, liveLapsed, liveMark, liveOrder, livePlan, liveStatus, pictureDown, playable } from "./common.ts";
import type { Channel } from "../ha.ts";

const now = 10_000_000;

test("live plays by WebRTC where the device has it, else HLS where it plays that, else not at all", () => {
  const webrtc = { RTCPeerConnection: class {} };
  assert.equal(liveBy(webrtc, () => true), "webrtc");
  assert.equal(liveBy({}, () => true), "hls"); // the Home Assistant app for the Mac
  assert.equal(liveBy({}, () => false), ""); // the drawn main camera, as with live off
});

test("HLS has longer to show its first frame", () => {
  assert.equal(liveLapsed(now - LIVE_WAIT_MS, 0, now, LIVE_WAIT_HLS_MS), null);
  assert.equal(liveLapsed(now - LIVE_WAIT_HLS_MS, 0, now, LIVE_WAIT_HLS_MS), "no video arrived");
});

test("a session holds only while frames are recent", () => {
  assert.equal(liveLapsed(now - 60_000, now - 100, now), null);
  assert.equal(liveLapsed(now - 60_000, now - LIVE_LEASE_MS, now), "the video stopped");
});

test("no frame yet: it has the wait from its start, then it has failed", () => {
  assert.equal(liveLapsed(now - LIVE_WAIT_MS + 1, 0, now), null);
  assert.equal(liveLapsed(now - LIVE_WAIT_MS, 0, now), "no video arrived");
  assert.equal(liveLapsed(0, 0, now), "no video arrived"); // no start known: never live
});

test("a failed channel's mark lapses, later for each failure in a row, up to the cap", () => {
  const first = liveMark(undefined, "no video arrived", now - 10_000, now);
  assert.deepEqual(first, { since: now - 10_000, until: now + LIVE_RETRY_MS, fails: 1, why: "no video arrived" });
  const second = liveMark(first, "the video stopped", now + 40_000, now + 50_000);
  assert.deepEqual(second, { since: now - 10_000, until: now + 50_000 + 2 * LIVE_RETRY_MS, fails: 2, why: "the video stopped" });
  let mark = second;
  for (let i = 0; i < 20; i++) mark = liveMark(mark, "again", now, now);
  assert.equal(mark.until, now + LIVE_RETRY_MAX_MS); // every try ends: there is no giving up
});

const channels: [string, number, number][] = [["low", 640, 360], ["medium", 1280, 720], ["high", 2560, 1440]];

test("a device tries only the channels it says it can decode, and all when it would try none", () => {
  const camera: Channel[] = [["low", 640, 360, "hevc"], ["medium", 1280, 720, "hevc"], ["high", 3840, 2160, "hevc"]];
  const tablet = ([, w]: Channel) => w <= 2560; // its H.265 decoder's largest
  assert.deepEqual(playable(camera, tablet).map(([c]) => c), ["low", "medium"]);
  assert.deepEqual(playable(camera, () => undefined), camera); // not answered yet: as before
  assert.deepEqual(playable(camera, ([c]) => (c === "high" ? undefined : false)).map(([c]) => c), ["high"]);
  assert.deepEqual(playable(camera, () => false), camera); // none: the ladder tries and says why
});

test("the order to try channels: the one that fits, then down the sizes, then up", () => {
  assert.deepEqual(liveOrder(channels, [1200, 600], false), ["medium", "low", "high"]);
  assert.deepEqual(liveOrder(channels, [600, 300], false), ["low", "medium", "high"]);
  assert.deepEqual(liveOrder(channels, [4000, 3000], false), ["high", "medium", "low"]);
  assert.deepEqual(liveOrder([["only", 0, 0]], [800, 600], true), ["only"]);
});

test("the plan: the best channel with frames is shown, a better one is tried unseen", () => {
  const order = ["medium", "low", "high"];
  const plan = (live: string[], bad: string[]) => livePlan(order, (c) => live.includes(c), (c) => bad.includes(c));
  assert.deepEqual(plan([], []), { shown: undefined, tried: "medium", missed: undefined }); // the start
  assert.deepEqual(plan(["medium"], []), { shown: "medium", tried: undefined, missed: undefined });
  assert.deepEqual(plan([], ["medium"]), { shown: undefined, tried: "low", missed: undefined }); // down the sizes
  assert.deepEqual(plan(["low"], ["medium"]), { shown: "low", tried: undefined, missed: "medium" }); // said by the caption
  assert.deepEqual(plan(["low"], []), { shown: "low", tried: "medium", missed: undefined }); // its mark lapsed: tried under the one shown
  assert.deepEqual(plan(["medium", "low"], []), { shown: "medium", tried: undefined, missed: undefined }); // and it took over
  assert.deepEqual(plan([], order), { shown: undefined, tried: undefined, missed: undefined }); // all bad: the drawn picture
});

test("a channel's tier is read from Protect's entity name, and nothing from another camera's", () => {
  assert.equal(channelTier("camera.gate_high_resolution_channel"), "High");
  assert.equal(channelTier("camera.gate_medium_resolution_channel"), "Medium");
  assert.equal(channelTier("camera.gate_low_resolution_channel"), "Low");
  assert.equal(channelTier("camera.gate_high_resolution_channel_insecure"), ""); // not one the card plays
  assert.equal(channelTier("camera.driveway"), "");
});

test("the caption's chip: starting, a better channel coming, a better one failed, or nothing", () => {
  const H = "camera.gate_high_resolution_channel";
  const M = "camera.gate_medium_resolution_channel";
  const failed = { since: now - 60_000, until: now + 120_000, fails: 2, why: "no video arrived" };
  const marks = (c: string) => (c === H ? failed : undefined);
  const said = (plan: Parameters<typeof liveStatus>[0]) => liveStatus(plan, marks, now);

  assert.deepEqual(said({ tried: M }), { tier: "Medium", text: "Starting", tone: "muted", tip: "The live video is starting" }); // nothing shown yet
  assert.deepEqual(said({ tried: "camera.driveway" }), { tier: "", text: "Starting", tone: "muted", tip: "The live video is starting" });
  assert.deepEqual(said({ shown: M, tried: H }), { tier: "High", text: "coming", tone: "muted", tip: "A sharper channel is starting unseen: the picture changes to it at its first frame" });
  assert.deepEqual(said({ shown: M, missed: H }), { tier: "High", text: "failed", tone: "warn", tip: "no video arrived; tried again in 2 min" });
  assert.equal(said({ shown: "camera.a", tried: "camera.b" })?.text, "Larger coming"); // not Protect's: no tier
  assert.equal(said({ shown: H }), null); // the best there is
  assert.equal(said({}), null); // nothing at all: the caption says live is lost
});

test("frames over a WebSocket: only for a stream through Home Assistant, on the page's host", () => {
  const page = "https://ha.example/lovelace/cameras";
  assert.equal(framesAddress("/api/casa_mia_commander/live/g/cameras.mjpg?w=640&token=t&main=video", page), "wss://ha.example/api/casa_mia_commander/live/g/cameras.ws?w=640&token=t&main=video");
  assert.equal(framesAddress("/api/casa_mia_commander/live/g/cameras.mjpg?w=640", "http://ha.example:8123/x"), "ws://ha.example:8123/api/casa_mia_commander/live/g/cameras.ws?w=640");
  assert.equal(framesAddress("http://192.0.2.10:8781/g/cameras.mjpg?w=640", page), ""); // direct: the <img> stream
  assert.equal(framesAddress("", page), "");
});

test("a deadline lapses unless it is put off in time, and can be called off", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  let lapses = 0;
  const lease = deadline(() => lapses++);

  // The socket's frames: each one puts it off, and silence lets it lapse, once.
  lease.renew(NO_FRAME_MS);
  t.mock.timers.tick(NO_FRAME_MS - 1);
  lease.renew(FRAME_LEASE_MS);
  t.mock.timers.tick(FRAME_LEASE_MS - 1);
  assert.equal(lapses, 0);
  t.mock.timers.tick(1);
  assert.equal(lapses, 1);
  t.mock.timers.tick(FRAME_LEASE_MS * 4);
  assert.equal(lapses, 1);

  // Called off (the socket closed, or the card let it go): nothing lapses.
  lease.renew(FRAME_LEASE_MS);
  lease.end();
  t.mock.timers.tick(FRAME_LEASE_MS);
  assert.equal(lapses, 1);

  // A run of failures reads as one: a retry that gets no frame fails again before the notice lapses.
  assert.ok(5_000 + NO_FRAME_MS < PICTURE_DOWN_MS);
});

test("how long, as people say it", () => {
  assert.equal(ago(12_400), "12 s");
  assert.equal(ago(4 * 60_000 + 5_000), "4 min");
  assert.equal(ago(2 * 3_600_000 + 5 * 60_000), "2 h 5 min");
  assert.equal(ago(3_600_000), "1 h");
});

test("the picture failing: said from the first error, until none comes for a while", () => {
  const since = now - 3 * 60_000;
  assert.equal(pictureDown(since, now - 2_000, now), "Picture failing for 3 min: retrying");
  assert.equal(pictureDown(now - 5_000, now - 5_000, now), "Picture failing for 5 s: retrying");
  assert.equal(pictureDown(since, now - PICTURE_DOWN_MS, now), null); // lapsed: no error since
  assert.equal(pictureDown(0, 0, now), null); // never failed
});

test("a Responsive commander in a phone's column takes the room below it, not a 16:9 strip", () => {
  const column = { mode: "column" as const, room: 700 };
  assert.equal(columnHeight(column, 393, 16 / 9, true), 700);
  // a Fixed one keeps its own shape, as its panels are set for it
  assert.equal(columnHeight(column, 393, 16 / 9, false), 221);
  // a wide column (a tablet, a desktop) keeps its shape too
  assert.equal(columnHeight(column, NARROW_COLUMN, 16 / 9, true), Math.round(NARROW_COLUMN / (16 / 9)));
  // low on the page, with less room than its own shape: its shape
  assert.equal(columnHeight({ mode: "column", room: 150 }, 393, 16 / 9, true), 221);
});

test("where its container gives the height, a Responsive commander takes that as before", () => {
  assert.equal(columnHeight({ mode: "tile", room: 700 }, 393, 16 / 9, true), null);
  assert.equal(columnHeight({ mode: "cell", room: 700 }, 393, 16 / 9, true), null);
  assert.equal(columnHeight({ mode: "screen", room: 640 }, 393, 16 / 9, true), 640);
  assert.equal(columnHeight({ mode: "preview", room: 700 }, 393, 16 / 9, true), 221);
});
