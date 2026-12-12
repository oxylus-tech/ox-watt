from typing import Any
from functools import cached_property

import nh3

from .conf import ow_content_settings
from .renderers import Renderer


__all__ = ("RichTextFieldMixin",)


class RichTextFieldMixin:
    """
    Mixin class used in order to clean richtext input using
    :py:attr:`~.conf.ow_content_settings`.

    It uses nh3, and provided attributes reflects nh3's ``Cleaner`` arguments.

    .. note::

        Whenever you use renderer and blocks, you shall specify on the field.
        This ensures that the related blocks' parameter attributes are not cleaned
        away.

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
    renderer: Renderer | None = None
    """
    The expected renderer used to display this field's content.

    This allows to:

        - Retrieve the expected renderer for this field.
        - Whitelist the renderer's block related attributes.
    """

    def __init__(
        self,
        *args,
        allowed_tags=None,
        allowed_attributes=None,
        allowed_url_schemes=None,
        allowed_styles=None,
        cleaner_options=None,
        renderer=None,
        **kwargs
    ):
        if allowed_tags is not None:
            self.allowed_tags = allowed_tags
        if allowed_attributes is not None:
            self.allowed_attributes = allowed_attributes
        if allowed_url_schemes is not None:
            self.allowed_url_schemes = allowed_url_schemes
        if allowed_styles is not None:
            self.allowed_styles = allowed_styles
        self.cleaner_options = cleaner_options
        self.renderer = renderer

        super().__init__(*args, **kwargs)

    @cached_property
    def cleaner(self) -> nh3.Cleaner:
        """The nh3 cleaner instance."""
        options = self.get_cleaner_options()
        return nh3.Cleaner(**options)

    def get_cleaner_options(self) -> dict[str, Any]:
        """Return the cleaner's options."""
        options = {
            "tags": set(self.allowed_tags),
            "attributes": dict(self.allowed_attributes),
            "url_schemes": set(self.allowed_url_schemes),
            "filter_style_properties": set(self.allowed_styles),
            "tag_attribute_values": dict(),
            **(self.cleaner_options or {}),
        }

        if self.renderer:
            for block in self.renderer.blocks:
                self._add_block_options(options, block)

        return options

    def _add_block_options(self, options, block):
        tags = options["tags"]
        attrs = options["attributes"]
        attrs_vals = options["tag_attribute_values"]

        block_attrs = block.get_param_attrs(self.renderer)
        block_attrs_vals = {a: v for a, v in block_attrs.items() if v}
        block_attrs_names = set(block_attrs.keys()) - set(block_attrs_vals.keys())

        for tag in block.tags:
            tags.add(tag)
            attrs[tag] = attrs.get(tag, set()) | block_attrs_names

            if not block_attrs_vals:
                continue

            if tag in attrs_vals:
                avals = attrs_vals[tag]
            else:
                avals = {}
                attrs_vals[tag] = avals

            for attr, vals in block_attrs_vals.items():
                avals[attr] = avals.get(attr, set()) | vals

    def _clean(self, value):
        if value is None:
            return value
        return self.cleaner.clean(value)
