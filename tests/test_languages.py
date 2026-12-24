"""Every language file must fit the English one: same keys, same {placeholders}."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PHRASES = ROOT / "custom_components/houselore/phrases"
CARDS = ROOT / "frontend/src/lang"
TRANSLATIONS = ROOT / "custom_components/houselore/translations"
_SLOT = re.compile(r"\{(\w+)\}")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _slots(value) -> set[str]:
    if isinstance(value, list):
        return set().union(*(_slots(v) for v in value)) if value else set()
    if isinstance(value, dict):
        return set().union(*(_slots(v) for v in value.values())) if value else set()
    return set(_SLOT.findall(str(value)))


def _flat(d: dict, prefix: str = "") -> dict:
    out = {}
    for key, value in d.items():
        if isinstance(value, dict):
            out.update(_flat(value, f"{prefix}{key}."))
        else:
            out[f"{prefix}{key}"] = value
    return out


@pytest.mark.parametrize("folder", [PHRASES, CARDS, TRANSLATIONS], ids=["phrases", "cards", "ha"])
def test_same_keys_and_placeholders(folder: Path) -> None:
    english = _load(folder / "en.json")
    if folder is not PHRASES:
        english = _flat(english)
    for path in folder.glob("*.json"):
        other = _load(path)
        if folder is not PHRASES:
            other = _flat(other)
        for key, value in english.items():
            if key == "icon_words":
                continue
            assert key in other, f"{path.name}: missing {key}"
            assert _slots(other[key]) == _slots(value), f"{path.name}: {key} placeholders"
            if isinstance(value, list):
                assert len(other[key]) == len(value), f"{path.name}: {key} length"
        assert not set(other) - set(english), f"{path.name}: unknown keys {set(other) - set(english)}"


def test_same_languages_everywhere() -> None:
    names = [{p.stem for p in folder.glob("*.json")} for folder in (PHRASES, CARDS, TRANSLATIONS)]
    assert names[0] == names[1] == names[2]


def test_icon_words_are_valid_patterns() -> None:
    for path in PHRASES.glob("*.json"):
        for icon, words in _load(path).get("icon_words", {}).items():
            assert icon.startswith("mdi:")
            for word in words:
                re.compile(word)
