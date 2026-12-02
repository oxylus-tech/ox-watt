from django import apps


__all__ = ("AppConfig",)


class AppConfig(apps.AppConfig):
    name = "ox_watt.files"
    label = "ow_files"

    def ready(self):
        from .processors import registry

        registry.populate()
