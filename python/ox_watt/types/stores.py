from typing import Any, Generic, TypeVar, ClassVar, Iterable

from pydantic import RootModel, model_validator, model_serializer

from ox_watt.utils.stores import KeyedStore, KeyGetter


__all__ = ("StoreAsList",)


T = TypeVar("T")


class StoreAsList(RootModel[list[T]], Generic[T]):
    """Pydantic model representing a keyed store serialized as a list."""

    key: ClassVar[KeyGetter[T]]
    """Attribute or callable used to retrieve an item's key."""

    @model_validator(mode="before")
    @classmethod
    def validate_input(cls, value: Any) -> Any:
        """Normalize input into a list of items."""
        if isinstance(value, KeyedStore):
            return list(value.values())

        return value

    @model_validator(mode="after")
    def initialize_store(self):
        """Replace the validated list with a keyed store."""
        store = KeyedStore[T](self.key, self.root)
        self.__dict__["root"] = store
        return self

    @model_serializer(mode="plain")
    def serialize(self) -> list[T]:
        """Serialize the store as a list of items."""
        return list(self.root.values())

    def add(self, item: T) -> None:
        """Add or replace an item."""
        self.root.add(item)

    def extend(self, items: Iterable[T]) -> None:
        """Add or replace multiple items."""
        self.root.extend(items)

    def get_key(self, item: T) -> str:
        """Return the key associated with an item."""
        return self.root.get_key(item)

    def __getitem__(self, key: str) -> T:
        """Return an item by its key."""
        return self.root[key]

    def __setitem__(self, key: str, item: T) -> None:
        """Set an item by its key."""
        self.root[key] = item

    def __delitem__(self, key: str) -> None:
        """Delete an item by its key."""
        del self.root[key]

    def __contains__(self, key: object) -> bool:
        """Check whether an item key exists."""
        return key in self.root

    def __iter__(self):
        """Iterate over item keys."""
        return iter(self.root)

    def __len__(self) -> int:
        """Return the number of items."""
        return len(self.root)

    def get(self, key: str, default=None):
        """Return an item or a default value."""
        return self.root.get(key, default)

    def keys(self):
        """Return the store's keys."""
        return self.root.keys()

    def values(self):
        """Return the store's values."""
        return self.root.values()

    def items(self):
        """Return the store's key-item pairs."""
        return self.root.items()

    def pop(self, key):
        """Remove item from the store."""
        return self.root.pop(key)
