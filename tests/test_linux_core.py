import importlib.util
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "platform" / "linux" / "alif.py"
SPEC = importlib.util.spec_from_file_location("alif_linux_app", APP)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FilenameSafetyTests(unittest.TestCase):
    def test_path_components_are_removed(self):
        self.assertEqual(MODULE.safe_filename("../../folder/bad:name?.mp4"), "bad_name_.mp4")

    def test_long_utf8_name_is_bounded(self):
        name = MODULE.safe_filename("বাংলা" * 100 + ".mkv")
        self.assertLessEqual(len(name.encode("utf-8")), 184)
        self.assertTrue(name.endswith(".mkv"))

    def test_windows_reserved_name_is_prefixed(self):
        self.assertEqual(MODULE.safe_filename("CON.txt"), "_CON.txt")

    def test_duplicate_name_gets_suffix(self):
        with tempfile.TemporaryDirectory() as folder:
            existing = Path(folder) / "video.mp4"
            existing.write_bytes(b"old")
            next_path = MODULE.unique_output_path(Path(folder), "video.mp4")
            self.assertEqual(next_path.name, "video (1).mp4")
            self.assertFalse(next_path.exists())


if __name__ == "__main__":
    unittest.main()
