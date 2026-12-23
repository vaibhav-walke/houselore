"""Pick an icon for a diary line. Free of Home Assistant imports so it is easy to test."""

from __future__ import annotations

import re

from .phrases import icon_keywords

# Checked in order; the first word found in the line's name wins, then its message.
KEYWORDS: list[tuple[str, str]] = icon_keywords()  # phrases/<lang>.json, "icon_words"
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
