// Casa Mia Clock's Kitchen face (clock_style: kitchen): an open iron frame with Roman
// numerals of flat bars and brass spear hands, after a wall clock (face.ts has its measures).
// It takes HA's analogue clock's options: `ticks` says which hours have a numeral (minute
// adds marks inside the inner ring), `face_style` how it's drawn (Roman, the default; Arabic
// numbers; or a plain bar), and the seconds, date, title and zone are as HA's.
//
// The frame is the theme's text colour: black on a light theme, as the clock is, and light
// on a dark one, where black would vanish (owner, 2026-11-28). The hands are brass on both.
// It is drawn at HA's analogue clock's size for clock_size, and the card scales it whole into
// its place (card.ts).
//
// The frame is one SVG, drawn once. Each hand is an element of its own, turned by a CSS
// animation as HA's analogue clock's hands are, so the browser turns it without drawing it
// again and no timer runs each second. Its shadow is a blurred copy turned the same way
// inside a wrapper that is moved down and doesn't turn, so the shadow falls downwards
// whatever the time (a shadow drawn on the hand itself would turn with it).
import { LitElement, type PropertyValues, css, html, nothing, svg } from "lit";
import type { CardConfig } from "../ha.ts";
import { dateText, hasDate } from "./date.ts";
import { BAND, BAR, HANDS, type HandName, HUB, INNER, RIM, RING, ROMAN, SPOKE, bar, bars, dateLines, handBox, hoursFor, spokeGap } from "./face.ts";

/** HA's analogue clock's sizes (px) for clock_size. */
const SIZES: Record<string, number> = { small: 100, medium: 160, large: 220 };
/** A turn of each hand, in seconds, as HA's. */
const TURN: Record<HandName, number> = { hour: 43_200, minute: 3_600, second: 60 };
/** The date is written again each minute, as HA's is. */
const DATE_MS = 60_000;

type At = Record<HandName, number>;

/** How far round each hand is, in seconds of its turn, now, in a zone. */
function at(zone?: string): At {
  const now = new Date();
  const time = new Intl.DateTimeFormat("en-GB", { timeZone: zone, hour: "numeric", minute: "numeric", second: "numeric", hourCycle: "h23" });
  const part = Object.fromEntries(time.formatToParts(now).map((p) => [p.type, Number(p.value)]));
  const second = part.second + now.getMilliseconds() / 1000;
  return { second, minute: part.minute * 60 + second, hour: (part.hour % 12) * 3600 + part.minute * 60 + second };
}

export class KitchenClock extends LitElement {
  static properties = { config: { attribute: false }, zone: { attribute: false }, language: { attribute: false }, _at: { state: true }, _date: { state: true }, _failed: { state: true } };
  config?: CardConfig;
  /** The zone the clock shows; undefined: the device's. */
  zone?: string;
  language = "en";
  _at?: At;
  _date = "";
  /** Why it can't show the time (a zone the browser doesn't know), said on the card. */
  _failed = "";
  private dateTimer?: number;

  /** After a device sleeps, the hands are set again, as HA's are. */
  private woken = () => {
    if (!document.hidden) this.setTime();
  };

  connectedCallback() {
    super.connectedCallback();
    document.addEventListener("visibilitychange", this.woken);
    this.dateTimer = window.setInterval(() => this.setDate(), DATE_MS);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    document.removeEventListener("visibilitychange", this.woken);
    clearInterval(this.dateTimer);
  }

  private setTime() {
    try {
      this._at = at(this.zone);
      this._failed = "";
    } catch (err) {
      this._failed = `The clock can't show the time in ${this.zone}: ${(err as Error).message}`;
    }
    this.setDate();
  }

  private setDate() {
    const format = this.config?.date_format;
    this._date = !this._failed && hasDate(format) ? dateText(new Date(), format, this.language, this.zone) : "";
  }

  willUpdate(changed: PropertyValues) {
    if (changed.has("config") || changed.has("zone") || changed.has("language")) this.setTime();
  }

  updated(changed: PropertyValues) {
    // A hand's start is where its animation-delay puts it, from when it began: a new delay
    // on a running animation would count the time since then twice, so each starts again.
    if (changed.has("_at")) for (const turn of this.renderRoot.querySelectorAll(".hand")) for (const a of turn.getAnimations()) a.currentTime = 0;

    // A date too wide for the inner circle is made narrower to fit it.
    const lines = dateLines(this._date ? this._date.split("\n").length : 0);
    this.renderRoot.querySelectorAll<SVGTextElement>("text.date").forEach((text, i) => {
      text.removeAttribute("transform");
      const width = text.getComputedTextLength();
      if (width > lines[i].room) text.setAttribute("transform", `scale(${lines[i].room / width})`);
    });
  }

  render() {
    const config = this.config;
    if (!config) return nothing;
    if (this._failed) return html`<p class="failed">${this._failed}</p>`;
    const size = SIZES[config.clock_size] ? config.clock_size : "small";
    return html`<div class="wrap ${size}">
      ${config.title !== undefined ? html`<div class="title">${config.title}</div>` : nothing}
      <div class="clock" style="--size:${SIZES[size]}px" role="img" aria-label="Kitchen clock">
        ${this.face(config)}
        <div class="shadows">${this.hands(config)}</div>
        <div class="hands">${this.hands(config)}</div>
        <div class="cap"></div>
      </div>
    </div>`;
  }

