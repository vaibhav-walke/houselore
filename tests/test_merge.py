"""Diary merge rules. Plain pytest, no Home Assistant needed."""

from custom_components.houselore.merge import add_entry, parse_change

MERGE = 120
DUP = 600


def _add(entries, ts, name, message, cause=None):
    return add_entry(
        entries, {"ts": ts, "name": name, "message": message, "cause": cause}, MERGE, DUP
    )


def test_parse_change():
    assert parse_change("set 17° → 10°. Evening reset at 20:00.") == (
        "set ",
        "17°",
        "10°",
        ". Evening reset at 20:00.",
    )
    assert parse_change("changed 7 -> 8") == ("changed ", "7", "8", "")
    assert parse_change("Garage closed") is None


def test_quick_repeats_become_one_line():
    entries = []
    for i, temp in enumerate(range(7, 17)):
        _add(entries, 1000 + i * 5, "Office temperature", f"changed {temp}° → {temp + 1}°")
    assert len(entries) == 1
    assert entries[0]["message"] == "changed 7° → 17°"
    assert entries[0]["count"] == 10
    assert entries[0]["first_ts"] == 1000


def test_merge_with_another_line_between():
    entries = []
    _add(entries, 1000, "Office heater", "set 14° → 17°")
    _add(entries, 1010, "Front door", "locked")
    _add(entries, 1020, "Office heater", "set 17° → 18°")
    assert [e["message"] for e in entries] == ["locked", "set 14° → 18°"]


def test_round_trip_is_dropped():
    entries = []
    _add(entries, 1000, "Office heater", "set 17° → 18°")
    assert _add(entries, 1030, "Office heater", "set 18° → 17°") == "dropped"
    assert entries == []


def test_no_merge_after_window():
    entries = []
    _add(entries, 1000, "Office heater", "set 17° → 18°")
    assert _add(entries, 1000 + MERGE + 1, "Office heater", "set 18° → 19°") == "added"
    assert len(entries) == 2


def test_different_item_not_merged():
    entries = []
    _add(entries, 1000, "Office heater", "set 17° → 18°")
    _add(entries, 1010, "Dining heater", "set 18° → 19°")
    assert len(entries) == 2


def test_identical_line_skipped():
    entries = []
    _add(entries, 1000, "Garage", "closed")
    assert _add(entries, 1200, "Garage", "closed") == "skipped"
    assert _add(entries, 1000 + DUP + 1, "Garage", "closed") == "added"
    assert len(entries) == 2


def test_cause_follows_latest_change():
    entries = []
    _add(entries, 1000, "Office heater", "set 17° → 18°", {"type": "user", "name": "Vaibhav"})
    _add(entries, 1010, "Office heater", "set 18° → 10°", {"type": "automation", "name": "Reset"})
    assert entries[0]["cause"]["name"] == "Reset"
