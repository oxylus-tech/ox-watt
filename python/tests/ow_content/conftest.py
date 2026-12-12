from pathlib import Path

import pytest

from ox_watt.types.descriptors import Descriptor, GroupDescriptor, DescriptorItems
from ox_watt.content.renderers import Renderer
from ox_watt.content.blocks import DynamicBlock, VariableBlock, IfVariableBlock


@pytest.fixture
def content_data_path(data_path) -> Path:
    return data_path / "content"


@pytest.fixture
def content_templates_path(content_data_path) -> Path:
    return content_data_path / "templates"


@pytest.fixture
def dyn_block():
    return DynamicBlock(name="dynamic", repl="<b>{content}</b>")


@pytest.fixture
def var_block():
    return VariableBlock()


@pytest.fixture
def ifvar_block():
    return IfVariableBlock()


@pytest.fixture
def renderer(content_templates_path):
    return Renderer(
        variables=DescriptorItems(
            [
                Descriptor(name="name", title="Name"),
                GroupDescriptor(
                    name="contact",
                    title="Contact",
                    items=[
                        Descriptor(name="first_name", title="First Name"),
                        Descriptor(name="last_name", title="Last Name"),
                    ],
                ),
            ]
        ),
        template_dirs=[content_templates_path],
    )
