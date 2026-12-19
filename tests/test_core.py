from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.configuration import Config, ConfigError
from core.history import TaskStore
from core.platform import PlatformInfo
from core.update import verify_sha256, version_tuple
from core.utilities import safe_filename, safe_output_path, validate_url


class UtilitiesTest(unittest.TestCase):
    def test_http_url(self) -> None:
        self.assertEqual(validate_url("https://example.com/video"), "https://example.com/video")

    def test_magnet_url(self) -> None:
        self.assertTrue(validate_url("magnet:?xt=urn:btih:abc").startswith("magnet:?"))

    def test_rejects_shell_or_unknown_url(self) -> None:
        for value in ("", "youtube.com", "javascript:alert(1)", "data:text/plain,test"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_url(value)

    def test_safe_filename(self) -> None:
        filename = safe_filename("../../bad/name?.mkv")
        self.assertNotIn("/", filename)
        self.assertNotIn("?", filename)

    def test_safe_output_path_cannot_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            candidate = safe_output_path(directory, "video.mp4")
            self.assertEqual(candidate.parent.resolve(), directory.resolve())


class ConfigTest(unittest.TestCase):
    def test_defaults_and_save(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = Config(Path(tmp) / "config.json")
            self.assertEqual(config.data["threads"], 16)
            config.data["main_dir"] = tmp
            config.save()
            loaded = json.loads(config.path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["threads"], 16)

    def test_invalid_type_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = Config(Path(tmp) / "config.json")
            config.data["threads"] = "many"
            with self.assertRaises(ConfigError):
                config.validate()

    def test_invalid_range_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = Config(Path(tmp) / "config.json")
            config.data["splits"] = 999
            with self.assertRaises(ConfigError):
                config.validate()

    def test_malformed_json_falls_back_and_backs_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{broken", encoding="utf-8")
            config = Config(path)
            self.assertEqual(config.data["threads"], 16)
            self.assertTrue(path.with_suffix(".json.bak").is_file())


class TaskStoreTest(unittest.TestCase):
    def test_create_update_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TaskStore(Path(tmp) / "tasks.json")
            task = store.create("file", "https://example.com/a.zip", tmp)
            store.update(task["id"], status="completed", exit_code=0)
            listed = store.list()
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["status"], "completed")
            self.assertEqual(listed[0]["exit_code"], 0)


class PlatformTest(unittest.TestCase):
    @patch("core.platform.platform.system", return_value="Linux")
    @patch("core.platform.platform.machine", return_value="x86_64")
    def test_linux_detection(self, _machine, _system) -> None:
        info = PlatformInfo.detect()
        self.assertIn(info.kind, ("linux", "termux"))


class UpdateTest(unittest.TestCase):
    def test_version_comparison(self) -> None:
        self.assertGreater(version_tuple("31.0"), version_tuple("30.0"))
        self.assertEqual(version_tuple("v31.0"), (31, 0))

    def test_sha256_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "asset.bin"
            path.write_bytes(b"ALIF")
            import hashlib

            digest = hashlib.sha256(b"ALIF").hexdigest()
            self.assertTrue(verify_sha256(path, digest))
            self.assertFalse(verify_sha256(path, "0" * 64))


if __name__ == "__main__":
    unittest.main()
