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
        if "." in path.stem:
            continue  # a tone file (<lang>.<tone>.json), checked below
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


def test_tone_files_fit_their_language() -> None:
    """A tone only rewords: known keys, the same {placeholders} as the plain sentence."""
    tones = list(PHRASES.glob("*.*.json"))
    assert tones, "no tone files found"
    for path in tones:
        lang = path.stem.split(".")[0]
        plain = {**_load(PHRASES / "en.json"), **_load(PHRASES / f"{lang}.json")}
        tone_only = {"summary", "summary_only", "summary_routine", "summary_time", "summary_time_only", "then_join"}
        for key, value in _load(path).items():
            if key in tone_only:
                continue
            assert key in plain, f"{path.name}: unknown key {key}"
            assert _slots(value) == _slots(plain[key]), f"{path.name}: {key} placeholders"
        for key in tone_only:
            assert key in _load(path), f"{path.name}: missing {key}"


def test_same_languages_everywhere() -> None:
    names = [{p.stem for p in folder.glob("*.json") if "." not in p.stem} for folder in (PHRASES, CARDS, TRANSLATIONS)]
    assert names[0] == names[1] == names[2]


def test_icon_words_are_valid_patterns() -> None:
    for path in PHRASES.glob("*.json"):
        for icon, words in _load(path).get("icon_words", {}).items():
            assert icon.startswith("mdi:")
            for word in words:
                re.compile(word)
