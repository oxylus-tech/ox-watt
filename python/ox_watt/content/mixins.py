from typing import Any

import nh3

from .conf import ow_content_settings


__all__ = ("RichTextFieldMixin",)


class RichTextFieldMixin:
    """
    Mixin class used in order to clean richtext input using
    :py:attr:`~.conf.ow_content_settings`.

    It uses nh3, and provided attributes reflects nh3's ``Cleaner`` arguments.
    """

    allowed_tags: set[str] | None = ow_content_settings.ALLOWED_TAGS
    """ Allowed HTML tags inside the content. """
    allowed_attributes: dict[str, set[str]] | None = ow_content_settings.ALLOWED_ATTRIBUTES
    """ Allowed tags attributes. """
    allowed_url_schemes: set[str] | None = ow_content_settings.ALLOWED_URL_SCHEMES
    """ Allowed protocols. """
    allowed_styles: set[str] | None = ow_content_settings.ALLOWED_STYLES
    """ Allowed style properties. """
    cleaner_options: dict[str, Any] | None = None
    """ Extra attributes passed to the nh3 Cleaner constructor. """

    def __init__(
        self,
        *args,
        allowed_tags=None,
        allowed_attributes=None,
        allowed_protocols=None,
        allowed_styles=None,
        cleaner_options=None,
        **kwargs
    ):
        if allowed_tags is not None:
            self.allowed_tags = allowed_tags
        if allowed_attributes is not None:
            self.allowed_attributes = allowed_attributes
        if allowed_protocols is not None:
            self.allowed_protocols = allowed_protocols
        if allowed_styles is not None:
            self.allowed_styles = allowed_styles

        self.cleaner = nh3.Cleaner(
            tags=self.allowed_tags,
            attributes=self.allowed_attributes,
            url_schemes=self.allowed_url_schemes,
            styles=self.allowed_styles,
            **(cleaner_options or {})
        )

        super().__init__(*args, **kwargs)

    def _clean(self, value):
        if value is None:
            return value
        return self.cleaner.clean(value)
