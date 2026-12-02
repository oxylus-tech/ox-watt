from __future__ import annotations

from dataclasses import dataclass
import os
from functools import cached_property
from pathlib import Path
import stat
import shutil

from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from ox_watt.django.models import Described, Timestamped
from ox_watt.django.models.tree import TreeNode, TreeNodeQuerySet, TreeNodeConfig

from ..utils import validate_filesystem_operation


__all__ = (
    "FolderQuerySet",
    "BaseFolder",
    "validate_name",
)


def validate_name(value):
    """Validate folder or file name."""
    forbidden = "/:" if os.name == "nt" else "/"
    for char in forbidden:
        if char in value:
            raise ValidationError(_("The character `{}` is forbidden in name.").format(char))


class FolderQuerySet(TreeNodeQuerySet):
    pass


@dataclass
class FolderConfig(TreeNodeConfig):
    recursive_delete: bool = True
    """ Allow recursive file deletion. """


class BaseFolder(Described, Timestamped, TreeNode):
    """
    Represent a folder in which files are stored.

    The folder assumes that a concrete model :py:class:`.file.BaseFile`
    relates to it with reverse name ``files``.

    Queryset: :py:class:`FolderQuerySet`
    Configuration: :py:class:`FolderConfig`

    .. important::

        Updating :py:attr:`parent`, :py:attr:`name` and :py:attr:`path` should not be done manually. Instead use
        :py:meth:`rename` and :py:meth:`move_to` methods to ensure that these values are correctly set.

        When thoses values raise a ValidationError, user should assume that new values of the model are invalid.

    .. note::

        The filesystem will be affected by saving the model operation (through underlying tree node synchronization). For example when calling ``move_to``
        or ``rename``.

    """

    name = models.CharField(_("Name"), max_length=64, validators=[validate_name])

    objects = FolderQuerySet.as_manager()
    _node_config = FolderConfig(leaves_field="files")

    class Meta:
        abstract = True
        verbose_name = _("Folder")
        verbose_name_plural = _("Folders")
        constraints = [models.UniqueConstraint("parent", "name", name="unique_folder_name")]

    @cached_property
    def _settings(self):
        return self.leaf_model()._settings

    def abspath(self) -> Path:
        """File system path of the folder."""
        path = self.path or self.get_node_path()
        return self.leaf_model()._settings.resolve(path)

    def sync_node(self, source_path: str | None = None, target_path: str | None = None):
        """
        Synchronize folder with filesystem (move or create it).

        .. note::

            This method is called by ``TreeNode.on_save`` method.

        :yield ValueError: if new path collides with an existing file or directory on \
                           the filesystem.
        """
        source_p = source_path and self._settings.resolve(source_path) or None
        target_p = self._settings.resolve(target_path)

        self.validate_filesystem_operation(target_p, source_p)

        super().sync_node(source_path, target_path)

        def sync_filesystem() -> None:
            if source_p and source_p.exists():
                shutil.move(source_p, target_p)
            else:
                target_p.mkdir(parents=True, exist_ok=True)

        transaction.on_commit(sync_filesystem)

    def delete(self):
        self._remove_from_fs()
        super().delete()

    def _remove_from_fs(self):
        """Remove folder from filesystem."""
        path = self.abspath()
        if not path.exists():
            return

        if self._node_config.recursive_delete:
            shutil.rmtree(path, onexc=self._remove_readonly)
        else:
            path.rmdir()

    @staticmethod
    def _remove_readonly(func, path, _):
        os.chmod(path, stat.S_IWRITE)
        func(path)

    def validate_filesystem_operation(
        self,
        target_path: Path,
        source_path: Path | None = None,
    ) -> None:
        """
        Validate the filesystem operation for this folder.

        :param target_path: Destination path. Defaults to the folder path.
        :param source_path: Existing source path when moving.
        """
        validate_filesystem_operation(
            target_path=target_path,
            source_path=source_path,
            is_dir=True,
            space_threshold=self._settings.FILE_SYSTEM_SPACE_THRESOLD,
        )
