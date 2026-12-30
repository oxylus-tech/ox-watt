from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
import itertools
import logging
from typing import Generator, Iterable
from pathlib import Path


from django.conf import settings
from django.templatetags.static import static

from ox_watt.utils.functional import Owned


__all__ = ("Asset", "Assets", "unique_dfs")


logger = logging.getLogger()


@dataclass(frozen=True)
class Asset(Owned):
    """A single Asset's dependency.

    It target a specific static module and can provide:
        - javascript and development javascript distribution file
        - css directory

    """

    name: str
    """Asset's package/module name, used as is for generated import map and
    in order to find packages in ``node_modules``."""
    js: str = ""
    """Static directory name, defaults to :py:attr:`~name`."""
    css: str = ""
    """Include this javascript file."""
    dev_js: str = ""
    """ Development javascript file. """
    static_dir: str = ""
    """Include this css file."""
    dist: str = "dist"
    """Distribution path. The file will be looked up there."""

    def __post_init__(self):
        if settings.DEBUG and self.dev_js:
            object.__setattr__(self, "js", self.dev_js)

        if not self.static_dir:
            object.__setattr__(self, "static_dir", self.name)


@dataclass
class Assets(Owned):
    """
    This class represent a package for a Django application.

    It is responsible to:

        - provide a list of CSS, JS to include;
        - generate the import map (in ``ox/core/base.html``);
        - provide list of directories and dependencies to include in statics;
        - provide list of exported files to include into the rendered templates;

    A package can be related to a Django application or not:

        - related to a Django app: in this case it is expected that the
          package resides in ``app_dir/assets`` (see :py:class:`ox.utils.functional.Owned`, and
          :py:meth:`contribute`);
        - not related to a Django app: in this case, a path to the package
          is provided;

    We make distinction between:
        - :py:attr:`includes`: the packages exports to include on the page.
        - :py:attr:`dependencies`: external dependencies, as ``vue``, etc.
    """

    name: str = ""
    """ Package name """
    path: Path | None = None
    """ Path of the package (or workspace's packages dir).

    The actual package path is retrieved using :py:attr:`package_path`.
    """
    includes: list[Asset] = field(default_factory=list)
    """ Exported assets. """
    dependencies: list[Asset | Assets] = field(default_factory=list)
    """ Dependencies. """

    @cached_property
    def package_path(self) -> Path:
        """Get the actual path to package directory.

        :raises RuntimeError: assets is related to an app and the assets directory \
            does not exists or when not related to a path and no :py:attr:`path` \
            is provided.
        """
        if self.path:
            return self.path

        if self._owner:
            # First look in app's `assets` directory
            path = Path(self._owner.path) / "assets" / "package.json"
            if path and path.exists():
                return path.parent

            raise RuntimeError(f"Assets directory ({path}) does not exists for `{self._owner.name}`.")

        raise RuntimeError("Assets is not linked to an application and no path is provided.")

    def contribute(self, owner):
        """TODO"""
        self = super().contribute(owner)

        # ensure cached properties are cleaned up
        for key in ("package_path", "import_map", "css_urls", "js_urls"):
            if key in self.__dict__:
                del self.__dict__[key]

        self.name = self.name or owner.npm_package or owner.label
        return self

    def get_locations(self) -> Generator[tuple[str, Path]]:
        """Get locations of npm packages.

        Return a generator that yield tuples of ``(prefix, path_to_dist)``.
        It doesn't yield values from inner :py:class:`Assets` instances.
        """
        path = self.package_path / "dist"
        if path.is_dir():
            yield self.name, path

        path = self.package_path / "node_modules"
        for asset in self.dependencies:
            if isinstance(asset, Asset):
                location = path / asset.name / asset.dist
                if location.is_dir():
                    yield (asset.static_dir, location)
                else:
                    logger.warning(f"Directory does not exists for asset {asset.name}: {location}")

    @cached_property
    def css_urls(self) -> set[str]:
        """A list of CSS static urls."""
        return {url for _, url in self.get_urls("css")}

    @cached_property
    def js_urls(self) -> set[str]:
        """A list of JS static urls."""
        return {url for _, url in self.get_urls("js")}

    @cached_property
    def import_map(self) -> dict[str, str]:
        """A list of CSS static urls."""
        return {"imports": dict(self.get_urls("js"))}

    def get_urls(self, attr: str) -> Generator[tuple[str, str]]:
        """Iter over assets and yield tuples ``(asset.name, attribute)``."""
        return (val for val in itertools.chain(self.get_dependencies_urls(attr), self.get_includes_urls(attr)))

    def get_dependencies_urls(self, attr: str) -> Generator[tuple[str, str]]:
        """
        Yield urls of dependencies, based on ``attr`` attribute value.

        Each yielded value is a tuple of ``asset.name, url``.
        """
        for asset in self.dependencies:
            if isinstance(asset, Assets):
                yield from asset.get_urls(attr)
            elif val := self.get_dependency_url(asset, attr):
                yield val

    def get_dependency_url(self, asset: Asset, attr: str) -> tuple[str, str] | None:
        """
        Return the static url of an asset's dependency, using provided attribute (eg. ``css`` or ``js``).

        It uses django ``static()`` under the hood.

        :param asset: the Asset to get url from
        :param attr: attribute name
        :returns: a tuple of ``asset.name, url``.
        """
        if val := getattr(asset, attr, None):
            return asset.name, static(f"{asset.static_dir}/{val}")

    def get_includes_urls(self, attr: str) -> Generator[tuple[str, str]]:
        """
        Yield urls of includes, based on ``attr`` attribute value.
        """

        # For includes, the algorithm is slightly different, as it takes
        # `self.name` as prefix.
        # Assets is not handled here as it does not make sense. This may
        # change in the future.
        for asset in self.includes:
            if val := self.get_include_url(asset, attr):
                yield val

    def get_include_url(self, asset: Asset, attr: str) -> tuple[str, str] | None:
        if val := getattr(asset, attr, None):
            if asset.static_dir:
                prefix = self.name + "/" + asset.static_dir
            else:
                prefix = self.name
            return prefix, static(f"{self.name}/{val}")


def unique_dfs(assets_list: Iterable[Assets]) -> list[Assets]:
    """Run a DFS lookup over assets lists and dependencies.

    :return list of unique Assets instance.
    """
    items, todo = [], list(assets_list)
    while todo:
        item = todo.pop(0)
        if item not in items:
            todo.extend(dep for dep in item.dependencies if isinstance(dep, Assets) and dep not in todo)
            items.append(item)
    return items
