from ox_watt.utils.stores import KeyedStore
from ox_watt.types.stores import StoreAsList
from ..conftest import PyItem


class MyStore(StoreAsList[PyItem]):
    key = "name"


class TestStoreAsList:
    def test_validate_with_list(self, py_item, py_item_1):
        store = MyStore.validate([py_item, py_item_1])
        assert store.get(py_item.name) is py_item
        assert store.get(py_item_1.name) is py_item_1

    def test_validate_with_keyed_store(self, py_item, py_item_1):
        keyed_store = KeyedStore("name", [py_item, py_item_1])
        store = MyStore.validate(keyed_store)

        assert store.get(py_item.name) is py_item
        assert store.get(py_item_1.name) is py_item_1

    def test_serialize(self, py_item, py_item_1):
        store = MyStore.validate([py_item, py_item_1])
        serialized = store.serialize()

        assert isinstance(serialized, list)
        assert serialized == [py_item, py_item_1]
