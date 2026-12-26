"""Phrase files: one JSON file per language in phrases/.

English is complete; any key a language file lacks falls back to English, so a
half-done translation still reads well. Files are read once, when the module is
imported (Home Assistant imports integrations outside the event loop).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PHRASE_DIR = Path(__file__).parent / "phrases"
FALLBACK = "en"


def _read(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def load_all(directory: Path = PHRASE_DIR) -> dict[str, dict[str, Any]]:
    """Every language in the folder, each filled up with English."""
    raw = {path.stem: _read(path) for path in sorted(directory.glob("*.json")) if "." not in path.stem}
    base = raw[FALLBACK]
    return {lang: {**base, **texts} for lang, texts in raw.items()}


def load_tones(plain: dict[str, dict[str, Any]], directory: Path = PHRASE_DIR) -> dict[tuple[str, str], dict[str, Any]]:
    """Tones ("house": the house speaks for itself) as <lang>.<tone>.json over that language.

    A sentence a tone file lacks stays in the language's plain wording, never
    in another language. A language without the tone file simply stays plain.
    """
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for path in sorted(directory.glob("*.*.json")):
        lang, tone = path.stem.split(".", 1)
        if lang in plain:
            out[(lang, tone)] = {**plain[lang], **_read(path)}
    return out


T: dict[str, dict[str, Any]] = load_all()
TONES: dict[tuple[str, str], dict[str, Any]] = load_tones(T)
LANGUAGES: tuple[str, ...] = tuple(sorted(T))
TONE_NAMES: tuple[str, ...] = ("plain", *sorted({tone for _, tone in TONES}))


def phrases_for(lang: str, tone: str = "plain") -> dict[str, Any]:
    """The sentences for a language and tone (plain when the tone isn't there)."""
    return TONES.get((lang, tone)) or T.get(lang, T[FALLBACK])


def icon_keywords() -> list[tuple[str, str]]:
    """Icon word lists of all languages merged, in the English file's order.

    The diary picks an icon from a line's words whatever language the line is
    in, because a house often mixes languages in its names.
    """
    order = list(_read(PHRASE_DIR / f"{FALLBACK}.json")["icon_words"])
    words: dict[str, list[str]] = {icon: [] for icon in order}
    for lang in LANGUAGES:
        for icon, items in _read(PHRASE_DIR / f"{lang}.json").get("icon_words", {}).items():
            bucket = words.setdefault(icon, [])
            bucket.extend(w for w in items if w not in bucket)
    return [("|".join(items), icon) for icon, items in words.items() if items]
