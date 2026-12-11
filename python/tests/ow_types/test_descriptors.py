from ox_watt.types.descriptors import (
    Descriptor,
    GroupDescriptor,
    descriptor_from_field,
    group_descriptor_from_enum,
    group_descriptor_from_model,
)

from tests.django_project.testapp.models import SharedStatus, Value


class TestDescriptorFromField:
    def test_simple_field(self):
        field = Value._meta.get_field("name")
        desc = descriptor_from_field(field, icon="mdi-icon")

        assert isinstance(desc, Descriptor) and not isinstance(desc, GroupDescriptor)
        assert desc.name == "name"
        assert desc.title == "Name"
        assert desc.description == "Name of the value."
        assert desc.icon == "mdi-icon"

    def test_field_with_choices(self):
        field = Value._meta.get_field("status")
        desc = descriptor_from_field(field)

        assert isinstance(desc, GroupDescriptor)
        assert desc.name == "status"
        assert desc.title == "Status"
        assert list(desc.items.values()) == [
            Descriptor(name="active", title="Active"),
            Descriptor(name="inactive", title="Inactive"),
        ]


class TestGroupDescriptorFromModel:
    def test_simple_model(self):
        desc = group_descriptor_from_model(Value, ["name", "value"])

        assert isinstance(desc, GroupDescriptor)
        assert desc.name == "testapp.value"
        assert desc.title == "Value"
        assert list(desc.items.values()) == [
            Descriptor(name="name", title="Name", description="Name of the value."),
            Descriptor(name="value", title="Value"),
        ]


class TestGroupDescriptorFromEnum:
    def test_simple_enum(self):
        desc = group_descriptor_from_enum(SharedStatus)

        assert desc.name == "SharedStatus"
        assert desc.title == "Shared Status"
        assert list(desc.items.values()) == [
            Descriptor(name="ENABLED", title="Enabled"),
            Descriptor(name="DISABLED", title="Disabled"),
        ]
