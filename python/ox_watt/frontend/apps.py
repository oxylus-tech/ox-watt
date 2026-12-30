from django import apps
from django.utils.translation import gettext_lazy as _

from .assets import Assets, Asset, ow_assets


__all__ = ("AppConfig", "OwFrontendAppConfig")


class AppConfig(apps.AppConfig):
    """
    Base app config application class to use for Ox-Watt applications.
    """

    assets: Assets = Assets(
        includes=[
            Asset("", "index.js"),
        ],
        dependencies=[ow_assets],
    )
    """
    The assets use by the application. It will be used at two places:

        - building and managing assets, through ``./manage.py collectassets``;
        - rendering scripts and stylesheets includes into templates

    .. note:

        There is no need to provide an extra :py:class:`~ox_watt.frontend.assets.Asset`
        specifying the application to be compiled, since it is what the Assets class does.
    """

    icon: str | None = None
    """ Icon to use in menus, as material design icon class. """

    npm_package: str | None = None
    """ Name of the corresponding NPM package to lookup for. """

    root_url: str | None = None
    """
    Root url of the application.

    Default to the application label.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.assets = self.assets.contribute(self)
        self.root_url = self.root_url or self.label
        self.npm_package = self.npm_package or self.label


class OwFrontendAppConfig(AppConfig):
    name = "ox_watt.frontend"
    label = "ow_frontend"
    verbose_name = _("Ox-Watt: frontend")

    default = True
