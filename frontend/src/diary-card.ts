import { LitElement, css, html, nothing } from "lit";
import { Hass, clock, dayLabel, t } from "./common";

interface Entry {
  ts: number;
  first_ts: number;
  name: string;
  message: string;
  count: number;
  cause: { type: "automation" | "user"; name?: string | null; entity_id?: string } | null;
}

interface Config {
  type: string;
  title?: string;
  max_height?: string;
}

export class HouseloreDiaryCard extends LitElement {
  static properties = {
    _days: { state: true },
    _day: { state: true },
    _entries: { state: true },
    _error: { state: true },
  };

  private _hass?: Hass;
  private _config!: Config;
  private _days: string[] = [];
  private _day?: string;
  private _entries?: Entry[];
  private _error?: string;
  private _unsub?: Promise<() => void>;

  static getStubConfig() {
    return {};
  }

  setConfig(config: Config) {
    this._config = config;
  }

  set hass(hass: Hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._load();
      this._subscribe();
    }
  }

  connectedCallback() {
    super.connectedCallback();
    if (this._hass && !this._unsub) {
      this._load();
      this._subscribe();
    }
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this._unsub?.then((unsub) => unsub()).catch(() => undefined);
    this._unsub = undefined;
  }

  getCardSize() {
    return 4;
  }

  private _subscribe() {
    if (!this._hass) return;
    this._unsub = this._hass.connection.subscribeMessage<{ day: string }>(
      (msg) => {
        if (!this._day || msg.day === this._day || !this._days.includes(msg.day)) this._load();
      },
      { type: "houselore/diary/subscribe" },
    );
    this._unsub.catch(() => undefined);
  }

  private async _load() {
    if (!this._hass) return;
    try {
      const res = await this._hass.callWS<{ days: string[]; entries: Entry[] }>({
        type: "houselore/diary",
        ...(this._day ? { day: this._day } : {}),
      });
      this._days = res.days;
      this._entries = res.entries;
      this._error = undefined;
    } catch (err) {
      this._error = t(this._hass, "not_loaded");
    }
  }

  private _pick(day: string) {
    this._day = day;
    this._entries = undefined;
    this._load();
  }

  render() {
    const hass = this._hass;
    const today = new Date();
    const todayIso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    const days = this._days.includes(todayIso) ? this._days : [todayIso, ...this._days];
    const current = this._day ?? todayIso;
    return html`<ha-card>
      ${this._config.title === "" ? nothing : html`<h2 class="hl-title">${this._config.title ?? t(hass, "diary")}</h2>`}
      ${this._error
        ? html`<p class="muted pad">${this._error}</p>`
        : html`<div class="days" role="tablist">
              ${days.map(
                (d) => html`<button
                  role="tab"
                  aria-selected=${d === current}
                  class=${d === current ? "day sel" : "day"}
                  @click=${() => this._pick(d)}
                >${dayLabel(hass, d)}</button>`,
              )}
            </div>
            <div class="list" style="max-height:${this._config.max_height ?? "320px"}">
              ${!this._entries
                ? nothing
                : this._entries.length === 0
                  ? html`<p class="muted">${t(hass, "empty_diary")}</p>`
                  : this._entries.map((e) => this._line(e))}
            </div>`}
    </ha-card>`;
  }

  private _line(e: Entry) {
    const hass = this._hass;
    const cause = e.cause?.name ? html`<div class="cause">${t(hass, "by")} ${e.cause.name}</div>` : nothing;
    return html`<div class="line">
      <div class="time">${clock(hass, e.ts * 1000)}</div>
      <div class="text">
        <div><span class="name">${e.name}</span> ${e.message}</div>
        ${cause}
      </div>
    </div>`;
  }

  static styles = css`
    .hl-title { font-size: 20px; font-weight: 500; color: var(--primary-text-color); padding: 16px 16px 8px; margin: 0; letter-spacing: 0; }
    .pad { padding: 0 16px 16px; }
    .muted { color: var(--secondary-text-color); margin: 8px 0; }
    .days { display: flex; gap: 6px; padding: 8px 16px 8px; overflow-x: auto; scrollbar-width: none; }
    .day {
      all: unset; cursor: pointer; white-space: nowrap; font-size: 13px;
      padding: 4px 12px; border-radius: 14px; color: var(--secondary-text-color);
      background: color-mix(in srgb, var(--secondary-text-color) 12%, transparent);
    }
    .day.sel { color: var(--text-primary-color, #fff); background: var(--primary-color); }
    .day:focus-visible { outline: 2px solid var(--primary-color); }
    .list { overflow-y: auto; padding: 0 16px 12px; }
    .line { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 8px; padding: 6px 0; border-top: 1px solid var(--divider-color); }
    .line:first-child { border-top: none; }
    .time { white-space: nowrap; min-width: 40px; color: var(--secondary-text-color); font-size: 13px; font-variant-numeric: tabular-nums; padding-top: 1px; }
    .text { color: var(--primary-text-color); line-height: 1.4; overflow-wrap: anywhere; }
    .name { font-weight: 500; }
    .cause { color: var(--secondary-text-color); font-size: 12px; }
  `;
}
