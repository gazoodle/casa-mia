// The date a clock shows (date_format), as Home Assistant's clock writes it, for the Kitchen
// face. HA's is in its frontend's clock-date-format.ts (Apache 2.0), not given to cards, so
// its formatting is followed here: a preset (newer HA) is the language's own date style, or
// ISO; a list of parts is each part in the language, a space between two, the separators as
// they are ("separator-new-line" starts a line).

const PRESETS: Record<string, Intl.DateTimeFormatOptions> = {
  short: { dateStyle: "short" },
  medium: { dateStyle: "medium" },
  long: { dateStyle: "long" },
  full: { dateStyle: "full" },
};
const PARTS: Record<string, Intl.DateTimeFormatOptions> = {
  "weekday-short": { weekday: "short" },
  "weekday-long": { weekday: "long" },
  "day-numeric": { day: "numeric" },
  "day-2-digit": { day: "2-digit" },
  "month-short": { month: "short" },
  "month-long": { month: "long" },
  "month-numeric": { month: "numeric" },
  "month-2-digit": { month: "2-digit" },
  "year-2-digit": { year: "2-digit" },
  "year-numeric": { year: "numeric" },
};
const SEPARATORS: Record<string, string> = {
  "separator-dash": "-",
  "separator-slash": "/",
  "separator-dot": ".",
  "separator-comma": ", ",
  "separator-new-line": "\n",
};

export function hasDate(format: unknown): boolean {
  return typeof format === "string" ? format === "iso" || format in PRESETS : Array.isArray(format) && format.some((p) => p in PARTS || p in SEPARATORS);
}

/** The date in a language and zone (undefined: the device's), lines split by "\n". */
export function dateText(date: Date, format: unknown, language: string, timeZone?: string): string {
  if (format === "iso") {
    // ISO 8601 is the same in every language: the Gregorian calendar, Latin digits.
    const parts = new Intl.DateTimeFormat("en", { year: "numeric", month: "2-digit", day: "2-digit", calendar: "iso8601", numberingSystem: "latn", timeZone }).formatToParts(date);
    const of = (type: string) => parts.find((p) => p.type === type)?.value;
    return `${of("year")}-${of("month")}-${of("day")}`;
  }
  if (typeof format === "string") return format in PRESETS ? new Intl.DateTimeFormat(language, { ...PRESETS[format], timeZone }).format(date) : "";
  if (!Array.isArray(format)) return "";

  let text = "";
  let afterValue = false;
  for (const part of format) {
    if (part in SEPARATORS) {
      text += SEPARATORS[part];
      afterValue = false;
    } else if (part in PARTS) {
      text += (afterValue ? " " : "") + new Intl.DateTimeFormat(language, { ...PARTS[part], timeZone }).format(date);
      afterValue = true;
    }
  }
  return text;
}
