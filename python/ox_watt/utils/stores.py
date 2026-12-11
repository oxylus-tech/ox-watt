from collections import UserDict
from typing import Callable, Iterable, Generic, TypeVar


__all__ = ("KeyGetter", "KeyedStore")


T = TypeVar("T")
type KeyGetter[T] = str | Callable[[T], str]
"""
A key getter, either as an attribute name or a method that returns it.
"""


class KeyedStore(UserDict[str, T], Generic[T]):
    """
    Store of items, using provided key getter to index them.
    """

    key: KeyGetter[T]
    """ Attribute or method to get an item's key. """

    def __init__(self, key: KeyGetter[T], items: Iterable[T] = ()):
        super().__init__()
        self.key = key
        self.extend(items)

    def add(self, item: T):
        """Add an item on the store."""
        item_key = self.get_key(item)
        self.data[item_key] = item

    def extend(self, items: Iterable[T]):
        """Add multiple items on the store."""
        self.data.update((self.get_key(item), item) for item in items)

    def get_key(self, item: T):
        """Return the key for the provided item."""
        if isinstance(self.key, str):
            if isinstance(item, dict):
                return item.get(self.key)
            return getattr(item, self.key)
        return self.key(item)

    def __setitem__(self, key: str, value: T):
        item_key = self.get_key(value)
        if item_key != key:
            raise KeyError(f"The provided key `{key}` does not match item's one `{item_key}`")
        super().__setitem__(key, value)
