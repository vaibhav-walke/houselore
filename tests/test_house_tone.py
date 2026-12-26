"""0.9: the house voice rewords, never changes facts."""

import re

import pytest

from custom_components.houselore.explainer import Lookup, explain

NAMES = {
    "binary_sensor.back_door": "Back door",
    "cover.garage_door": "Garage door",
    "script.notify_robin": "Notify Robin",
    "light.porch": "Porch light",
    "lock.front": "Front lock",
    "input_number.door_alert_minutes": "Door alert minutes",
}

CONFIGS = [
    {"triggers": [{"trigger": "state", "entity_id": "binary_sensor.back_door", "from": "off", "to": "on", "for": {"minutes": 10}}],
     "actions": [{"action": "script.notify_robin"}]},
    {"triggers": [{"trigger": "time", "at": "23:00:00"}],
     "conditions": [{"condition": "state", "entity_id": "lock.front", "state": "unlocked"}],
     "actions": [{"action": "lock.lock", "target": {"entity_id": "lock.front"}}, {"delay": {"seconds": 8}}, {"action": "script.notify_robin"}]},
    {"triggers": [{"trigger": "sun", "event": "sunset", "offset": "-01:00:00"}],
     "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.porch"}},
                 {"if": [{"condition": "state", "entity_id": "cover.garage_door", "state": "closed"}], "then": [],
                  "else": [{"action": "cover.close_cover", "target": {"entity_id": "cover.garage_door"}}]}]},
    {"triggers": [{"trigger": "state", "entity_id": "binary_sensor.back_door", "to": "on",
                   "for": {"minutes": "{{ states('input_number.door_alert_minutes') | int }}"}}],
     "actions": [{"action": "script.notify_robin"}]},
]


def lk(lang, tone):
    return Lookup(name=lambda e: NAMES.get(e, e), state=lambda e: "10" if e.startswith("input_number") else None,
                  lang=lang, tone=tone)


def _facts(text: str) -> list[str]:
    """Names, numbers and clock times: what a voice may never change."""
    names = [n for n in NAMES.values() if n in text]
    numbers = re.findall(r"\d+(?:[.:]\d+)?", text)
    return sorted(names + numbers)


@pytest.mark.parametrize("lang", ["en", "nb"])
@pytest.mark.parametrize("config", CONFIGS)
def test_house_voice_keeps_every_fact(lang, config):
    plain = explain(lk(lang, "plain"), config)
    house = explain(lk(lang, "house"), config)
    for part in ("when", "only_if", "then"):
        assert _facts(" | ".join(plain[part])) == _facts(" | ".join(house[part])), part
    # The summary is built only from those lines, so it has exactly their facts.
    all_lines = " | ".join(house["when"] + house["only_if"] + house["then"])
    assert _facts(house["summary"]) == _facts(all_lines)
    assert "summary" not in plain


def test_house_voice_reads_like_the_house():
    out = explain(lk("en", "house"), CONFIGS[0])
    assert out["then"] == ["I message Robin"]
    assert out["summary"] == "If Back door goes from off to on for 10 minutes, I message Robin."


def test_routine_summary_and_norwegian():
    out = explain(lk("en", "house"), {"actions": [{"action": "light.turn_on", "target": {"entity_id": "light.porch"}}]})
    assert out["summary"] == "When you start this, I turn on Porch light."
    nb = explain(lk("nb", "house"), CONFIGS[0])
    assert nb["summary"] == "Hvis Back door går fra off til on i 10 minutter: jeg sender en melding til Robin."


def test_languages_without_a_house_voice_stay_plain():
    de_plain = explain(lk("de", "plain"), CONFIGS[0])
    de_house = explain(lk("de", "house"), CONFIGS[0])
    assert de_plain == de_house


def test_long_automations_get_no_summary():
    config = {"triggers": [{"trigger": "time", "at": "07:00:00"}],
              "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.porch"}}] * 1
              + [{"delay": {"seconds": n}} for n in (1, 2, 3, 4)]}
    assert explain(lk("en", "house"), config)["summary"] is None
