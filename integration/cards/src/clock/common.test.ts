import assert from "node:assert/strict";
import test from "node:test";
import { forHa, fromB23, schemaFor, shown, tidy, zoneOf } from "./common.ts";
import { dateText, hasDate } from "./date.ts";
import { BAR, INNER, RIM, RING, ROMAN, bars, dateLines, hoursFor, spokeGap } from "./face.ts";

// HA's clock form, as its editor draws it (frontend 20261028.5), cut to the rows that matter.
const HA_FORM = [
  { name: "title", selector: { text: {} } },
  { name: "clock_style", selector: { select: { mode: "box", options: [{ value: "digital", label: "Digital" }, { value: "analog", label: "Analog" }] } } },
  { name: "show_seconds", selector: { boolean: {} } },
  { name: "time_format", visible: { field: "clock_style", value: "digital" }, selector: { select: {} } },
  { name: "border", visible: { field: "clock_style", value: "analog" }, selector: { boolean: {} } },
  { name: "ticks", visible: { field: "clock_style", value: "analog" }, selector: { select: {} } },
  { name: "seconds_motion", visible: [{ field: "clock_style", value: "analog" }, { field: "show_seconds", value: true }], selector: { select: {} } },
  { name: "face_style", visible: [{ field: "clock_style", value: "analog" }, { field: "ticks", operator: "not_eq", value: "none" }], selector: { select: {} } },
  { name: "something_new", selector: { boolean: {} } },
];

test("the style is a select of HA's two and Kitchen, in place of HA's boxes", () => {
  for (const style of ["digital", "analog", "kitchen"]) {
    const row = schemaFor(HA_FORM, style).find((r) => r.name === "clock_style")!;
    assert.equal(row.selector.select.mode, "dropdown");
    assert.equal(row.required, true, "no button to clear it");
    assert.deepEqual(row.selector.select.options.map((o: { value: string }) => o.value), ["digital", "analog", "kitchen"]);
  }
  assert.equal(HA_FORM[1].selector.select!.mode, "box", "HA's own form is left as it is");
});

test("Digital and Analog get HA's form as it is, rows HA adds later too", () => {
  assert.deepEqual(schemaFor(HA_FORM, "analog").map((r) => r.name), HA_FORM.map((r) => r.name));
  assert.deepEqual(schemaFor(HA_FORM, "analog")[5], HA_FORM[5]);
});

test("Kitchen gets only the rows it draws, those shown for Analog shown for it", () => {
  const rows = schemaFor(HA_FORM, "kitchen");
  assert.deepEqual(rows.map((r) => r.name), ["title", "clock_style", "show_seconds", "ticks", "seconds_motion", "face_style"]);
  const by = Object.fromEntries(rows.map((r) => [r.name, r.visible]));
  assert.deepEqual(by.ticks, { field: "clock_style", value: "kitchen" });
  assert.deepEqual(by.seconds_motion, [{ field: "clock_style", value: "kitchen" }, { field: "show_seconds", value: true }]);
  assert.deepEqual(by.face_style, [{ field: "clock_style", value: "kitchen" }, { field: "ticks", operator: "not_eq", value: "none" }]);
});

test("HA's clock and editor are given Kitchen as Analog, the rest as they are", () => {
  assert.deepEqual(forHa({ type: "custom:casa-mia-clock", clock_style: "kitchen", ticks: "hour" }), { type: "custom:casa-mia-clock", clock_style: "analog", ticks: "hour" });
  const digital = { type: "custom:casa-mia-clock" };
  assert.equal(forHa(digital), digital);
});

test("b23's time formats become HA's", () => {
  assert.equal(fromB23({ type: "x", time_format: "24" }).time_format, "twenty_four");
  assert.equal(fromB23({ type: "x", time_format: "12" }).time_format, "am_pm");
  assert.equal("time_format" in fromB23({ type: "x", time_format: "auto" }) && fromB23({ type: "x", time_format: "auto" }).time_format, undefined);
  assert.equal(fromB23({ type: "x", time_format: "am_pm" }).time_format, "am_pm");
});

test("the form shows HA's defaults, Roman numerals for Kitchen", () => {
  assert.equal(shown({ type: "x" }).clock_style, "digital");
  assert.equal(shown({ type: "x", clock_style: "analog" }).face_style, "markers");
  assert.equal(shown({ type: "x", clock_style: "kitchen" }).face_style, "roman");
  assert.equal(shown({ type: "x", clock_style: "kitchen", face_style: "markers" }).face_style, "markers");
});

test("kept as HA's editor keeps it: no empty date, auto unset, analogue options only on a dial", () => {
  const digital = tidy({ type: "x", ...shown({ type: "x" }) }, "digital");
  assert.deepEqual(digital, { type: "x", clock_style: "digital", clock_size: "small", show_seconds: false, no_background: false });
  const analog = tidy({ type: "x", ...shown({ type: "x", clock_style: "analog" }) }, "analog");
  assert.deepEqual(analog, { type: "x", clock_style: "analog", clock_size: "small", show_seconds: false, no_background: false, border: false, ticks: "hour", face_style: "markers" });
  assert.equal(tidy({ type: "x", clock_style: "analog", show_seconds: true }, "analog").seconds_motion, "continuous");
  assert.equal("face_style" in tidy({ type: "x", clock_style: "analog", ticks: "none", face_style: "roman" }, "analog"), false);
});

