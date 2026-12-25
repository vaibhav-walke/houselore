"""Checker rules. Plain pytest."""

from custom_components.houselore.checks import (
    RULE_ADMIN_WORDS,
    RULE_MISSING,
    RULE_NUMBERS,
    RULE_UNNAMED,
    check_admin_words,
    check_missing,
    check_numbers,
    run_checks,
)
from custom_components.houselore.explainer import Lookup

OFFICE = {
    "triggers": [{"trigger": "time", "at": "20:00:00"}],
    "actions": [{"action": "climate.set_temperature", "target": {"entity_id": "climate.office"}, "data": {"temperature": 10}}],
}


def test_numbers_that_match_the_setup_pass():
    assert check_numbers("Every evening at 20:00 the office goes back to 10°.", OFFICE) is None


def test_out_of_date_number_is_flagged():
    assert check_numbers("Every evening at 20:00 the office goes back to 7°.", OFFICE) == {"values": "7"}


def test_durations_match_in_any_unit():
    config = {"triggers": [{"trigger": "state", "entity_id": "cover.garage", "to": "open", "for": {"minutes": 10}},
                           {"trigger": "template", "value_template": "{{ (now() - x).total_seconds() > 1800 }}"}]}
    assert check_numbers("After 10 minutes, and again after 30 minutes.", config) is None


def test_dates_and_years_are_ignored():
    assert check_numbers("Added 2026-12-18. Changed on 16 Dec 2026 at 20:00.", OFFICE) is None


def test_admin_words_in_family_text():
    assert check_admin_words("Turns on light.stairs_light at sunset.") == {"words": "light.stairs_light"}
    assert check_admin_words("Uses {{ states('x') }}") == {"words": "template/YAML"}
    assert check_admin_words("Turns on the stairs light at sunset.") is None


def test_missing_entities():
    config = {"triggers": [{"trigger": "state", "entity_id": ["sensor.washer_state", "sensor.gone"]}],
              "actions": [{"action": "script.notify_family"}, {"action": "light.turn_on", "target": {"entity_id": "{{ x }}"}}]}
    exists = {"sensor.washer_state", "script.notify_family"}.__contains__
    assert check_missing(config, exists) == {"entities": "sensor.gone"}


def test_run_checks_collects_rules_and_never_raises():
    lk = Lookup(lang="en")
    config = {"triggers": [{"trigger": "template", "value_template": "{{ x }}"}],
              "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.gone"}}]}
    found = run_checks(config, "At 07:00 turns on light.gone.", lambda e: False, lk)
    assert set(found) == {RULE_NUMBERS, RULE_ADMIN_WORDS, RULE_MISSING, RULE_UNNAMED}
    assert found[RULE_UNNAMED] == {"count": "1"}
    odd = run_checks({"triggers": "not a list of dicts", "actions": 5}, "", lambda e: True, lk)
    assert isinstance(odd, dict)  # odd setups never raise


def test_script_domain_actions_are_not_missing_scripts() -> None:
    from custom_components.houselore.checks import referenced_entities

    config = {"actions": [
        {"action": "script.turn_on", "target": {"entity_id": "script.good_night"}},
        {"action": "script.bedtime"},
    ]}
    assert referenced_entities(config) == {"script.good_night", "script.bedtime"}


# ---- 0.6: description names a device the steps don't use ----------------

from custom_components.houselore.checks import (
    check_dashboard,
    check_unused_names,
    dashboard_entities,
)

NAMES = {
    "back door": {"binary_sensor.back_door"},
    "side door": {"binary_sensor.side_door"},
    "porch light": {"light.porch"},
    "porch light battery": {"sensor.porch_light_battery"},
}


def test_unused_name_is_flagged():
    config = {"triggers": [{"trigger": "state", "entity_id": "binary_sensor.side_door", "to": "on"}]}
    found = check_unused_names("Tells you when the Back door is left open.", config, NAMES)
    assert found == {"names": "Back door"}


def test_used_name_is_fine_even_inside_a_template():
    config = {"triggers": [{"trigger": "template", "value_template": "{{ is_state('binary_sensor.back_door', 'on') }}"}]}
    assert check_unused_names("Tells you when the back door is left open.", config, NAMES) is None


def test_longer_name_hides_the_shorter_one():
    config = {"actions": [{"action": "notify.x", "data": {"message": "{{ states('sensor.porch_light_battery') }}"}}]}
    assert check_unused_names("Warns when the porch light battery is low.", config, NAMES) is None


def test_area_and_own_name_are_skipped():
    config = {"triggers": []}
    assert check_unused_names("The back door routine.", config, NAMES, skip={"back door"}) is None


def test_dashboard_entities_and_missing():
    config = {"views": [{"cards": [
        {"type": "tile", "entity": "light.porch"},
        {"type": "entities", "entities": ["sensor.gone", {"entity": "binary_sensor.back_door"}]},
        {"type": "custom:button-card", "entity": "[[[ return 'light.x' ]]]"},
        {"type": "markdown", "content": "{{ states('sensor.other') }}"},
    ]}]}
    assert dashboard_entities(config) == {"light.porch", "sensor.gone", "binary_sensor.back_door"}
    found = check_dashboard(config, lambda e: e != "sensor.gone")
    assert found == {"entities": "sensor.gone", "count": "1"}
    assert check_dashboard(config, lambda e: True) is None


# ---- 0.7: dashboard text that no longer matches the setup ---------------

from custom_components.houselore.checks import check_dashboard_text, dashboard_texts  # noqa: E402


def test_dashboard_text_numbers():
    config = {"views": [{"cards": [
        {"type": "markdown", "content": "## Car charging\nI keep the house under 10 kWh an hour.\n\n1. plug in\n2. done"},
        {"type": "markdown", "content": "## Heating\nThe office goes to 7° at {{ states('input_datetime.x') }} 20:00."},
        {"type": "tile", "entity": "light.x"},
    ]}]}
    texts = dashboard_texts(config)
    assert len(texts) == 2
    # The setup has 9.3 (not 10), 7 and 20:00: only "10" is out of date; list numbers are ignored.
    found = check_dashboard_text(texts, {9.3, 7.0}, {"20:00"})
    assert found == {"values": "Car charging: 10", "count": "1"}
    assert check_dashboard_text(texts, {10.0, 7.0}, {"20:00"}) is None
