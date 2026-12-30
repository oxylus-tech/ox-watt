from types import SimpleNamespace

import pytest

from ox_watt.frontend.assets.base import Asset, Assets


@pytest.fixture
def package_path(tmp_path):
    """Create a temporary frontend package structure."""

    package = tmp_path / "my-app"
    package.mkdir()

    (package / "package.json").write_text(
        '{"name": "@example/my-app"}',
        encoding="utf-8",
    )

    (package / "dist").mkdir()

    (package / "node_modules" / "vue" / "dist").mkdir(parents=True)

    (package / "node_modules" / "axios" / "dist").mkdir(parents=True)

    return package


@pytest.fixture
def owner(tmp_path):
    """Create a minimal Django application owner."""

    app_path = tmp_path / "my_app"
    app_path.mkdir()

    return SimpleNamespace(
        path=app_path,
        name="my_app",
        label="my_app",
        npm_package="@example/my-app",
    )


@pytest.fixture
def asset():
    """Create a representative external asset."""

    return Asset(
        name="vue",
        js="vue.esm-browser.prod.js",
        dev_js="vue.esm-browser.js",
        css="vue.css",
    )


@pytest.fixture
def assets(package_path):
    """Create a representative Assets instance."""

    return Assets(
        name="@example/my-app",
        path=package_path,
        includes=[
            Asset(
                name="main",
                js="index.js",
                css="style.css",
            ),
            Asset(
                name="components",
                js="components.js",
            ),
        ],
        dependencies=[
            Asset(
                name="vue",
                js="vue.esm-browser.prod.js",
                css="vue.css",
                static_dir="vue",
            ),
            Asset(
                name="axios",
                js="axios.min.js",
                static_dir="axios",
            ),
        ],
    )


@pytest.fixture
def dependency_graph(tmp_path):
    """Create a dependency graph with a shared dependency."""

    root_path = tmp_path / "root"
    child_path = tmp_path / "child"
    shared_path = tmp_path / "shared"

    for path in (root_path, child_path, shared_path):
        (path / "dist").mkdir(parents=True)

    shared = Assets(name="shared", path=shared_path)
    child = Assets(name="child", path=child_path, dependencies=[shared])
    root = Assets(name="root", path=root_path, dependencies=[child, shared])

    return root, child, shared
