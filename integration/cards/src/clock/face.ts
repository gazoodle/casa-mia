// The Kitchen face's shapes, in clock units: the clock is 200 across, centred on 0, up is
// negative y (SVG's), drawn at twelve o'clock and turned to each hour. Measured from a
// photo of an open-frame iron wall clock (2026-11-28) as shares of its size: two
// rings, Roman numerals of flat bars welded between them, four spokes, a hub, brass hands.

/** The outer ring's centre line: its outer edge at 95, the rest room for the shadow. */
export const RIM = 94;
/** The inner ring's centre line, 60% of the way out. */
export const INNER = 57;
export const RING = 2.3;
/** A numeral's bars, a little heavier than the rings, and the room between its letters. */
export const BAR = 2.6;
const GAP = 2.2;
/** The black disc the hands turn on, and the spokes from it to the inner ring. */
export const HUB = 12;
export const SPOKE = 0.8;
/** The middle of the band the numerals fill. */
export const BAND = (RIM + INNER) / 2;

const WIDTH: Record<string, number> = { I: BAR, V: 11, X: 14 };
/** Each hour's numeral, twelve first; four is IV, as on the clock. */
export const ROMAN = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"];

export type Bar = [x1: number, y1: number, x2: number, y2: number];

/** A bar from x on the rim to x on the inner ring, ending on the rings' centre lines: its
 * square ends then stay inside the rings (at most 0.6 out of true, a ring being 1 each
 * side), so it looks welded to them. */
export function bar(outer: number, inner: number): Bar {
  return [outer, -Math.sqrt(RIM * RIM - outer * outer), inner, -Math.sqrt(INNER * INNER - inner * inner)];
}

/** A numeral's bars, at twelve, tops at the rim: each I a bar, each V two meeting on the
 * inner ring, each X two crossing. */
export function bars(numeral: string): Bar[] {
  const letters = [...numeral];
  const width = letters.reduce((sum, l) => sum + WIDTH[l], 0) + GAP * (letters.length - 1);
  const out: Bar[] = [];
  let left = -width / 2;
  for (const letter of letters) {
    const mid = left + WIDTH[letter] / 2;
    const half = WIDTH[letter] / 2 - BAR / 2; // the bars' centre lines, inside the letter
    if (letter === "I") out.push(bar(mid, mid));
    if (letter === "V") out.push(bar(mid - half, mid), bar(mid + half, mid));
    if (letter === "X") out.push(bar(mid - half, mid + half), bar(mid + half, mid - half));
    left += WIDTH[letter] + GAP;
  }
  return out;
}

/** The hours that get a numeral for HA's `ticks`: none, the quarters, or all twelve. */
export function hoursFor(ticks: string): number[] {
  if (ticks === "none") return [];
  return ticks === "quarter" ? [0, 3, 6, 9] : [...Array(12).keys()];
}

/** The date's lines, centred where HA's analogue clock puts its date (68% down), in the
 * inner circle. More than two lines are smaller, and a date lower than 44 is moved up:
 * the circle is too narrow there. Each line says how wide it may be (room). */
const DATE_Y = 34;
const DATE_FONT = 11;
const DATE_LOWEST = 44;
export type DateLine = { y: number; font: number; room: number };

export function dateLines(count: number): DateLine[] {
  const font = DATE_FONT * Math.min(1, 2 / count);
  const line = font * 1.15;
  const mid = Math.min(DATE_Y, DATE_LOWEST - font / 2 - ((count - 1) / 2) * line);
  const clear = INNER - RING / 2 - 3;
  return [...Array(count).keys()].map((i) => {
    const y = mid + (i - (count - 1) / 2) * line;
    const far = Math.abs(y) + font / 2;
    return { y, font, room: 2 * Math.sqrt(Math.max(0, clear * clear - far * far)) };
  });
}

/** Where the spoke at six stops and starts again round the date's lines. */
export function spokeGap(lines: DateLine[]): [number, number] {
  const [first, last] = [lines[0], lines[lines.length - 1]];
  return [first.y - first.font / 2 - 1.5, last.y + last.font / 2 + 1.5];
}

/** The hands, at twelve, turning on 0: how far each reaches up (top) and down (bottom),
 * its half-width, and its outline. The minute hand's spear tip reaches into the numerals
 * (83% out) and its tail ends in a leaf; the hour hand's just passes the inner ring (63%).
 * The seconds hand is ours (the clock has none): a brass needle with a round weight. */
export const HANDS = {
  hour: { top: 60, bottom: 5, half: 4, path: "M0-60L3.6-40Q3.6-36.5 1.5-35L1.5 3A1.5 1.5 0 0 1-1.5 3L-1.5-35Q-3.6-36.5-3.6-40Z" },
  minute: {
    top: 79,
    bottom: 39,
    half: 6,
    path: "M0-79L3.4-55Q3.4-51.5 1.5-50L1.5 22C4.6 23 5.6 27 4.9 30.5Q3.4 34.5 0 38Q-3.4 34.5-4.9 30.5C-5.6 27-4.6 23-1.5 22L-1.5-50Q-3.4-51.5-3.4-55Z",
  },
  second: { top: 84, bottom: 19, half: 2.5, path: "M-0.45-84L0.45-84L0.45 13A2.4 2.4 0 1 1-0.45 13Z" },
};
export type HandName = keyof typeof HANDS;

/** A hand's box in the clock, in % of it, turning on the clock's centre. */
export function handBox(name: HandName): string {
  const { top, bottom, half } = HANDS[name];
  return `left:${50 - half / 2}%;top:${50 - top / 2}%;width:${half}%;height:${(top + bottom) / 2}%;transform-origin:50% ${(top / (top + bottom)) * 100}%`;
}
