from django.apps import AppConfig


class LoyaltyConfig(AppConfig):
    """Canonical Loyalty app package, stable historical app label.

    The codebase no longer imports from any legacy modules.
    """

    name = "loyalty"
    label = "loyalty"
    verbose_name = "Loyalty"
