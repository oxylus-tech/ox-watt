from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Type


@dataclass
class AdmRelation:
    repository: str
    """ Target adm model by repository name. """
    source: str
    """ Field on the current model providing the relation identifier. """
    many: bool = False
    """ Whether the relation resolved to multiple models. """


type AdmRelations = dict[str, AdmRelation]
""" Relation definitions by relation name. """


@dataclass
class AdmField:
    type: str
    """ Field type. """
    required: bool = False
    """ Field is required. """
    nullable: bool = False
    """ Field is nullable. """
    read_only: bool = False
    """ Field is read only. """
    write_only: bool = False
    """ Field is write only. """
    default: Any = None
    """ Field's default value. """

    options: dict[str, Any] = field(default_factory=dict)
    """ Other field's extra options. """
    choices: str | None = None
    """
    Field choices, as AdmEnum name.

    The enum shall be declared at
    """


type AdmFields = dict[str, AdmField]


@dataclass
class AdmEnum:
    entity: str
    """ The enum entity. """
    members: dict[str, Any]
    """ Enum members. """


@dataclass
class BaseAdmModel:
    entity: str | None = None
    """ The model entity. """
    idField: str = "id"
    """ Field used as id. """
    relations: AdmRelations | None = None
    """ Model relations. """
    fields: AdmFields | None = None
    """ Model fields. """


@dataclass
class AdmModel(BaseAdmModel):
    choices: dict[str, AdmEnum]


@dataclass
class AdmConfig(BaseAdmModel):
    """
    Configuration used to generate an :py:class:`AdmModel`.

    Common fields are reused as is. Other are generated.

    .. code-block:: python

        from .models import Visibility

        config = AdmConfig(
            entity="cms.Article",
            choices={
                # using an import path to a typescript object.
                "Status": "./types",
                # using a Choice class
                "Visibility": Visibility,
            }
        )

    """

    choices: dict[str, Type[Enum] | str]
    """
    Enums by name (as typescript class name).

    The value can either be:

    - An enum class (Django Choices subclass)
    - Or a typescript import string, as ``/path/to/module``
    """
