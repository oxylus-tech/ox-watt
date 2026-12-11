import pytest
from pydantic import BaseModel

from ox_watt.utils.stores import KeyedStore
from ox_watt.types.stores import StoreAsList


class Item(BaseModel):
    name: str
    value: int


class MyStore(StoreAsList[Item]):
    key = "name"


@pytest.fixture
def item():
    return Item(name="foo", value=123)


@pytest.fixture
def item_1():
    return Item(name="var", value=234)


class TestStoreAsList:
    def test_validate_with_list(self, item, item_1):
        store = MyStore.validate([item, item_1])
        assert store.get(item.name) is item
        assert store.get(item_1.name) is item_1

    def test_validate_with_keyed_store(self, item, item_1):
        keyed_store = KeyedStore("name", [item, item_1])
        store = MyStore.validate(keyed_store)

        assert store.get(item.name) is item
        assert store.get(item_1.name) is item_1

    def test_serialize(self, item, item_1):
        store = MyStore.validate([item, item_1])
        serialized = store.serialize()

        assert isinstance(serialized, list)
        assert serialized == [item, item_1]
