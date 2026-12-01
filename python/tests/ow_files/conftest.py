from pathlib import Path

import pytest

from ..django_project.testapp.models import Folder


@pytest.fixture
def files_root(media_root):
    path = media_root / "ow_files"
    path.mkdir(parents=True)
    return path


@pytest.fixture
def files_uploads(files_root):
    path = files_root / "uploads"
    path.mkdir(parents=True)
    return path


@pytest.fixture
def folder_path(files_root) -> Path:
    path = files_root / "folder"
    path.mkdir()
    return path


@pytest.fixture
def folder_2_path(files_root) -> Path:
    path = files_root / "folder-2"
    path.mkdir()
    return path


@pytest.fixture
def folder_subdir_path(folder_path) -> Path:
    path = folder_path / "subdir"
    path.mkdir()
    return path


@pytest.fixture
def folder_file_path(folder_path) -> Path:
    path = folder_path / "file_0.text"
    path.write("File 0")
    return path


@pytest.fixture
def folder_file_1_path(folder_path) -> Path:
    path = folder_path / "file_1.text"
    path.write("File 1")
    return path


@pytest.fixture
def folder(folder_path):
    return Folder(name=folder_path.name)


@pytest.fixture
def folder_2(folder, folder_2_path):
    return Folder(name=folder_2_path.name)


@pytest.fixture
def folder_subdir(folder_subdir_path, folder):
    return Folder(name="subdir", parent=folder)
