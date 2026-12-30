import pytest
from django.test import override_settings

from ox_watt.frontend.assets.base import Asset, Assets, unique_dfs


class TestAsset:
    """Tests for the Asset dataclass."""

    def test_default_static_dir(self):
        asset = Asset(
            name="vue",
            js="vue.js",
            css="vue.css",
        )

        assert asset.static_dir == "vue"

    def test_custom_static_dir(self):
        asset = Asset(
            name="vue",
            js="vue.js",
            css="vue.css",
            static_dir="vendor/vue",
        )

        assert asset.static_dir == "vendor/vue"

    def test_uses_production_js_when_debug_disabled(self):
        with override_settings(DEBUG=False):
            asset = Asset(
                name="vue",
                js="vue.prod.js",
                dev_js="vue.js",
                css="vue.css",
            )

        assert asset.js == "vue.prod.js"

    def test_uses_development_js_when_debug_enabled(self):
        with override_settings(DEBUG=True):
            asset = Asset(
                name="vue",
                js="vue.prod.js",
                dev_js="vue.js",
                css="vue.css",
            )

        assert asset.js == "vue.js"

    def test_keeps_production_js_when_dev_js_is_empty(self):
        with override_settings(DEBUG=True):
            asset = Asset(
                name="vue",
                js="vue.prod.js",
                css="vue.css",
            )

        assert asset.js == "vue.prod.js"

    def test_is_immutable(self, asset):
        with pytest.raises(AttributeError):
            asset.name = "other"


