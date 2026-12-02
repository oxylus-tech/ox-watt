from django import apps

from django.utils.translation import gettext_lazy as _


__all__ = ("AppConfig",)


class AppConfig(apps.AppConfig):
    name = "ox_watt.content"
    label = "ow_content"
    verbose_name = _("Ox Watt: Content")

    npm_package = "@ox-watt/content"
