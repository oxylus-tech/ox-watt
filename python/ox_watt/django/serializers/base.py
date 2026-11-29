from django.shortcuts import get_object_or_404
from rest_framework import serializers


__all__ = (
    "RelatedField",
    "RelatedObjectField",
    "ModelSerializer",
    "CreateOnlySerializer",
)


class RelatedField(serializers.SlugRelatedField):
    """Provide related field based on uuid."""

    def __init__(self, **kwargs):
        kwargs.setdefault("slug_field", "uuid")
        super().__init__(**kwargs)


class RelatedObjectField(RelatedField):
    """
    A DRF field that:
    - On input (deserialization): takes a UUID and returns the related instance.
    - On output (serialization): returns the serialized object as a dict.
    """

    def __init__(self, queryset, serializer_class, **kwargs):
        """
        :param queryset: Queryset for the related model (like RelatedField)
        :param serializer_class: Serializer to use when returning the full object
        """
        self.serializer_class = serializer_class
        super().__init__(queryset=queryset, **kwargs)

    def to_internal_value(self, data):
        """
        Convert UUID to model instance.
        """
        if not data:
            return None
        # assume data is UUID
        return get_object_or_404(self.queryset, uuid=data)

    def to_representation(self, value):
        """
        Return the full serialized object.
        """
        serializer = self.serializer_class(value, context=self.context)
        return serializer.data


class ModelSerializer(serializers.ModelSerializer):
    """
    This ModelSerializer provides ``id`` field defaulted to model's uuid.
    """

    id = serializers.UUIDField(source="uuid", read_only=True, required=False)

    class Meta:
        fields = ("id",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "uuid" in self.fields:
            del self.fields["uuid"]


class CreateOnlySerializer(serializers.Serializer):
    """
    A serializer that allows fields to be created but not updated.

    Those fields are declared on the ``Meta.create_only`` attribute, as:

    .. code-block:: python

        class MySerializer(CreateOnlySerializer):
            foo = serializers.CharField()
            bar = serializers.CharField()

            class Meta:
                create_only = ("bar",)

    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        create_only = getattr(self.Meta, "create_only", None)
        if self.instance and create_only:
            for field in create_only:
                self.fields.get(field).read_only = True
