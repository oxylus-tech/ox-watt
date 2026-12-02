from django import apps
from django.utils.translation import gettext_lazy as _


__all__ = ("AppConfig",)


class AppConfig(apps.AppConfig):
    name = "ox_watt.files"
    label = "ow_files"
    verbose_name = _("Ox Watt: files")

    def ready(self):
        from .processors import registry

        registry.populate()
