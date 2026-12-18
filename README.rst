Ox-Watt
=======

**Powering web applications**

Ox-Watt is an open-source collection of reusable libraries, utilities and development tools designed to simplify software development across multiple programming languages and ecosystems.

Originally developed as part of the Oxylus ecosystem, Ox-Watt aims to extract and generalize technologies that can be reused independently in other projects.

The project currently focuses on Python and TypeScript, with particular attention to software architecture, data management, developer productivity and integration with existing frameworks:

It uses for:

- Python: Django, Django Rest Framework, Pydantic;
- Typescript/Javascript: Vue, Vuetify;

Goals
-----

Ox-Watt follows a few core principles:

* **Reusability:** Build generic components that can be shared across different projects.
* **Modularity:** Keep components focused, composable and independently usable.
* **Simplicity:** Prefer straightforward APIs and avoid unnecessary abstractions.
* **Interoperability:** Integrate with existing languages, frameworks and development ecosystems.
* **Open source:** Make reusable technologies available to the wider developer community.

Features
--------

Features are presented by languages and modules. Note that this project is still under development so this list may
not be accurate.

Python
~~~~~~

Here are the main modules, but others are hidden. Check at the doc for more.

``ox_watt.django``:

- Models:
    - Common models: names, uuid, colors, validation, etc.
    - Trees: tree and leafs inspired by MPTT but more versatile and configurable
    - SaveHook: provide ``on_save`` method being called whenever a model is saved (from queryset or the model itself).
    - Locks: database locks allowing to execute concurrent tasks;
    - Others: versioning, class fields, counter, DRF serializer field, pydantic data field.
- Serializers:
    - Expose model by uuid instead of internal id;
    - RelatedField by model uuid;
    - Nesting serializers and synchronization.
- Various:
    - Settings and configuration classes, allowing autodoc and reuse;
    - Json Web Token: (de)serialization and views validation;

``ox_watt.frontend``:

- The glue between the typescript frontend (``ox-watt`` package) and the backend;
- I18n locales generation to use on frontend;
- Typescript models generation;
- More to come (menus, actions, bootstrap, etc);

``ox_watt.content`` (in conjuction with typscript ``@ox-watt/content``):

- Richtext field edition and cleaning;
- Dynamic content rendering in rich text content (as variables);
- Views, models and serialization;

``ox_watt.files``:

- Customizable files and folders upload management (abstract models + configuration);
- Preview and mime-type generations (multiple processors: documents, images, etc.);
- Optimized file serving whilst allowing programmatic control (Nginx/Apache + unoptimized backend)


Typescript
~~~~~~~~~~

``ox-watt``, integrating features with Vue and Vuetify:

- ``adm``: models and schema declaration, (de-)serialization and validation, fetch and get, relationship, etc;
- ``i18n``: localisation handling, including locales discovery and dynamic loading (built over ``vue-i18n``);
- ``ui``: common UI patterns, as actions, menus, toolsets, etc.
- ``utils``: functional utilities, stores, etc.
- it also provides components and composables for each + extras ones (autocomplete from api, etc.);

``@ox-watt/content``: counterpart of the ``ox_watt.content`` python:

- Richtext editor (based on tiptap);
- Toolsets and actions;
- Dynamic blocks integration;


Organization
------------

Ox-Watt brings together technologies developed for different programming languages and environments, organized into two main ecosystems: Python and TypeScript.

Each ecosystem has its own libraries, tools, dependencies, tests and documentation. Components are designed to remain as independent as practical, allowing them to be adopted individually without requiring the entire Ox-Watt ecosystem.

Some components provide general-purpose functionality and can be used independently of any application framework. Others integrate with specific environments, such as frontend or backend frameworks, or provide additional capabilities built on top of other Ox-Watt components.

The different technologies can also be combined when their responsibilities complement each other. This allows developers to use individual utilities where needed while benefiting from more integrated solutions when building complete applications.

Documentation, examples and development resources are maintained alongside their respective ecosystems, with general project information shared across the repository.

Technologies
------------

Ox-Watt currently focuses on two programming language ecosystems.

Python
~~~~~~

Python libraries and utilities for application development, automation and backend integration.

Components can be used independently or integrated with existing backend frameworks and application architectures.

TypeScript
~~~~~~~~~~

TypeScript libraries and utilities for application and frontend development.

Components range from framework-independent utilities and data management tools to integrations with frontend frameworks such as Vue.

License
-------

Ox-Watt is open-source software.

See ``LICENSE`` for licensing details.
