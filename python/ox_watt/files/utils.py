import os
import shutil
from pathlib import Path

from django.core.exceptions import ValidationError


__all__ = ("validate_filesystem_operation",)


def validate_filesystem_operation(
    is_dir: bool,
    target_path: Path,
    source_path: Path | None = None,
    required_space: int | None = None,
    space_threshold: int = 100 * 1024 * 1024,
) -> None:
    """
    Validate whether a filesystem operation can be performed.

    :param is_dir: Whether we talking about a directory or not.
    :param target_path: Destination path.
    :param source_path: Existing source path when moving.
    :param required_space: Minimum required free space in bytes.
        If omitted, the source size is used for cross-filesystem moves.
    :param space_threshold: Additional free space to preserve, in bytes.
    :raises ValidationError: If the operation cannot be performed.

    .. note::

        When target and source path are not on the same filesystem, a moving
        operation will actually be a copy one. This case is handled by the
        function.

    """
    if target_path.exists():
        raise ValidationError(f"A file or directory already exists at `{target_path}`.")

    target_parent = target_path.parent
    if is_dir:
        while not target_parent.exists():
            target_parent = target_parent.parent

    if not target_parent.is_dir():
        raise ValidationError(f"Destination parent directory `{target_parent}` is not a directory.")

    if not os.access(target_parent, os.W_OK | os.X_OK):
        raise ValidationError(f"Insufficient permissions to create `{target_path}`.")

    if source_path is not None:
        if not source_path.exists():
            raise ValidationError(f"Source path `{source_path}` does not exist.")

        if not os.access(source_path.parent, os.W_OK | os.X_OK):
            raise ValidationError(f"Insufficient permissions to move `{source_path}`.")

        source_device = source_path.stat().st_dev
        target_device = target_parent.stat().st_dev

        if source_device != target_device and required_space is None:
            required_space = _get_directory_size(source_path) if source_path.is_dir() else source_path.stat().st_size

    if required_space is not None or space_threshold > 0:
        required_space = required_space or 0
        free_space = shutil.disk_usage(target_parent).free
        total_required = required_space + space_threshold

        if free_space < total_required:
            raise ValidationError(
                f"Insufficient disk space: {free_space} bytes available, "
                f"{total_required} bytes required "
                f"({required_space} bytes for the operation and "
                f"{space_threshold} bytes threshold)."
            )


def _get_directory_size(path: Path) -> int:
    """
    Calculate the total size of regular files in a directory tree.

    :param path: Directory to inspect.
    :return: Total file size in bytes.
    """
    return sum(
        entry.stat(follow_symlinks=False).st_size
        for root, _, files in os.walk(path, followlinks=False)
        for filename in files
        if (entry := Path(root) / filename).is_file() and not entry.is_symlink()
    )
