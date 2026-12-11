import pytest
from bs4 import BeautifulSoup


class TestDynamicBlock:
    @pytest.fixture
    @staticmethod
    def source():
        return BeautifulSoup(
            """
            <div><p><span data-block="dynamic">test</span></p></div>
            <div><span data-block="dynamic">test 2</span></div>
            """,
            "html.parser",
        )

    def test_run(self, renderer, dyn_block, source):
        soup = dyn_block.run(renderer, source)
        result = str(soup)

        assert "<b>test</b>" in result
        assert "<b>test 2</b>" in result


class TestVariableBlock:
    @pytest.fixture
    @staticmethod
    def source():
        return BeautifulSoup(
            """
            <div>
                <span data-block="variable" data-block-variable="name"></span>
                <span data-block="variable"
                data-block-variable="contact.last_name"></span>
                <span data-block="variable" data-block-variable="wrong"></span>
            </div>
            """,
            "html.parser",
        )

    def test_run(self, renderer, var_block, source):
        soup = var_block.run(renderer, source)
        result = str(soup)

        assert "{{ name }}" in result
        assert "{{ contact.last_name }}" in result
        assert "{{ wrong }}" not in result
