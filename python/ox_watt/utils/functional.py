from typing import Any, Callable


__all__ = ("get_member", "resolve_path")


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
