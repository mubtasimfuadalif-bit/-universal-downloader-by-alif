from __future__ import annotations

import json
import subprocess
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
from core.recovery import FailureKind, classify_failure, recovery_steps
from core.runtime import RuntimeProbe
from core.update import verify_sha256, version_tuple
from core.utilities import redact_url, safe_filename, safe_output_path, validate_url


class UtilitiesTest(unittest.TestCase):
    def test_http_url(self) -> None:
        self.assertEqual(validate_url("https://example.com/video"), "https://example.com/video")

    def test_magnet_url(self) -> None:
        self.assertTrue(validate_url("magnet:?xt=urn:btih:abc").startswith("magnet:?"))

    def test_youtube_search_is_supported(self) -> None:
        self.assertEqual(validate_url("ytsearch1:lofi music"), "ytsearch1:lofi music")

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

    def test_redact_sensitive_url_parameters(self) -> None:
        value = redact_url("https://user:pass@example.com/file?token=secret&part=2#fragment")
        self.assertNotIn("user", value)
        self.assertNotIn("pass", value)
        self.assertNotIn("secret", value)
        self.assertIn("part=2", value)
        self.assertNotIn("fragment", value)

    def test_redact_url_handles_invalid_port_and_ipv6(self) -> None:
        self.assertEqual(redact_url("https://example.com:bad/path"), "<redacted-url>")
        value = redact_url("https://[2001:db8::1]:8080/a?token=secret")
        self.assertEqual(value, "https://[2001:db8::1]:8080/a?token=%5BREDACTED%5D")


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
            self.assertTrue(config.warnings)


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


class RuntimeTest(unittest.TestCase):
    def test_quickjs_is_reported_only_after_startup_check(self) -> None:
        with (
            patch("core.runtime.shutil.which", side_effect=lambda command: "/usr/bin/qjs" if command == "qjs" else None),
            patch("core.runtime.subprocess.run", return_value=subprocess.CompletedProcess(["qjs"], 0)) as run,
        ):
            status = RuntimeProbe().dependencies()["quickjs"]
        self.assertTrue(status.installed)
        self.assertEqual(status.version, "ready")
        self.assertEqual(run.call_args.args[0], ["/usr/bin/qjs", "-e", "1+1"])

    def test_broken_quickjs_is_reported_missing(self) -> None:
        with (
            patch("core.runtime.shutil.which", side_effect=lambda command: "/usr/bin/qjs" if command == "qjs" else None),
            patch("core.runtime.subprocess.run", return_value=subprocess.CompletedProcess(["qjs"], 1)),
        ):
            status = RuntimeProbe().dependencies()["quickjs"]
        self.assertFalse(status.installed)
        self.assertEqual(status.version, "failed startup check")

    def test_quickjs_timeout_is_reported_missing(self) -> None:
        with (
            patch("core.runtime.shutil.which", side_effect=lambda command: "/usr/bin/qjs" if command == "qjs" else None),
            patch("core.runtime.subprocess.run", side_effect=subprocess.TimeoutExpired(["qjs"], 5)),
        ):
            status = RuntimeProbe().dependencies()["quickjs"]
        self.assertFalse(status.installed)
        self.assertEqual(status.version, "failed startup check")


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


class RecoveryTest(unittest.TestCase):
    def test_transient_retries_are_capped(self) -> None:
        failure = classify_failure("HTTP Error 503: Service Unavailable", 1)
        self.assertEqual(failure.kind, FailureKind.TRANSIENT)
        self.assertEqual(recovery_steps(
            failure, is_youtube=False, quickjs_available=False, retry_count=0,
        )[0].delay, 2)
        self.assertEqual(recovery_steps(
            failure, is_youtube=False, quickjs_available=False, retry_count=1,
        )[0].delay, 6)
        self.assertEqual(recovery_steps(
            failure, is_youtube=False, quickjs_available=False, retry_count=2,
        ), ())

    def test_access_denial_and_captcha_stop(self) -> None:
        for output, expected in (
            ("HTTP Error 403: Forbidden", FailureKind.ACCESS_DENIED),
            ("Please complete the CAPTCHA", FailureKind.CAPTCHA_OR_BOT_CHECK),
        ):
            failure = classify_failure(output, 1)
            self.assertEqual(failure.kind, expected)
            self.assertEqual(recovery_steps(
                failure, is_youtube=True, quickjs_available=True, retry_count=0,
            ), ())

    def test_client_fallback_is_youtube_only_and_bounded(self) -> None:
        failure = classify_failure("Unsupported player client", 1)
        first = recovery_steps(
            failure, is_youtube=True, quickjs_available=False, retry_count=0,
        )
        second = recovery_steps(
            failure, is_youtube=True, quickjs_available=False, retry_count=1,
            client_attempt=1,
        )
        self.assertEqual(first[0].client, "tv,mweb")
        self.assertEqual(second[0].client, "android_vr")
        self.assertEqual(recovery_steps(
            failure, is_youtube=True, quickjs_available=False, retry_count=2,
            client_attempt=2,
        ), ())
        self.assertEqual(recovery_steps(
            failure, is_youtube=False, quickjs_available=False, retry_count=0,
        ), ())

    def test_common_http_server_errors_are_transient(self) -> None:
        for code in (502, 503, 504):
            with self.subTest(code=code):
                result = classify_failure(f"HTTP Error {code}: Server Error", 1)
                self.assertEqual(result.kind, FailureKind.TRANSIENT)

    def test_quickjs_only_for_reported_js_challenge(self) -> None:
        failure = classify_failure("JavaScript challenge solver failed", 1)
        self.assertEqual(failure.kind, FailureKind.JS_CHALLENGE)
        self.assertEqual(recovery_steps(
            failure, is_youtube=True, quickjs_available=True, retry_count=1,
        )[0].action, "quickjs")
        self.assertEqual(recovery_steps(
            failure, is_youtube=True, quickjs_available=True, retry_count=1,
            quickjs_attempted=True,
        ), ())
        self.assertEqual(recovery_steps(
            failure, is_youtube=True, quickjs_available=False, retry_count=0,
        ), ())

    def test_auth_failure_requires_consent_action(self) -> None:
        failure = classify_failure("Sign in to confirm your age", 1)
        self.assertEqual(failure.kind, FailureKind.AUTH_REQUIRED)
        self.assertEqual(recovery_steps(
            failure, is_youtube=True, quickjs_available=False, retry_count=0,
        )[0].action, "ask_cookies")


if __name__ == "__main__":
    unittest.main()
