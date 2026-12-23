// Houselore card bundle. Built from frontend/src by `npm run build`.
// v0.0.1 placeholder: registers the two card names so dashboards can
// already reference them; the real cards land in v0.1.
const placeholder = (name, label) =>
  class extends HTMLElement {
    setConfig(config) {
      this._config = config;
    }
    set hass(_hass) {
      if (this.shadowRoot) return;
      this.attachShadow({ mode: "open" }).innerHTML = `
        <ha-card header="${label}">
          <div style="padding:0 16px 16px;color:var(--secondary-text-color)">
            Coming in Houselore v0.1.
          </div>
        </ha-card>`;
    }
    getCardSize() {
      return 2;
    }
  };

for (const [name, label] of [
  ["houselore-manual-card", "Houselore manual"],
  ["houselore-diary-card", "Houselore diary"],
]) {
  if (!customElements.get(name)) customElements.define(name, placeholder(name, label));
  window.customCards = window.customCards || [];
  window.customCards.push({ type: name, name: label, description: "Houselore" });
}
