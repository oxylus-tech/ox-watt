"""
Dependency groups: django, files

This module provides files utilities for Django.

It provides:

    - Files mime-type detection based on file content.
    - Reusable File and Folder abstract models and configuration.

Required dependencies (with dependency group: ``django, files``):

- PIL: used for ImageProcessor & PDFProcessor
- libreoffice: LibreOfficeProcessor
- pymupdf: used PDFProcessor

"""

from ..utils.package import require_optional_deps
from . import processors, models

require_optional_deps("files", ["pymupdf", "PIL"])

__all__ = ("processors", "models")
