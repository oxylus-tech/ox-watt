.. _guide-frontend:

Frontend
========

.. automodule:: ox_watt.frontend


Application
-----------

The :py:class:`ox_watt.frontend.apps.AppConfig` class provided by Ox-Watt has different responsibilities:

- providing extra information that can be reused by the frontend (as icon, root url);
- assets: provide the required assets used to render the page;


Setup
~~~~~

After you have created your application, you'll need to make some changes to support features provided by Ox-Watt:


.. code-block:: python

    from django.utils.translation import gettext_lazy as _
    from ox_watt.frontend import apps


    __all__ = ("AppConfig",)


    class AppConfig(apps.AppConfig):
        name = "my_app"
        label = "my_app"
        verbose_name = _("My App")

        # Declare an icon used for rendering, using Material design icon
        icon = "mdi-card-account-mail"

        # Root url to use for API, templates and statics
        root_url = "my_app"

        # Name of the npm package used for frontend apps
        # This is used by the assets.
        npm_package = "my_app"


Assets
------

Why do we need assets to be handled on the backend side too? There actually are multiple
reasons for that:

- Ensuring the rendered HTML page includes all the assets (css, js, etc.);
- It also ensures to generate a correct import map;
- It integrates the npm packages and dependencies within django static finder;

Two classes are in used here:

- :py:class:`~ox_watt.frontend.assets.base.Asset`: declaration of a set of distributed files (js, js for development, and css);
- :py:class:`~ox_watt.frontend.assets.base.Assets`: the actual declaration for an application of its package, with distribution files and dependencies.

About the ``Assets`` class:

- It is related to an npm package provided by the django application. It is named and has a path to the npm package directory. Its dependencies either are other ``Asset`` or ``Assets``.
- The :py:attr:`~ox_watt.frontend.assets.base.Assets.name` attribute defaults to the AppConfig :py:attr:`~ox_watt.frontend.apps.AppConfig.npm_package` or its ``label``. The name is used to generate static urls.
- The default :py:attr:`~ox_watt.frontend.assets.base.Assets.path` to the package defaults to the ``AppConfig.path / "assets"``.

Example of usage:

.. code-block:: python

    from pathlib import Path
    # ...
    from ox_watt.frontend import apps
    from ox_watt.frontend.assets import Asset, Assets, ow_assets

    class AppConfig(apps.AppConfig):
        label = "my_app"

        assets = Assets(
            # Those are expected to be found within the npm package distribution directory.
            includes = [
                # dev_js is used when settings.DEBUG is True
                Asset("", js="index.min.js", dev_js="index.js"),
                Asset("", css="styles.js"),
            ]
            # Declare dependencies:
            dependencies = [ow_assets]
        )

Here, the static files will be found under ``my_app/index.min.js``, etc. We also declare that we require all the assets provided by ``ow_assets``.

Integration with AppConfig
~~~~~~~~~~~~~~~~~~~~~~~~~~

The ``AppConfig`` class provided by Ox-Watt (the one you just configured earlier) already provides a default set of assets with:

    - Dependencies set to :py:const:`ox_watt.frontend.assets.ow_assets`: it includes Vue, Material Design Icons, etc.
    - Entry point set to ``index.js`` (aka output distribution files to include in the rendered page).

The idea behind it (that you may customize by yourself), is that with a standard distribution files naming you only have to declare the ``npm_package`` or the ``label`` on the AppConfig.

Remember that the Assets class will know how to find files and generate static urls based on it.

So good practices are to follow those conventions:

- Use ``index.js`` as distributed file, or ``index.min.js``;
- Set your npm package source code in the ``assets/`` django application directory. If you do not like it, you still either can create a symlink or provide a specific path;
- You can use inheritance or composition to provide a common ground for your own conventions;


Setup static finders
~~~~~~~~~~~~~~~~~~~~

Now, for the assets to be found using Django ``static()``, we need to setup the finder in the project's settings, as:

.. code-block:: python

    STATICFILES_FINDERS = [
        # Add Ox-Watt static finder here:
        "ox_watt.frontend.assets.finders.AssetsFinder",
        # Default finders
        "django.contrib.staticfiles.finders.FileSystemFinder",
        "django.contrib.staticfiles.finders.AppDirectoriesFinder",
    ]


This will allow to use ``static("my_app/index.js")`` or to run ``collectstatics``.
