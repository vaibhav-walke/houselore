"""Constants for Houselore."""

import logging

LOGGER = logging.getLogger(__package__)

DOMAIN = "houselore"

CONF_DAYS_KEPT = "days_kept"
CONF_MERGE_WINDOW = "merge_window"
CONF_DUPLICATE_WINDOW = "duplicate_window"
CONF_LOG_RUNS = "log_runs"
CONF_CHECKER = "checker"

DEFAULT_DAYS_KEPT = 7
DEFAULT_MERGE_WINDOW = 120  # seconds: same item changed again -> one line
DEFAULT_DUPLICATE_WINDOW = 600  # seconds: identical line repeated -> skipped
DEFAULT_LOG_RUNS = False  # one line per automation run (noisy for frequent ones)
DEFAULT_CHECKER = True  # warnings in Settings -> Repairs

CARD_URL = "/houselore/houselore-cards.js"

SIGNAL_DIARY_UPDATED = f"{DOMAIN}_diary_updated"
SERVICE_ADD_ENTRY = "add_entry"
