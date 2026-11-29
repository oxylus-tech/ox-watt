import pytest

from ox_watt.django.serializers import (
    NestedInfo,
)
from tests.django_project.testapp.serializers import (
    NestedConfigSerializer,
    ParentSerializer,
)


def test_nested_info_defaults_to_delete():
    info = NestedInfo("children")

    assert info.field == "children"
    assert info.delete is True


def test_nested_info_can_disable_deletion():
    info = NestedInfo("children", delete=False)

    assert info.field == "children"
    assert info.delete is False


@pytest.mark.parametrize(
    ("field_name", "expected_delete"),
    [
        ("children", True),
        ("optional_children", False),
        ("configured_children", False),
        ("dict_children", False),
    ],
)
def test_nested_meta_normalizes_supported_formats(field_name, expected_delete):
    info = NestedConfigSerializer.Meta.nested[field_name]

    assert isinstance(info, NestedInfo)
    assert info.field == field_name
    assert info.delete is expected_delete


def test_nested_serializer_extracts_nested_data():
    serializer = ParentSerializer(
        data={
            "name": "Parent",
            "children": [{"name": "Child"}],
        }
    )

    assert serializer.is_valid(), serializer.errors

    validated_data = dict(serializer.validated_data)
    nested = serializer._pop_nested(validated_data)

    assert "children" not in validated_data
    assert len(nested) == 1

    field, values = next(iter(nested.items()))

    assert field is serializer.fields["children"]
    assert values == [{"name": "Child"}]


def test_nested_serializer_handles_missing_nested_data():
    serializer = ParentSerializer(data={"name": "Parent"})

    assert serializer.is_valid(), serializer.errors

    validated_data = dict(serializer.validated_data)

    assert serializer._pop_nested(validated_data) == {}
    assert validated_data["name"] == "Parent"


def test_nested_serializer_handles_empty_nested_list():
    serializer = ParentSerializer(data={"name": "Parent", "children": []})

    assert serializer.is_valid(), serializer.errors

    validated_data = dict(serializer.validated_data)

    assert serializer._pop_nested(validated_data) == {}
