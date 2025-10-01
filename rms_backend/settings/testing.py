from .development import *  # noqa: F401,F403
import os

# Test settings extend development but tweak DB/migrations for reliability.

# Disable problematic migrations for selected apps to allow test DB setup.
# Django will create tables directly from models for these apps (syncdb behavior).
MIGRATION_MODULES = globals().get("MIGRATION_MODULES", {}).copy()
MIGRATION_MODULES.update({
    "inventory": None,
})

# Use an in-memory SQLite database for faster tests if not explicitly configured.
if not os.getenv("DATABASE_URL") and not os.getenv("PG_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
