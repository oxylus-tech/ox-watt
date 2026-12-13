from dataclasses import dataclass
from pathlib import Path

import pytest
from pydantic import BaseModel


# ---- Paths and directories
@pytest.fixture
def data_path() -> Path:
    """Test data directory."""
    return (Path(__file__).parent / "data").resolve()


@pytest.fixture
def static_root(tmp_path, settings) -> Path:
    """Django STATIC_ROOT in temp directory."""
    static_dir = tmp_path / "static"
    static_dir.mkdir()

    media_dir = static_dir / "media"
    media_dir.mkdir()

    settings.STATIC_ROOT = static_dir
    settings.MEDIA_ROOT = media_dir
    return static_dir


@pytest.fixture
def media_root(static_root) -> Path:
    """Django MEDIA_ROOT in temp directory."""
    return static_root / "media"


@pytest.fixture
def tests_data_path() -> Path:
    """Tests data directory."""
    return Path(__file__).parent / "data"


@pytest.fixture
def tests_data_logo(tests_data_path) -> Path:
    """Tests data logo."""
    return tests_data_path / "oxylus-tech.jpg"


# ---- Simple values
@dataclass
class DSItem:
    """Simple dummy item."""

    name: str
    value: int


class PyItem(BaseModel):
    """Simple pydantic item model."""

    name: str
    value: int


@pytest.fixture
def ds_item():
    return DSItem("foo", 123)


@pytest.fixture
def ds_item_1():
    return DSItem("bar", 234)


@pytest.fixture
def py_item():
    return PyItem(name="foo", value=123)


@pytest.fixture
def py_item_1():
    return PyItem(name="var", value=234)
