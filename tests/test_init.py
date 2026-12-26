"""Setup, diary collection and the websocket commands in a real Home Assistant."""

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.houselore.const import DOMAIN

AUTOMATION = {
    "id": "office_reset",
    "alias": "Office to 10 at 20:00",
    "description": "Every evening at 20:00 the office goes back to 10 °C.\n\n---\nAdmin: sets climate.office.",
    "triggers": [{"trigger": "time", "at": "20:00:00"}],
    "actions": [
        {
            "action": "logbook.log",
            "data": {"name": "Office heater", "message": "set 17° → 10°."},
        }
    ],
}


async def _setup(hass: HomeAssistant, logbook: bool = False) -> MockConfigEntry:
    if logbook:
        assert await async_setup_component(hass, "logbook", {})
    assert await async_setup_component(hass, "automation", {"automation": [AUTOMATION]})
    entry = MockConfigEntry(domain=DOMAIN, title="Houselore", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_logbook_line_from_automation_has_cause(hass: HomeAssistant) -> None:
    await _setup(hass, logbook=True)
    await hass.services.async_call(
        "automation", "trigger", {"entity_id": "automation.office_to_10_at_20_00"}, blocking=True
    )
    await hass.async_block_till_done()

    entries = hass.data[DOMAIN]["diary"].entries()
    assert len(entries) == 1
    assert entries[0]["name"] == "Office heater"
    assert entries[0]["message"] == "set 17° → 10°."
    assert entries[0]["cause"]["type"] == "automation"
    assert entries[0]["cause"]["entity_id"] == "automation.office_to_10_at_20_00"
    assert entries[0]["icon"] == "mdi:radiator"

    from custom_components.houselore.manual import describe

    item = describe(hass, "automation.office_to_10_at_20_00")
    assert item["last_line"]["message"] == "set 17° → 10°."


async def test_add_entry_action(hass: HomeAssistant) -> None:
    await _setup(hass)
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Garage", "message": "closed"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Garage", "message": "closed"}, blocking=True
    )
    assert [e["message"] for e in hass.data[DOMAIN]["diary"].entries()] == ["closed"]


async def test_manual_and_diary_websocket(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    label = lr.async_get(hass).async_create("Heating", icon="mdi:radiator")
    er.async_get(hass).async_update_entity(
        "automation.office_to_10_at_20_00", labels={label.label_id}
    )
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Front door", "message": "locked"}, blocking=True
    )

    # A non-admin user can read both.
    client = await hass_ws_client(hass, hass_read_only_access_token)

    await client.send_json_auto_id({"type": "houselore/manual"})
    msg = await client.receive_json()
    assert msg["success"], msg
    topics = msg["result"]["topics"]
    assert [t["name"] for t in topics] == ["Heating"]
    item = topics[0]["automations"][0]
    assert item["description"] == "Every evening at 20:00 the office goes back to 10 °C."
    assert item["on"] is True
    assert item["next_run"] is not None and "T20:00:00" in item["next_run"]
    assert "triggers" not in item and "actions" not in item
    assert item["explained"]["when"] == ["every day at 20:00"]
    assert item["explained"]["then"] == ["writes in the diary"]

    await client.send_json_auto_id({"type": "houselore/diary"})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["entries"][0]["message"] == "locked"

    await client.send_json_auto_id(
        {"type": "houselore/explain", "entity_id": "automation.office_to_10_at_20_00"}
    )
    msg = await client.receive_json()
    assert msg["result"]["name"] == "Office to 10 at 20:00"


