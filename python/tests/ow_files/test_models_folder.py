import os

import pytest
from django.core.exceptions import ValidationError

from ox_watt.files.models.folder import validate_name
from ..django_project.testapp.models import Folder, File


def test_validate_name():
    with pytest.raises(ValidationError):
        validate_name("test/name")
    validate_name("correct.name")


def test_validate_name_windows_forbids_chars(monkeypatch):
    monkeypatch.stattr(os, "name", "nt")
    with pytest.raises(ValidationError):
        validate_name("test/name")
    with pytest.raises(ValidationError):
        validate_name("test:name")
    validate_name("correct.name")


class TestBaseFolder:
    def file_model(self):
        assert Folder.file_model() is File

    def abs_path(self, folder, files_root):
        expected = files_root / folder.name
        assert folder.abspath() == expected

    def rename_save(self, folder, files_root):
        old_path = folder.abs_path()
        folder.rename("new-name")

        new_path = folder.abs_path()

        assert new_path != old_path
        assert new_path == files_root / "new-name"
        assert new_path.exists()

    def move_to(self, folder):
        pass

    def validate_node(self, folder):
        pass

    def sync_node(self, folder):
        pass

    def delete(self, folder):
        pass
