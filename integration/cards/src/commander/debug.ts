// The Camera Commander card's debug box, while its commander's debug is on: where the card
// is, the picture asked for, and each size in use with where it comes from. The sizes are
// fixed (CLAUDE.md, "Sizes are fixed CSS px"): when one looks wrong, change its number.
// The tool that tried sizes by hand on a device and recorded them (2026.11.14-b12 to b14)
// was taken out in 2026.11.17-b3, as fixed sizes left it nothing to do.
import { css, html, type TemplateResult } from "lit";

/** Where the card is: in the page or with the whole screen (its Full button), and whether
 * the main camera is shown full screen on top. */
export const whereOf = (screen: boolean, full: boolean): string =>
  `${screen ? "commander full screen" : "page"}${full ? ", main camera full screen" : ""}`;

/** The debug box folded down to its button, to see the tiles past it on a phone. */
const BOX = { folded: false };

/** What the debug box says: where the card is, its size and the main camera's place, the
 * smallest tile, and each size in use with how it is worked out. */
export type Figures = {
  where: string;
  box: [number, number];
  place: [number, number];
  tile: [number, number];
  sizes: { main: number; tile: number; dot: number };
  sums: { main: string; tile: string; dot: string };
};

export function debugBox(o: { colour: string; head: TemplateResult; figures: Figures; changed: () => void }): TemplateResult {
  const f = o.figures;
  const fold = html`<div class="debug-buttons">
    <button
      class="debug-fold"
      @click=${() => ((BOX.folded = !BOX.folded), o.changed())}
      aria-label=${BOX.folded ? "Show the figures" : "Fold the figures away"}
    >
      ${BOX.folded ? "+" : "−"}
    </button>
  </div>`;
  if (BOX.folded) return html`<div class="debug folded" style="color:${o.colour}">${fold}</div>`;
  return html`<div class="debug" style="color:${o.colour}">
    ${fold} ${o.head}<br />
    ${f.where}: card ${f.box.map(Math.round).join(" x ")}, main camera ${f.place.map(Math.round).join(" x ")} px<br />
    main name ${f.sizes.main} px: ${f.sums.main}<br />
    smallest tile ${f.tile.map(Math.round).join(" x ")} px: names ${f.sizes.tile} px: ${f.sums.tile}<br />
    motion dot ${f.sizes.dot} px: ${f.sums.dot}
  </div>`;
}

export const debugStyles = css`
  .debug button {
    pointer-events: auto;
    padding: 1px 6px;
    border: 1px solid currentColor;
    border-radius: 4px;
    background: #000;
    color: inherit;
    font: inherit;
    cursor: pointer;
  }
  .debug-buttons {
    display: flex;
    margin-bottom: 4px;
  }
  .debug.folded {
    padding: 4px 6px;
  }
  .debug.folded .debug-buttons {
    margin-bottom: 0;
  }
`;
