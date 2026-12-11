"""
This module provides descriptors and utilities to work with the frontend application.

A Descriptor is simply a data model with name, title, icon and description.
This is used for example to pass on menus and actions.

We provide different functions as :py:func:`group_descriptor_from_model`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from enum import Enum
from typing import Any, TypeVar, Generator

from django.db import models
from django.utils.translation import gettext
from django.utils.encoding import force_str
from pydantic import BaseModel, Field

from ..utils.strings import humanize_name
from ..utils.functional import resolve_path, get_member
from .stores import StoreAsList


__all__ = (
    "Descriptor",
    "DescriptorItems",
    "GroupDescriptor",
    "descriptor_from_field",
    "group_descriptor_from_model",
    "descriptor_from_enum",
    "group_descriptor_from_enum",
)


class Descriptor(BaseModel):
    """
    Represent common descriptive properties.

    Maps to typescript `ox-watt/Descriptor`.
    """

    name: str
    title: str
    description: str | None = None
    icon: str | None = None


class DescriptorItems(StoreAsList):
    key = "name"

    def resolve(self, path: str):
        """Resolve item using provided path."""
        return resolve_path(self, path, get=self._resolve_get)

    @staticmethod
    def _resolve_get(item: Any, name: str):
        if isinstance(item, DescriptorItems):
            return item.get(name)
        if isinstance(item, GroupDescriptor):
            return item.items.get(name)
        return get_member(item, name)


class GroupDescriptor(Descriptor):
    """
    Represent a group of descriptors.

    Maps to typescript `ox-watt/GroupDescriptor`.
    """

    items: DescriptorItems[Descriptor | GroupDescriptor] = Field(default_factory=list)

    def resolve(self, path: str):
        """Resolve item using the provided path."""
        return self.items.resolve(path)

    def descriptors(self, recursive: bool = False) -> Generator[Descriptor, None]:
        """Yield nested descriptors."""
        for item in self.items:
            if isinstance(item, GroupDescriptor):
                if recursive:
                    yield from item.descriptors(recursive=True)
            else:
                yield item


DescriptorT = TypeVar("DescriptorT", bound=BaseModel)
GroupDescriptorT = TypeVar("GroupDescriptorT", bound=BaseModel)


def descriptor_from_field(
    field: models.Field,
    *,
    icon: str | None = None,
    extra: Mapping[str, Any] | None = None,
    descriptor_cls: type[DescriptorT] = Descriptor,
    group_cls: type[GroupDescriptorT] = GroupDescriptor,
) -> DescriptorT | GroupDescriptorT:
    """
    Create a descriptor from a Django model field.

    The field's verbose name and help text are resolved using the
    currently active Django language.

    :param field: Django model field.
    :param icon: Optional icon associated with the descriptor.
    :param extra: Additional attributes passed to the descriptor.
    :param descriptor_cls: Pydantic model class used to create the descriptor.
    :return: Generated descriptor.
    """
    data = {
        "name": field.name,
        "title": force_str(gettext(field.verbose_name)),
        "description": force_str(gettext(field.help_text)) or None,
        "icon": icon,
        **(extra or {}),
    }

    if field.choices:
        data["items"] = [
            descriptor_cls(
                name=force_str(value),
                title=force_str(gettext(label)),
            )
            for value, label in field.choices
        ]
        return group_cls(**data)
    return descriptor_cls(**data)


def group_descriptor_from_model(
    model: type[models.Model],
    fields: Sequence[str],
    *,
    icon: str | None = None,
    extra: Mapping[str, Any] | None = None,
    descriptor_extra: Mapping[str, Any] | None = None,
    descriptor_cls: type[DescriptorT] = Descriptor,
    group_cls: type[GroupDescriptorT] = GroupDescriptor,
) -> GroupDescriptorT:
    """
    Create a group descriptor from a Django model.

    Each requested field is converted into a descriptor. The group
    uses the model's verbose name and plural verbose name.

    :param model: Django model class.
    :param fields: Names of the model fields to include.
    :param icon: Optional icon associated with the group.
    :param extra: Additional attributes passed to the group descriptor.
    :param descriptor_extra: Additional attributes passed to each field descriptor.
    :param descriptor_cls: Pydantic model class used for field descriptors.
    :param group_cls: Pydantic model class used for the group descriptor.
    :return: Generated group descriptor.
    :raises FieldDoesNotExist: If a requested field does not exist.
    """
    opts = model._meta

    items = [
        descriptor_from_field(
            opts.get_field(field_name),
            extra=descriptor_extra,
            descriptor_cls=descriptor_cls,
        )
        for field_name in fields
    ]

    data = {
        "name": opts.label_lower,
        "title": force_str(gettext(opts.verbose_name)),
        "description": None,
        "icon": icon,
        "items": items,
        **(extra or {}),
    }

    return group_cls(**data)


def descriptor_from_enum(
    member: Enum,
    *,
    icon: str | None = None,
    extra: Mapping[str, Any] | None = None,
    descriptor_cls: type[DescriptorT] = Descriptor,
    group_cls: type[GroupDescriptorT] = GroupDescriptor,
) -> DescriptorT:
    """
    Create a descriptor from an enum member.

    Django TextChoices and IntegerChoices labels are resolved using
    the currently active Django language. For regular enums, the
    member value is used as the title.

    :param member: Enum member.
    :param icon: Optional icon associated with the descriptor.
    :param extra: Additional attributes passed to the descriptor.
    :param descriptor_cls: Pydantic model class used to create the descriptor.
    :return: Generated descriptor.
    """
    label = getattr(member, "label", member.value)

    data = {
        "name": member.name,
        "title": force_str(gettext(label)),
        "description": None,
        "icon": icon,
        **(extra or {}),
    }

    return descriptor_cls(**data)


def group_descriptor_from_enum(
    enum_cls: type[Enum],
    *,
    name: str | None = None,
    title: str | None = None,
    description: str | None = None,
    icon: str | None = None,
    extra: Mapping[str, Any] | None = None,
    descriptor_extra: Mapping[str, Any] | None = None,
    descriptor_cls: type[DescriptorT] = Descriptor,
    group_cls: type[GroupDescriptorT] = GroupDescriptor,
) -> GroupDescriptorT:
    """
    Create a group descriptor from an enum class.

    Each enum member is converted into a descriptor.

    :param enum_cls: Enum class.
    :param name: Optional group name. Defaults to the enum class name.
    :param title: Optional group title. Defaults to the enum class name.
    :param description: Optional group description.
    :param icon: Optional icon associated with the group.
    :param extra: Additional attributes passed to the group descriptor.
    :param descriptor_extra: Additional attributes passed to each member descriptor.
    :param descriptor_cls: Pydantic model class used for member descriptors.
    :param group_cls: Pydantic model class used for the group descriptor.
    :return: Generated group descriptor.
    """
    items = [
        descriptor_from_enum(
            member,
            extra=descriptor_extra,
            descriptor_cls=descriptor_cls,
        )
        for member in enum_cls
    ]

    data = {
        "name": name or enum_cls.__name__,
        "title": title or humanize_name(enum_cls.__name__),
        "description": description,
        "icon": icon,
        "items": items,
        **(extra or {}),
    }

    return group_cls(**data)
