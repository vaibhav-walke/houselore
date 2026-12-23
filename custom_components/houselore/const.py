"""Constants for Houselore."""

DOMAIN = "houselore"

CONF_DAYS_KEPT = "days_kept"
CONF_MERGE_WINDOW = "merge_window"
CONF_DUPLICATE_WINDOW = "duplicate_window"

DEFAULT_DAYS_KEPT = 7
DEFAULT_MERGE_WINDOW = 120  # seconds: same item changed again -> one line
DEFAULT_DUPLICATE_WINDOW = 600  # seconds: identical line repeated -> skipped

CARD_URL = "/houselore/houselore-cards.js"