async def test_unload(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "diary" not in hass.data[DOMAIN]
    assert not hass.services.has_service(DOMAIN, "add_entry")


async def test_checker_creates_and_clears_repairs(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir

    await _setup(hass)
    label = lr.async_get(hass).async_create("Heating")
    er.async_get(hass).async_update_entity("automation.office_to_10_at_20_00", labels={label.label_id})
    checker = hass.data[DOMAIN]["checker"]
    await checker.async_run()

    # The description says 10 °C and 20:00, and the setup agrees: no number warning.
    issues = ir.async_get(hass).issues
    assert (DOMAIN, "description_numbers.office_to_10_at_20_00") not in issues

    # Remove the label: the automation leaves the manual, so nothing is checked.
    er.async_get(hass).async_update_entity("automation.office_to_10_at_20_00", labels=set())
    await checker.async_run()
    assert not [i for (d, i) in ir.async_get(hass).issues if d == DOMAIN]


async def test_checker_flags_out_of_date_description(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir

    stale = dict(AUTOMATION, id="stale", alias="Stale", description="Every evening at 20:00 the office goes back to 7 °C.")
    assert await async_setup_component(hass, "automation", {"automation": [stale]})
    entry = MockConfigEntry(domain=DOMAIN, title="Houselore", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    label = lr.async_get(hass).async_create("Heating")
    er.async_get(hass).async_update_entity("automation.stale", labels={label.label_id})
    await hass.data[DOMAIN]["checker"].async_run()

    issue = ir.async_get(hass).async_get_issue(DOMAIN, "description_numbers.stale")
    assert issue is not None
    assert issue.translation_placeholders["values"] == "7"
    assert issue.translation_placeholders["name"] == "Stale"
    assert issue.learn_more_url == "/config/automation/edit/stale"


async def test_missing_entity_warning_is_calmer_when_switched_off(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir

    broken = dict(AUTOMATION, id="broken", alias="Broken", description="Turns on the lamp.",
                  actions=[{"action": "light.turn_on", "target": {"entity_id": "light.gone"}}])
    assert await async_setup_component(hass, "automation", {"automation": [broken]})
    entry = MockConfigEntry(domain=DOMAIN, title="Houselore", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    label = lr.async_get(hass).async_create("Lights")
    er.async_get(hass).async_update_entity("automation.broken", labels={label.label_id})
    checker = hass.data[DOMAIN]["checker"]

    await checker.async_run()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "missing_entities.broken")
    assert issue.translation_key == "missing_entities"
    assert issue.translation_placeholders["entities"] == "light.gone"

    await hass.services.async_call("automation", "turn_off", {"entity_id": "automation.broken"}, blocking=True)
    await checker.async_run()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "missing_entities.broken")
    assert issue.translation_key == "missing_entities_off"


async def test_cause_names_people_only(hass: HomeAssistant, hass_admin_user) -> None:
    await _setup(hass)
    diary = hass.data[DOMAIN]["diary"]
    # A user that is not a person (a tool account) is not shown as "by".
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Garage", "message": "closed"},
        blocking=True, context=Context(user_id=hass_admin_user.id),
    )
    assert diary.entries()[0].get("cause") is None
    # Linked to a person: named by the person.
    hass.states.async_set("person.kari", "home", {"user_id": hass_admin_user.id, "friendly_name": "Kari"})
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Front door", "message": "locked"},
        blocking=True, context=Context(user_id=hass_admin_user.id),
    )
    assert diary.entries()[0]["cause"]["name"] == "Kari"


async def test_diagnostics_has_counts_not_content(hass: HomeAssistant, hass_client) -> None:
    from pytest_homeassistant_custom_component.components.diagnostics import (
        get_diagnostics_for_config_entry,
    )

    assert await async_setup_component(hass, "diagnostics", {})
    entry = await _setup(hass)
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Secret room", "message": "private words"}, blocking=True
    )
    result = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert result["diary"]["lines_per_day"] == [1]
    assert result["automations"]["total"] == 1
    text = str(result)
    assert "Secret room" not in text and "private words" not in text and "Office" not in text


async def test_removing_deletes_the_diary(hass: HomeAssistant, hass_storage) -> None:
    entry = await _setup(hass)
    await hass.services.async_call(
        DOMAIN, "add_entry", {"name": "Garage", "message": "closed"}, blocking=True
    )
    await hass.data[DOMAIN]["diary"].async_stop()
    assert f"{DOMAIN}.diary" in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert f"{DOMAIN}.diary" not in hass_storage


async def test_scripts_in_the_manual(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    """A labelled script is a routine in the manual: Then only, never its configuration."""
    await _setup(hass)
    assert await async_setup_component(hass, "script", {"script": {"evening_routine": {
        "alias": "Evening routine",
        "description": "Turns everything off for the night.\n---\nAdmin: uses light.porch.",
        "sequence": [{"action": "light.turn_off", "target": {"entity_id": "light.porch"}}],
    }}})
    await hass.async_block_till_done()
    label = lr.async_get(hass).async_create("Evening")
    reg = er.async_get(hass)
    reg.async_update_entity("script.evening_routine", labels={label.label_id})
    reg.async_update_entity("automation.office_to_10_at_20_00", labels={label.label_id})

    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": "houselore/manual"})
    msg = await client.receive_json()
    assert msg["success"]
    items = msg["result"]["topics"][0]["automations"]
    assert [i["kind"] for i in items] == ["script", "automation"]  # routines first
    routine = items[0]
    assert routine["name"] == "Evening routine"
    assert routine["description"] == "Turns everything off for the night."
    assert routine["explained"]["when"] == [] and routine["explained"]["only_if"] == []
    assert routine["explained"]["then"] == ["turns off porch"]
    assert "sequence" not in str(msg["result"]) and "light.porch" not in str(msg["result"])

    await client.send_json({"id": 2, "type": "houselore/explain", "entity_id": "script.evening_routine"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["kind"] == "script"


async def test_checker_covers_scripts_and_dashboards(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir

    await _setup(hass)
    assert await async_setup_component(hass, "script", {"script": {"old_routine": {
        "alias": "Old routine",
        "sequence": [{"action": "light.turn_on", "target": {"entity_id": "light.gone"}}],
    }}})
    await hass.async_block_till_done()
    label = lr.async_get(hass).async_create("Lights")
    er.async_get(hass).async_update_entity("script.old_routine", labels={label.label_id})

    class Dashboard:
        def __init__(self):
            self.config = {"title": "Phones"}

        async def async_load(self, force):
            return {"views": [{"cards": [
                {"type": "tile", "entity": "sensor.gone"},
                {"type": "markdown", "content": "## Office\nBack to 10 °C at 20:00, every 45 minutes."},
            ]}]}

    class Lovelace:
        def __init__(self):
            self.dashboards = {"phones": Dashboard()}

    hass.data["lovelace"] = Lovelace()
    await hass.data[DOMAIN]["checker"].async_run()
    issues = ir.async_get(hass)
    script_issue = issues.async_get_issue(DOMAIN, "missing_entities.script_old_routine")
    assert script_issue is not None and script_issue.learn_more_url == "/config/script/edit/old_routine"
    dash_issue = issues.async_get_issue(DOMAIN, "dashboard_missing_entities.phones")
    assert dash_issue is not None
    assert dash_issue.translation_placeholders == {"name": "Phones", "entities": "sensor.gone", "count": "1"}
    # 10 °C and 20:00 are in the office automation; 45 minutes is nowhere in the house.
    text_issue = issues.async_get_issue(DOMAIN, "dashboard_text_numbers.phones")
    assert text_issue is not None
    assert text_issue.translation_placeholders["values"] == "Office: 45"


async def test_diary_today_sensor_counts_lines(hass: HomeAssistant) -> None:
    """sensor.houselore_diary_lines_today counts today's lines and updates with the diary."""
    await _setup(hass)
    state = hass.states.get("sensor.houselore_diary_lines_today")
    assert state is not None and state.state == "0"
    await hass.services.async_call(DOMAIN, "add_entry", {"name": "Garage", "message": "closed"}, blocking=True)
    await hass.services.async_call(DOMAIN, "add_entry", {"name": "Porch light", "message": "on"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.houselore_diary_lines_today").state == "2"


async def test_manual_house_tone_and_right_now(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    """tone: house gives a summary sentence; Right now shows only devices with the topic's label."""
    await _setup(hass)
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"guest_mode": {"name": "Guest mode"}}})
    await hass.async_block_till_done()
    label = lr.async_get(hass).async_create("Evening")
    reg = er.async_get(hass)
    reg.async_update_entity("automation.office_to_10_at_20_00", labels={label.label_id})
    reg.async_update_entity("input_boolean.guest_mode", labels={label.label_id})

    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": "houselore/manual", "tone": "house"})
    msg = await client.receive_json()
    assert msg["success"]
    topic = msg["result"]["topics"][0]
    item = topic["automations"][0]
    assert item["explained"]["summary"] == "Every day at 20:00, I write it in my diary."
    assert topic["now"]["states"] == [{"name": "Guest mode", "state": "off"}]
    assert topic["now"]["next"] is not None

    await client.send_json({"id": 2, "type": "houselore/manual", "tone": "shouty"})
    assert not (await client.receive_json())["success"]


async def test_house_wide_card_settings(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    """Houselore → Configure sets the voice for every card; a card's own choice still wins."""
    entry = await _setup(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "tone": "house", "intro": True, "right_now": True})
    await hass.async_block_till_done()
    label = lr.async_get(hass).async_create("Evening")
    er.async_get(hass).async_update_entity("automation.office_to_10_at_20_00", labels={label.label_id})

    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": "houselore/manual"})
    res = (await client.receive_json())["result"]
    assert res["defaults"] == {"tone": "house", "intro": True, "right_now": True}
    assert res["topics"][0]["automations"][0]["explained"]["then"] == ["I write it in my diary"]

    await client.send_json({"id": 2, "type": "houselore/manual", "tone": "plain"})
    res = (await client.receive_json())["result"]
    assert res["topics"][0]["automations"][0]["explained"]["then"] == ["writes in the diary"]

    await client.send_json({"id": 3, "type": "houselore/diary"})
    assert (await client.receive_json())["result"]["defaults"]["tone"] == "house"
