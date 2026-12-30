from types import SimpleNamespace

import pytest

from ox_watt.frontend.assets.finders import AssetsFinder


@pytest.fixture
def finder_apps(assets):
    """Create a minimal application list for AssetsFinder."""

    return [
        SimpleNamespace(assets=assets),
    ]


class TestAssetsFinder:
    """Tests for the AssetsFinder static files finder."""

    def test_assets(self, finder_apps, assets):
        finder = AssetsFinder(apps=finder_apps)

        assert finder.assets == [assets]

    def test_assets_ignores_apps_without_assets(self, assets):
        apps = [
            SimpleNamespace(),
            SimpleNamespace(assets=None),
            SimpleNamespace(assets="invalid"),
            SimpleNamespace(assets=assets),
        ]

        finder = AssetsFinder(apps=apps)

        assert finder.assets == [assets]

    def test_assets_includes_nested_dependencies(self, dependency_graph):
        root, child, shared = dependency_graph

        apps = [
            SimpleNamespace(assets=root),
        ]

        finder = AssetsFinder(apps=apps)

        assert finder.assets == [
            root,
            child,
            shared,
        ]

    def test_assets_deduplicates_shared_dependencies(
        self,
        dependency_graph,
    ):
        root, child, shared = dependency_graph

        apps = [
            SimpleNamespace(assets=root),
            SimpleNamespace(assets=child),
            SimpleNamespace(assets=shared),
        ]

        finder = AssetsFinder(apps=apps)

        assert finder.assets == [
            root,
            child,
            shared,
        ]

    def test_locations(self, finder_apps, assets, package_path):
        finder = AssetsFinder(apps=finder_apps)

        assert finder.locations == [
            ("@example/my-app", package_path / "dist"),
            ("vue", package_path / "node_modules" / "vue" / "dist"),
            ("axios", package_path / "node_modules" / "axios" / "dist"),
        ]

    def test_locations_includes_nested_dependencies(
        self,
        dependency_graph,
    ):
        root, child, shared = dependency_graph

        finder = AssetsFinder(
            apps=[SimpleNamespace(assets=root)],
        )

        assert finder.locations == [
            ("root", root.package_path / "dist"),
            ("child", child.package_path / "dist"),
            ("shared", shared.package_path / "dist"),
        ]

    def test_check(self, finder_apps):
        finder = AssetsFinder(apps=finder_apps)

        assert finder.check() == []

    def test_find_location(self, tmp_path):
        root = tmp_path / "static"
        root.mkdir()

        file = root / "index.js"
        file.write_text("export default {}", encoding="utf-8")

        finder = AssetsFinder(apps=[])

        assert finder.find_location(root, "index.js") == file

    def test_find_location_with_prefix(self, tmp_path):
        root = tmp_path / "static"
        root.mkdir()

        file = root / "index.js"
        file.write_text("export default {}", encoding="utf-8")

        finder = AssetsFinder(apps=[])

        assert (
            finder.find_location(
                root,
                "my-app/index.js",
                prefix="my-app",
            )
            == file
        )

    def test_find_location_ignores_different_prefix(self, tmp_path):
        root = tmp_path / "static"
        root.mkdir()

        (root / "index.js").touch()

        finder = AssetsFinder(apps=[])

        assert (
            finder.find_location(
                root,
                "other-app/index.js",
                prefix="my-app",
            )
            is None
        )

    def test_find_location_returns_none_for_missing_file(self, tmp_path):
        root = tmp_path / "static"
        root.mkdir()

        finder = AssetsFinder(apps=[])

        assert finder.find_location(root, "missing.js") is None

    def test_find_location_requires_prefix_boundary(self, tmp_path):
        root = tmp_path / "static"
        root.mkdir()

        (root / "index.js").touch()

        finder = AssetsFinder(apps=[])

        assert (
            finder.find_location(
                root,
                "my-application/index.js",
                prefix="my-app",
            )
            is None
        )

    def test_find(self, finder_apps, assets, package_path):
        file = package_path / "dist" / "index.js"
        file.write_text("export default {}", encoding="utf-8")

        finder = AssetsFinder(apps=finder_apps)

        assert finder.find("@example/my-app/index.js") == file

    def test_find_dependency(self, finder_apps, assets, package_path):
        file = package_path / "node_modules" / "vue" / "dist" / "vue.js"
        file.write_text("export default {}", encoding="utf-8")

        finder = AssetsFinder(apps=finder_apps)

        assert finder.find("vue/vue.js") == file

    def test_find_returns_none_when_file_does_not_exist(
        self,
        finder_apps,
    ):
        finder = AssetsFinder(apps=finder_apps)

        assert finder.find("@example/my-app/missing.js") is None

    def test_find_all(self, tmp_path):
        first = tmp_path / "first"
        second = tmp_path / "second"

        first.mkdir()
        second.mkdir()

        first_file = first / "index.js"
        second_file = second / "index.js"

        first_file.touch()
        second_file.touch()

        finder = AssetsFinder(apps=[])

        finder.locations = [
            ("my-app", first),
            ("my-app", second),
        ]

        assert finder.find("my-app/index.js", find_all=True) == [
            first_file,
            second_file,
        ]

    def test_find_returns_first_match(self, tmp_path):
        first = tmp_path / "first"
        second = tmp_path / "second"

        first.mkdir()
        second.mkdir()

        first_file = first / "index.js"
        second_file = second / "index.js"

        first_file.touch()
        second_file.touch()

        finder = AssetsFinder(apps=[])

        finder.locations = [
            ("my-app", first),
            ("my-app", second),
        ]

        assert finder.find("my-app/index.js") == first_file

    def test_list(self, finder_apps, assets, package_path):
        files = [
            package_path / "dist" / "index.js",
            package_path / "dist" / "style.css",
            package_path / "node_modules" / "vue" / "dist" / "vue.js",
            package_path / "node_modules" / "axios" / "dist" / "axios.js",
        ]

        for file in files:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()

        finder = AssetsFinder(apps=finder_apps)

        result = list(finder.list())

        assert {(path, storage.prefix) for path, storage in result} == {
            ("index.js", "@example/my-app"),
            ("style.css", "@example/my-app"),
            ("vue.js", "vue"),
            ("axios.js", "axios"),
        }

    def test_list_respects_ignore_patterns(
        self,
        finder_apps,
        package_path,
    ):
        files = [
            package_path / "dist" / "index.js",
            package_path / "dist" / "debug.js",
        ]

        for file in files:
            file.touch()

        finder = AssetsFinder(apps=finder_apps)

        result = list(finder.list(ignore_patterns=["debug.js"]))

        assert {(path, storage.prefix) for path, storage in result} == {
            ("index.js", "@example/my-app"),
        }

    def test_empty_apps(self):
        finder = AssetsFinder(apps=[])

        assert finder.assets == []
        assert finder.locations == []
        assert list(finder.list()) == []
        assert finder.find("anything.js") is None
