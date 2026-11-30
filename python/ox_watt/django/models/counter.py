from typing import Type

from django.contrib.contenttypes.models import ContentType
from django.db import models, transaction


__all__ = ("ModelIdCounterQuerySet", "ModelIdCounter")


class ModelIdCounterQuerySet(models.QuerySet):
    def acquire(self, model: Type[models.Model]) -> int:
        """
        Atomically acquire the next identifier for a model.

        :param model: Django model class for which to acquire an identifier.
        :returns: The next available identifier.
        """
        model_ct = ContentType.objects.get_for_model(model)

        with transaction.atomic():
            self.get_or_create(model=model_ct, defaults={"value": 0})

            entry = self.select_for_update().get(model=model_ct)
            entry.value += 1
            entry.save(update_fields=["value"])

            return entry.value


class ModelIdCounter(models.Model):
    """
    Store an identifier counter for each Django model.

    It ensures concurrency is safe.
    """

    model = models.OneToOneField(ContentType, on_delete=models.CASCADE, db_index=True)
    value = models.PositiveIntegerField(default=0)

    objects = ModelIdCounterQuerySet.as_manager()
