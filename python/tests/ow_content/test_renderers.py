import pytest
from django.template import Context


class TestRenderer:
    @pytest.fixture
    @staticmethod
    def source():
        return """
        <div>
            <span data-block="variable" data-block-variable="name"></span>
            <span data-block="ifvariable" data-block-variable="contact.first_name">
                Hello <span data-block="variable" data-block-variable="contact.first_name"></span>
            </span>
        </div>
        {% if not_valid %}NOT VALID{% endif %}
        """

    def test_compile(self, renderer, source):
        template = renderer.compile(source)
        rendered = template.render(Context({"name": "Alice"}))
        assert "Alice" in rendered
        assert "Hello" not in rendered
        assert "&#123;% if not_valid %&#125;" in rendered

    def test_compile_with_optional_variable(self, renderer, source):
        template = renderer.compile(source)
        rendered = template.render(Context({"name": "Alice", "contact": {"first_name": "John"}}))
        assert "Alice" in rendered
        assert "Hello John" in rendered
        assert "&#123;% if not_valid %&#125;" in rendered

    def test_compile_with_non_declared_variable(self, renderer, source):
        # remove the declared variable
        renderer.variables.pop("contact")
        template = renderer.compile(source)
        rendered = template.render(Context({"name": "Alice", "contact": {"first_name": "John"}}))
        assert "Hello John" not in rendered

    def test_get_template_dirs(self, renderer):
        assert renderer.get_template_dirs() == [str(renderer.template_dirs[0])]

    def test_sanitize_template_syntax(self, renderer):
        source = "{{ custom_var }}"
        cleaned = renderer.sanitize_template_syntax(source)

        assert cleaned == "\uf000\uf000 custom_var \uf001\uf001"
