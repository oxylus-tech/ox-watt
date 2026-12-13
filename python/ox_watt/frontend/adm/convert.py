from abc import ABC, abstractmethod
from typing import ClassVar, Generic, TypeVar, Type, Iterable

from django.core.exceptions import FieldDoesNotExist
from rest_framework import serializers

from ox_watt.utils.functional import get_mapped_values
from .types import AdmField, AdmFields, AdmModel, AdmRelation, AdmRelations


__all__ = ("BaseConvert", "ConvertSerializer")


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


class BaseConvert(Generic[TM, TF], ABC):
    field_map: ClassVar[dict[str, str]]
    """ Main field mappings. """
    fields_map: ClassVar[FieldsMap]
    """ Per field type mappings. """

    @abstractmethod
    def get_adm_model(self, item: TM) -> AdmModel | None:
        pass

    def get_adm_fields(self, items: Iterable[tuple[str, TM]]) -> AdmFields:
        """Return the fields of the source model."""
        return {name: self.get_adm_field(item) for name, item in items}

    def get_adm_field(self, field: TF, **kwargs) -> AdmField | None:
        """
        Return the AdmField from the provided backend field.

        :param field: the input field to map into AdmField.
        :param **kwargs: override attributes (except for ``options`` that is merged).
        :returns: an AdmField instance mapped from the provided backend field
        """
        options_map = self.get_adm_field_options_map(field)
        options = get_mapped_values(field, options_map)
        if opts := kwargs.pop("options", None):
            options.update(opts)

        attrs = get_mapped_values(field, self.field_map)
        attrs.update(**kwargs)
        attrs["options"] = options
        return AdmField(**attrs)

    def get_adm_field_options_map(self, field: TF) -> FieldMapDesc:
        """
        Return the field map from the provided backend type.

        This includes:

            - Main field mapping (:py:attr:`field_map`)


        """
        field_map = self.fields_map.get(type(field))
        if field_map is None:
            for cls in type(field).__mro__:
                if cls in self.fields_map:
                    field_map = self.fields_map[cls]
                    break

        match field_map:
            case str():
                return {"__type__": field_map}
            case None:
                return {"__type__": "Field"}
            case dict():
                return field_map
            case _:
                raise ValueError(f"Invalid field map `{field_map}`")


class ConvertSerializer(BaseConvert[Type[serializers.Serializer], serializers.Field]):
    """Convert a serializer into an ADMModel."""

    field_map = {
        "read_only": "read_only",
        "write_only": "write_only",
        "required": "required",
        "default": "default",
        "allow_null": "nullable",
    }

    fields_map = {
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
        serializers.BooleanField: "BooleanField",
        serializers.DateField: "DateField",
        serializers.DateTimeField: "DateField",
        serializers.JSONField: "JSONField",
        serializers.ListField: "ListField",
        # serializers.ChoiceField: None,
        # serializers.MultipleChoiceField: None,
    }

    def get_adm_model(self, serializer: Type[serializers.Serializer]) -> AdmModel | None:
        item = serializer()

        meta = getattr(serializer, "Meta", None)
        declared = getattr(meta, "adm", None)
        model = meta and getattr(meta, "model", None)

        kwargs = {
            "entity": getattr(declared, "entity"),
            "idField": getattr(declared, "idField"),
        }

        if model and not kwargs["entity"]:
            kwargs["entity"] = model._meta.label_lower

        if not kwargs["entity"]:
            raise ValueError(
                "No entity could be determined. Either provide a model on "
                "the serializer or an entity in its ADM configuration."
            )

        generated_fields = self.get_adm_fields(
            (name, field) for name, field in item.fields.items() if name not in kwargs["fields"]
        )
        declared_fields = getattr(declared, "fields", None) or {}

        generated_relations = self.get_adm_relations(item)
        declared_relations = getattr(declared, "relations", None) or {}

        kwargs["fields"] = {**generated_fields, **declared_fields}
        kwargs["relations"] = {**generated_relations, **declared_relations}

        return AdmModel(**kwargs)

    def get_adm_field(self, field: TF, **kwargs) -> AdmField | None:
        if isinstance(field, serializers.ListField):
            kwargs.setdefault("options", {})
            kwargs["options"]["child"] = self.get_adm_field(field.child)
        return super().get_adm_field(field, **kwargs)

    def get_adm_relations(
        self,
        serializer: serializers.Serializer,
    ) -> AdmRelations:
        """Resolve the relations exposed by a serializer."""

        relations = {}
        model = getattr(getattr(serializer, "Meta", None), "model", None)

        for name, field in serializer.fields.items():
            many = isinstance(field, serializers.ManyRelatedField)

            # Unwrap multiple related fields.
            if many:
                field = field.child_relation

            # Only consider related fields.
            if not isinstance(
                field,
                (
                    serializers.SlugRelatedField,
                    serializers.PrimaryKeyRelatedField,
                ),
            ):
                continue

            source = field.source or name
            if source == "*":
                continue

            # Resolve the corresponding Django model field.
            model_field = None
            if model:
                try:
                    model_field = model._meta.get_field(source.split(".", 1)[0])
                except FieldDoesNotExist:
                    pass

            # Resolve the related model.
            queryset = field.get_queryset()
            related_model = queryset.model if queryset is not None else None

            if related_model is None and model_field is not None:
                related_model = getattr(model_field, "related_model", None)

            if related_model is None:
                continue

            relations[name] = AdmRelation(
                repository=related_model._meta.label_lower,
                source=source,
                many=many,
            )

        return relations
