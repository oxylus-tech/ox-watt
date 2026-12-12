"""
This module provide content edition related utilities.

Typescript package: ``@ox-watt/content``

It provides:

- Rich text edition and validation support (fields, serializers);
- Dynamic blocks rendering inside user's edited content;
- Focus on sanitization;
- Messages: various models and views for messages.

"""

from ..utils.package import require_optional_deps

require_optional_deps("content", ["nh3"])
