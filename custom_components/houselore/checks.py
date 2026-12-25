"""The checker's rules. Pure Python, so they are easy to test.

Each rule looks at one automation shown in the manual (it has a label) and
returns findings: (rule, placeholders). The integration turns them into
Repairs issues. Rules stay cautious: a finding means "worth a look", and a
rule that can't tell stays silent.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Iterable

from .explainer import Lookup, explain

RULE_NUMBERS = "description_numbers"
RULE_ADMIN_WORDS = "description_admin_words"
RULE_MISSING = "missing_entities"
RULE_UNNAMED = "unnamed_steps"
RULE_UNUSED = "description_unused_names"
RULE_DASHBOARD = "dashboard_missing_entities"
RULE_DASHBOARD_TEXT = "dashboard_text_numbers"

ALL_RULES = (RULE_NUMBERS, RULE_ADMIN_WORDS, RULE_MISSING, RULE_UNNAMED, RULE_UNUSED)

# Devices and settings a description may name. Automations, scripts, people
# and zones are left out: naming them is normal and says nothing about the setup.
NAMEABLE_DOMAINS = frozenset({
    "binary_sensor", "button", "camera", "climate", "cover", "event", "fan", "humidifier",
    "input_boolean", "input_button", "input_datetime", "input_number", "input_select",
    "input_text", "lawn_mower", "light", "lock", "media_player", "number", "select",
    "sensor", "siren", "switch", "vacuum", "valve", "water_heater",
})

_DOMAINS = (
    "automation|binary_sensor|button|calendar|camera|climate|cover|device_tracker|fan|"
    "image|input_boolean|input_button|input_datetime|input_number|input_select|input_text|"
    "light|lock|media_player|notify|number|person|scene|script|select|sensor|siren|switch|"
    "timer|update|vacuum|valve|water_heater|weather|zone|event|lawn_mower|counter|schedule"
)
_ENTITY_ID = re.compile(rf"\b(?:{_DOMAINS})\.[a-z0-9_]+\b")
_ADMIN = re.compile(r"\{\{|\{%|\bservice:|\bentity_id\b|\bvalue_template\b")
# A number someone would expect to find in the setup: "10 minutes", "30%", "7°", "23:00".
_CLOCK = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
# Dates and years are history ("added 2026-12-18"), not promises about the setup.
_DATES = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\.?\s+(?:jan|feb|mar|apr|ma[iy]|jun|jul|aug|sep|o[ck]t|nov|de[cs])[a-z]*\.?(?:\s+\d{4})?\b"
    r"|\b(?:jan|feb|mar|apr|ma[iy]|jun|jul|aug|sep|o[ck]t|nov|de[cs])[a-z]*\.?\s+\d{1,2}\b|\b(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"(?<![\w.:])(\d+(?:[.,]\d+)?)(?![\w.:])")
_FALLBACK_KEYS = ("other_trigger", "custom_cond", "custom_rule", "do_other")


# ---- collecting what the setup contains ---------------------------------


def _walk(value: Any) -> Iterable[Any]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)
    else:
        yield value


def setup_numbers(config: dict[str, Any]) -> tuple[set[float], set[str]]:
    """Every number and clock time in the setup, in the units people use.

    Durations count in seconds, minutes and hours, so "10 minutes" in a
    description matches {"minutes": 10}, "00:10:00" and a template's "> 600".
    """
    numbers: set[float] = set()
    clocks: set[str] = set()

    def add(n: float) -> None:
        numbers.add(round(n, 2))
        for div in (60, 3600, 86400):
            if n >= div and (n / div) == int(n / div):
                numbers.add(float(n / div))
        for mul in (60, 3600):
            numbers.add(round(n * mul, 2))  # minutes or hours written as seconds elsewhere

    for value in _walk({k: v for k, v in config.items() if k not in ("description", "alias", "id")}):
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            add(float(value))
        elif isinstance(value, str):
            for hh, mm, ss in re.findall(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b", value):
                clocks.add(f"{int(hh):02d}:{mm}")
                add(int(hh) * 3600 + int(mm) * 60 + int(ss or 0))  # as a duration too
            for num in _NUMBER.findall(value):
                add(float(num.replace(",", ".")))
    return numbers, clocks


def description_numbers(family_text: str) -> tuple[list[str], list[str]]:
    """Numbers and clock times a description promises."""
    text = _DATES.sub(" ", family_text)
    clocks = [f"{int(h):02d}:{m}" for h, m in _CLOCK.findall(text)]
    without_clocks = _CLOCK.sub(" ", text)
    numbers = [n.replace(",", ".") for n in _NUMBER.findall(without_clocks)]
    return numbers, clocks


# ---- rules ---------------------------------------------------------------


def check_numbers(family_text: str, config: dict[str, Any]) -> dict[str, str] | None:
    """The description mentions a number or time the setup doesn't have."""
    if not family_text:
        return None
    have_numbers, have_clocks = setup_numbers(config)
    numbers, clocks = description_numbers(family_text)
    missing = [c for c in clocks if c not in have_clocks]
    missing += [n for n in numbers if round(float(n), 2) not in have_numbers]
    missing = list(dict.fromkeys(missing))
    if not missing:
        return None
    return {"values": ", ".join(missing[:5])}


