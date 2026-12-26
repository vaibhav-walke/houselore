import { LitElement, css, html, nothing } from "lit";
import { Hass, clock, dayLabel, haLanguage, makeEditor, t } from "./common";

interface Entry {
  ts: number;
  first_ts: number;
  name: string;
  message: string;
  count: number;
  icon?: string | null;
  cause: { type: "automation" | "user"; name?: string | null; entity_id?: string } | null;
}

interface Config {
  type: string;
  title?: string;
  max_height?: string;
  /** Show only the newest N lines, with a "+N earlier" button for the rest. */
  latest?: number;
  /** "plain" (default) or "house": the house talks about itself. */
  tone?: "plain" | "house" | "auto";
}

export class HouseloreDiaryCard extends LitElement {
  static properties = {
    _days: { state: true },
    _day: { state: true },
    _entries: { state: true },
    _error: { state: true },
    _openTs: { state: true },
    _why: { state: true },
    _showAll: { state: true },
  };

  private _hass?: Hass;
  private _config!: Config;
  private _days: string[] = [];
  private _day?: string;
  private _entries?: Entry[];
  private _error?: string;
  private _unsub?: Promise<() => void>;
  private _openTs?: number;
  private _why: Record<string, string> = {};
  private _showAll = false;
  private _defaultTone?: string;

  static getStubConfig() {
    return {};
  }

  static getConfigElement() {
    return document.createElement("houselore-diary-card-editor");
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
      const res = await this._hass.callWS<{ days: string[]; entries: Entry[]; defaults?: { tone?: string } }>({
        type: "houselore/diary",
        ...(this._day ? { day: this._day } : {}),
      });
      this._defaultTone = res.defaults?.tone;
      this._days = res.days;
      this._entries = res.entries;
      this._error = undefined;
    } catch (err) {
      this._error = t(this._hass, "not_loaded");
    }
  }

  private _pick(day: string) {
    this._day = day;
    this._showAll = false;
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
                  ? html`<p class="muted">${t(hass, (this._config.tone && this._config.tone !== "auto" ? this._config.tone : this._defaultTone) === "house" ? "empty_diary_house" : "empty_diary")}</p>`
                  : this._lines(this._entries)}
            </div>`}
    </ha-card>`;
  }

  /** All lines, or the newest `latest` lines plus a button for the rest. */
  private _lines(entries: Entry[]) {
    const limit = Number(this._config.latest) || 0;
    if (!limit || this._showAll || entries.length <= limit) {
      return html`${entries.map((e) => this._line(e))}${this._showAll && limit && entries.length > limit
        ? html`<button class="more" @click=${() => (this._showAll = false)}>${t(this._hass, "show_less")}</button>`
        : nothing}`;
    }
    const more = entries.length - limit;
    return html`${entries.slice(0, limit).map((e) => this._line(e))}
      <button class="more" @click=${() => (this._showAll = true)}>
        ${t(this._hass, "earlier").replace("{n}", String(more))}</button>`;
  }

  private async _toggle(e: Entry) {
    this._openTs = this._openTs === e.ts ? undefined : e.ts;
    const id = e.cause?.type === "automation" ? e.cause.entity_id : undefined;
    if (this._openTs !== undefined && id && this._why[id] === undefined && this._hass) {
      try {
        const res = await this._hass.callWS<{ description: string; explained?: { then: string[] } | null }>({
          type: "houselore/explain",
          entity_id: id,
          ...(haLanguage(this._hass) ? { language: haLanguage(this._hass) } : {}),
          ...(this._config.tone && this._config.tone !== "auto" ? { tone: this._config.tone } : {}),
        });
        const fromSetup = res.explained?.then?.length ? res.explained.then.map((l) => `• ${l}`).join("\n") : "";
        this._why = { ...this._why, [id]: res.description || fromSetup || t(this._hass, "no_description") };
      } catch (err) {
        this._why = { ...this._why, [id]: t(this._hass, "no_description") };
      }
    }
  }

  private _explain(e: Entry) {
    const hass = this._hass;
    if (e.cause?.type === "automation" && e.cause.entity_id) {
      const text = this._why[e.cause.entity_id];
      return html`<div class="why">
        <div class="why-title"><ha-icon .icon=${"mdi:robot-happy-outline"}></ha-icon>${e.cause.name}</div>
        <div class="why-text">${text ?? "…"}</div>
      </div>`;
    }
    if (e.cause?.name) return html`<div class="why"><div class="why-text">${t(hass, "by_hand")} ${e.cause.name}.</div></div>`;
    return html`<div class="why"><div class="why-text">${t(hass, "no_cause")}</div></div>`;
  }

  private _line(e: Entry) {
    const hass = this._hass;
    const open = this._openTs === e.ts;
    const cause = e.cause?.name ? html`<div class="cause">${t(hass, "by")} ${e.cause.name}</div>` : nothing;
    return html`<div class="line">
      <button class="row" aria-expanded=${open} @click=${() => this._toggle(e)}>
        <span class="ico"><ha-icon .icon=${e.icon || "mdi:information-outline"}></ha-icon></span>
        <span class="text">
          <span class="top"><span class="name">${e.name}</span><span class="time">${clock(hass, e.ts * 1000)}</span></span>
          <span class="msg">${e.message}</span>
          ${cause}
        </span>
      </button>
      ${open ? this._explain(e) : nothing}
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
    .line { border-top: 1px solid var(--divider-color); }
    .line:first-child { border-top: none; }
    .row { all: unset; box-sizing: border-box; cursor: pointer; width: 100%; display: grid;
      grid-template-columns: 36px minmax(0, 1fr); gap: 12px; padding: 8px 0; }
    .row:focus-visible { outline: 2px solid var(--primary-color); border-radius: 8px; }
    .ico { width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center;
      color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 16%, transparent); --mdc-icon-size: 20px; }
    .text { display: block; color: var(--primary-text-color); line-height: 1.4; overflow-wrap: anywhere; }
    .top { display: flex; gap: 8px; justify-content: space-between; align-items: baseline; }
    .name { font-weight: 500; }
    .time { white-space: nowrap; color: var(--secondary-text-color); font-size: 13px; font-variant-numeric: tabular-nums; }
    .msg { display: block; }
    .cause { color: var(--secondary-text-color); font-size: 12px; }
    .why { margin: 0 0 10px 48px; padding: 10px 12px; border-radius: 12px;
      background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
    .why-title { display: flex; gap: 6px; align-items: center; font-weight: 500; font-size: 13px; margin-bottom: 4px; --mdc-icon-size: 16px; }
    .more { all: unset; box-sizing: border-box; cursor: pointer; display: block; width: 100%; margin-top: 8px; padding: 8px;
      border-radius: 12px; text-align: center; font-size: 13px; font-weight: 500; color: var(--primary-color);
      background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); }
    .more:focus-visible { outline: 2px solid var(--primary-color); }
    .why-text { white-space: pre-wrap; font-size: 13px; line-height: 1.45; color: var(--primary-text-color); }
  `;
}

export const HouseloreDiaryCardEditor = makeEditor((hass) => [
  { name: "title", selector: { text: {} } },
  { name: "max_height", selector: { text: {} } },
  {
    name: "tone",
    selector: {
      select: {
        mode: "dropdown",
        options: [
          { value: "auto", label: t(hass, "follow_settings") },
          { value: "plain", label: t(hass, "tone_plain") },
          { value: "house", label: t(hass, "tone_house") },
        ],
      },
    },
  },
  { name: "latest", selector: { number: { min: 1, max: 50, mode: "box" } } },
]);
