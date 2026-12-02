from __future__ import annotations

from pathlib import Path

from django.db import models, transaction
from django.conf import settings
from django.utils.translation import gettext_lazy as _

from ox_watt.django.models import Described, Timestamped, UUID
from ox_watt.django.models.tree import TreeLeaf, TreeLeafConfig, TreeLeafQuerySet

from .. import processors
from ..conf import files_settings
from ..utils import validate_filesystem_operation
from .folder import validate_name


__all__ = ("FileQuerySet", "BaseFile", "file_upload_to")


class FileQuerySet(TreeLeafQuerySet):
    def delete(self, clear_files: bool | None = None):
        if clear_files is None:
            clear_files = self.model._settings.CLEAR_FILES_ON_DELETE

        if clear_files:
            self.clear_files(update=False)
        return super().delete()

    def clear_files(self, update: bool = True):
        """
        Delete files from filesystem and optionally update fields.

        :param update: if True (default), update queryset fields.
        """
        for file, preview in self.values_list("file", "preview"):
            (settings.MEDIA_ROOT / file).unlink(missing_ok=True)
            preview and (settings.MEDIA_ROOT / preview).unlink(missing_ok=True)

        if update:
            self.update(file=None, preview=None)


def file_upload_to(instance, filename) -> str:
    """Return target upload file depending on whether the folder is synchronized or not."""
    if instance.node_model() and instance.folder:
        path = f"{instance.folder.path}/{filename}"
    else:
        path = f"/{filename}"
    return instance._settings.resolve(path, relative=True)


class BaseFile(Described, Timestamped, UUID, TreeLeaf):
    """
    This class represent a file.

    Files are looked up for a matching :py:class:`~.processors.FileProcessor` (reading mime-type). A processor
    handles different tasks such as creating preview (thumbnails) or getting metadata. In order to do so, it uses
    :py:data:`~.processors.registry` that provides helpers to read mime types and register file processors.

    Queryset: :py:class:`FileQuerySet`

    Folders
    -------

    A file can be nested under a :py:attr:`parent` folder. If ``None`` is provided, then it will be
    at the root of the filesystem.

    You must add the ``folder`` foreign key:

        - Reverse name as ``files``.
        - One Folder concrete subclass per File subclass.
        - Required

    File
    ----

    Files are stored using FileSystemStorage. On saving, it will check for
    an existing file if no :py:attr:`file` is provided:

    .. code-block::

        file = File(name="my_file.txt")
        file.save()

    You may enforce file detection without saving:

        file.initial_detect()

    Settings
    --------

    The model uses by default the :py:attr:`~ox_watt.files.conf.files_settings`. However
    you might want to integrate your own FileSettings instance by assigning :py:attr:`_settings`.

    Deletion
    --------

    At deletion, related files and previews are deleted based on ``.conf.files_settings`` (``CLEAR_FILES_ON_DELETE=True`` option).

    However if you prefer to delay the deletion, you may use :py:meth:`FileQuerySet.clear_files`.
    """

    _settings = files_settings
    """ Specify settings to use for files. """

    # folder = models.ForeignKey(Folder, models.CASCADE, related_name="files", verbose_name=_("Folder"))

    name = models.CharField(_("Name"), max_length=128, validators=[validate_name])
    file = models.FileField(
        _("File"),
        upload_to=file_upload_to,
        null=True,
    )
    preview = models.FileField(_("Preview"), null=True, blank=True)
    mime_type = models.CharField(_("Mime Type"), max_length=127, blank=True)
    file_size = models.PositiveIntegerField(_("File Size"), blank=True, default=0)
    preview_size = models.PositiveIntegerField(_("Preview Size"), blank=True, default=0)

    caption = models.TextField(
        _("Caption"),
        default="",
        help_text=_("Displayed below object when rendered in page or documents."),
        blank=True,
        null=True,
    )
    alternate = models.TextField(
        _("Alternate text"),
        default="",
        help_text=_("Displayed as replacement text when object is not displayed."),
        blank=True,
        null=True,
    )
    ariaDescription = models.TextField(
        _("ARIA Description"),
        default="",
        blank=True,
        null=True,
        help_text=_("Provide a description of the content for visually impaired people."),
    )
    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)

    objects = FileQuerySet.as_manager()
    _node_config = TreeLeafConfig(parent_field="folder")

    class Meta:
        abstract = True
        verbose_name = _("File")
        verbose_name_plural = _("Files")
        # FIXME: add unique constraint

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._initial_path = self.file and self.file.path

    def abspath(self) -> Path:
        """Return absolute Path to the file."""
        return self.folder.abspath() / self.name

    def storage_path(self) -> str:
        """Return storage path to the file (relative to MEDIA_ROOT)."""
        return str(self.storage_path.relative_to(settings.MEDIA_ROOT))

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.file:
            # Force renaming based on the upload name.
            name = Path(self.file.name).name
            if self.name != name:
                self.rename(name)

    def on_save(self, fields=None):
        self.initial_detect()
        super().on_save(fields)

    def initial_detect(self):
        """
        Ensure to initialize the :py:attr:`file` if not provided but exists on filesystem.
        """
        if not self.file:
            path = self.abspath()

            if path.is_file():
                self.file.name = self.storage_path()

    def read_mime_type(self, save: bool = True) -> str:
        """Read mime-type from file and update corresponding field.

        :param save: save object instance
        :return the mime type
        """
        real_path = Path(self.file.path).resolve()
        self.file_size = real_path.stat().st_size
        self.mime_type = processors.registry.read_mime_type(real_path)
        save and self.save()
        return self.mime_type

    def get_processor(
        self, save: bool = True, registry: processors.FileProcessors = processors.registry
    ) -> processors.Processor:
        """Return processor to use for this file type.

        Read mime-type from file if not already set.

        :param save: save model if mime type is updated (default is True)
        :param registry: use this processors instead of :py:data:`.processors.processors`
        """
        if not self.mime_type:
            self.read_mime_type(save)
        return registry.get(self.mime_type)

    def create_preview(self, force: bool = True) -> tuple[bool, Path]:
        """
        Generate and assign a preview to this file instance.

        :param force: if True (default), create preview even if already present.
        :return a tuple of ``created, preview_path``.
        """
        if self.preview:
            if not force:
                return (False, self.preview.path)
            self.preview.delete()
            self.preview = None
            self.save(update_fields=["preview"])

        processor = self.get_processor()

        with transaction.atomic():
            size = self._settings.THUMBNAIL_SIZE
            path = self._settings.preview_dir / f"{self.uuid}-{size[0]}x{size[1]}.jpg"
            real_path = Path(self.file.path).resolve()

            path.parent.mkdir(parents=True, exist_ok=True)
            created = processor.create_preview(Path(real_path), path, size, force=True)

            if created:
                self.preview.name = str(path.relative_to(settings.MEDIA_ROOT))
                self.save()
        return (created, path)

    def delete(self, *args, clear_files: bool | None = None, **kwargs):
        """
        Ensure file deletion.

        :param *args: forward to super's ``delete()``
        :param clear_files: if True or False, overrides default settings.
        :param **kwargs: forward to super's ``delete()``
        """
        if clear_files is None:
            clear_files = self._settings.CLEAR_FILES_ON_DELETE

        if clear_files:
            if self.preview:
                self.preview.delete(False)
            if self.file:
                self.file.delete(False)

            self.preview = None
            self.file = None
        return super().delete(*args, **kwargs)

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
            space_threshold=self._settings.FILE_SYSTEM_SPACE_THRESOLD,
        )
