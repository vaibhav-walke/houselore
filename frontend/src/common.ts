// Shared helpers for the Houselore cards.

export interface Hass {
  callWS<T>(msg: Record<string, unknown>): Promise<T>;
  callService(domain: string, service: string, data?: Record<string, unknown>): Promise<unknown>;
  user?: { is_admin?: boolean };
  config?: { location_name?: string };
  connection: {
    subscribeMessage<T>(cb: (msg: T) => void, msg: Record<string, unknown>): Promise<() => void>;
  };
  locale?: { language?: string; time_format?: "12" | "24" | "language" | "system" };
  language?: string;
}

import da from "./lang/da.json";
import de from "./lang/de.json";
import en from "./lang/en.json";
import es from "./lang/es.json";
import fr from "./lang/fr.json";
import nb from "./lang/nb.json";
import nl from "./lang/nl.json";
import sv from "./lang/sv.json";

// One file per language in src/lang/. A key a language lacks falls back to English.
export type TextKey = keyof typeof en;
type Texts = Partial<Record<TextKey, string>>;
const TEXT: Record<string, Texts> = { da, de, en, es, fr, nb, nl, sv };

export const lang = (hass?: Hass): string => {
  let l = (hass?.locale?.language || hass?.language || "en").toLowerCase().replace("_", "-");
  if (l.startsWith("no") || l.startsWith("nn")) l = "nb";
  if (TEXT[l]) return l;
  const base = l.split("-")[0];
  return TEXT[base] ? base : "en";
};

/** The user's Home Assistant language, for words the server translates. */
export const haLanguage = (hass?: Hass): string | undefined => hass?.locale?.language || hass?.language;

export const t = (hass: Hass | undefined, key: TextKey): string => TEXT[lang(hass)][key] ?? en[key];

const locale = (hass?: Hass) => (lang(hass) === "nb" ? "nb-NO" : hass?.locale?.language || "en");

/** Follows the user's Home Assistant time format (12/24 h), not the browser's. */
const hour12 = (hass?: Hass): boolean | undefined => {
  const f = hass?.locale?.time_format;
  if (f === "24") return false;
  if (f === "12") return true;
  if (f === "system") return undefined;
  return undefined;
};

export const clock = (hass: Hass | undefined, when: string | number | Date): string => {
  const h12 = hass?.locale?.time_format === "system" ? undefined : hour12(hass);
  const loc = hass?.locale?.time_format === "system" ? undefined : locale(hass);
  return new Date(when).toLocaleTimeString(loc, { hour: "2-digit", minute: "2-digit", hour12: h12 });
};

/** "20:00" today, "Yesterday 20:00", or "Mon 20:00" within a week, else a date. */
export const when = (hass: Hass | undefined, iso: string | null | undefined): string => {
  if (!iso) return t(hass, "never");
  const d = new Date(iso);
  const today = new Date();
  const day = (x: Date) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diff = Math.round((day(d) - day(today)) / 864e5);
  if (diff === 0) return clock(hass, d);
  if (diff === -1) return `${t(hass, "yesterday")} ${clock(hass, d)}`;
  if (Math.abs(diff) < 7)
    return `${d.toLocaleDateString(locale(hass), { weekday: "short" })} ${clock(hass, d)}`;
  return d.toLocaleDateString(locale(hass), { day: "numeric", month: "short" });
};

export const dayLabel = (hass: Hass | undefined, iso: string): string => {
  const [y, m, dd] = iso.split("-").map(Number);
  const d = new Date(y, m - 1, dd);
  const now = new Date();
  const diff = Math.round(
    (d.getTime() - new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()) / 864e5,
  );
  if (diff === 0) return t(hass, "today");
  if (diff === -1) return t(hass, "yesterday");
  return d.toLocaleDateString(locale(hass), { weekday: "short", day: "numeric" });
};

/** Small config editor built on Home Assistant's own ha-form. */
export const makeEditor = (schema: (hass?: Hass) => Record<string, unknown>[]) =>
  class extends HTMLElement {
    private _hass?: Hass;
    private _config: Record<string, unknown> = {};
    private _form?: HTMLElement & Record<string, unknown>;

    setConfig(config: Record<string, unknown>) {
      this._config = config;
      this._render();
    }

    set hass(hass: Hass) {
      this._hass = hass;
      this._render();
    }

    private _render() {
      if (!this._form) {
        this._form = document.createElement("ha-form") as HTMLElement & Record<string, unknown>;
        this._form.addEventListener("value-changed", (ev: Event) => {
          const value = (ev as CustomEvent).detail.value as Record<string, unknown>;
          const config = { ...this._config, ...value };
          for (const key of Object.keys(config)) {
            const v = config[key];
            if (key !== "title" && (v === undefined || v === "" || (Array.isArray(v) && v.length === 0)))
              delete config[key];
          }
          this._config = config;
          this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
        });
        this.appendChild(this._form);
      }
      this._form.hass = this._hass;
      this._form.data = this._config;
      this._form.schema = schema(this._hass);
      this._form.computeLabel = (s: { name: TextKey; label?: string }) => s.label ?? t(this._hass, s.name);
    }
  };
