import pytest

from ox_watt.utils.stores import KeyedStore


@pytest.fixture
def store():
    return KeyedStore("name")


class TestStore:
    def test_add(self, store, ds_item):
        store.add(ds_item)
        assert ds_item.name in store
        assert store.get(ds_item.name) is ds_item

    def test_extend(self, store, ds_item, ds_item_1):
        store.extend((ds_item, ds_item_1))

        assert store.get(ds_item.name) is ds_item
        assert store.get(ds_item_1.name) is ds_item_1

    def test_get_key(self, store, ds_item):
        assert store.get_key(ds_item) == ds_item.name
        assert store.get_key({"name": "alice"}) == "alice"

    def test_get_key_with_callable(self, store, ds_item):

        store.key = lambda v: v.value

        assert store.get_key(ds_item) == ds_item.value

    def test___setitem___check_key(self, store, ds_item):
        store[ds_item.name] = ds_item  # shall pass

        with pytest.raises(KeyError):
            store["wrong-name"] = ds_item
