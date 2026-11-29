from rest_framework.permissions import SAFE_METHODS

from ox.core.views import ModelViewSet


__all__ = ("MessageViewSet",)


class MessageViewSet(ModelViewSet):
    """
    This viewsets ensure common behaviors around models.
    """

    filterset_fields = {
        "author__id": ["exact"],
        "type": ["exact", "in"],
    }

    def get_queryset(self):
        """Restrict queryset when action is an update or a delete."""
        query = super().get_queryset().select_related("source")
        if self.request.method not in SAFE_METHODS:
            query = query.filter(author=self.get_author())
        return query

    def get_author(self):
        """
        Return author value for current user.

        This method allows to change the type of author on the :py:class:`.models.Message`
        abstract model.
        """
        return self.request.user
