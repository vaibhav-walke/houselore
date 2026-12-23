"""Icon picking and the family/admin split. Plain pytest."""

from custom_components.houselore.icons import pick_icon
from custom_components.houselore.manual import family_text


def test_icons_from_words():
    assert pick_icon("Office heater", "set 17° → 10°") == "mdi:radiator"
    assert pick_icon("Garage door", "left closed on arrival") == "mdi:garage"
    assert pick_icon("Front door lock", "battery low") == "mdi:lock"
    assert pick_icon("Stairs light", "turned on") == "mdi:stairs"
    assert pick_icon("Vacation mode", "turned off. Heating back") == "mdi:airplane"
    assert pick_icon("Kontorovn", "satt 17° → 10°") == "mdi:radiator"


def test_entity_icon_wins_unless_shared():
    assert pick_icon("Pump", "on", "mdi:pump", "switch") == "mdi:pump"
    assert pick_icon("Office heater", "set", "mdi:gesture-tap-button", "input_button") == "mdi:radiator"


def test_fallbacks():
    assert pick_icon("Something", "happened", cause_type="user") == "mdi:account"
    assert pick_icon("Something", "happened", cause_type="automation") == "mdi:robot-happy-outline"
    assert pick_icon("Something", "happened") == "mdi:information-outline"


def test_family_text_stops_at_separator():
    text = "When you leave, the garage closes.\n\n---\nUses cover.garage_garage_door, 30 s."
    assert family_text(text) == "When you leave, the garage closes."
    assert family_text("No separator here.") == "No separator here."
    assert family_text("") == ""
