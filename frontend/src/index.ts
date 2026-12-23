import { HouseloreDiaryCard } from "./diary-card";
import { HouseloreManualCard } from "./manual-card";

declare global {
  interface Window {
    customCards?: { type: string; name: string; description: string; preview?: boolean }[];
  }
}

const cards: [string, CustomElementConstructor, string, string][] = [
  ["houselore-manual-card", HouseloreManualCard, "Houselore manual", "What your automations do, in plain words"],
  ["houselore-diary-card", HouseloreDiaryCard, "Houselore diary", "What the house did, day by day"],
];

window.customCards = window.customCards || [];
for (const [tag, cls, name, description] of cards) {
  if (!customElements.get(tag)) customElements.define(tag, cls);
  if (!window.customCards.some((c) => c.type === tag))
    window.customCards.push({ type: tag, name, description, preview: true });
}

console.info("%c HOUSELORE %c v0.1.1 ", "background:#378ADD;color:#fff", "");
