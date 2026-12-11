from dataclasses import dataclass, field
from pathlib import Path
from functools import cached_property
from typing import Iterable
import re

from bs4 import BeautifulSoup, Tag
from django.template import Engine, Template

from ox_watt.types.descriptors import Descriptor, GroupDescriptor, DescriptorItems
from . import blocks as o_blocks


__all__ = ("Renderer", "renderer")


_TEMPLATE_SYNTAX_RE = re.compile(
    r"({{.*?}}|{%.*?%}|{#.*?#})",
    re.DOTALL,
)

_TEMPLATE_MARKERS = {
    "{": "\uf000",
    "}": "\uf001",
}


@dataclass
class Renderer:
    """
    Base class for rendering richtext content.

    This class ensures to sanitize user input and generate a django template
    using the provided blocks.

    So what do we have?

    - Class user can provide a list of blocks, used for dynamic content generation, \
      as for example variables, or conditional rendering.
    - User's input will be sanitized of potential custom django template directives.

    .. code-block:: python

        from django.template import Context
        from ox_watt.types.descriptors import Descriptor, DescriptorItems

        renderer = Renderer(
            # Declare allowed variables
            variables=DescriptorItems([
                Descriptor(name="name", title="Name"),
            ])
        )

        source = \"""
            <span data-block="variable" data-block-variable="name"></span>
            <span data-block="ifvariable" data-block-variable="contact">
                Hello <span data-block="variable" data-block-variable="contact.first_name"></span>
            </span>
            {% if name %}NOT VALID{% endif %}
        \"""

        template = renderer.compile(source)
        result = template.render(Context({
            name: "Alice",
            # Note: this variable has not been declared on the renderer
            contact: {"first_name": "John"}
        }))

        # custom user's directive are sanitized
        assert "&#123; if name &#125;" in result

        # variable "name" has been declared on the renderer.
        assert "Alice" in result
        # variable "contact" has not been declared on the renderer.
        assert "John" not in result

    """

    template_libraries = {
        "cache": "django.templatetags.cache",
        "i18n": "django.templatetags.i18n",
        "l10n": "django.templatetags.l10n",
        # 'static': 'django.templatetags.static',
        "tz": "django.templatetags.tz",
    }
    """ Libraries provided by template engine. """

    # template_name: str = "index.html"
    # """ Name of default template file to render """
    # template_dirs: Iterable[str|Path] = field(default_factory=list)

    blocks: list[o_blocks.DynamicBlock] = field(
        default_factory=lambda: [
            o_blocks.VariableBlock(),
            o_blocks.IfVariableBlock(),
        ]
    )
    """ Dynamic blocks used to generate templates. """

    variables: DescriptorItems[Descriptor | GroupDescriptor] = field(default_factory=lambda: DescriptorItems([]))
    """ Allowed variables. """

    template_dirs: list[Path | str] = field(default_factory=list)

    @cached_property
    def engine(self):
        """Engine to use in order to render templates."""
        return Engine(dirs=self.get_template_dirs(), app_dirs=False, libraries=self.template_libraries)

    def compile(self, source: str) -> Template:
        """
        From provided source code, return a Template instance.

        It runs blocks in order to transform user's dynamic blocks into jinja
        template code.

        This is what you'll use to transform user's rich text content into
        a template.
        """
        source = self.sanitize_template_syntax(source)
        soup = BeautifulSoup(source, "html.parser")

        def process(node):
            if not isinstance(node, (BeautifulSoup, Tag)):
                return

            # Recursive processing, starting
            # FIXME: avoid full recursion
            # for child in node.children:
            #     process(child)

            for block in self.blocks:
                block.run(self, node)

        process(soup)
        source = str(soup)

        # we have to replace with the actual character after str(soup),
        # otherwise BeautifulSoup will render them as the actual "{" and "}" ones.
        source = source.replace(_TEMPLATE_MARKERS["{"], "&#123;").replace(_TEMPLATE_MARKERS["}"], "&#125;")
        return self.engine.from_string(source)

    def get_template_dirs(self) -> Iterable[str]:
        """Return template directory lookup."""
        # Ensure to use strings as path
        return [str(dir) for dir in self.template_dirs]

    @staticmethod
    def sanitize_template_syntax(source: str) -> str:
        """
        Neutralize Django template syntax in untrusted content.

        This prevents user-provided content from introducing template variables,
        template tags or template comments.

        The delimiters are HTML-escaped so that Django's template parser treats
        them as ordinary text.

        :param source: Untrusted HTML or text.
        :returns: Content with Django template syntax neutralized.
        """
        return _TEMPLATE_SYNTAX_RE.sub(
            lambda match: (match.group(0).replace("{", _TEMPLATE_MARKERS["{"]).replace("}", _TEMPLATE_MARKERS["}"])),
            source,
        )


renderer: Renderer = Renderer(blocks=[])
"""
This renderer provide basic rendering without extra blocks.

This is used for rich text editor for comments, etc.
"""
