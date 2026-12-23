"""Diary merge rules, free of Home Assistant imports so they are easy to test.

A day's diary is a list of entry dicts, oldest first:

    {"ts": 1766512800.0,          # when it (last) happened, epoch seconds
     "first_ts": 1766512790.0,    # when the first merged part happened
     "name": "Office heater",     # what it is about
     "message": "set 17° → 10°",  # what happened
     "cause": {...} | None,       # automation or person behind it
     "icon": "mdi:radiator",      # what the card shows beside it
     "count": 1}                  # how many events were merged into it

Rules (see README):
1. The same item changed again within ``merge_window`` seconds is merged into
   one line, even with other lines in between: "7° → 8°" then "8° → 9°"
   becomes "7° → 9°".
2. A merged change that ends where it started is dropped.
3. A line identical to one written within ``duplicate_window`` seconds is
   skipped.
"""

from __future__ import annotations

import re
from typing import Any

# "A → B" or "A -> B": the first value change in a message.
_CHANGE = re.compile(r"^(?P<pre>.*?)(?P<old>[^\s→]+)\s*(?:→|->)\s*(?P<new>[^\s,;]+?)(?P<post>[.,;]?(?:\s.*)?)$")


def parse_change(message: str) -> tuple[str, str, str, str] | None:
    """Split "set 17° → 10°. Evening reset" into (pre, old, new, post)."""
    match = _CHANGE.match(message.strip())
    if not match:
        return None
    return match["pre"], match["old"], match["new"], match["post"]


def add_entry(
    entries: list[dict[str, Any]],
    entry: dict[str, Any],
    merge_window: float,
    duplicate_window: float,
) -> str:
    """Add ``entry`` to ``entries`` in place, applying the rules.

    Returns what happened: "added", "merged", "dropped" (round trip removed
    the line) or "skipped" (duplicate).
    """
    ts = entry["ts"]
    name = entry.get("name", "")
    message = entry.get("message", "")

    # Rule 3: identical line written recently.
    for old in reversed(entries):
        if ts - old["ts"] > duplicate_window:
            break
        if old.get("name", "") == name and old.get("message", "") == message:
            return "skipped"

    # Rules 1 and 2: the same item changed again recently.
    change = parse_change(message)
    if change and merge_window > 0:
        pre, _old, new, post = change
        for index in range(len(entries) - 1, -1, -1):
            prev = entries[index]
            if ts - prev["ts"] > merge_window:
                break
            if prev.get("name", "") != name:
                continue
            prev_change = parse_change(prev.get("message", ""))
            if not prev_change or prev_change[0] != pre:
                continue
            start = prev_change[1]
            if start == new:
                del entries[index]
                return "dropped"
            prev["message"] = f"{pre}{start} → {new}{post}"
            prev["ts"] = ts
            prev["count"] = prev.get("count", 1) + 1
            if entry.get("cause"):
                prev["cause"] = entry["cause"]
            if entry.get("icon"):
                prev["icon"] = entry["icon"]
            # Keep the list in time order: the merged line moves to the end.
            entries.append(entries.pop(index))
            return "merged"

    entries.append(
        {
            "ts": ts,
            "first_ts": ts,
            "name": name,
            "message": message,
            "cause": entry.get("cause"),
            "icon": entry.get("icon"),
            "count": 1,
        }
    )
    return "added"
