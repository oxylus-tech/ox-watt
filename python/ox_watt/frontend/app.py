from django import apps
from django.utils.translation import gettext_lazy as _


class AppConfig(apps.AppConfig):
    name = "ox_watt.frontend"
    label = "ow_frontend"
    verbose_name = _("Ox Watt: frontend")
