import { LitElement, css, html, nothing } from "lit";
import { Hass, haLanguage, makeEditor, t, when } from "./common";

interface Automation {
  entity_id: string;
  kind?: "automation" | "script";
  name: string;
  description: string;
  on: boolean;
  last_run: string | null;
  next_run: string | null;
  last_line?: { ts: number; name: string; message: string } | null;
  explained?: { when: string[]; only_if: string[]; then: string[]; summary?: string | null } | null;
}

interface Topic {
  id: string;
  name: string;
  icon: string | null;
  color: string | null;
  description: string | null;
  automations: Automation[];
  now?: {
    states: { name: string; state: string }[];
    next: string | null;
    last: { ts: number; name: string; message: string } | null;
  };
}

interface Config {
  type: string;
  title?: string;
  labels?: string[];
  open?: boolean;
  /** Show a Start button on routines (scripts). Off by default. */
  run_buttons?: boolean;
  /** "list" (default): topics open in place. "grid": topic tiles; tap one to open it. */
  layout?: "list" | "grid";
  /** "plain" (default) or "house": the house talks about itself (I, me). */
  tone?: "plain" | "house" | "auto";
  /** true / "on" for the default intro, false / "off" for none, or your own text. Unset or "auto": Houselore's setting. */
  intro?: boolean | string;
  /** A "Right now" line in each topic. Unset or "auto": Houselore's setting. */
  right_now?: boolean | "on" | "off" | "auto";
}

export class HouseloreManualCard extends LitElement {
  static properties = {
    _topics: { state: true },
    _open: { state: true },
    _error: { state: true },
    _actual: { state: true },
    _arm: { state: true },
    _started: { state: true },
    _selected: { state: true },
  };

  private _hass?: Hass;
  private _config!: Config;
  private _topics?: Topic[];
  private _open = new Set<string>();
  private _error?: string;
  private _loadedAt = 0;
  private _actual = new Set<string>();
  private _arm?: string;
  private _started?: string;
  private _armTimer?: number;
  private _selected?: string;
  private _defaults: { tone?: string; intro?: boolean; right_now?: boolean } = {};

  static getStubConfig() {
    return {};
  }

  static getConfigElement() {
    return document.createElement("houselore-manual-card-editor");
  }

  setConfig(config: Config) {
    this._config = config;
    this._loadedAt = 0;
  }

  set hass(hass: Hass) {
    const first = !this._hass;
    this._hass = hass;
    // State changes arrive often; refresh at most once a minute.
    if (first || Date.now() - this._loadedAt > 60_000) this._load();
  }

  getCardSize() {
    return 3;
  }

  private async _load() {
    if (!this._hass) return;
    this._loadedAt = Date.now();
    try {
      const res = await this._hass.callWS<{ topics: Topic[]; defaults?: { tone?: string; intro?: boolean; right_now?: boolean } }>({
        type: "houselore/manual",
        ...(this._config.labels ? { labels: this._config.labels } : {}),
        ...(haLanguage(this._hass) ? { language: haLanguage(this._hass) } : {}),
        ...(this._config.tone && this._config.tone !== "auto" ? { tone: this._config.tone } : {}),
      });
      this._defaults = res.defaults ?? {};
      this._topics = res.topics;
      if (this._config.open && this._open.size === 0)
        this._open = new Set(res.topics.map((x) => x.id));
      this._error = undefined;
    } catch (err) {
      this._error = t(this._hass, "not_loaded");
    }
  }

  private _toggle(id: string) {
    const open = new Set(this._open);
    open.has(id) ? open.delete(id) : open.add(id);
    this._open = open;
  }

  render() {
    const hass = this._hass;
    return html`<ha-card>
      ${this._config.title === "" ? nothing : html`<h2 class="hl-title">${this._config.title ?? t(hass, "manual")}</h2>`}
      <div class="body">
        ${this._intro()}
        ${this._error
          ? html`<p class="muted">${this._error}</p>`
          : !this._topics
            ? nothing
            : this._topics.length === 0
              ? html`<p class="muted">${t(hass, this._house ? "empty_manual_house" : "empty_manual")}</p>`
              : this._config.layout === "grid"
                ? this._grid(this._topics)
                : this._topics.map((topic) => this._topic(topic))}
      </div>
    </ha-card>`;
  }

  /** A card's own setting wins; otherwise the house-wide one from Houselore → Configure. */
  private get _house() {
    const own = this._config.tone && this._config.tone !== "auto" ? this._config.tone : undefined;
    return (own ?? this._defaults.tone) === "house";
  }

