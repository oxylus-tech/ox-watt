from django.db import models, router, transaction


__all__ = ("VersionConflict", "Versioned", "StrictVersioned")


class VersionConflict(Exception):
    """Raised when an instance has been modified since it was loaded."""


class Versioned(models.Model):
    """
    Abstract model providing automatic version tracking.

    The version starts at 1 and is incremented on every save.
    """

    version = models.PositiveBigIntegerField(default=0, editable=False)

    class Meta:
        abstract = True

    def save(
        self,
        *args,
        force_insert=False,
        force_update=False,
        using=None,
        update_fields=None,
    ):
        using = using or router.db_for_write(type(self), instance=self)

        if update_fields is not None:
            update_fields = set(update_fields)
            if not update_fields:
                return
            update_fields.add("version")

        with transaction.atomic(using=using):
            if self._state.adding:
                self.version = 1
            else:
                current_version = (
                    type(self)
                    ._base_manager.using(using)
                    .select_for_update()
                    .filter(pk=self.pk)
                    .values_list("version", flat=True)
                    .first()
                )

                if current_version is not None:
                    self.version = current_version + 1

            super().save(
                *args,
                force_insert=force_insert,
                force_update=force_update,
                using=using,
                update_fields=update_fields,
            )


class StrictVersioned(Versioned):
    """
    Abstract model enforcing optimistic concurrency control.

    Saving an instance fails if its version differs from the
    version currently stored in the database.
    """

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        using = kwargs.get("using") or router.db_for_write(
            type(self),
            instance=self,
        )

        if self._state.adding:
            return super().save(*args, **kwargs)

        with transaction.atomic(using=using):
            current_version = (
                type(self)
                ._base_manager.using(using)
                .select_for_update()
                .filter(pk=self.pk)
                .values_list("version", flat=True)
                .first()
            )

            if current_version is None or self.version != current_version:
                raise VersionConflict(f"{type(self).__name__} has been modified or deleted.")

            return super().save(*args, **kwargs)
