from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class ActivitiesConfig(AppConfig):
    name = 'activities'
    verbose_name = _('Activities')

    def ready(self):
        import core.signals  # noqa: F401
        from activities import signals as outlook_signals  # noqa: F401  # registers Outlook sync handlers