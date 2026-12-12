from dataclasses import dataclass, field
from typing import Any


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


@dataclass
class AdmModel:
    name: str
    """ The model name. """
    app: str
    """ The model application label. """
    idField: str = "id"
    """ Field used as id. """
    relations: list[AdmRelation] | None = None
    """ Model relations. """
