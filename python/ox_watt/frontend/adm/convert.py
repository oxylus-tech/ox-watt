from dataclasses import field
from typing import Any, ClassVar, Generic, TypeVar

from rest_framework import serializers

from .types import AdmField


__all__ = ("SERIALIZER_FIELDS_MAP", "BaseConvert")


TM = TypeVar("TM")
TF = TypeVar("TF")

type FieldMapDesc = dict[str, str] | str
"""
Described how a single backend field is mapped.

It can either be a string (ADM field name), or a dict of options. In this last
case, it MUST have a ``__name__`` item with its value to the ADM field name.
"""

type FieldMap[TF] = dict[TF, FieldMapDesc]
"""
Described how backend fields are mapped.
"""


SERIALIZER_FIELDS_MAP: FieldMap = {
    serializers.CharField: {
        "__name__": "StringField",
        "min_length": "minLength",
        "max_length": "maxLength",
        "allow_blank": "allowBlank",
    },
    serializers.IntegerField: {"__name__": "IntegerField", "min_value": "min", "max_value": "max"},
    serializers.BigIntegerField: {"__name__": "IntegerField", "min_value": "min", "max_value": "max"},
    serializers.FloatField: {"__name__": "NumberField", "min_value": "min", "max_value": "max"},
    serializers.DecimalField: {"__name__": "NumberField", "min_value": "min", "max_value": "max"},
    serializers.DateField: "DateField",
    serializers.DateTimeField: "DateField",
    serializers.JSONField: "JSONField",
    # serializers.ChoiceField: None,
    # serializers.MultipleChoiceField: None,
    # serializers.ListField: None,
}
""" Field mapping for django rest framework serializers. """


class BaseConvert(Generic[TM, TF]):
    map: ClassVar[FieldMap] = field(default_factory=dict)

    def get_field(self, item: TF, options: dict[str, Any]) -> tuple[str, AdmField] | None:
        """Return the AdmField from the provided backend type."""
        map = self.get_field_map(item)

        if isinstance(map, str):
            name = map
        else:
            name = map.pop("__name__")

        return [name, AdmField()]
        # TODO:
        # - map to AdmField.options from the provided item's values
        # - options as AdmField kwargs.

    def get_field_map(self, item: TF) -> FieldMapDesc | None:
        """Return the field map from the provided backend type."""
        if field_map := self.map.get(type(item)):
            return field_map

        # fallback using isinstance
        for ty, field_map in self.map.items():
            if isinstance(item, ty):
                return field_map

        return None
