"""
Database-backed locking utilities.

This module provides database-backed locks that allow applications to
coordinate concurrent operations on shared resources.

Locks are identified by a model and a key. The model defines the lock
namespace, while the key identifies a specific resource within that namespace.

Two lock types are provided:

* :class:`IntLock`: Uses an integer key.
* :class:`StringLock`: Uses a string key.

Both lock types rely on Django's ``select_for_update()`` mechanism to
acquire an exclusive database lock. The lock is held until the surrounding
database transaction is committed or rolled back.

Lock acquisition must therefore take place inside an active transaction.
The transaction is managed by the caller, allowing the lock to remain held
throughout the complete operation.

The lock namespace is determined by the model passed to
:meth:`LockQuerySet.acquire`. Different models therefore have independent
lock namespaces, even when they use the same key.

Example usage
-------------

Locking a resource using an integer identifier::

    from django.db import transaction
    from ox_watt.django.models.lock import IntLock

    with transaction.atomic():
        IntLock.objects.acquire(Folder, folder.tree_id)
        folder.move_to(destination)

Locking a resource using a string identifier::

    from django.db import transaction
    from ox_watt.django.models.lock import StringLock

    with transaction.atomic():
        StringLock.objects.acquire(Document, document.uuid)
        document.process()


Sharing a lock between different model types
---------------------------------------------

When multiple models operate on the same logical resource, they can share
a lock by using the same namespace model and key.

For example, tree nodes and tree leaves can use the same integer lock
to coordinate operations affecting a common tree::

    from django.db import transaction
    from ox_watt.django.models.lock import IntLock

    with transaction.atomic():
        IntLock.objects.acquire(Folder, node.tree_id)
        # Perform operations on both nodes and leaves.

Notes
-----

* Locks must be acquired inside an active database transaction.
* Locks remain held until the surrounding transaction ends.
* All operations that need mutual exclusion must use the same lock
  namespace and key.
* When acquiring multiple locks within a transaction, acquire them
  in a consistent order to reduce the risk of deadlocks.
* Locks are not automatically deleted. Their database records act as
  stable synchronization points for concurrent transactions.
* The effectiveness of ``select_for_update()`` depends on database
  backend support. SQLite, for example, does not provide equivalent
  row-level locking semantics.
"""

from django.contrib.contenttypes.models import ContentType
from django.db import models


__all__ = ("LockQuerySet", "Lock", "IntLock", "StringLock")


class LockQuerySet(models.QuerySet):
    def acquire(self, model, key):
        """
        Acquire a lock for the given model and key.

        :param model: Model class used as the lock namespace.
        :param key: Value identifying the lock.
        :return: The acquired lock instance.
        """
        using = self.db
        content_type = ContentType.objects.db_manager(using).get_for_model(model)

        self.get_or_create(model=content_type, key=key)
        return self.select_for_update().get(
            model=content_type,
            key=key,
        )


class Lock(models.Model):
    """
    Abstract base model for database-backed application locks.
    """

    model = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )
    """ Content type identifying the lock namespace. """

    objects = LockQuerySet.as_manager()

    class Meta:
        abstract = True


class IntLock(Lock):
    """
    Database lock identified by an integer key.
    """

    key = models.BigIntegerField()
    """ Integer identifying the lock. """

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("model", "key"),
                name="unique_int_lock",
            ),
        ]


class StringLock(Lock):
    """
    Database lock identified by a string key.
    """

    key = models.CharField(max_length=255)
    """ String identifying the lock. """

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("model", "key"),
                name="unique_string_lock",
            ),
        ]
