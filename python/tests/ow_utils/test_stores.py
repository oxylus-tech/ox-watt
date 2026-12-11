from dataclasses import dataclass
import pytest

from ox_watt.utils.stores import KeyedStore


@dataclass
class Item:
    name: str
    value: int


@pytest.fixture
def store():
    return KeyedStore("name")


@pytest.fixture
def item():
    return Item("foo", 123)


@pytest.fixture
def item_1():
    return Item("bar", 234)


class TestStore:
    def test_add(self, store, item):
        store.add(item)
        assert item.name in store
        assert store.get(item.name) is item

    def test_extend(self, store, item, item_1):
        store.extend((item, item_1))

        assert store.get(item.name) is item
        assert store.get(item_1.name) is item_1

    def test_get_key(self, store, item):
        assert store.get_key(item) == item.name
        assert store.get_key({"name": "alice"}) == "alice"

    def test_get_key_with_callable(self, store, item):

        store.key = lambda v: v.value

        assert store.get_key(item) == item.value

    def test___setitem___check_key(self, store, item):
        store[item.name] = item  # shall pass

        with pytest.raises(KeyError):
            store["wrong-name"] = item
