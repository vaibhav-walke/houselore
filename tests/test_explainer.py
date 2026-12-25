"""Explaining automations from their real configuration. Plain pytest."""

from custom_components.houselore.explainer import Lookup, explain

NAMES = {
    "cover.garage_door": "Garage door",
    "person.vaibhav": "Vaibhav",
    "person.bhagyashri": "Bhagyashri",
    "zone.home": "Home",
    "script.notify_vaibhav": "Notify Vaibhav",
    "lock.front_door": "Front door lock",
    "climate.office": "Office heater",
    "input_boolean.vacation_mode": "Vacation mode",
}
WORDS = {("cover.garage_door", "open"): "open", ("lock.front_door", "unlocked"): "unlocked"}


def lk(lang="en"):
    return Lookup(
        name=lambda e: NAMES.get(e, e),
        state_word=lambda e, s: WORDS.get((e, s), s),
        unit=lambda e: "%" if "battery" in e else "",
        label=lambda label_id: label_id.replace("_", " ").capitalize(),
        lang=lang,
    )


def test_garage_left_open():
    out = explain(lk(), {
        "triggers": [{"trigger": "state", "entity_id": "cover.garage_door", "to": "open", "for": {"minutes": 10}}],
        "actions": [{"action": "script.notify_vaibhav", "data": {"message": "Garage open"}}],
    })
    assert out == {
        "when": ["Garage door becomes open for 10 minutes"],
        "only_if": [],
        "then": ["sends a message to Vaibhav"],
    }


def test_time_condition_and_heater():
    out = explain(lk(), {
        "triggers": [{"trigger": "time", "at": "20:00:00"}],
        "conditions": [{"condition": "state", "entity_id": "input_boolean.vacation_mode", "state": "off"}],
        "actions": [{"action": "climate.set_temperature", "target": {"entity_id": "climate.office"}, "data": {"temperature": 10}}],
    })
    assert out["when"] == ["every day at 20:00"]
    assert out["only_if"] == ["Vacation mode is off"]
    assert out["then"] == ["sets Office heater to 10°"]


def test_choose_options_become_lines_named_by_trigger():
    out = explain(lk(), {
        "triggers": [
            {"trigger": "state", "entity_id": "lock.front_door", "to": "unlocked", "for": "00:30:00", "id": "long"},
            {"trigger": "time", "at": "23:00:00", "id": "late"},
        ],
        "actions": [{"choose": [
            {"conditions": [{"condition": "trigger", "id": "long"}], "sequence": [{"action": "script.notify_vaibhav"}]},
            {"conditions": [{"condition": "trigger", "id": "late"}], "sequence": [{"action": "lock.lock", "target": {"entity_id": "lock.front_door"}}]},
        ]}],
    })
    assert out["then"] == [
        "After “Front door lock becomes unlocked for 30 minutes”: sends a message to Vaibhav",
        "After “every day at 23:00”: locks Front door lock",
    ]


def test_same_result_options_merge():
    option = {"conditions": [{"condition": "template", "value_template": "{{ x }}"}], "sequence": [{"action": "script.notify_vaibhav"}]}
    out = explain(lk(), {"triggers": [], "actions": [{"choose": [option, option]}]})
    assert out["then"] == ["sends a message to Vaibhav"]


def test_people_sun_and_labels():
    out = explain(lk(), {
        "triggers": [{"trigger": "state", "entity_id": ["person.vaibhav", "person.bhagyashri"], "to": "home"}],
        "conditions": [{"condition": "state", "entity_id": "sun.sun", "state": "below_horizon"}],
        "actions": [{"action": "light.turn_on", "target": {"label_id": "outdoor_lights"}}],
    })
    assert out["when"] == ["Vaibhav or Bhagyashri becomes home"]
    assert out["only_if"] == ["it is dark"]
    assert out["then"] == ["turns on Outdoor lights"]


def test_unknown_and_templates_never_guess_or_crash():
    out = explain(lk(), {
        "triggers": [{"trigger": "mqtt", "topic": "x"}, {"trigger": "template", "value_template": "{{ 1 }}"}],
        "actions": [
            {"delay": {"minutes": "{{ range(0, 21) | random }}"}},
            {"action": "fancy.thing"},
            {"variables": {"a": 1}},
        ],
    })
    assert out["when"] == ["something else happens", "a custom rule becomes true"]
    # A random wait is still a wait: say so without guessing how long (0.6).
    assert out["then"] == ["waits a while", "does something else"]


def test_norwegian():
    out = explain(lk("nb"), {
        "triggers": [{"trigger": "sun", "event": "sunset", "offset": "00:15:00"}],
        "actions": [{"action": "cover.close_cover", "target": {"entity_id": "cover.garage_door"}}],
    })
    assert out["when"] == ["15 minutter etter solnedgang"]
    assert out["then"] == ["lukker Garage door"]


def test_known_events_in_plain_words():
    out = explain(lk(), {
        "triggers": [{"trigger": "event", "event_type": "mobile_app_notification_action", "event_data": {"action": "LOCK"}}],
        "actions": [{"action": "lock.lock", "target": {"entity_id": "lock.front_door"}}],
    })
    assert out["when"] == ["someone taps a button in a phone message"]
    nb = explain(lk("nb"), {"triggers": [{"trigger": "event", "event_type": "mobile_app_notification_action"}]})
    assert nb["when"] == ["noen trykker på en knapp i en telefonmelding"]


def test_step_names_fill_only_the_gaps():
    out = explain(lk(), {
        "triggers": [{"trigger": "template", "value_template": "{{ x }}", "alias": "the car is almost empty"}],
        "conditions": [
            {"condition": "template", "value_template": "{{ y }}", "alias": "nobody tapped Keep open"},
            {"condition": "state", "entity_id": "input_boolean.vacation_mode", "state": "off", "alias": "ignored: explained already"},
        ],
        "actions": [
            {"wait_template": "{{ z }}", "alias": "the door has closed"},
            {"action": "fancy.thing", "alias": "flashes the hallway light"},
            {"variables": {"a": 1}, "alias": "set things up"},
        ],
    })
    assert out["when"] == ["the car is almost empty"]
    assert out["only_if"] == ["nobody tapped Keep open", "Vacation mode is off"]
    assert out["then"] == ["the door has closed", "flashes the hallway light"]


def test_purpose_specific_trigger_and_wait_timeout():
    out = explain(lk(), {
        "triggers": [{"trigger": "door.opened", "target": {"entity_id": "cover.garage_door"}, "options": {"for": {"minutes": 5}}}],
        "actions": [{"wait_for_trigger": [{"trigger": "state", "entity_id": "lock.front_door", "to": "unlocked"}], "timeout": {"minutes": 60}}],
    })
    assert out["when"] == ["Garage door has been open for 5 minutes"]
    assert out["then"] == ["waits up to 1 hour until Front door lock becomes unlocked"]
    assert explain(lk(), {"triggers": [{"trigger": "light.turned_on", "target": {"label_id": "outdoor_lights"}}]})["when"] == ["Outdoor lights turns on"]
