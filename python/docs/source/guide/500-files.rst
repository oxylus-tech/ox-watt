.. _guide-files:

Files
=====

.. automodule:: ox_watt.files


Models
------

We provide two abstract models: :py:class:`ox_watt.files.BaseFile`
and :py:class:`ox_watt.files.Folder`.

These provides bases for file management and handling, including:

    - Folder-File tree organisation and management (move, upload, deletion);
    - File mime-type detection and preview generation (using \
      :py:class:`~ox_watt.processors.processor.Processor`
    - File stats, as size
    - Checks on available space and filesystem permissions (extensible, eg.
      for quotas management)
    - Upload and preview directory settings.

Basically, you'll have to extend those models into concrete ones:

.. code-block:: python

    from django.db import models
    from ox_watt.settings import files_settings
    from ox_watt.files.models import BaseFile, BaseFolder

    class Folder(BaseFolder):
        pass

    class File(BaseFile):
        # you MUST provide this field
        folder = models.ForeignKey(Folder, models.CASCADE, null=True, blank=True)

    # Example usage
    folder = Folder.objects.create(name="my_folder")
    file = File(name="my_file.txt", folder=folder)

When the file already exists, it will be detected on saving:

.. code-block:: python

    assert not file.pk and not file.file
    file.save()
    assert file.file

If you want to detect the existing file *before* saving:

.. code-block:: python

    file.initial_detect()

Some operations:

.. code-block:: python

    # Renaming and moving
    file.rename("my_new_file.txt")
    file.move_to(folder_2) # assuming folder_2 is another folder

    # Create a preview, as you may want in a task
    file.create_preview()

    # Read mime-type
    file.read_mime_type()


.. note::

    The BaseFile class inherit from :py:class:`~ox_watt.django.models.tree.TreeLeaf`,
    and BaseFolder from :py:class:`~ox_watt.django.models.TreeNode`.

    You may want to read the :ref:`related documentation <guide-django-tree>`.


Processors
----------

The :py:class:`ox_watt.files.processors.Processor` class provide a common interface
to read file metadata and provide preview. It may later be extended to support more
features.

A Processor declares a set of supported mime-types, and the type of file (programmatic and
human ones).

We currently have:

- `~ox_watt.files.processors.ImageProcessor` (using PIL): to process images.
- `~ox_watt.files.processors.PDFProcessor` (using PyMuPDF): support pdf, epub, and various M$ standard documents.
- `~ox_watt.files.processors.LibreOfficeProcessor` (using libreoffice): document files (m$ and opendocument ones) + some images, csv, xml, etc. supported by libreoffice.

Processors are configured using the :py:attr:`~ox_watt.files.conf.FileSettings.PROCESSORS`,
and the :py:const:`~ox_watt.files.processors.registry` is populated when the ``ox-watt.files`` application is ready. This means that you
can configure them in your django settings, as:

.. code-block:: python

    OW_FILES = {
        "PROCESSORS": [
            "ox_watt.files.processors.ImageProcessor",
            "ox_watt.files.processors.PDFProcessor",
            "ox_watt.files.processors.LibreOfficeProcessor",
            # add other processors here.
        ]
    }


.. note::

    Only the :py:const:`~ox_watt.files.conf.files_settings` configuration is taken
    in account, despite a different settings configured on the File model.


Configuration
-------------

The configuration is handled by the :py:class:`ox_watt.files.conf.FileSettings` class.
Default configuration is assigned to :py:const:`ox_watt.files.conf.files_settings` (``OW_FILES``
django settings key).

It allows you to define:

- directories for files and for their previews;
- file size limit, thumbnails size;
- buffers for mime-type detection;
- processors (effective only the ``files_settings`` object).

It also provide a method for file path resolution.

Example configuration in your project settings:

.. code-block:: python

    OW_FILES = {
        "FILE_SIZE_LIMIT": 100 * 1024 * 1024, # 100 MB
    }

    # Lets say you want a custom configuration for a specific file model
    TINY_FILES = {
        "FILE_SIZE_LIMIT": 1024,
    }

You can then reuse this custom settings:

.. code-block:: python

    from ox_watt.files.conf import FileSettings
    from ox_watt.files.models import BaseFile, BaseFolder

    tiny_files_settings = FileSettings("TINY_FILES")
    """ Tiny files configuration, using key ``TINY_FILES``. """

    class TinyFolder(BaseFolder):
        pass

    class TinyFile(BaseFile):
        _settings = tiny_files_settings


Resource Detection and Validation
---------------------------------

The filesystem validation logic is based on two values:

- ``source_path``: the file's old path (when being moved, renamed, etc);
- ``target_path``: the file's current (or new) path.

The filesystem validation logic distinguishes between two situations based on whether the ``source_path`` is provided.


Resource Detection
..................

When ``source_path`` is not provided, the operation targets an existing or new resource:

* **Target exists:** The resource is considered to already exist and is being referenced. Its type must match the expected type (file or directory).
* **Target does not exist:** The resource is considered new and is expected to be created at the target location.

When ``source_path`` is provided, the operation is considered a move:

* The source must exist and match the expected type.
* The target must not already exist.

Filesystem Validation
.....................

Before performing a creation or move operation, the validation checks that:

* The process has the required permissions to perform the operation.
* The source exists and is accessible, when applicable.
* The target does not already exist, when a new resource is expected.
* The target's parent directory exists, or can be created, and is accessible.
* The operation is compatible with the underlying filesystem.
* Sufficient free disk space is available, including any configured safety margin.

For an existing resource being referenced, no creation or move is performed. The target's existence and type are checked instead.

Summary
.......

+----------------+----------------+----------------------------------------------+
| ``source_path``| Target exists  | Interpretation                               |
+================+================+==============================================+
| Not provided   | Yes            | Reference an existing resource               |
+----------------+----------------+----------------------------------------------+
| Not provided   | No             | Create a new resource                        |
+----------------+----------------+----------------------------------------------+
| Provided       | Yes            | Invalid: target already exists               |
+----------------+----------------+----------------------------------------------+
| Provided       | No             | Move source to target (source must exist)    |
+----------------+----------------+----------------------------------------------+

This convention keeps the API simple: the presence or absence of ``source_path`` determines the intended operation, without requiring an additional operation mode.