def check_admin_words(family_text: str) -> dict[str, str] | None:
    """The family part of a description contains technical names."""
    if not family_text:
        return None
    found = list(dict.fromkeys(_ENTITY_ID.findall(family_text)))
    if _ADMIN.search(family_text):
        found.append("template/YAML")
    if not found:
        return None
    return {"words": ", ".join(found[:5])}


_SCRIPT_ACTIONS = {"script.turn_on", "script.turn_off", "script.toggle", "script.reload"}


def referenced_entities(config: dict[str, Any]) -> set[str]:
    """Entity ids the automation names directly (not inside templates)."""
    found: set[str] = set()

    def visit(value: Any, key: str | None = None) -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                visit(v, k)
        elif isinstance(value, list):
            for v in value:
                visit(v, key)
        elif isinstance(value, str) and key in ("entity_id", "zone", "scene", "media_player_entity_id", "action", "service"):
            if "{" in value:
                return
            if key in ("action", "service"):
                # "script.good_night" runs that script; "script.turn_on" and the
                # other script actions are the domain's own actions, not scripts.
                if value.startswith("script.") and value not in _SCRIPT_ACTIONS:
                    found.add(value)
                return
            if _ENTITY_ID.fullmatch(value):
                found.add(value)

    visit({k: v for k, v in config.items() if k in ("triggers", "trigger", "conditions", "condition", "actions", "action")})
    return found


def check_missing(config: dict[str, Any], exists: Callable[[str], bool]) -> dict[str, str] | None:
    """The setup uses entities that no longer exist."""
    missing = sorted(e for e in referenced_entities(config) if not exists(e))
    if not missing:
        return None
    return {"entities": ", ".join(missing[:5]) + (" …" if len(missing) > 5 else "")}


def all_entity_ids(config: dict[str, Any]) -> set[str]:
    """Every entity id written anywhere in the steps, templates included."""
    found: set[str] = set()
    steps = {k: v for k, v in config.items() if k not in ("description", "alias", "id")}
    for value in _walk(steps):
        if isinstance(value, str):
            found.update(_ENTITY_ID.findall(value))
    return found


def check_unused_names(
    family_text: str,
    config: dict[str, Any],
    names: dict[str, set[str]],
    skip: set[str] | frozenset[str] = frozenset(),
) -> dict[str, str] | None:
    """The description names a device the automation doesn't use (any more).

    names: lower-case name → entity ids with that name. Only names of two words
    or more are passed in, and names that are also an area's or the automation's
    own name are skipped, so "office" or "kitchen" never count. Cautious: if any
    entity with that name is used anywhere in the steps, it's fine.
    """
    if not family_text or not names:
        return None
    used = all_entity_ids(config)
    text = family_text.lower()
    found: list[str] = []
    for name in sorted(names, key=len, reverse=True):
        if name in skip:
            continue
        pattern = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
        if not pattern.search(text):
            continue
        text = pattern.sub(" ", text)  # "office window battery" hides "office window"
        if names[name] & used:
            continue
        found.append(name)
    if not found:
        return None
    shown = []
    for name in found:  # as the description writes it
        match = re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", family_text, re.IGNORECASE)
        shown.append(match.group(0) if match else name)
    return {"names": ", ".join(dict.fromkeys(shown[:5]))}


