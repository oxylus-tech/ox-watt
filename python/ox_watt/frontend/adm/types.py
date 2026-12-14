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
    choices: dict[str, Any] | None = None
    """ Field choices. """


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
    choices: dict[str, Type[Enum]]