class TestAssets:
    """Tests for the Assets package abstraction."""

    def test_package_path_from_explicit_path(self, assets, package_path):
        assert assets.package_path == package_path

    def test_package_path_from_owner(self, owner):
        package = owner.path / "assets"
        package.mkdir()

        (package / "package.json").write_text(
            "{}",
            encoding="utf-8",
        )

        assets = Assets()
        assets = assets.contribute(owner)

        assert assets.package_path == package

    def test_package_path_raises_without_path_or_owner(self):
        assets = Assets()

        with pytest.raises(RuntimeError):
            _ = assets.package_path

    def test_package_path_raises_when_owner_assets_directory_is_missing(
        self,
        owner,
    ):
        assets = Assets()
        assets = assets.contribute(owner)

        with pytest.raises(RuntimeError, match="Assets directory"):
            _ = assets.package_path

    def test_contribute_sets_name_from_npm_package(self, owner):
        assets = Assets()
        assets = assets.contribute(owner)

        assert assets.name == "@example/my-app"

    def test_contribute_uses_label_when_npm_package_is_empty(
        self,
        owner,
    ):
        owner.npm_package = ""

        assets = Assets()
        assets = assets.contribute(owner)

        assert assets.name == owner.label

    def test_contribute_preserves_existing_name(self, owner):
        assets = Assets(name="@custom/package")
        assets = assets.contribute(owner)

        assert assets.name == "@custom/package"

    def test_get_include_url(self, assets):
        asset = assets.includes[0]

        assert assets.get_include_url(asset, "js") == (
            "@example/my-app/main",
            "/static/%40example/my-app/index.js",
        )

    def test_get_include_url_without_static_dir(self, assets):
        asset = Asset(
            name="main",
            js="index.js",
            css="style.css",
            static_dir="",
        )

        # Asset defaults static_dir to its name.
        assert assets.get_include_url(asset, "js") == (
            "@example/my-app/main",
            "/static/%40example/my-app/index.js",
        )

    def test_get_include_url_returns_none_when_attribute_is_empty(
        self,
        assets,
    ):
        asset = assets.includes[0]

        assert assets.get_include_url(asset, "missing") is None

    def test_get_dependency_url(self, assets):
        asset = assets.dependencies[0]

        assert assets.get_dependency_url(asset, "js") == (
            "vue",
            "/static/vue/vue.esm-browser.prod.js",
        )

    def test_get_dependency_url_returns_none_when_attribute_is_empty(
        self,
        assets,
    ):
        asset = assets.dependencies[0]

        assert assets.get_dependency_url(asset, "missing") is None

    def test_get_dependencies_urls(self, assets):
        urls = list(assets.get_dependencies_urls("js"))

        assert urls == [
            ("vue", "/static/vue/vue.esm-browser.prod.js"),
            ("axios", "/static/axios/axios.min.js"),
        ]

    def test_get_includes_urls(self, assets):
        urls = list(assets.get_includes_urls("js"))

        assert urls == [
            (
                "@example/my-app/main",
                "/static/%40example/my-app/index.js",
            ),
            (
                "@example/my-app/components",
                "/static/%40example/my-app/components.js",
            ),
        ]

    def test_get_urls(self, assets):
        urls = list(assets.get_urls("js"))

        assert urls == [
            ("vue", "/static/vue/vue.esm-browser.prod.js"),
            ("axios", "/static/axios/axios.min.js"),
            (
                "@example/my-app/main",
                "/static/%40example/my-app/index.js",
            ),
            (
                "@example/my-app/components",
                "/static/%40example/my-app/components.js",
            ),
        ]

    def test_css_urls(self, assets):
        assert assets.css_urls == {
            "/static/vue/vue.css",
            "/static/%40example/my-app/style.css",
        }

    def test_js_urls(self, assets):
        assert assets.js_urls == {
            "/static/vue/vue.esm-browser.prod.js",
            "/static/axios/axios.min.js",
            "/static/%40example/my-app/index.js",
            "/static/%40example/my-app/components.js",
        }

    def test_import_map(self, assets):
        assert assets.import_map == {
            "imports": {
                "vue": "/static/vue/vue.esm-browser.prod.js",
                "axios": "/static/axios/axios.min.js",
                "@example/my-app/main": ("/static/%40example/my-app/index.js"),
                "@example/my-app/components": ("/static/%40example/my-app/components.js"),
            }
        }

    def test_nested_assets_dependencies(self, package_path):
        nested = Assets(
            name="@example/nested",
            path=package_path,
            includes=[
                Asset(
                    name="nested-entry",
                    js="nested.js",
                ),
            ],
        )

        assets = Assets(
            name="@example/main",
            path=package_path,
            dependencies=[nested],
        )

        assert list(assets.get_dependencies_urls("js")) == [
            (
                "@example/nested/nested-entry",
                "/static/%40example/nested/nested.js",
            ),
        ]

    def test_get_locations(self, assets, package_path):
        locations = list(assets.get_locations())

        assert locations == [
            ("@example/my-app", package_path / "dist"),
            ("vue", package_path / "node_modules" / "vue" / "dist"),
            (
                "axios",
                package_path / "node_modules" / "axios" / "dist",
            ),
        ]

    def test_get_locations_ignores_missing_package_dist(self, tmp_path):
        assets = Assets(
            name="@example/my-app",
            path=tmp_path,
        )

        assert list(assets.get_locations()) == []

    def test_get_locations_ignores_nested_assets(self, package_path):
        nested = Assets(
            name="@example/nested",
            path=package_path,
        )

        assets = Assets(
            name="@example/main",
            path=package_path,
            dependencies=[nested],
        )

        # Nested Assets are handled by unique_dfs / AssetsFinder.
        assert list(assets.get_locations()) == [
            ("@example/main", package_path / "dist"),
        ]

    def test_get_locations_logs_missing_dependency(
        self,
        package_path,
        caplog,
    ):
        assets = Assets(
            name="@example/main",
            path=package_path,
            dependencies=[
                Asset(
                    name="missing",
                    js="missing.js",
                ),
            ],
        )

        with caplog.at_level("WARNING"):
            list(assets.get_locations())

        assert "Directory does not exists for asset missing" in caplog.text

    def test_cached_properties_are_recomputed_after_contribute(
        self,
        owner,
    ):
        package = owner.path / "assets"
        package.mkdir()

        (package / "package.json").write_text(
            "{}",
            encoding="utf-8",
        )

        assets = Assets(
            includes=[
                Asset(
                    name="main",
                    js="index.js",
                ),
            ],
        )

        # Populate cached properties before contribution.
        _ = assets.js_urls
        _ = assets.import_map

        assets = assets.contribute(owner)

        assert assets.name == owner.npm_package
        assert assets.import_map == {
            "imports": {
                "@example/my-app/main": ("/static/%40example/my-app/index.js"),
            },
        }


class TestUniqueDFS:
    """Tests for dependency graph traversal."""

    def test_traverses_dependencies(self, dependency_graph):
        root, child, shared = dependency_graph

        assert unique_dfs([root]) == [
            root,
            child,
            shared,
        ]

    def test_deduplicates_shared_dependencies(self, dependency_graph):
        root, child, shared = dependency_graph

        result = unique_dfs([root, child, shared])

        assert result == [
            root,
            child,
            shared,
        ]

    def test_deduplicates_repeated_root_entries(self, dependency_graph):
        root, child, shared = dependency_graph

        result = unique_dfs([root, root, child, shared])

        assert result == [
            root,
            child,
            shared,
        ]

    def test_handles_empty_input(self):
        assert unique_dfs([]) == []

    def test_handles_circular_dependencies(self, tmp_path):
        first = Assets(
            name="first",
            path=tmp_path / "first",
        )

        second = Assets(
            name="second",
            path=tmp_path / "second",
        )

        first.dependencies.append(second)
        second.dependencies.append(first)

        assert unique_dfs([first]) == [
            first,
            second,
        ]
