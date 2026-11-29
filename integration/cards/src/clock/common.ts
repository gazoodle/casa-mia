// Casa Mia Clock's config rules, apart from the page so the tests can run them: the styles,
// what Home Assistant's clock is given, and what its editor shows and keeps.
import type { CardConfig, Hass } from "../ha.ts";

/** Ours, beside HA's digital and analog: drawn by this card (kitchen.ts). */
export const KITCHEN = "kitchen";

/** The time formats b23's own clock had, as HA names them. */
const B23_FORMATS: Record<string, string | undefined> = { "12": "am_pm", "24": "twenty_four", auto: undefined };

export function fromB23(config: CardConfig): CardConfig {
  const format = config.time_format;
  return format in B23_FORMATS ? { ...config, time_format: B23_FORMATS[format] } : config;
}

/** The config for HA's own clock and its editor, which know only digital and analog:
 * Kitchen is an analogue clock with the same options. */
export function forHa(config: CardConfig): CardConfig {
  return config.clock_style === KITCHEN ? { ...config, clock_style: "analog" } : config;
}

/** The zone the clock shows: the card's own, else the user's profile choice of their
 * device's zone or the server's, as HA's clock has it (an unset zone is the device's). */
export function zoneOf(config: CardConfig, hass?: Hass): string | undefined {
  return config.time_zone || (hass?.locale?.time_zone === "server" ? hass?.config?.time_zone : undefined);
}

// --- The editor (editor.ts) ----------------------------------------------------------------

/** The rows of HA's clock form that the Kitchen face draws; HA's others aren't shown for it,
 * so none appears that does nothing (border: the rim is its border). */
const KITCHEN_ROWS = new Set(["title", "clock_style", "clock_size", "show_seconds", "no_background", "date_format", "ticks", "seconds_motion", "face_style", "time_zone"]);
const ANALOG_ONLY = ["border", "ticks", "face_style", "seconds_motion"];

type Row = { name: string; visible?: unknown; selector?: any; [key: string]: unknown };

/** A row shown for Analog, shown for Kitchen instead. */
function asKitchen(visible: any): any {
  if (Array.isArray(visible)) return visible.map(asKitchen);
  return visible?.field === "clock_style" && visible.value === "analog" ? { ...visible, value: KITCHEN } : visible;
}

/** HA's clock form for a style: its style row a select with Kitchen added, in place of its
 * two boxes; for Kitchen, only the rows the face draws, those shown for Analog shown. */
export function schemaFor(schema: Row[], style: string, kitchenLabel = "Kitchen"): Row[] {
  return schema.flatMap((row) => {
    if (row.name === "clock_style") {
      const select = row.selector.select;
      // Required, as HA's boxes are: a select that isn't offers to clear it.
      return [{ ...row, required: true, selector: { select: { ...select, mode: "dropdown", options: [...select.options, { value: KITCHEN, label: kitchenLabel }] } } }];
    }
    if (style !== KITCHEN) return [row];
    return KITCHEN_ROWS.has(row.name) ? [{ ...row, visible: asKitchen(row.visible) }] : [];
  });
}

/** What the form shows for a config: HA's editor's defaults, Roman numerals for Kitchen. */
export function shown(config: CardConfig): CardConfig {
  const kitchen = config.clock_style === KITCHEN;
  return {
    clock_style: "digital",
    clock_size: "small",
    time_format: "auto",
    show_seconds: false,
    no_background: false,
    border: false,
    ticks: "hour",
    face_style: kitchen ? "roman" : "markers",
    date_format: [],
    ...config,
  };
}

/** The config the form's value is kept as: HA's editor's rules (no empty date, "auto" as
 * unset, the analogue options only for an analogue clock), Kitchen keeping them too. Turned
 * to Kitchen, it starts as the clock it's drawn from: Roman numerals at each hour. */
export function tidy(value: CardConfig, was?: string): CardConfig {
  const config = { ...value };
  if (!config.date_format?.length) delete config.date_format;
  if (config.time_format === "auto") delete config.time_format;

  const style = config.clock_style ?? "digital";
  if (style !== "analog" && style !== KITCHEN) {
    for (const key of ANALOG_ONLY) delete config[key];
    return config;
  }
  if (style === KITCHEN && was !== KITCHEN) Object.assign(config, { ticks: "hour", face_style: "roman" });

  config.ticks ??= "hour";
  if (config.ticks === "none") delete config.face_style;
  else config.face_style ??= style === KITCHEN ? "roman" : "markers";
  if (config.show_seconds) config.seconds_motion ??= "continuous";
  else delete config.seconds_motion;
  if (style === KITCHEN) delete config.border;
  else config.border ??= false;
  return config;
}
