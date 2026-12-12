from dataclasses import dataclass, field
from typing import Any, Callable

from django.core.exceptions import ValidationError
from bs4 import BeautifulSoup, Tag


__all__ = ("DynamicBlock", "VariableBlock", "IfVariableBlock")


@dataclass
class DynamicBlock:
    """
    This declare a dynamic block that user can use on the rich text editor
    to add template behaviors.

    The default implementation takes a lookup tag and attribute in which
    the value is stored, and replace the matching elements with :py:attr:`repl`
    substitution string.

    .. note::

        The XML tree is modified in place.

    """

    name: str
    """ Programmatic name designating the block.

    This is used by frontend text editor to know which capabilities are available
    for rendering user content.
    """
    repl: str = ""
    """ Replacement string formatted with the result of :py:meth:`validate` """

    tags: list[str] = field(default_factory=lambda: ["span", "div"])
    """
    The tags searched to detect this block in the source code.
    """

    params: dict[str, Callable[[str], Any]] = field(default_factory=dict)
    """
    A dict of parameters used by the block and retrieved from its HTML tag.

    The key is the parameter name, the value a factory/instanciator.

    Thoses parameters are prefixed with ``data-block-`` on the HTML node.
    """
    required_params: set[str] = field(default_factory=set)
    """ Define which parameters are mandatory. """

    def run(self, renderer, soup):
        """Convert dynamic block into Django template code."""
        for node in soup.find_all(self.tags, {"data-block": self.name}):
            values = self.validate(renderer, node)
            if values is not None:
                self.convert_node(node, values)
        return soup

    def convert_node(self, node: Tag, values: dict[str, str]):
        """
        Convert a single node into Django template.

        Default behavior: replace node with :py:attr:`repl` formatted using
        ``values`` attribute.

        :param node: element tag to replace
        :param values: values returned by :py:meth:`validate`
        """
        new_code = self.repl.format(**values)
        node.replace_with(BeautifulSoup(new_code, "html.parser"))

    def validate(self, renderer, el) -> dict[str, str] | None:
        """Validate and return replacement values used to format :py:attr:`repl`.

        Default implementation returns a dict with ``content`` as element's content;

        :returns: the value or None if validation failed.

        .. important:: The value is not sanitized by default!
        """
        values = {
            "content": "".join(str(c) for c in el.contents),
        }

        params = self.get_params()
        required = self.required_params or getattr(type(self), "required_params", set())

        for param, ty in params.items():
            attr = self.get_param_attr(param)
            val = el.get(attr)
            if val:
                values[param] = ty(val)
            elif required.has(param):
                raise ValidationError(
                    f"[Block {self.name}] The parameter `{param}` is mandatory and missing on node `{el}`."
                )

        return values

    def get_params(self):
        """Returns block parameters."""
        return self.params or getattr(type(self), "params", {})

    def get_param_attr(self, name: str) -> str:
        """Return tag attribute for the provided parameter name."""
        return "data-block-" + name

    def get_param_attrs(self, renderer=None) -> dict[str, set[str] | None]:
        """
        Return a dict of all :py:attr:`param` attributes.

        When the value is ``None``, it means that any value is allowed.
        Otherwise, it provides a set of allowed values.
        """
        attrs = {self.get_param_attr(p): None for p in self.get_params().keys()}
        attrs["data-block"] = {self.name}
        return attrs


@dataclass
class VariableBlock(DynamicBlock):
    """A block linked to a single variable.

    The default implementation is used for rendering the variable.
    """

    repl: str = "{{{{ {variable} }}}}"
    name: str = "variable"
    tag: str = "span"

    params = {
        "variable": str,
    }
    required_params = {"variable"}

    def validate(self, renderer, el):
        """Ensure provided attribute matches a renderer variable."""
        values = super().validate(renderer, el)
        variable = values.get("variable")

        if not variable or not renderer.variables.resolve(variable):
            values["variable"] = None
        return values

    def convert_node(self, node, values):
        if not values.get("variable"):
            node.extract()
        else:
            super().convert_node(node, values)

    # TODO: get_param_attrs => data-block-variable values based on renderer's


@dataclass
class IfVariableBlock(VariableBlock):
    """A condition based on the existence of the provided variable."""

    repl: str = "{{% if {variable} %}}{content}{{% endif %}}"
    name: str = "ifvariable"