def dashboard_entities(config: Any) -> set[str]:
    """Entity ids a dashboard's cards name directly (not in templates)."""
    found: set[str] = set()

    def visit(value: Any, key: str | None = None) -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                visit(v, k)
        elif isinstance(value, list):
            for v in value:
                visit(v, key)
        elif isinstance(value, str) and key in ("entity", "entities", "entity_id", "camera_image"):
            if "{" not in value and "[[[" not in value and _ENTITY_ID.fullmatch(value):
                found.add(value)

    visit(config)
    return found


def check_dashboard(config: Any, exists: Callable[[str], bool]) -> dict[str, str] | None:
    """A dashboard shows entities that no longer exist."""
    missing = sorted(e for e in dashboard_entities(config) if not exists(e))
    if not missing:
        return None
    return {"entities": ", ".join(missing[:5]) + (" …" if len(missing) > 5 else ""), "count": str(len(missing))}


_TEMPLATE_BLOCK = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.DOTALL)
_LIST_MARKER = re.compile(r"(?m)^\s*\d+[.)]\s")
_HEADING = re.compile(r"^\s*#+\s*")


def dashboard_texts(config: Any) -> list[str]:
    """The text of every markdown card on a dashboard (how-it-works pages and the like)."""
    found: list[str] = []

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            if value.get("type") == "markdown" and isinstance(value.get("content"), str):
                found.append(value["content"])
            for item in value.values():
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)

    visit(config)
    return found


def _card_title(text: str) -> str:
    for line in text.splitlines():
        line = _TEMPLATE_BLOCK.sub("", line).strip()
        if line:
            title = _HEADING.sub("", line).strip("*_ ")
            return title[:40] + ("…" if len(title) > 40 else "")
    return ""


def check_dashboard_text(texts: list[str], numbers: set[float], clocks: set[str]) -> dict[str, str] | None:
    """Dashboard text promises a number or time that nothing in the setup has.

    numbers/clocks: everything the house's automations, scripts and settings
    contain (see setup_numbers). Template parts and list numbers are skipped,
    so only what the family reads as a fact is compared.
    """
    missing: list[str] = []
    for text in texts:
        clean = _LIST_MARKER.sub(" ", _TEMPLATE_BLOCK.sub(" ", text))
        found_numbers, found_clocks = description_numbers(clean)
        values = [c for c in found_clocks if c not in clocks]
        values += [n for n in found_numbers if round(float(n), 2) not in numbers]
        title = _card_title(text)
        for value in dict.fromkeys(values):
            missing.append(f"{title}: {value}" if title else value)
    missing = list(dict.fromkeys(missing))
    if not missing:
        return None
    return {"values": "; ".join(missing[:5]) + (" …" if len(missing) > 5 else ""), "count": str(len(missing))}


def check_unnamed(lk: Lookup, config: dict[str, Any]) -> dict[str, str] | None:
    """Steps Houselore can't put in words and that have no name either."""
    out = explain(lk, config)
    fallbacks = [lk.raw(k) for k in _FALLBACK_KEYS]
    count = 0
    for lines in out.values():
        for line in lines:
            count += sum(line.count(f) for f in fallbacks)
    if not count:
        return None
    return {"count": str(count)}


def run_checks(
    config: dict[str, Any],
    family_text: str,
    exists: Callable[[str], bool],
    lk: Lookup,
    rules: Iterable[str] = ALL_RULES,
    names: dict[str, set[str]] | None = None,
    skip_names: set[str] | frozenset[str] = frozenset(),
) -> dict[str, dict[str, str]]:
    """All findings for one automation or script: {rule: placeholders}."""
    found: dict[str, dict[str, str]] = {}
    rules = set(rules)
    results = {
        RULE_NUMBERS: lambda: check_numbers(family_text, config),
        RULE_ADMIN_WORDS: lambda: check_admin_words(family_text),
        RULE_MISSING: lambda: check_missing(config, exists),
        RULE_UNNAMED: lambda: check_unnamed(lk, config),
        RULE_UNUSED: lambda: check_unused_names(family_text, config, names or {}, skip_names),
    }
    for rule, make in results.items():
        if rule not in rules:
            continue
        try:
            result = make()
        except Exception:  # noqa: BLE001 - a rule must never break Houselore
            result = None
        if result:
            found[rule] = result
    return found
