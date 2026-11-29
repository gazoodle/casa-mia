// Casa Mia Clock: Home Assistant's own clock card, or a face of ours (kitchen.ts), made to
// fill its place (card.ts); its editor is HA's clock form with the style a select (editor.ts).
import { define, register } from "../ha.ts";
import { ClockCard } from "./card.ts";
import { ClockEditor } from "./editor.ts";
import { KitchenClock } from "./kitchen.ts";

define("casa-mia-clock", ClockCard);
define("casa-mia-clock-editor", ClockEditor);
define("casa-mia-clock-kitchen", KitchenClock);
register(
  "casa-mia-clock",
  "Casa Mia Clock",
  "Home Assistant's clock, with all its options, or the Kitchen face (an open iron frame with brass hands), made as big as its place: a Camera Commander's last place, a Tablet Layout panel.",
);
