// Casa Mia Clock's editor: Home Assistant's own clock form, its style a select of Digital,
// Analog and Kitchen in place of HA's two boxes. HA's clock editor rejects a style but its
// two, so it is drawn out of sight, given Kitchen as Analog, and its form is taken from it:
// the fields, labels and help in the user's language, and whatever HA adds to its clock
// later, by itself. The rules for what's shown and kept are in common.ts.
//
// Should a later HA draw its editor so the form can't be taken, its editor is shown as it
// is, saying Kitchen can't be chosen there: nothing is lost, and the reason is on screen.
import { LitElement, css, html, nothing } from "lit";
import { type CardConfig, fire, type Hass } from "../ha.ts";
import { KITCHEN, forHa, fromB23, schemaFor, shown, tidy } from "./common.ts";

type HaEditor = HTMLElement & { hass?: Hass; setConfig(config: CardConfig): void; updateComplete: Promise<unknown> };
type Form = HTMLElement & { schema?: any[]; computeLabel?: unknown; computeHelper?: unknown };

/** HA's clock editor: its card is made once so that HA defines it (lazily). */
async function haClockEditor(): Promise<HaEditor> {
  const helpers = await (window as any).loadCardHelpers();
  helpers.createCardElement({ type: "clock" });
  await customElements.whenDefined("hui-clock-card");
  return (customElements.get("hui-clock-card") as any).getConfigElement();
}

export class ClockEditor extends LitElement {
  static properties = { hass: { attribute: false }, _config: { state: true }, _form: { state: true }, _failed: { state: true } };
  hass?: Hass;
  _config?: CardConfig;
  /** HA's clock form, once its editor has drawn it. */
  _form?: Form;
  /** Why HA's editor or its form couldn't be had, said in the editor. */
  _failed = "";
  private ha?: HaEditor;
  private asked = false;
  /** The last schema made, kept while HA's and the style are the same: a new one each
   * draw would draw the form again and lose the place being typed in. */
  private made?: { from: unknown; style: string; schema: unknown[] };

  /** HA's editor checks each config, as for its own clock: one it rejects throws, and HA's
   * dialog says why and offers YAML. */
  setConfig(config: CardConfig) {
    this._config = fromB23(config);
    this.ha?.setConfig(forHa(this._config));
  }

  willUpdate() {
    if (this.hass && !this.asked) {
      this.asked = true;
      haClockEditor()
        .then((editor) => {
          editor.setConfig(forHa(this._config!));
          this.ha = editor;
          this.requestUpdate();
        })
        .catch((err) => (this._failed = `Home Assistant's clock editor: ${err?.message ?? err}`));
    }
    if (this.ha) this.ha.hass = this.hass;
  }

  async updated() {
    if (!this.ha?.isConnected || this._form || this._failed) return;
    await this.ha.updateComplete;
    const form = this.ha.shadowRoot?.querySelector<Form>("ha-form");
    if (form?.schema?.some((row) => row.name === "clock_style")) this._form = form;
    else this._failed = "Home Assistant's clock editor has changed, so its own is shown and Kitchen can't be chosen here (clock_style: kitchen in YAML still works).";
  }

  private schema(style: string) {
    const from = this._form!.schema;
    if (this.made?.from !== from || this.made?.style !== style) this.made = { from, style, schema: schemaFor(from!, style) };
    return this.made!.schema;
  }

  private save(config: CardConfig) {
    this.setConfig(config);
    fire(this, "config-changed", { config });
  }

  render() {
    if (!this._config || !this.hass) return nothing;
    const style = this._config.clock_style ?? "digital";
    const fallback = this._failed && this.ha;
    return html`
      ${this._failed ? html`<p class="failed">${this._failed}</p>` : nothing}
      ${this._form && !this._failed
        ? html`<ha-form
            .hass=${this.hass}
            .data=${shown(this._config)}
            .schema=${this.schema(style)}
            .computeLabel=${this._form.computeLabel}
            .computeHelper=${this._form.computeHelper}
            @value-changed=${(ev: CustomEvent) => {
              ev.stopPropagation();
              this.save(tidy(ev.detail.value, style));
            }}
          ></ha-form>`
        : nothing}
      <div
        ?hidden=${!fallback}
        @value-changed=${(ev: Event) => ev.stopPropagation()}
        @config-changed=${(ev: CustomEvent) => {
          // Out of sight, HA's editor has nothing to say; shown, Analog stays Kitchen.
          ev.stopPropagation();
          if (!fallback) return;
          const config = ev.detail.config;
          this.save(style === KITCHEN && config.clock_style === "analog" ? { ...config, clock_style: KITCHEN } : config);
        }}
      >
        ${this.ha ?? nothing}
      </div>
    `;
  }

  static styles = css`
    .failed {
      color: var(--error-color);
    }
  `;
}
