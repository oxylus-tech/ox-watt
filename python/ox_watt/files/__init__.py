"""
Dependency groups: django, files

This module provides files utilities for Django.

It provides:

    - Files mime-type detection based on file content.
    - Reusable File and Folder abstract models and configuration.
    - Preview generation and files processors.

Required dependencies (with dependency group: ``django, files``):

- PIL: used for ImageProcessor & PDFProcessor
- libreoffice: LibreOfficeProcessor
- pymupdf: used PDFProcessor

"""

from ..utils.package import require_optional_deps

require_optional_deps("files", ["pymupdf", "PIL"])
