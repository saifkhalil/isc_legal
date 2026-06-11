from django.apps import AppConfig
from django.db.models import ManyToManyField
from django.db.models.signals import m2m_changed
from django.utils.translation import gettext_lazy as _


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = _('Core')

    def ready(self):
        import core.signals  # noqa: F401 — registers post_save handler

        # Apply DB-backed SiteSetting overrides at boot (best-effort: DB / table
        # may not exist yet during the first migration).
        try:
            from .models import SiteSetting
            SiteSetting.load()._apply_runtime_settings()
        except Exception:
            pass