from dataclasses import field
from typing import ClassVar, Generic, TypeVar

from rest_framework import serializers


__all__ = ("SERIALIZER_FIELDS_MAP",)


TM = TypeVar("TM")
TF = TypeVar("TF")

type FieldMapDesc = dict[str, str] | str
type FieldMap[TF] = dict[TF, FieldMapDesc]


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


class BaseConvert(Generic[TM, TF]):
    map: ClassVar[FieldMap] = field(default_factory=dict)

    def get_field_map(self, item: TF) -> FieldMapDesc | None:
        if field_map := self.map.get(type(item)):
            return field_map

        # fallback using isinstance
        for ty, field_map in self.map.items():
            if isinstance(item, ty):
                return field_map

        return None
