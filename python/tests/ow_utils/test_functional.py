from ox_watt.utils.functional import get_member, resolve_path, get_mapped_values


def test_get_member(ds_item):
    assert get_member(ds_item, "name") == ds_item.name
    assert get_member(ds_item, "value") == ds_item.value
    assert get_member({"foo": "bar"}, "foo") == "bar"


def test_resolve_path(ds_item):
    tree = {"foo": {"bar": ds_item}}

    assert resolve_path(tree, "foo.bar.name") == ds_item.name


def test_get_mapped_values_with_object_and_dict(ds_item):
    map = {"name": "newName", "value": "newValue", "missing": "newMissing"}
    expected = {"newName": ds_item.name, "newValue": ds_item.value, "newMissing": None}

    assert get_mapped_values(ds_item, map) == expected
    assert get_mapped_values({"name": ds_item.name, "value": ds_item.value}, map) == expected


def test_get_mapped_values_with_resolve(ds_item):
    map = {"foo.name": "newName", "foo.value": "newValue"}

    assert get_mapped_values({"foo": ds_item}, map, resolve=True) == {
        "newName": ds_item.name,
        "newValue": ds_item.value,
    }
