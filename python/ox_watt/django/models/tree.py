"""
This module provide abstract models to work with trees. It is initially inspired
by django-mptt with different improvements.

Features
--------

- :py:class:`TreeNode`: a configurable tree node. You can have multiple trees
  for each. Configuration is done using :py:class:`TreeNodeConfig`.
- :py:class:`TreeLeaf`: optional leaf model that can be added to a node.
- custom field for node's parent and name, path separator, unicity.
- handle common operation on tree node and leafs.


Example
-------

.. code-block:: python

    class MyNode(TreeNode):
        # leaves_field designate we have a related TreeLeaf model.
        _node_config = TreeNodeConfig(leaves_field="leaves")

    class MyLeaf(TreeLeaf):
        parent = models.ForeignKey(MyNode, models.CASCADE, related_name="leaves")


    # Create nodes...
    root_node = MyNode.objects.create(name="root")
    other_root_node = MyNode.objects.create(name="second-root")

    child_1 = MyModel.objects.create(name="child-1", parent=root_node)
    child_2 = MyModel.objects.create(name="child-2", parent=root_node)

    # Operations
    child_2.move_to(child_1)
    root_node.insert(child_2)

    # Get relatives...
    child_1.get_siblings()      # sibling nodes
    child_1.get_children()      # direct descendants
    child_1.get_descendants()   # all descendants
    child_1.get_descendants(inclusive=True)   # all descendants including self
    child_2.get_ancestors()     # all ancestors
    child_2.get_ancestors(inclusive=True)     # all ancestors including self

You can use :py:attr:`BaseTreeNode.tree_id` to assign nodes and leaves to particular
tree. This allows for example to have multiple node with the same path:

.. code-block:: python

    # We use this class to avoid race condition on id acquisition.
    # But you're not constraint to use it.
    from ox_watt.django.models import ModelIdCounter

    tree_id_1 = ModelIdCounter.objects.acquire(MyNode)
    tree_id_2 = ModelIdCounter.objects.acquire(MyNode)

    root_1 = MyNode.objects.create(name="root", tree_id=tree_id_1)
    root_2 = MyNode.objects.create(name="root", tree_id=tree_id_2)

.. note::

    Tree id is propagated to children, and taken from the parent on insert/move.
    However this is still up to you to manage tree_id acquisition and cross-trees
    operations.

Custom related fields:

.. code-block:: python

    class MyFolder(TreeNode):
        folder = models.ForeignKey(MyFolder, models.CASCADE, related_name="files")

        _node_config = TreeNodeConfig(leaves_field="files")

        # Clear up parent model field
        # You can do the same for name if you want to change it
        parent = None


    class MyFile(TreeLeaf):
        folder = models.ForeignKey(MyFolder, models.CASCADE, related_name="files")

        _node_config = TreeLeafConfig(parent_field="folder")
        parent = None


Configuration
-------------

You can configure the data model and some behaviors using :py:class:`TreeNodeConfig`
and :py:class:`TreeLeafConfig` on the concrete models.


Concurrency
-----------

Since it can be really complex to handle concurrency with trees, you can use
a global lock as the following:

.. code-block:: python

    from django.db import transaction
    from ox_watt.django.models import IntLock

    # ...
    # my_node = ...

    with transaction.atomic():
        IntLock.objects.acquire(MyNode, my_node.tree_id)
        # Perform tree operation

        # If you're doing cross-trees operation, you'll have to lock
        # the other tree's id.


"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Type


from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Value, Q, OuterRef, Subquery, F
from django.db.models.functions import Concat, Substr
from django.utils.translation import gettext_lazy as _

from .save_hook import SaveHook, SaveHookQuerySet


__all__ = ("TreeNodeConfig", "TreeLeafConfig", "TreeNodeQuerySet", "TreeNode", "TreeLeafQuerySet", "TreeLeaf")


@dataclass
class BaseTreeNodeConfig:
    """Configuration of a TreeNode model."""

    parent_field: str = "parent"
    """ Field used to target the parent node. """
    name_field: str = "name"
    """ Field used as node path part. """
    sep: str = "/"
    """ Path separator. """
    unique: bool = True
    """ If True, ensure path is unique. """

    @property
    def parent_id_field(self):
        return self.parent_field + "_id"


@dataclass
class TreeNodeConfig(BaseTreeNodeConfig):
    """Configuration of a TreeNode model."""

    leaves_field: str | None = None
    """Reverse relation to the leaf model."""


@dataclass
class TreeLeafConfig(BaseTreeNodeConfig):
    """Configuration of a TreeLeaf model."""

    pass


class BaseTreeNodeQuerySet(SaveHookQuerySet):
    @property
    def node_config(self) -> BaseTreeNodeConfig:
        return self.model._node_config

    def root_nodes(self) -> BaseTreeNode:
        """Root nodes."""
        return self.filter(**{self.node_config.parent_field: None})

    def find_clone(self, node: BaseTreeNode, **lookups) -> BaseTreeNodeQuerySet:
        """
        Search for a node that would be the same as this one.
        This is used in order to search for colliding paths.

        .. note::

            You can use a different model subclass of BaseTreeNodeQuerySet
            that don't inherit from the queryset's model.

        :param node: node to look.
        :param **lookup: extra filters to add.
        """
        node_config = self.node_config
        self = self.filter(
            **{
                **lookups,
                "tree_id": node.tree_id,
                node_config.name_field: node.get_node_name(),
                node_config.parent_id_field: node.get_node_parent_id(),
            }
        )
        if node.pk and issubclass(node._meta.concrete_model, self.model._meta.concrete_model):
            return self.exclude(pk=node.pk)
        return self


class TreeNodeQuerySet(BaseTreeNodeQuerySet):
    def root_nodes(self) -> TreeNodeQuerySet:
        """Return root nodes."""
        return self.filter(level=0)

    def descendants(self, node, inclusive: bool = False):
        """Return all descendants of a node."""

        config = self.node_config
        prefix = node.path + config.sep

        query = self.filter(
            tree_id=node.tree_id,
            level__gte=node.level + 1,
            path__startswith=prefix,
        )

        if inclusive:
            query |= self.filter(pk=node.pk)

        return query.order_by("level", "path")

    def children(self, node) -> TreeNodeQuerySet:
        """Return direct children for the provided node."""
        return self.filter(**{self.node_config.parent_id_field: node.pk})

    def ancestors(self, node, inclusive: bool = False):
        """
        Return all ancestors of a node, ordered by level.

        :param node: Node whose ancestors are retrieved.
        :param inclusive: Whether to include the node itself.
        """
        if node.level == 0:
            return self.filter(pk=node.pk) if inclusive else self.none()

        sep = self.node_config.sep
        parts = node.path.split(sep)[1:]

        query = Q()

        for level in range(node.level):
            query |= Q(
                tree_id=node.tree_id,
                level=level,
                path=sep + sep.join(parts[: level + 1]),
            )

        if inclusive:
            query |= Q(pk=node.pk)

        return self.filter(query).order_by("level")


class BaseTreeNode(SaveHook):
    """
    Base node class, providing common interface and behaviors for TreeNode and TreeLeaf.
    """

    tree_id = models.PositiveIntegerField(_("Tree id"), blank=True, null=True)
    """ Tree id. """
    name = models.CharField(_("Name"), max_length=128, db_index=True)
    """ Tree node name. """
    path = models.CharField(_("Path"), max_length=4096, db_index=True)
    """ Tree node path. """

    objects = BaseTreeNodeQuerySet.as_manager()

    _node_config = BaseTreeNodeConfig()

    class Meta:
        abstract = True

    def get_node_name(self) -> str:
        return getattr(self, self._node_config.name_field)

    def get_node_parent(self) -> TreeNode | None:
        return getattr(self, self._node_config.parent_field, None)

    def get_node_parent_id(self) -> int | None:
        return getattr(self, self._node_config.parent_id_field, None)

    def get_node_path(self) -> str:
        """
        Return the node path computed from parent and name.

        It may differs to the actual value of the node when it has been
        moved.
        """
        parent = self.get_node_parent()
        prefix = parent and parent.get_node_path() or ""
        name = self.get_node_name()
        sep = self._node_config.sep
        if prefix.endswith(sep):
            prefix = prefix[: -len(sep)]
        return f"{prefix}{sep}{name}"

    def save(self, *args, **kwargs):
        """Save the node and its synchronized descendants atomically."""

        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = list(
                set(kwargs["update_fields"])
                | {
                    "path",
                    "tree_id",
                }
            )

        with transaction.atomic(using=kwargs.get("using")):
            return super().save(*args, **kwargs)

    def on_save(self, fields=None):
        """
        Ensure node validation and synchronization.
        """
        super().on_save(fields)
        self.validate_node()

        # ensure we have updated the tree metadata
        self.update_tree_metadata()

        initial_path = getattr(self, "_node_old_path", None)
        if not initial_path or initial_path != self.path:
            self.sync_node(initial_path, self.path)

    def validate_node(self):
        """
        Validate the node consistency.

        :raises ValidationError: on failed validation.
        """
        if self._node_config.unique:
            self.validate_unique_node()

    def validate_unique_node(self):
        """
        Validate that node is unique.

        :raises Validationrror: whenever a duplicate exists.
        """
        cls = type(self)
        query = cls.objects.find_clone(self)
        if query.exists():
            path = self.get_node_path()
            raise ValidationError(
                {self._node_config.name_field: f"Another {cls._meta.verbose_name} exists for this path `{path}`."}
            )

    def sync_node(self, initial_path, target_path):
        """
        Ensure to synchronize data from database (or mor by subclasses) after
        a node has been validated.

        This method is only run if the original path and new path differs.
        """
        self.path = target_path

    def get_tree_metadata(self) -> dict[str, Any]:
        return {"tree_id": self.tree_id, "path": self.path}

    def update_tree_metadata(self):
        """
        Update the node's tree metadata from its parent.

        This method only modifies the current instance in memory.
        It does not perform database queries or persist changes.
        """
        if not getattr(self, "_node_old_state", None):
            self._node_old_state = self.get_tree_metadata()
            self._node_old_path = self._node_old_state["path"]

        parent = self.get_node_parent()

        if parent:
            self.tree_id = parent.tree_id
            self.path = self.get_node_path()
        else:
            self.path = self.get_node_path()

    def move_to(self, parent: TreeNode | None, save: bool = True):
        """Insert node into the provided parent.

        :param parent: parent node (or ``None`` for root node).
        :param save: whether to save instance (default is ``True``).
        """
        setattr(self, self._node_config.parent_field, parent)
        if save:
            self.save(update_fields=self.pk and [self._node_config.parent_field])
        else:
            self.update_tree_metadata()

    def rename(self, name: str, save: bool = True):
        """Rename tree node or leaf."""
        if name != self.get_node_name():
            setattr(self, self._node_config.name_field, name)
            self.update_tree_metadata()
            if save:
                self.save(update_fields=self.pk and [self._node_config.name_field])
            else:
                self.update_tree_metadata()


class TreeNode(BaseTreeNode):
    """Represent a tree node, using mechanism similar to MPTT.

    Each node has:

    - :py:attr:`tree_id`: an actual tree id. If None provided, it will generate
      a new one (there can be multiple trees).
    - :py:attr:`level`: node depth in the tree
    - :py:attr:`parent`: parent node.
    - :py:attr:`path`: full path to the node using its name and his parents'.

    The path is generated and **must not be directly set**. Use instead the
    adequate methods, as :py:meth:`move_to`.

    To construct it, it looks up for the field declared by :py:attr:`_node_config`.
    The default field is ``name``, but is not provided by this model.

    Configuration
    -------------

    This model is volontary abstract for you to implement concrete one.

    You can configure the node using :py:class:`TreeNodeConfig` in order to
    customize path building, or parent addressing.

    Leafs
    -----

    You can optionally add a leaf model. To do so, after creating a TreeLeaf subclass,
    you have to configure on this node, as presented on the :py:class:`TreeLeaf`
    documentation.
    """

    level = models.PositiveIntegerField(_("Tree level"), default=0, blank=True)
    parent = models.ForeignKey("self", models.CASCADE, null=True, blank=True, related_name="children")

    _node_config: TreeNodeConfig = TreeNodeConfig()

    objects = TreeNodeQuerySet.as_manager()

    class Meta:
        abstract = True

    @classmethod
    def leaf_model(cls) -> Type[TreeLeaf] | None:
        """
        Return the leaf model related to this folder.

        The attribute :py:attr:`_leaf_field` MUST be set
        otherwise it will returns None.
        """
        # We cache the leaf model.
        if not hasattr(cls, "_leaf_model"):
            model = None
            if name := cls._node_config.leaves_field:
                model = cls._meta.get_field(name).related_model
            setattr(cls, "_leaf_model", model)
        return cls._leaf_model

    def save(self, *args, **kwargs):
        """Save the node and its synchronized descendants atomically."""

        if update_fields := kwargs.get("update_fields"):
            if "level" not in update_fields:
                kwargs["update_fields"] = list(update_fields) + ["level"]

        with transaction.atomic(using=kwargs.get("using")):
            return super().save(*args, **kwargs)

    def on_save(self, fields=None):
        """
        Ensure tree metadata is set and descendants are synchronized.
        """
        old_state = None
        descendants = None

        if self.pk:
            old_state = type(self).objects.filter(pk=self.pk).values("tree_id", "level", "path", "parent_id").first()

        if old_state:
            config = self._node_config

            descendants = type(self).objects.filter(
                tree_id=old_state["tree_id"],
                level__gt=old_state["level"],
                path__startswith=old_state["path"] + config.sep,
            )

            # Validate the new parent before changing tree metadata.
            if self.parent_id and descendants.filter(pk=self.parent_id).exists():
                raise ValidationError(_("A node cannot be moved inside one of its descendants."))

            # this is assured by BaseTreeNode.update_tree_metadata to not
            # be modified if already present and assigned.
            self._node_old_state = old_state
            self._node_old_path = old_state["path"]

        self._node_descendants = descendants
        super().on_save(fields)

    def validate_node(self):
        """Validate the node.

        :yield ValidationError: if a path exists for parent and should be unique.
        """
        cls = type(self)

        # check for circular dependency graph
        if self.pk and self.parent and self.parent.pk:
            circular_qs = self.get_descendants().filter(parent=self.parent)
            if circular_qs.exists():
                raise ValidationError(f"The parent {cls._meta.verbose_name} is nested under this one.")

        super().validate_node()

    def validate_unique_node(self):
        """
        Validate there is no duplicate for paths.
        """
        super().validate_unique_node()
        leaf_model = self.leaf_model()
        if not leaf_model:
            return

        query = leaf_model.objects.find_clone(self)
        if query.exists():
            raise ValidationError(f"A {leaf_model._meta.verbose_name} exists with this name.")

    def sync_node(self, initial_path, target_path):
        """
        Synchronize descendant nodes and associated leaves.

        This method is called before the current node is saved to the database.

        :param initial_path: Previous node path.
        :param target_path: New node path.
        """
        self.path = target_path

        old_state = getattr(self, "_node_old_state", None)
        descendants = getattr(self, "_node_descendants", None)

        if not old_state or not self.pk:
            return

        config = self._node_config
        sep = config.sep

        old_level = old_state["level"]

        descendant_ids = []

        if descendants is not None:
            descendant_ids = list(descendants.values_list("pk", flat=True))
            if descendant_ids:
                descendants.update(
                    tree_id=self.tree_id,
                    level=F("level") + self.level - old_level,
                    path=Concat(
                        Value(target_path + sep),
                        Substr(
                            "path",
                            len(initial_path) + len(sep) + 1,
                        ),
                    ),
                )

        # Synchronize leaves attached to descendants.
        self.sync_leaves(descendant_ids)

        # Synchronize leaves attached directly to the current node.
        self.sync_leaves([self.pk], parent_path=target_path)

    def sync_descendants(self, descendants, initial_path, target_path):
        """
        Synchronize descendant paths, tree IDs and levels.

        :param descendants: QuerySet of descendants using their old paths.
        :param initial_path: Previous path of the current node.
        :param target_path: New path of the current node.
        """
        config = self._node_config
        sep = config.sep

        old_len = len(initial_path)

        descendants.update(
            tree_id=self.tree_id,
            level=models.F("level") + self.level - self._old_level,
            path=Concat(
                Value(target_path + sep),
                Substr("path", old_len + len(sep) + 1),
            ),
        )

    def sync_leaves(self, node_ids, parent_path=None):
        """
        Synchronize paths of leaves attached to the provided nodes.

        When parent_path is provided, all leaves are attached directly
        to the node whose new path is given.

        Otherwise, parent paths are retrieved from the database.

        :param node_ids: IDs of the parent nodes.
        :param parent_path: Optional explicit parent path.
        """
        leaf_model = self.leaf_model()

        if not leaf_model or not node_ids:
            return

        leaf_config = leaf_model._node_config
        parent_id_field = leaf_config.parent_id_field
        sep = self._node_config.sep

        query = leaf_model.objects.filter(
            **{
                f"{parent_id_field}__in": node_ids,
            }
        )

        if parent_path is not None:
            query.update(
                tree_id=self.tree_id,
                path=Concat(
                    Value(parent_path + sep),
                    F(leaf_config.name_field),
                ),
            )
            return

        parent_path_query = Subquery(
            type(self)
            .objects.filter(
                pk=OuterRef(parent_id_field),
            )
            .values("path")[:1]
        )

        query.update(
            tree_id=self.tree_id,
            path=Concat(
                parent_path_query,
                Value(sep),
                F(leaf_config.name_field),
            ),
        )

    def get_tree_metadata(self) -> dict[str, Any]:
        return {
            **super().get_tree_metadata(),
            "level": self.level,
        }

    def update_tree_metadata(self):
        super().update_tree_metadata()

        parent = self.get_node_parent()
        self.level = parent.level + 1 if parent else 0

    # ---- modifiers
    def insert(self, child: TreeNode, save: bool = True):
        """
        Insert child into self.

        :param child: child node to insert
        :param save: save instance if True
        """
        child.move_to(self, save)

    # ---- getters
    def get_tree(self) -> TreeNodeQuerySet:
        """Return queryset of nodes of the same tree."""
        return type(self).objects.filter(tree_id=self.tree_id)

    def get_siblings(self, inclusive: bool = False) -> TreeNodeQuerySet:
        """Return queryset to node siblings.

        :param inclusive: whether to include self.
        """
        query = type(self).objects.filter(parent_id=self.parent_id)
        if not inclusive and self.pk:
            query = query.exclude(pk=self.pk)
        return query

    def get_children(self) -> TreeNodeQuerySet:
        """Return direct children for this node."""
        return type(self).objects.children(self)

    def get_descendants(self, inclusive: bool = False) -> TreeNodeQuerySet:
        """Return a queryset to all descendants (shortcut to :py:meth:`TreeNodeQuerySet.descendants`).

        :param inclusive: whether to include self.
        """
        return type(self).objects.descendants(self, inclusive)

    def get_ancestors(self, inclusive: bool = False) -> TreeNodeQuerySet:
        """Return a queryset to all ancestors (shortcut to :py:meth:`TreeNodeQuerySet.ancestors`).

        :param inclusive: whether to include self.
        """
        return type(self).objects.ancestors(self, inclusive)


class TreeLeafQuerySet(BaseTreeNodeQuerySet):
    def descendants_of(self, node: TreeNode, inclusive: bool = False) -> TreeLeafQuerySet:
        return self.filter(tree_id=node.tree_id, parent__in=node.get_descendants(inclusive))


class TreeLeaf(BaseTreeNode):
    """
    A leaf of a tree.

    You MUST provide a foreign key to the parent field (ensuring ``related_name``), as:

    .. code-block:: python

        class MyNode(TreeNode):
            _node_config = TreeNodeConfig(leaves_field="leaves")

        class MyLeaf(TreeLeaf):
            parent = models.ForeignKey(MyNode, models.CASCADE, related_name="leaves")
    """

    objects = TreeLeafQuerySet.as_manager()

    class Meta:
        abstract = True

    @classmethod
    def node_model(cls) -> Type[TreeNode]:
        """Return the TreeNode model of this leaf."""
        if not hasattr(cls, "_node_model"):
            model = cls._meta.get_field(cls._node_config.parent_field).related_model
            setattr(cls, "_node_model", model)
        return cls._node_model

    def on_save(self, fields=None):
        parent = self.get_node_parent()
        if not parent:
            raise ValidationError(f"A {type(self)._meta.verbose_name} must have a parent.")
        self.tree_id = parent.tree_id
        super().on_save(fields)

    def validate_unique_node(self):
        super().validate_unique_node()

        node_model = self.node_model()
        query = node_model.objects.find_clone(self)
        if query.exists():
            raise ValidationError(f"A {node_model._meta.verbose_name} exists with this name.")
