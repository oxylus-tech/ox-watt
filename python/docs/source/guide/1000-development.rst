Development
===========

Setup
-----

In order to develop Ox-Watt python source code:

.. code-block:: sh

    # Clone repository
    https://github.com/oxylus-tech/ox-watt/

    # Install all dependencies and extras
    uv sync --all-extras --all-groups

    # To run tests
    uv run pytest -s tests/


Tests
-----

Test are organized under the ``tests`` directory, where you'll find (pytest):

- ``django_project``: the base django project used for tests.
- ``django_project/testapp``: a test application where models and other are defined.

Notes:

- ``tests/ow_django`` for ``ox_watt.django``: to avoid name conflicts that arise otherwise.
- We usually tend to organize tests under test classes.
