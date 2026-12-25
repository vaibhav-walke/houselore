import { HouseloreChecksCard, HouseloreChecksCardEditor } from "./checks-card";
import { HouseloreDiaryCard, HouseloreDiaryCardEditor } from "./diary-card";
import { HouseloreManualCard, HouseloreManualCardEditor } from "./manual-card";

declare global {
  interface Window {
    customCards?: { type: string; name: string; description: string; preview?: boolean }[];
  }
}

const cards: [string, CustomElementConstructor, string, string][] = [
  ["houselore-manual-card", HouseloreManualCard, "Houselore manual", "What your automations do, in plain words"],
  ["houselore-diary-card", HouseloreDiaryCard, "Houselore diary", "What the house did, day by day"],
  ["houselore-checks-card", HouseloreChecksCard, "Houselore checks", "Houselore's warnings in one list (admins)"],
];

for (const [tag, cls] of [
  ["houselore-manual-card-editor", HouseloreManualCardEditor],
  ["houselore-diary-card-editor", HouseloreDiaryCardEditor],
  ["houselore-checks-card-editor", HouseloreChecksCardEditor],
] as [string, CustomElementConstructor][]) {
  if (!customElements.get(tag)) customElements.define(tag, cls);
}

window.customCards = window.customCards || [];
for (const [tag, cls, name, description] of cards) {
  if (!customElements.get(tag)) customElements.define(tag, cls);
  if (!window.customCards.some((c) => c.type === tag))
    window.customCards.push({ type: tag, name, description, preview: true });
}

console.info("%c HOUSELORE %c v0.7.0 ", "background:#378ADD;color:#fff", "");