test("turned to Kitchen, it starts with Roman numerals at each hour, and keeps what's then set", () => {
  const turned = tidy({ type: "x", ...shown({ type: "x", clock_style: "analog" }), clock_style: "kitchen" }, "analog");
  assert.equal(turned.face_style, "roman");
  assert.equal(turned.ticks, "hour");
  assert.equal("border" in turned, false, "the rim is its border");
  const set = tidy({ ...turned, ticks: "quarter", face_style: "numbers_upright" }, "kitchen");
  assert.equal(set.ticks, "quarter");
  assert.equal(set.face_style, "numbers_upright");
});

test("the zone: the card's, else the server's when the profile says so, else the device's", () => {
  const hass = (time_zone: string) => ({ states: {}, callService: async () => undefined, locale: { time_zone }, config: { time_zone: "Europe/Lisbon" } });
  assert.equal(zoneOf({ type: "x", time_zone: "Asia/Tokyo" }, hass("server")), "Asia/Tokyo");
  assert.equal(zoneOf({ type: "x" }, hass("server")), "Europe/Lisbon");
  assert.equal(zoneOf({ type: "x" }, hass("local")), undefined);
});

// --- The date, as HA's clock writes it --------------------------------------------------

const DAY = new Date(Date.UTC(2026, 10, 26, 12)); // Thursday 26 November 2026

test("a date from parts: each in the language, a space between two, separators as they are", () => {
  assert.equal(dateText(DAY, ["weekday-short", "day-numeric", "month-short"], "en-GB", "UTC"), "Thu 26 Nov");
  assert.equal(dateText(DAY, ["weekday-long", "separator-comma", "day-numeric", "month-long"], "en-GB", "UTC"), "Thursday, 26 November");
  assert.equal(dateText(DAY, ["day-2-digit", "separator-slash", "month-2-digit", "separator-slash", "year-numeric"], "en-GB", "UTC"), "26/11/2026");
  assert.equal(dateText(DAY, ["weekday-long", "separator-new-line", "day-numeric", "month-long"], "en-GB", "UTC"), "Thursday\n26 November");
  assert.equal(dateText(DAY, ["weekday-long"], "fr", "UTC"), "jeudi");
});

test("a date from a preset (newer HA): the language's style, or ISO in any language", () => {
  assert.equal(dateText(DAY, "iso", "ar", "UTC"), "2026-11-26");
  assert.equal(dateText(DAY, "long", "en-GB", "UTC"), "26 November 2026");
  assert.equal(dateText(DAY, "short", "en-GB", "UTC"), "26/11/2026");
});

test("a date is in the clock's zone", () => {
  const late = new Date(Date.UTC(2026, 10, 26, 23, 30));
  assert.equal(dateText(late, ["day-numeric"], "en-GB", "UTC"), "26");
  assert.equal(dateText(late, ["day-numeric"], "en-GB", "Asia/Tokyo"), "27");
});

test("no date: none set, an empty list, or nothing HA knows", () => {
  for (const format of [undefined, [], ["nonsense"], "nonsense"]) assert.equal(hasDate(format), false, String(format));
  for (const format of [["day-numeric"], "iso", "full"]) assert.equal(hasDate(format), true, String(format));
});

// --- The face ---------------------------------------------------------------------------

test("each numeral's bars end inside both rings, so they look welded to them", () => {
  for (const numeral of ROMAN)
    for (const [x1, y1, x2, y2] of bars(numeral)) {
      // The square ends' corners, half a bar to each side of the centre line.
      const len = Math.hypot(x2 - x1, y2 - y1);
      const [nx, ny] = [(-(y2 - y1) / len) * (BAR / 2), ((x2 - x1) / len) * (BAR / 2)];
      for (const s of [1, -1]) {
        assert.ok(Math.abs(Math.hypot(x1 + s * nx, y1 + s * ny) - RIM) <= RING / 2, `${numeral}: rim end`);
        assert.ok(Math.abs(Math.hypot(x2 + s * nx, y2 + s * ny) - INNER) <= RING / 2, `${numeral}: inner end`);
      }
    }
});

test("numerals are made as on the clock: I a bar, V two meeting on the inner ring, X two crossing", () => {
  assert.equal(bars("I").length, 1);
  assert.equal(bars("XII").length, 4);
  assert.equal(bars("VIII").length, 5);
  const [left, right] = bars("V");
  assert.ok(Math.abs(left[2] - right[2]) < 1e-9 && Math.abs(left[3] - right[3]) < 1e-9, "V's bars meet");
  assert.ok(Math.abs(Math.hypot(left[2], left[3]) - INNER) < 1e-9, "on the inner ring");
  assert.equal(ROMAN[4], "IV");
});

test("no numeral runs into the next one at the inner ring, where they are closest", () => {
  const room = INNER * Math.sin(Math.PI / 12) * 2; // the chord to the half-hour each side
  for (const numeral of ROMAN) {
    const xs = bars(numeral).flatMap(([x1, , x2]) => [x1, x2]);
    const width = Math.max(...xs) - Math.min(...xs) + BAR;
    assert.ok(width < room, `${numeral}: ${width.toFixed(1)} of ${room.toFixed(1)}`);
  }
});

test("ticks say which hours get a numeral", () => {
  assert.deepEqual(hoursFor("none"), []);
  assert.deepEqual(hoursFor("quarter"), [0, 3, 6, 9]);
  assert.equal(hoursFor("hour").length, 12);
  assert.equal(hoursFor("minute").length, 12);
});

test("the date sits inside the inner circle, the spoke at six stopping round it", () => {
  for (const count of [1, 2, 3]) {
    const lines = dateLines(count);
    for (const { room } of lines) assert.ok(room > 30, `${count} lines: ${room}`);
    const [from, to] = spokeGap(lines);
    assert.ok(from > 12 && to < INNER, `${count} lines: ${from}..${to}`);
    assert.ok(from < lines[0].y && to > lines[count - 1].y);
  }
});
