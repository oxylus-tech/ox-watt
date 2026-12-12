from typing import ClassVar, Generic, TypeVar

from rest_framework import serializers

from .types import AdmField


__all__ = ("SERIALIZER_FIELDS_MAP", "BaseConvert")


TM = TypeVar("TM")
TF = TypeVar("TF")

type FieldMapDesc = dict[str, str] | str
"""
Described how a single backend field is mapped.

It can either be a string (ADM field type), or a dict of options. In this last
case, it MUST have a ``__type__`` item with its value to the ADM field name.
"""

type FieldsMap[TF] = dict[TF, FieldMapDesc]
"""
Described how backend fields are mapped.
"""


SERIALIZER_FIELDS_MAP: FieldsMap = {
    serializers.CharField: {
        "__type__": "StringField",
        "min_length": "minLength",
        "max_length": "maxLength",
        "allow_blank": "allowBlank",
    },
    serializers.IntegerField: {"__type__": "IntegerField", "min_value": "min", "max_value": "max"},
    serializers.BigIntegerField: {"__type__": "IntegerField", "min_value": "min", "max_value": "max"},
    serializers.FloatField: {"__type__": "NumberField", "min_value": "min", "max_value": "max"},
    serializers.DecimalField: {"__type__": "NumberField", "min_value": "min", "max_value": "max"},
    serializers.DateField: "DateField",
    serializers.DateTimeField: "DateField",
    serializers.JSONField: "JSONField",
    # serializers.ChoiceField: None,
    # serializers.MultipleChoiceField: None,
    # serializers.ListField: None,
}
""" Field mapping for django rest framework serializers. """


class BaseConvert(Generic[TM, TF]):
    field_map: ClassVar[dict[str, str]]
    fields_map: ClassVar[FieldsMap]

    def get_adm_field(self, field: TF, **kwargs) -> AdmField | None:
        """
        Return the AdmField from the provided backend field.

        :param field: the field to map into AdmField.
        :param **kwargs: override attributes (except for ``options`` that is merged).
        :returns: an AdmField instance mapped from the provided backend field
        """
        ty, opts_map = self.get_adm_field_map(field)

        # map adm field attributes
        attrs = {
            k: v
            for k, v in ((adm_attr, getattr(field, attr, None)) for attr, adm_attr in self.field_map.items())
            if v is not None
        }
        options = {
            k: v
            for k, v in ((adm_attr, getattr(field, attr, None)) for attr, adm_attr in opts_map.items())
            if v is not None
        }
        options.update(kwargs.pop("options", {}))

        attrs.update(**kwargs)
        attrs["options"] = options
        return AdmField(**attrs)

    def get_adm_field_map(self, item: TF) -> FieldMapDesc:
        """Return the field map from the provided backend type."""
        field_map = self.fields_map.get(type(item))
        if not field_map:
            # fallback using isinstance
            for ty, map in self.fields_map.items():
                if isinstance(item, ty):
                    field_map = map

        match field_map:
            case str():
                return {"__type__": field_map}
            case None:
                return {"__type__": "Field"}
            case dict():
                return field_map
            case _:
                raise ValueError(f"Invalid field map `{field_map}`")