  /** true / "on", false / "off", or undefined for "use Houselore's setting". */
  private _flag(value: unknown): boolean | undefined {
    if (value === true || value === "on") return true;
    if (value === false || value === "off") return false;
    return undefined;
  }

  private _intro() {
    const raw = this._config.intro;
    const custom = typeof raw === "string" && !["on", "off", "auto", ""].includes(raw) ? raw : undefined;
    const intro = custom ?? this._flag(raw) ?? this._defaults.intro;
    if (!intro) return nothing;
    const home = this._hass?.config?.location_name || "Home";
    const text =
      typeof intro === "string" ? intro : t(this._hass, this._house ? "intro_house" : "intro_plain").replace("{home}", home);
    return html`<p class="intro">${text}</p>`;
  }

  /** "Right now: Garage door closed · Next check 23:00 · Last did 20:00: …" from facts only. */
  private _now(topic: Topic) {
    const n = topic.now;
    const hass = this._hass;
    if (!(this._flag(this._config.right_now) ?? this._defaults.right_now) || !n || (!n.states.length && !n.next && !n.last)) return nothing;
    const parts = [
      ...n.states.map((s) => html`<span><b>${s.name}</b> ${s.state}</span>`),
      ...(n.next ? [html`<span>${t(hass, "next")}: ${when(hass, n.next)}</span>`] : []),
      ...(n.last
        ? [html`<span>${t(hass, "last_did")} ${when(hass, new Date(n.last.ts * 1000).toISOString())}: ${n.last.name} ${n.last.message}</span>`]
        : []),
    ];
    return html`<div class="now"><span class="now-h">${t(hass, "right_now")}</span>${parts.map(
      (p, i) => html`${i ? html`<span class="dot">·</span>` : nothing}${p}`,
    )}</div>`;
  }

  private _color(topic: Topic) {
    return topic.color ? `var(--${topic.color}-color, ${topic.color})` : "var(--primary-color)";
  }

  /** Grid layout: one tile per topic; tapping a tile opens just that topic. */
  private _grid(topics: Topic[]) {
    const hass = this._hass;
    const open = topics.find((x) => x.id === this._selected);
    if (open) {
      return html`<div class="detail">
        <button class="back" @click=${() => (this._selected = undefined)}>
          <ha-icon .icon=${"mdi:arrow-left"}></ha-icon>${t(hass, "back")}
        </button>
        <div class="detail-head">
          <span class="icon" style="color:${this._color(open)}">
            <ha-icon .icon=${open.icon || "mdi:book-open-variant"}></ha-icon></span>
          <span class="name">${open.name}</span>
        </div>
        ${open.description ? html`<p class="muted">${open.description}</p>` : nothing}
        ${this._now(open)}
        ${open.automations.map((a) => this._item(a))}
      </div>`;
    }
    return html`<div class="grid">
      ${topics.map(
        (topic) => html`<button class="tile" @click=${() => (this._selected = topic.id)}>
          <span class="icon" style="color:${this._color(topic)}">
            <ha-icon .icon=${topic.icon || "mdi:book-open-variant"}></ha-icon></span>
          <span class="tile-text">
            <span class="tile-name">${topic.name}</span>
            ${topic.description ? html`<span class="tile-sub">${topic.description}</span>` : nothing}
          </span>
        </button>`,
      )}
    </div>`;
  }

  private _topic(topic: Topic) {
    const open = this._open.has(topic.id);
    const color = this._color(topic);
    return html`<div class="topic">
      <button class="head" aria-expanded=${open} @click=${() => this._toggle(topic.id)}>
        <span class="icon" style="color:${color}">
          <ha-icon .icon=${topic.icon || "mdi:book-open-variant"}></ha-icon>
        </span>
        <span class="name">${topic.name}</span>
        <span class="count">${topic.automations.length}</span>
        <ha-icon class="chev" .icon=${open ? "mdi:chevron-up" : "mdi:chevron-down"}></ha-icon>
      </button>
      ${open
        ? html`<div class="items">
            ${topic.description ? html`<p class="muted">${topic.description}</p>` : nothing}
            ${this._now(topic)}
            ${topic.automations.map((a) => this._item(a))}
          </div>`
        : nothing}
    </div>`;
  }

