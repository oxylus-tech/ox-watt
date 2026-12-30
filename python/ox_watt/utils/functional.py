from copy import copy
from typing import Any, Callable


__all__ = ("Owned", "get_member", "resolve_path", "get_mapped_values")


class Owned:
    """Class designed to be owned by a parent one, referencing it.

    The ``_owner`` attribute is set **after** instanciation, using
    :py:meth:`contribute`. This method ensure to create a shallow
    copy of self that can be referenced by owner class.
    """

    _owner: object | None = None

    def contribute(self, owner: object):
        """Copy self, assign owner and return."""
        self = copy(self)
        self._owner = owner
        return self


def get_member(item, name) -> Any | None:
    """
    From a provided object or dict, return child attribute or object.

    It supports: dict and object.
    """
    if isinstance(item, dict):
        return item.get(name)
    return getattr(item, name)


def resolve_path(root, path: str, sep: str = ".", get: Callable[[Any, str], Any] = get_member):
    """
    Resolve a path from a root object.

    Example:

    .. code-block:: python

        @dataclass
        class Item:
            name: str
            value: int

        item = Item("Alice", 123)
        root = {"foo": {"bar": item}}
        assert resolve_path(root, "foo.bar") is item
        assert resolve_path(root, "foo/bar/name", sep="/") == "Alice"

    :param root: root object.
    :param path: path to nested child or attribute.
    :param sep: path names separator.
    :param get: getter function.
    """
    name, *stems = path.split(sep)
    if not name:
        return None

    item = get(root, name)
    for stem in stems:
        if not item:
            return None
        item = get(item, stem)
    return item


def get_mapped_values(item: object | dict[str, Any], map: dict[str, str], resolve: bool = False) -> dict[str, Any]:
    """
    Return a dict of values from the provided item using the provided mapping.

    :param item: the object to get values from
    :param map: the mapping, as dict of ``{source_attr: dest_attr}``
    :param resolve: resolve each mapping using :py:func:`resolve_path`.
    """
    if resolve:
        getter = resolve_path
    elif isinstance(item, dict):

        def getter(i, a):
            i.get(a)

    else:

        def getter(i, a):
            getattr(i, a, None)

    return {dest_attr: getter(item, src_attr) for src_attr, dest_attr in map.items()}
