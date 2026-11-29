from django.contrib.auth.models import User
from django.utils.html import strip_tags
from rest_framework import serializers

from ox.core.serializers import ModelSerializer

from . import mixins


__all__ = (
    "RichTextField",
    "StripCharField",
    # ----
    "MessageSerializer",
    # "TemplatePackSerializer",
)


class RichTextField(mixins.RichTextFieldMixin, serializers.CharField):
    """Handles cleaning input HTML rich text content."""

    def validate(self, value):
        return super().validate(self._clean(value))


class StripCharField(serializers.CharField):
    """Strip HTML tags of provided input."""

    def to_internal_value(self, value):
        return strip_tags(value).strip()


class MessageSerializer(ModelSerializer):
    """
    Base serializer for a :py:class:`~.models.Message`.

    Ensure authors are validated.
    """

    author = serializers.IntegerField(source="author_id", read_only=True)
    author_name = serializers.SerializerMethodField("get_name", read_only=True)
    content = RichTextField()

    class Meta:
        """Specify which field to treat as thread or source."""

        fields = ("id", "author", "author_name", "content", "created", "updated", "source")

    def get_name(self, obj):
        return obj.author.get_full_name()

    def validate(self, data):
        vdata = super().validate(data)

        author = self.instance and self.instance.author
        vdata["author"] = author or self.get_current_author()
        return vdata

    def get_current_author(self) -> User | None:
        """Return author for current user."""
        if request := self.context.get("request"):
            return not request.user.is_anonymous and request.user or None
        return None


# class TemplatePackSerializer(ModelSerializer):
#     template_dir = serializers.CharField()
#     static_dir = serializers.CharField()
#
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         if request := self.context.get("request"):
#             if not request.user.has_perm("ox_content.change_templatepack"):
#                 del self.fields["template_dir"]
#                 del self.fields["static_dir"]
#
#     class Meta:
#         model = models.TemplatePack
#         fields = "__all__"
