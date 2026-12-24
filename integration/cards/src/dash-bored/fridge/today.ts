// The Fridge's notepad: what the day comes to.
import { lights, type Day, type Gap, type House } from "../house.ts";

const NAMED = 2; // names before "and 3 more": the pad is narrow, and each name is a room's and a device's
// What Home Assistant doesn't know about the house: a line each, and what is counted.
// Short, so that a line fits the pad (290 px) without wrapping.
const GAPS: Record<Gap["kind"], [string, string]> = {
  loose: ["No room", "thing"],
  plumbing: ["Shown as things", "setting"],
  clash: ["Same name twice", "thing"],
  floorless: ["No floor", "room"],
  cold: ["No thermometer", "room"],
};

const sky = (word: string) => word.replace("partlycloudy", "partly cloudy").replace(/[-_]/g, " ");
/** A few names, and how many more there are: a broken integration can take dozens with it. */
const some = (names: string[]) => (names.length > NAMED ? `${names.slice(0, NAMED).join(", ")} and ${names.length - NAMED} more` : names.join(", "));

/** The notepad's lines: what the day comes to, said as somebody would jot it down.
 * `days` is the forecast by the day, where the weather entity gives one. */
export function today(house: House, days: Day[] = [], now = Date.now()): string[] {
  const devices = house.rooms.flatMap((r) => r.devices);
  const lit = lights(house).filter((d) => d.on).length;
  const undone = devices.filter((d) => d.kind === "lock" && !d.on && !d.away);
  const warm = house.rooms.filter((r) => r.temp !== undefined).sort((a, b) => b.temp! - a.temp!);
  const home = house.people.filter((p) => p.place === "home").map((p) => p.name);
  const away = devices.filter((d) => d.away).map((d) => `${d.room} ${d.name}`);
  const tomorrow = days.find((d) => new Date(d.at).toDateString() !== new Date(now).toDateString());
  return [
    lit ? `${lit} ${lit === 1 ? "light" : "lights"} on` : "All the lights are off",
    ...(house.kw === undefined ? [] : [`Using ${house.kw.toFixed(2)} kW`]),
    ...undone.map((d) => `${d.room} ${d.name} is UNLOCKED!`),
    ...(away.length ? [`Not answering: ${some(away)}`] : []),
    ...(house.appliances.length ? [`Running: ${some(house.appliances.map((a) => a.name))}`] : []),
    ...(house.outside ? [`Outside: ${house.outside.temp.toFixed(1)}°, ${sky(house.outside.sky)}`] : []),
    ...(tomorrow ? [`Next: ${Math.round(tomorrow.high)}°, ${sky(tomorrow.sky)}`] : []),
    ...(warm.length > 1 ? [`Warmest: ${warm[0].name} ${warm[0].temp!.toFixed(1)}°`, `Coldest: ${warm.at(-1)!.name} ${warm.at(-1)!.temp!.toFixed(1)}°`] : []),
    ...(house.people.length ? [home.length ? `In: ${home.join(", ")}` : "Nobody is in"] : []),
    ...house.gaps.map((g) => `${GAPS[g.kind][0]}: ${g.items.length} ${GAPS[g.kind][1]}${g.items.length === 1 ? "" : "s"}`),
  ];
}
