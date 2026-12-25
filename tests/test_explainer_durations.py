"""0.6: waiting times from settings, attribute triggers, full lists, event names."""

from custom_components.houselore.explainer import Lookup, explain

NAMES = {
    "binary_sensor.back_door": "Back door",
    "binary_sensor.side_door": "Side door",
    "input_number.door_alert_minutes": "Door alert minutes",
    "input_number.porch_delay": "Porch delay",
    "climate.study": "Study heater",
    "climate.den": "Den heater",
    "sensor.attic_battery": "Attic sensor battery",
    "sensor.cellar_battery": "Cellar sensor battery",
    "sensor.shed_battery": "Shed sensor battery",
    "sensor.loft_battery": "Loft sensor battery",
    "script.notify_owner": "Notify Robin",
}
STATES = {"input_number.door_alert_minutes": "10.0", "input_number.porch_delay": "90"}
UNITS = {"input_number.porch_delay": "s"}


def lk(lang="en", states=None):
    states = STATES if states is None else states
    return Lookup(
        name=lambda e: NAMES.get(e, e),
        unit=lambda e: UNITS.get(e, "%" if "battery" in e else ""),
        state=lambda e: states.get(e),
        lang=lang,
    )


TEMPLATE_MINUTES = {"minutes": "{{ states('input_number.door_alert_minutes') | int(10) }}"}


def _door(for_value):
    return {"triggers": [{"trigger": "state", "entity_id": "binary_sensor.back_door", "from": "off", "to": "on", "for": for_value}]}


def test_template_duration_names_the_setting_and_its_value():
    when = explain(lk(), _door(TEMPLATE_MINUTES))["when"]
    assert when == ["Back door goes from off to on for the time set in “Door alert minutes” (now 10 minutes)"]


def test_template_duration_never_disappears():
    """Any template in `for` still says something about waiting."""
    when = explain(lk(), _door({"minutes": "{{ 5 + 5 }}"}))["when"][0]
    assert when.endswith("for a while")
    when = explain(lk(), _door("{{ states('input_number.door_alert_minutes') | int * states('sensor.x') | int }}"))["when"][0]
    assert when.endswith("for a while")


def test_template_duration_without_a_current_value():
    when = explain(lk(states={}), _door(TEMPLATE_MINUTES))["when"][0]
    assert when.endswith("for the time set in “Door alert minutes”")


def test_template_duration_uses_the_settings_unit():
    """A whole-duration template takes its unit from the setting (here seconds)."""
    when = explain(lk(), _door("{{ states('input_number.porch_delay') }}"))["when"][0]
    assert when.endswith("(now 1.5 minutes)")


def test_two_triggers_with_and_without_wait_read_differently():
    out = explain(lk(), {"triggers": [
        {"trigger": "state", "entity_id": "binary_sensor.back_door", "to": "on"},
        {"trigger": "state", "entity_id": "binary_sensor.back_door", "to": "on", "for": TEMPLATE_MINUTES},
    ]})
    assert len(out["when"]) == 2


def test_template_duration_in_other_languages():
    when = explain(lk("nb"), _door(TEMPLATE_MINUTES))["when"][0]
    assert "«Door alert minutes»" in when and "10 minutter" in when


def test_purpose_trigger_with_template_duration():
    out = explain(lk(), {"triggers": [{
        "trigger": "door.opened",
        "target": {"entity_id": ["binary_sensor.back_door"]},
        "options": {"for": TEMPLATE_MINUTES},
    }]})
    assert "Door alert minutes" in out["when"][0] and "10 minutes" in out["when"][0]


def test_delay_from_a_setting():
    out = explain(lk(), {"triggers": [], "actions": [{"delay": "{{ states('input_number.porch_delay') }}"}]})
    assert out["then"] == ["waits for the time set in “Porch delay” (now 1.5 minutes)"]


def test_numeric_attribute_trigger():
    out = explain(lk(), {"triggers": [{
        "trigger": "numeric_state", "entity_id": "climate.study", "attribute": "current_temperature",
        "below": 8, "for": {"minutes": 30},
    }]})
    assert out["when"] == ["Study heater's temperature goes below 8° for 30 minutes"]


def test_numeric_attribute_condition_and_unknown_attribute():
    out = explain(lk(), {"triggers": [], "conditions": [
        {"condition": "numeric_state", "entity_id": "climate.den", "attribute": "current_temperature", "above": 18},
        {"condition": "numeric_state", "entity_id": "climate.den", "attribute": "fan_speed_level", "above": 2},
    ]})
    assert out["only_if"] == ["Den heater's temperature is above 18°", "Den heater's fan speed level is above 2"]


def test_numeric_attribute_in_norwegian():
    out = explain(lk("nb"), {"triggers": [{
        "trigger": "numeric_state", "entity_id": "climate.study", "attribute": "current_temperature", "below": 8,
    }]})
    assert out["when"] == ["temperaturen på Study heater går under 8°"]


def test_numeric_trigger_names_every_entity():
    out = explain(lk(), {"triggers": [{
        "trigger": "numeric_state",
        "entity_id": ["sensor.attic_battery", "sensor.cellar_battery"],
        "below": 15,
    }]})
    assert out["when"] == ["Attic sensor battery or Cellar sensor battery goes below 15 %"]
    out = explain(lk(), {"triggers": [{
        "trigger": "numeric_state",
        "entity_id": ["sensor.attic_battery", "sensor.cellar_battery", "sensor.shed_battery", "sensor.loft_battery"],
        "below": 15,
    }]})
    assert out["when"] == ["Attic sensor battery, Cellar sensor battery and 2 more goes below 15 %"]


def test_event_trigger_uses_its_own_name():
    out = explain(lk(), {"triggers": [
        {"trigger": "event", "event_type": "mobile_app_notification_action", "event_data": {"action": "OPEN"}, "alias": "Robin taps Open the gate"},
        {"trigger": "event", "event_type": "mobile_app_notification_action"},
    ]})
    assert out["when"] == ["Robin taps Open the gate", "someone taps a button in a phone message"]


def test_if_with_only_an_else_reads_as_unless():
    out = explain(lk(), {"triggers": [], "actions": [{
        "if": [{"condition": "state", "entity_id": "binary_sensor.back_door", "state": "off"}],
        "then": [],
        "else": [{"action": "script.notify_owner"}],
    }]})
    assert out["then"] == ["unless Back door is off: sends a message to Robin"]
