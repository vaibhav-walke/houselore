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
    empty_manual: "No topics yet. Give your automations a description and a label.",
    empty_diary: "Nothing happened on this day.",
    by: "by",
    not_loaded: "Houselore is not set up. Add it under Settings → Devices & services.",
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
    empty_manual: "Ingen emner ennå. Gi automasjonene en beskrivelse og en etikett.",
    empty_diary: "Ingenting skjedde denne dagen.",
    by: "av",
    not_loaded: "Houselore er ikke satt opp. Legg det til under Innstillinger → Enheter og tjenester.",
  },
};

export type TextKey = keyof typeof TEXT.en;

export const lang = (hass?: Hass): "en" | "nb" => {
  const l = (hass?.locale?.language || hass?.language || "en").toLowerCase();
  return l.startsWith("nb") || l.startsWith("no") || l.startsWith("nn") ? "nb" : "en";
};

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