  private _item(a: Automation) {
    const hass = this._hass;
    const routine = a.kind === "script";
    const chip = routine
      ? html`<span class="chip routine">${a.on ? t(hass, "running") : t(hass, "routine")}</span>`
      : html`<span class="chip ${a.on ? "on" : "off"}">${a.on ? t(hass, "on") : t(hass, "off")}</span>`;
    return html`<div class="item">
      <div class="title">
        ${routine ? html`<ha-icon class="routine-icon" .icon=${"mdi:play-circle-outline"}></ha-icon>` : nothing}
        ${a.name}
        ${chip}
        ${routine && this._config.run_buttons ? this._startButton(a) : nothing}
      </div>
      ${a.description ? html`<div class="desc">${a.description}</div>` : nothing}
      ${this._explained(a)}
      ${a.last_line
        ? html`<div class="did">${t(hass, "last_did")} ${when(hass, new Date(a.last_line.ts * 1000).toISOString())}:
            <b>${a.last_line.name}</b> ${a.last_line.message}</div>`
        : nothing}
      <div class="meta">
        ${t(hass, "last")}: ${when(hass, a.last_run)}
        ${a.next_run ? html` · ${t(hass, "next")}: ${when(hass, a.next_run)}` : nothing}
      </div>
    </div>`;
  }

  private _explained(a: Automation) {
    const hass = this._hass;
    const ex = a.explained;
    if (!ex || (!ex.when.length && !ex.then.length)) return nothing;
    const open = !a.description || this._actual.has(a.entity_id);
    const part = (key: "when_h" | "only_if_h" | "then_h", lines: string[]) =>
      lines.length
        ? html`<div class="ex-part"><div class="ex-h">${t(hass, key)}</div>
            <ul>${lines.map((l) => html`<li>${l}</li>`)}</ul></div>`
        : nothing;
    return html`<div class="ex">
      ${a.description
        ? html`<button class="ex-toggle" aria-expanded=${open} @click=${() => this._toggleActual(a.entity_id)}>
            <ha-icon .icon=${open ? "mdi:chevron-up" : "mdi:cog-outline"}></ha-icon>${t(hass, "actual")}</button>`
        : html`<div class="ex-note"><ha-icon .icon=${"mdi:cog-outline"}></ha-icon>${t(hass, "from_setup")}</div>`}
      ${open
        ? html`<div class="ex-body">${ex.summary ? html`<p class="ex-summary">${ex.summary}</p>` : nothing}${part("when_h", ex.when)}${part("only_if_h", ex.only_if)}${part("then_h", ex.then)}</div>`
        : nothing}
    </div>`;
  }

  /** Two taps to start a routine, so a stray tap never runs anything. */
  private _startButton(a: Automation) {
    const hass = this._hass;
    const armed = this._arm === a.entity_id;
    const done = this._started === a.entity_id;
    return html`<button class="start ${armed ? "armed" : ""}" ?disabled=${a.on || done}
      @click=${() => this._start(a.entity_id)}>
      ${done ? t(hass, "started") : armed ? t(hass, "start_confirm") : t(hass, "start")}</button>`;
  }

  private async _start(entityId: string) {
    if (!this._hass) return;
    window.clearTimeout(this._armTimer);
    if (this._arm !== entityId) {
      this._arm = entityId;
      this._armTimer = window.setTimeout(() => (this._arm = undefined), 4000);
      return;
    }
    this._arm = undefined;
    try {
      await this._hass.callService("script", "turn_on", { entity_id: entityId });
      this._started = entityId;
      window.setTimeout(() => (this._started = undefined), 4000);
    } catch (err) {
      this._started = undefined;
    }
  }

  private _toggleActual(id: string) {
    const s = new Set(this._actual);
    s.has(id) ? s.delete(id) : s.add(id);
    this._actual = s;
  }

