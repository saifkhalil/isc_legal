from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _

class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    icon_name = 'group'
    verbose_name = _("Accounts")

    def ready(self):
        from . import adapters  # noqa: F401  register signal receivers

