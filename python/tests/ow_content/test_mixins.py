import pytest


from ox_watt.content.mixins import RichTextFieldMixin


@pytest.fixture
def richtext(renderer):
    return RichTextFieldMixin(allowed_tags={"p", "u"}, allowed_attributes={"p": {"class"}}, renderer=renderer)


class TestRichTextMixin:
    def test_get_cleaner_options(self, richtext):
        options = richtext.get_cleaner_options()

        assert options["tags"] == richtext.allowed_tags | {"span", "div"}
        assert options["attributes"] == {
            "p": {"class"},
            "span": {"data-block-variable"},
            "div": {"data-block-variable"},
        }
        assert options["tag_attribute_values"] == {
            "span": {"data-block": {"variable", "ifvariable"}},
            "div": {"data-block": {"variable", "ifvariable"}},
        }

        # ensure no inplace modification
        assert options["tags"] != richtext.allowed_tags
        assert options["attributes"] != richtext.allowed_attributes

    def test__clean(self, richtext):
        source = """
        <p class="blink"><a href="some-url">link</a></p>
        <u>underlined</u>
        <span data-block="variable" data-block-variable="name"></span>
        <span data-block="wrong-block" data-block-variable="name"></span>
        """

        result = richtext._clean(source)

        assert "<a" not in result and "</a>" not in result
        assert '<p class="blink">link</p>' in result
        assert "<u>underlined</u>" in result
        assert "wrong-block" not in result
