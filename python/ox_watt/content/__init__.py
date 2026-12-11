"""
This module provide content edition related utilities.

Typescript package: ``@ox-watt/content``

It provides:

- Rich text fields and rendering: this includes dynamic blocks (variables, etc.) inclusion.
- Various models and views for messages.


"""

from ..utils.package import require_optional_deps

require_optional_deps("content", ["nh3"])
