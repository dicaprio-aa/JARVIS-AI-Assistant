from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from download_voice_model import MODEL_NAME, safe_extract


class DownloadTests(unittest.TestCase):
    def test_expected_archive_extracts(self):
        contents = BytesIO()
        with ZipFile(contents, "w") as archive:
            archive.writestr(f"{MODEL_NAME}/conf/model.conf", "ok")
        contents.seek(0)
        with tempfile.TemporaryDirectory() as folder, ZipFile(contents) as archive:
            safe_extract(archive, Path(folder))
            self.assertEqual((Path(folder) / MODEL_NAME / "conf" / "model.conf").read_text(), "ok")

    def test_archive_cannot_escape_destination(self):
        contents = BytesIO()
        with ZipFile(contents, "w") as archive:
            archive.writestr(f"{MODEL_NAME}/../../outside.txt", "unexpected")
        contents.seek(0)
        with tempfile.TemporaryDirectory() as folder, ZipFile(contents) as archive:
            with self.assertRaises(ValueError):
                safe_extract(archive, Path(folder))


if __name__ == "__main__":
    unittest.main()
