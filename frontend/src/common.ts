// Shared helpers for the Houselore cards.

export interface Hass {
  callWS<T>(msg: Record<string, unknown>): Promise<T>;
  connection: {
    subscribeMessage<T>(cb: (msg: T) => void, msg: Record<string, unknown>): Promise<() => void>;
  };
  locale?: { language?: string; time_format?: "12" | "24" | "language" | "system" };
  language?: string;
}

const TEXT = {
  en: {
    manual: "How the house works",
    diary: "What the house did",
    on: "On",
    off: "Off",
    last: "Last",
    next: "Next check",
    never: "not yet",
    today: "Today",
    yesterday: "Yesterday",
    empty_manual: "No topics yet. Add a label to some automations (Settings → Automations → ⋮ → Labels); each label becomes a topic.",
    empty_diary: "Nothing happened on this day.",
    by: "by",
    not_loaded: "Houselore is not set up. Add it under Settings → Devices & services.",
    last_did: "Last did",
    actual: "What it actually does",
    from_setup: "Explained from the setup",
    when_h: "When",
    only_if_h: "Only if",
    then_h: "Then",
    why: "Why",
    by_hand: "Done by",
    no_cause: "No automation or person was recorded for this line.",
    no_description: "This automation has no description yet.",
    title: "Title (empty hides it)",
    labels: "Only these labels (empty = all)",
    open: "Start with all topics open",
    max_height: "Height before it scrolls (e.g. 320px)",
  },
  nb: {
    manual: "Slik fungerer huset",
    diary: "Hva huset gjorde",
    on: "På",
    off: "Av",
    last: "Sist",
    next: "Neste sjekk",
    never: "ikke ennå",
    today: "I dag",
    yesterday: "I går",
    empty_manual: "Ingen emner ennå. Gi noen automasjoner en etikett (Innstillinger → Automasjoner → ⋮ → Etiketter); hver etikett blir et emne.",
    empty_diary: "Ingenting skjedde denne dagen.",
    by: "av",
    not_loaded: "Houselore er ikke satt opp. Legg det til under Innstillinger → Enheter og tjenester.",
    last_did: "Sist gjort",
    actual: "Hva den faktisk gjør",
    from_setup: "Forklart ut fra oppsettet",
    when_h: "Når",
    only_if_h: "Bare hvis",
    then_h: "Så",
    why: "Hvorfor",
    by_hand: "Gjort av",
    no_cause: "Ingen automasjon eller person ble registrert for denne linjen.",
    no_description: "Denne automasjonen har ingen beskrivelse ennå.",
    title: "Tittel (tom skjuler den)",
    labels: "Bare disse etikettene (tom = alle)",
    open: "Start med alle emner åpne",
    max_height: "Høyde før den ruller (f.eks. 320px)",
  },
};

export type TextKey = keyof typeof TEXT.en;

export const lang = (hass?: Hass): "en" | "nb" => {
  const l = (hass?.locale?.language || hass?.language || "en").toLowerCase();
  return l.startsWith("nb") || l.startsWith("no") || l.startsWith("nn") ? "nb" : "en";
};

/** The user's Home Assistant language, for words the server translates. */
export const haLanguage = (hass?: Hass): string | undefined => hass?.locale?.language || hass?.language;

export const t = (hass: Hass | undefined, key: TextKey): string => TEXT[lang(hass)][key];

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
      this._form.computeLabel = (s: { name: TextKey }) => t(this._hass, s.name);
    }
  };