  static styles = css`
    .hl-title { font-size: 20px; font-weight: 500; color: var(--primary-text-color); padding: 16px 16px 8px; margin: 0; letter-spacing: 0; }
    .body { padding: 0 16px 12px; }
    .muted { color: var(--secondary-text-color); margin: 4px 0 8px; }
    .topic { border-top: 1px solid var(--divider-color); }
    .topic:first-child { border-top: none; }
    .head {
      all: unset; box-sizing: border-box; cursor: pointer; width: 100%;
      display: flex; align-items: center; gap: 12px; padding: 10px 0;
    }
    .head:focus-visible { outline: 2px solid var(--primary-color); border-radius: 8px; }
    .icon {
      width: 36px; height: 36px; border-radius: 50%; flex: none;
      display: grid; place-items: center;
      background: color-mix(in srgb, currentColor 18%, transparent);
    }
    .name { flex: 1; font-size: 15px; font-weight: 500; color: var(--primary-text-color); }
    .count { color: var(--secondary-text-color); font-size: 13px; }
    .chev { color: var(--secondary-text-color); }
    .items { padding: 0 0 8px 48px; }
    .item { padding: 8px 0; }
    .title { font-weight: 500; color: var(--primary-text-color); display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .desc { white-space: pre-wrap; color: var(--primary-text-color); margin: 4px 0; line-height: 1.45; }
    .meta { color: var(--secondary-text-color); font-size: 12px; }
    .ex { margin: 4px 0; }
    .ex-toggle { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 4px;
      font-size: 12px; color: var(--primary-color); --mdc-icon-size: 16px; }
    .ex-toggle:focus-visible { outline: 2px solid var(--primary-color); border-radius: 6px; }
    .ex-note { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--secondary-text-color); --mdc-icon-size: 16px; }
    .ex-body { margin-top: 4px; padding: 8px 10px; border-radius: 10px; border: 1px solid var(--divider-color); }
    .ex-part + .ex-part { margin-top: 6px; }
    .ex-h { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--secondary-text-color); }
    .ex-body ul { margin: 2px 0 0; padding-left: 18px; }
    .ex-body li { font-size: 13px; line-height: 1.45; color: var(--primary-text-color); }
    .did { font-size: 13px; color: var(--primary-text-color); margin: 2px 0 4px; padding: 6px 10px; border-radius: 10px;
      background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
    .chip { font-size: 11px; padding: 1px 8px; border-radius: 10px; font-weight: 500; }
    .chip.on { background: color-mix(in srgb, var(--success-color, #4caf50) 20%, transparent); color: var(--success-color, #4caf50); }
    .chip.off { background: color-mix(in srgb, var(--secondary-text-color) 18%, transparent); color: var(--secondary-text-color); }
    .intro { font-size: 15px; line-height: 1.5; color: var(--primary-text-color); margin: 0 0 10px; }
    .now { display: flex; flex-wrap: wrap; gap: 4px 6px; align-items: baseline; font-size: 13px; line-height: 1.45;
      color: var(--primary-text-color); margin: 4px 0 8px; padding: 8px 10px; border-radius: 12px;
      background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
    .now-h { font-weight: 600; color: var(--primary-color); margin-right: 2px; }
    .dot { color: var(--secondary-text-color); }
    .ex-summary { margin: 0 0 8px; font-size: 14px; line-height: 1.5; color: var(--primary-text-color); }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; padding: 4px 0; }
    .tile { all: unset; box-sizing: border-box; cursor: pointer; display: flex; align-items: center; gap: 12px;
      padding: 12px; border-radius: 16px; border: 1px solid var(--divider-color); min-width: 0; }
    .tile:hover { background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
    .tile:focus-visible { outline: 2px solid var(--primary-color); }
    .tile-text { display: flex; flex-direction: column; min-width: 0; }
    .tile-name { font-size: 15px; font-weight: 500; color: var(--primary-text-color); }
    .tile-sub { font-size: 12px; color: var(--secondary-text-color); line-height: 1.35; }
    .detail-head { display: flex; align-items: center; gap: 12px; margin: 4px 0; }
    .back { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; font-size: 13px;
      color: var(--primary-color); --mdc-icon-size: 18px; margin: 4px 0; }
    .back:focus-visible { outline: 2px solid var(--primary-color); border-radius: 6px; }
    .chip.routine { background: color-mix(in srgb, var(--primary-color) 16%, transparent); color: var(--primary-color); }
    .routine-icon { --mdc-icon-size: 18px; color: var(--primary-color); }
    .start { all: unset; cursor: pointer; margin-left: auto; font-size: 12px; font-weight: 500; padding: 3px 12px;
      border-radius: 14px; color: var(--text-primary-color, #fff); background: var(--primary-color); }
    .start.armed { background: var(--warning-color, #ff9800); }
    .start[disabled] { opacity: 0.55; cursor: default; }
    .start:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  `;
}

const onOff = (hass?: Hass) => [
  { value: "auto", label: t(hass, "follow_settings") },
  { value: "on", label: t(hass, "on") },
  { value: "off", label: t(hass, "off") },
];

export const HouseloreManualCardEditor = makeEditor((hass) => [
  { name: "title", selector: { text: {} } },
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
  { name: "intro", selector: { select: { mode: "dropdown", options: onOff(hass) } } },
  { name: "right_now", label: t(hass, "right_now_opt"), selector: { select: { mode: "dropdown", options: onOff(hass) } } },
  {
    name: "layout",
    selector: {
      select: {
        mode: "dropdown",
        options: [
          { value: "list", label: t(hass, "layout_list") },
          { value: "grid", label: t(hass, "layout_grid") },
        ],
      },
    },
  },
  { name: "labels", selector: { label: { multiple: true } } },
  { name: "open", selector: { boolean: {} } },
  { name: "run_buttons", selector: { boolean: {} } },
]);