  /** The frame: rings, spokes, hub, numerals and the date. */
  private face(config: CardConfig) {
    const ticks = config.ticks ?? "hour";
    const style: string = config.face_style ?? "roman";
    const hours = hoursFor(ticks);
    const date = this._date ? this._date.split("\n") : [];
    const lines = dateLines(date.length);
    const spoke = (from: number, to: number, turn: number) => svg`<line y1=${-from} y2=${-to} transform="rotate(${turn})" />`;

    return html`<svg class="face" viewBox="-100 -100 200 200">
      <g fill="none" stroke="currentColor">
        <circle r=${RIM} stroke-width=${RING} />
        <circle r=${INNER} stroke-width=${RING} />
        <g stroke-width=${SPOKE}>
          ${spoke(HUB, INNER, 0)}${spoke(HUB, INNER, 90)}${spoke(HUB, INNER, 270)}
          ${lines.length ? spokeGap(lines).map((end, i) => (i ? spoke(end, INNER, 180) : spoke(HUB, end, 180))) : spoke(HUB, INNER, 180)}
        </g>
        ${style === "roman"
          ? hours.map((h) => svg`<g transform="rotate(${h * 30})" stroke-width=${BAR}>${bars(ROMAN[h]).map(([x1, y1, x2, y2]) => svg`<line x1=${x1} y1=${y1} x2=${x2} y2=${y2} />`)}</g>`)
          : style === "markers"
            ? hours.map((h) => {
                const [x1, y1, x2, y2] = bar(0, 0);
                return svg`<line x1=${x1} y1=${y1} x2=${x2} y2=${y2} stroke-width=${BAR * 1.6} transform="rotate(${h * 30})" />`;
              })
            : nothing}
        ${ticks === "minute"
          ? [...Array(60).keys()].map((m) => {
              const hour = m % 5 === 0;
              return svg`<line y1=${-(INNER - RING / 2)} y2=${-(INNER - (hour ? 6.5 : 4))} stroke-width=${hour ? 1.4 : 0.7} transform="rotate(${m * 6})" />`;
            })
          : nothing}
      </g>
      ${style.includes("numbers") ? hours.map((h) => this.number(h, style.includes("upright"))) : nothing}
      <circle r=${HUB} fill="currentColor" />
      ${lines.map(({ y, font }, i) => svg`<g transform="translate(0 ${y})"><text class="date" font-size=${font}>${date[i]}</text></g>`)}
    </svg>`;
  }

  /** An Arabic number in the band, upright or turned with its hour. */
  private number(hour: number, upright: boolean) {
    const turn = hour * 30;
    const rad = (turn * Math.PI) / 180;
    const place = upright ? `translate(${BAND * Math.sin(rad)} ${-BAND * Math.cos(rad)})` : `rotate(${turn}) translate(0 ${-BAND})`;
    return svg`<text class="number" transform=${place}>${hour || 12}</text>`;
  }

  private hands(config: CardConfig) {
    const hand = (name: HandName) => {
      const { top, bottom, half, path } = HANDS[name];
      const step = name === "second" && config.seconds_motion === "tick";
      // Ticking, the seconds hand starts on a whole second, as HA's does.
      const delay = step ? Math.floor(this._at![name]) : this._at![name];
      return html`<div class="hand ${step ? "step" : ""}" style="${handBox(name)};animation-duration:${TURN[name]}s;animation-delay:-${delay}s">
        <svg viewBox="${-half} ${-top} ${2 * half} ${top + bottom}"><path d=${path} /></svg>
      </div>`;
    };
    return [hand("hour"), hand("minute"), config.show_seconds ? hand("second") : nothing];
  }

  static styles = css`
    :host {
      display: block;
    }
    /* As HA's clock card lays out its title and clock. */
    .wrap {
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 6px 8px;
      row-gap: 6px;
    }
    .wrap.medium,
    .wrap.large {
      padding: 16px;
      row-gap: var(--ha-space-3, 12px);
    }
    .title {
      max-width: var(--size);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      color: var(--primary-text-color);
      font-size: var(--ha-font-size-m, 14px);
      line-height: var(--ha-line-height-condensed, 1.2);
    }
    .medium .title {
      font-size: var(--ha-font-size-l, 16px);
    }
    .large .title {
      font-size: var(--ha-font-size-2xl, 24px);
    }
    .clock {
      position: relative;
      width: var(--size);
      height: var(--size);
      color: var(--primary-text-color);
    }
    .face,
    .shadows,
    .hands {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
    }
    /* The frame stands off the wall, the hands further: their shadows fall further. */
    .face {
      filter: drop-shadow(0 calc(var(--size) * 0.0125) calc(var(--size) * 0.006) rgb(0 0 0 / 0.28));
    }
    .shadows {
      transform: translateY(2.5%);
    }
    .shadows .hand {
      filter: blur(calc(var(--size) * 0.006));
    }
    .shadows path {
      fill: rgb(0 0 0 / 0.28);
    }
    .hands path {
      fill: #cfba90;
      stroke: #a28b5b;
      stroke-width: 0.3;
    }
    .hand {
      position: absolute;
      animation-name: kitchen-turn;
      animation-timing-function: linear;
      animation-iteration-count: infinite;
      will-change: transform;
    }
    .hand.step {
      animation-timing-function: steps(60, end);
    }
    .hand svg {
      display: block;
      width: 100%;
      height: 100%;
      overflow: visible;
    }
    @keyframes kitchen-turn {
      to {
        transform: rotate(360deg);
      }
    }
    /* The brass cap the hands are held by: 8 of the clock's 200. */
    .cap {
      position: absolute;
      left: 48%;
      top: 48%;
      width: 4%;
      height: 4%;
      border-radius: 50%;
      background: radial-gradient(circle at 40% 35%, #e8d9b4, #c2aa78 60%, #9c8556);
    }
    text {
      fill: currentColor;
      text-anchor: middle;
      dominant-baseline: central;
      font-weight: 500;
    }
    .number {
      font-size: 22px;
    }
    .failed {
      margin: 8px;
      color: var(--error-color);
    }
  `;
}
