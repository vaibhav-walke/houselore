import { LitElement, css, html, nothing } from "lit";
import { Hass, makeEditor, t, when } from "./common";

interface Automation {
  entity_id: string;
  name: string;
  description: string;
  on: boolean;
  last_run: string | null;
  next_run: string | null;
  last_line?: { ts: number; name: string; message: string } | null;
}

interface Topic {
  id: string;
  name: string;
  icon: string | null;
  color: string | null;
  description: string | null;
  automations: Automation[];
}

interface Config {
  type: string;
  title?: string;
  labels?: string[];
  open?: boolean;
}

export class HouseloreManualCard extends LitElement {
  static properties = {
    _topics: { state: true },
    _open: { state: true },
    _error: { state: true },
  };

  private _hass?: Hass;
  private _config!: Config;
  private _topics?: Topic[];
  private _open = new Set<string>();
  private _error?: string;
  private _loadedAt = 0;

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
      const res = await this._hass.callWS<{ topics: Topic[] }>({
        type: "houselore/manual",
        ...(this._config.labels ? { labels: this._config.labels } : {}),
      });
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
        ${this._error
          ? html`<p class="muted">${this._error}</p>`
          : !this._topics
            ? nothing
            : this._topics.length === 0
              ? html`<p class="muted">${t(hass, "empty_manual")}</p>`
              : this._topics.map((topic) => this._topic(topic))}
      </div>
    </ha-card>`;
  }

  private _topic(topic: Topic) {
    const open = this._open.has(topic.id);
    const color = topic.color ? `var(--${topic.color}-color, ${topic.color})` : "var(--primary-color)";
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
            ${topic.automations.map((a) => this._item(a))}
          </div>`
        : nothing}
    </div>`;
  }

  private _item(a: Automation) {
    const hass = this._hass;
    return html`<div class="item">
      <div class="title">
        ${a.name}
        <span class="chip ${a.on ? "on" : "off"}">${a.on ? t(hass, "on") : t(hass, "off")}</span>
      </div>
      <div class="desc">${a.description}</div>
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
    .did { font-size: 13px; color: var(--primary-text-color); margin: 2px 0 4px; padding: 6px 10px; border-radius: 10px;
      background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
    .chip { font-size: 11px; padding: 1px 8px; border-radius: 10px; font-weight: 500; }
    .chip.on { background: color-mix(in srgb, var(--success-color, #4caf50) 20%, transparent); color: var(--success-color, #4caf50); }
    .chip.off { background: color-mix(in srgb, var(--secondary-text-color) 18%, transparent); color: var(--secondary-text-color); }
  `;
}

export const HouseloreManualCardEditor = makeEditor(() => [
  { name: "title", selector: { text: {} } },
  { name: "labels", selector: { label: { multiple: true } } },
  { name: "open", selector: { boolean: {} } },
]);
