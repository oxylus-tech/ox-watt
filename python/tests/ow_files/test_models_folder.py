import os

import pytest
from django.core.exceptions import ValidationError

from ox_watt.files.models.folder import validate_name


def test_validate_name():
    with pytest.raises(ValidationError):
        validate_name("test/name")
    validate_name("correct.name")


def test_validate_name_windows_forbids_chars(monkeypatch):
    monkeypatch.setattr(os, "name", "nt")
    with pytest.raises(ValidationError):
        validate_name("test/name")
    with pytest.raises(ValidationError):
        validate_name("test:name")
    validate_name("correct.name")


class TestBaseFolder:
    def test_path_building(self, folder_subdir, folder):
        subdir_path = folder_subdir.abs_path()
        assert str(subdir_path.relative_to(folder.abs_path())) == "subdir"

    def test_abs_path(self, folder, files_uploads):
        expected = files_uploads / folder.name
        assert folder.abs_path() == expected

    @pytest.mark.django_db(transaction=True)
    def test_rename_sync_fs(self, folder, files_uploads):
        old_path = folder.abs_path()
        folder.rename("new-name")

        new_path = folder.abs_path()

        assert new_path != old_path
        assert new_path == files_uploads / "new-name"
        assert new_path.exists()

    @pytest.mark.django_db(transaction=True)
    def test_move_to_sync_fs(self, folder, folder_subdir, folder_2):
        old_path = folder_subdir.abs_path()

        folder_2.save()
        folder_subdir.move_to(folder_2)

        new_path = folder_subdir.abs_path()

        assert new_path != old_path
        assert new_path == folder_2.abs_path() / "subdir"
        assert new_path.exists()

    @pytest.mark.django_db(transaction=True)
    def test_delete_with_nested_children(self, folder, folder_subdir):
        folder.save()
        folder_subdir.save()

        assert folder.abs_path().exists()
        assert folder_subdir.abs_path().exists()

        folder.delete()

        assert not folder.abs_path().exists()

    @pytest.mark.django_db(transaction=True)
    def test_delete_with_nested_children_not_allowed(self, monkeypatch, folder, folder_subdir):
        folder.save()
        folder_subdir.save()

        monkeypatch.setattr(folder._node_config, "recursive_delete", False)

        assert folder.abs_path().exists()
        assert folder_subdir.abs_path().exists()

        with pytest.raises(OSError):
            folder.delete()

        assert folder.abs_path().exists()
