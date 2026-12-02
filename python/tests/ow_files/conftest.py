from pathlib import Path

import pytest

from ..django_project.testapp.models import Folder, File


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
def folder_path(files_uploads) -> Path:
    path = files_uploads / "folder"
    path.mkdir(parents=True)
    return path


@pytest.fixture
def folder_2_path(files_uploads) -> Path:
    path = files_uploads / "folder-2"
    return path


@pytest.fixture
def folder_subdir_path(folder_path) -> Path:
    path = folder_path / "subdir"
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


# ---- Files
@pytest.fixture
def file_path(folder_path) -> Path:
    path = folder_path / "file_0.text"
    path.write("File 0")
    return path


@pytest.fixture
def file_1_path(folder_path) -> Path:
    path = folder_path / "file_1.text"
    path.write("File 1")
    return path


@pytest.fixture
def logo_path(transactional_db, folder, tests_data_logo) -> Path:
    path = folder.abspath() / "logo.jpg"
    path.symlink_to(tests_data_logo)
    return path


@pytest.fixture
def logo_file(folder, logo_path, media_root):
    file = File(name=logo_path.name, folder=folder)
    file.file.name = str(logo_path.relative_to(media_root))
    return file
