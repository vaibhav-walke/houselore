import { LitElement, css, html, nothing } from "lit";
import { Hass, TextKey, makeEditor, t } from "./common";

interface Finding {
  rule: string;
  translation_key: string;
  entity_id: string | null;
  url: string | null;
  placeholders: Record<string, string>;
}

interface Config {
  type: string;
  title?: string;
}

// The detail placeholder each rule carries, shown under the name.
const DETAIL: Record<string, string> = {
  description_numbers: "values",
  description_admin_words: "words",
  missing_entities: "entities",
  missing_entities_off: "entities",
  unnamed_steps: "count",
  description_unused_names: "names",
  dashboard_missing_entities: "entities",
  dashboard_text_numbers: "values",
};

const ICON: Record<string, string> = {
  description_numbers: "mdi:numeric",
  description_admin_words: "mdi:code-braces",
  missing_entities: "mdi:link-variant-off",
  missing_entities_off: "mdi:link-variant-off",
  unnamed_steps: "mdi:tag-text-outline",
  description_unused_names: "mdi:text-search",
  dashboard_missing_entities: "mdi:view-dashboard-outline",
  dashboard_text_numbers: "mdi:text-box-search-outline",
};

/** Houselore's Repairs warnings in one list, for admins. */
export class HouseloreChecksCard extends LitElement {
  static properties = { _findings: { state: true }, _error: { state: true } };

  private _hass?: Hass;
  private _config!: Config;
  private _findings?: Finding[];
  private _error?: TextKey;
  private _loadedAt = 0;

  static getStubConfig() {
    return {};
  }

  static getConfigElement() {
    return document.createElement("houselore-checks-card-editor");
  }

  setConfig(config: Config) {
    this._config = config;
    this._loadedAt = 0;
  }

  set hass(hass: Hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || Date.now() - this._loadedAt > 60_000) this._load();
  }

  getCardSize() {
    return 3;
  }

  private async _load() {
    if (!this._hass) return;
    this._loadedAt = Date.now();
    if (this._hass.user && !this._hass.user.is_admin) {
      this._error = "checks_admin_only";
      return;
    }
    try {
      const res = await this._hass.callWS<{ enabled: boolean; findings: Record<string, Finding> }>({
        type: "houselore/checks",
      });
      if (!res.enabled) {
        this._error = "checks_disabled";
        return;
      }
      this._findings = Object.values(res.findings).sort(
        (a, b) => a.rule.localeCompare(b.rule) || (a.placeholders.name || "").localeCompare(b.placeholders.name || ""),
      );
      this._error = undefined;
    } catch (err) {
      this._error = "checks_admin_only";
    }
  }

  render() {
    const hass = this._hass;
    return html`<ha-card>
      ${this._config.title === "" ? nothing : html`<h2 class="hl-title">${this._config.title ?? t(hass, "checks_title")}</h2>`}
      <div class="body">
        ${this._error
          ? html`<p class="muted">${t(hass, this._error)}</p>`
          : !this._findings
            ? nothing
            : this._findings.length === 0
              ? html`<p class="ok"><ha-icon .icon=${"mdi:check-circle-outline"}></ha-icon>${t(hass, "checks_none")}</p>`
              : this._findings.map((f) => this._row(f))}
      </div>
    </ha-card>`;
  }

  private _row(f: Finding) {
    const hass = this._hass;
    const key = `rule_${f.translation_key}` as TextKey;
    const detail = f.placeholders[DETAIL[f.translation_key] ?? ""];
    const body = html`<span class="icon"><ha-icon .icon=${ICON[f.translation_key] ?? "mdi:alert-outline"}></ha-icon></span>
      <span class="text">
        <span class="name">${f.placeholders.name}</span>
        <span class="rule">${t(hass, key) ?? f.rule}${detail ? html`: <b>${detail}</b>` : nothing}</span>
      </span>
      ${f.url ? html`<ha-icon class="chev" .icon=${"mdi:chevron-right"}></ha-icon>` : nothing}`;
    return f.url
      ? html`<a class="row" href=${f.url} @click=${(ev: Event) => this._open(ev, f.url!)}>${body}</a>`
      : html`<div class="row">${body}</div>`;
  }

  /** Navigate inside Home Assistant instead of reloading the page. */
  private _open(ev: Event, url: string) {
    ev.preventDefault();
    history.pushState(null, "", url);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  static styles = css`
    .hl-title { font-size: 20px; font-weight: 500; color: var(--primary-text-color); padding: 16px 16px 8px; margin: 0; letter-spacing: 0; }
    .body { padding: 0 16px 12px; }
    .muted { color: var(--secondary-text-color); margin: 4px 0 8px; }
    .ok { display: flex; align-items: center; gap: 8px; color: var(--success-color, #4caf50); margin: 4px 0 8px; }
    .row { display: flex; align-items: center; gap: 12px; padding: 8px 0; text-decoration: none; color: inherit;
      border-top: 1px solid var(--divider-color); }
    .row:first-child { border-top: none; }
    a.row:focus-visible { outline: 2px solid var(--primary-color); border-radius: 8px; }
    .icon { width: 32px; height: 32px; border-radius: 50%; flex: none; display: grid; place-items: center;
      color: var(--warning-color, #ff9800); background: color-mix(in srgb, var(--warning-color, #ff9800) 16%, transparent);
      --mdc-icon-size: 18px; }
    .text { flex: 1; display: flex; flex-direction: column; min-width: 0; }
    .name { font-weight: 500; color: var(--primary-text-color); }
    .rule { font-size: 13px; color: var(--secondary-text-color); overflow-wrap: anywhere; }
    .chev { color: var(--secondary-text-color); }
  `;
}

export const HouseloreChecksCardEditor = makeEditor(() => [{ name: "title", selector: { text: {} } }]);
