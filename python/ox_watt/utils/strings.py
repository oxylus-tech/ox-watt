import re


__all__ = ("humanize_name",)


def humanize_name(name: str) -> str:
    """
    Convert an snake/camel case name into a human-readable title.

    Supports snake_case, camelCase and PascalCase names.

    :param name: Enum member name.
    :return: Human-readable title.
    """
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", name)
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    return name.replace("_", " ").title()
