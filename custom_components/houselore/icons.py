"""Pick an icon for a diary line. Free of Home Assistant imports so it is easy to test."""

from __future__ import annotations

import re

# Checked in order; the first word found in the line's name wins, then its message.
KEYWORDS: list[tuple[str, str]] = [
    (r"heater|heating|radiator|ovn|varme", "mdi:radiator"),
    (r"garage|garasje", "mdi:garage"),
    (r"\block|lås", "mdi:lock"),
    (r"door|dør", "mdi:door"),
    (r"window|vindu", "mdi:window-closed-variant"),
    (r"stairs?|trapp", "mdi:stairs"),
    (r"lamp|light|lys|lampe", "mdi:lightbulb"),
    (r"vacation|holiday|ferie", "mdi:airplane"),
    (r"wash|dryer|laundry|vask|tørk", "mdi:washing-machine"),
    (r"tesla|\bcar\b|charg|\bbil\b|lading|lader", "mdi:car-electric"),
    (r"vacuum|robot|støvsug", "mdi:robot-vacuum"),
    (r"mower|lawn|gress|klipp", "mdi:robot-mower"),
    (r"camera|kamera", "mdi:cctv"),
    (r"smoke|røyk|fire|brann", "mdi:smoke-detector"),
    (r"leak|water|lekk|vann", "mdi:water-alert"),
    (r"radon|co2|\bair\b|luft", "mdi:air-filter"),
    (r"power|electric|energy|strøm|kwh", "mdi:flash"),
    (r"tablet|screen|skjerm", "mdi:tablet"),
    (r"good night|god natt|bedtime|night", "mdi:weather-night"),
    (r"update|oppdater", "mdi:update"),
    (r"backup", "mdi:cloud-check"),
]
# No word boundary by default, so Norwegian compounds match ("kontorovn").
_COMPILED = [(re.compile(words, re.IGNORECASE), icon) for words, icon in KEYWORDS]

# Entities that many different lines are written against say nothing about the line.
SHARED_DOMAINS = {"input_button", "input_text", "input_boolean", "script", "automation"}


def pick_icon(
    name: str,
    message: str,
    entity_icon: str | None = None,
    entity_domain: str | None = None,
    cause_type: str | None = None,
) -> str:
    """The most telling icon for a line."""
    if entity_icon and entity_domain not in SHARED_DOMAINS:
        return entity_icon
    for text in (name, message):
        for pattern, icon in _COMPILED:
            if pattern.search(text or ""):
                return icon
    if cause_type == "user":
        return "mdi:account"
    if cause_type == "automation":
        return "mdi:robot-happy-outline"
    return "mdi:information-outline"
