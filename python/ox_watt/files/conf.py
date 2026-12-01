from pathlib import Path

from django.conf import settings
from ..django import conf


__all__ = ("FileSettings", "files_settings", "resolve")


class FileSettings(conf.Settings):
    """
    Setting class used by the files module.
    """

    FILES_ROOT: Path = "ow_files"
    """ MEDIA directory """
    UPLOAD_DIR: str = "uploads"
    """ Subdirectory in media dir where to upload files. """
    PREVIEW_DIR: str = "previews"
    """ Directory in media dir which to save previews. """

    FILE_SIZE_LIMIT = 15 * 1024 * 1024
    """ Set maximum file size. """
    FILE_SYSTEM_SPACE_THRESOLD = 10 * 1024 * 1024
    """
    Additional free space to preserve on the filesystem.

    This value is used to determine whether a file or folder can be uploaded
    or moved on a target filesystem.
    """

    MAGIC_BUFFER: int = 2048
    """ Buffer size used by Python-Magic to read mime types. """
    THUMBNAIL_SIZE: tuple[int, int] = (600, 800)
    """ Size for thumbnails """

    PROCESSORS: list[str] = [
        "ox_watt.files.processors.ImageProcessor",
        "ox_watt.files.processors.PDFProcessor",
        "ox_watt.files.processors.LibreOfficeProcessor",
    ]
    """ List of file processors. """

    @property
    def files_root(self) -> Path:
        """Return full path to the root files directory."""
        return settings.MEDIA_ROOT / self.FILES_ROOT

    @property
    def upload_dir(self) -> Path:
        """Return full path to upload dir."""
        # We enforce media to be protected
        return self.files_root / self.UPLOAD_DIR

    @property
    def preview_dir(self) -> Path:
        """Return full path to preview dir."""
        # We enforce media to be protected
        return self.files_root / self.PREVIEW_DIR

    def resolve(self, path: str, relative: bool = False):
        """Resolve path under file upload directory.

        :param path: path to resolve.
        :param relative: if True, return path relative to MEDIA_ROOT.
        """
        if path.startswith("/"):
            path = path[1:]

        path = self.upload_dir / path
        if relative:
            return path.relative_to(settings.MEDIA_ROOT)
        return path


files_settings: FileSettings = FileSettings("OW_FILES")
"""
Settings used by file models by default, using key ``OW_FILES``.
"""

resolve = files_settings.resolve
""" Shortcut to ``files_settings`` 's :py:meth:`Settings.resolve`. """
