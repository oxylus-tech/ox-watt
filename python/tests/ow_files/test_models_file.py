import pytest
from PIL import Image

from ox_watt.files.processors import Processor


class TestFileModel:
    def test_read_mime_type(self, logo_file):
        mime_type = logo_file.read_mime_type(save=False)
        assert mime_type == "image/jpeg"
        assert logo_file.mime_type == mime_type

    def test_get_processor(self, logo_file):
        processor = logo_file.get_processor(save=False)

        assert isinstance(processor, Processor)
        assert logo_file.mime_type in processor.mime_types

    @pytest.mark.django_db(transaction=True)
    def test_create_preview(self, logo_path, logo_file):
        logo_file.folder.save()

        size = logo_file._settings.THUMBNAIL_SIZE
        [created, path] = logo_file.create_preview()

        assert created
        assert path.name == f"{logo_file.uuid}-{size[0]}x{size[1]}.jpg"

        with Image.open(path) as im:
            w, h = im.size
            assert w == size[0] or h == size[1]

    @pytest.mark.django_db(transaction=True)
    def test_delete_clear_files(self, logo_path, logo_file):
        logo_file.folder.save()

        [created, path] = logo_file.create_preview()

        assert created
        assert logo_file.abspath().exists()
        assert path.exists()

        logo_file.delete(clear_files=True)

        assert not logo_file.abspath().exists()
        assert not path.exists()
