import importlib
from types import ModuleType


def require_optional_deps(group: str, dependencies: list[str], package="ox-watt") -> dict[str, ModuleType]:
    """
    Check whether provided dependencies are installed.

    When one or more dependencies are missing, it provides a usefull and
    consistant message to user.
    """
    missing = {dep for dep in dependencies if importlib.util.find_spec(dep) is None}

    if missing:
        raise ImportError(
            f"The following package haven't been found: {', '.join(missing)}. "
            f'Did you forget to install {package} with "[{group}]" feature? '
        )
