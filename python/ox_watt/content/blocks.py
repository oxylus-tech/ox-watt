from dataclasses import dataclass, field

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

    tag: str | list[str] = field(default_factory=lambda: ["span", "div"])
    """
    The tag searched to detect this block in the source code.
    """

    def run(self, renderer, soup):
        """Convert dynamic block into Django template code."""
        for node in soup.find_all(self.tag, {"data-block": self.name}):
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
        content = "".join(str(c) for c in el.contents)
        return {"content": content}


@dataclass
class VariableBlock(DynamicBlock):
    """A block linked to a single variable.

    The default implementation is used for rendering the variable.
    """

    repl: str = "{{{{ {variable} }}}}"
    name: str = "variable"
    tag: str = "span"

    def validate(self, renderer, el):
        """Ensure provided attribute matches a renderer variable."""
        path = el.get("data-block-variable")
        if path and renderer.variables.resolve(path):
            variable = path
        else:
            variable = None
        return {**super().validate(renderer, el), "variable": variable}

    def convert_node(self, node, values):
        if not values.get("variable"):
            node.replace_with(BeautifulSoup("", "html.parser"))
        else:
            super().convert_node(node, values)


@dataclass
class IfVariableBlock(VariableBlock):
    """A condition based on the existence of the provided variable."""

    repl: str = "{{% if {variable} %}}{content}{{% endif %}}"
    name: str = "ifvariable"
