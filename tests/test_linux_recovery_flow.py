from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "platform" / "linux"))

import alif


class LinuxRecoveryFlowTest(unittest.TestCase):
    def run_engine(self, home: Path) -> alif.Engine:
        config = alif.Config(home / "config.json")
        config.data["main_dir"] = str(home / "downloads")
        config.data["auto_open"] = False
        with patch.object(alif, "xdg_config_home", return_value=home / "xdg"):
            return alif.Engine(config)

    def test_transient_failures_retry_with_bounded_delays(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            with (
                patch.object(alif.shutil, "which", side_effect=lambda name: "/usr/bin/yt-dlp" if name == "yt-dlp" else None),
                patch.object(alif.Engine, "run_media_pass", side_effect=[
                    (1, "Connection reset by peer"),
                    (1, "Connection reset by peer"),
                    (1, "Connection reset by peer"),
                ]) as backend,
                patch.object(alif.time, "sleep") as sleep,
                patch.object(alif.UI, "message"),
            ):
                result = engine.media("https://example.com/video", "best", "video")

            self.assertEqual(result, 1)
            self.assertEqual(backend.call_count, 3)
            self.assertEqual([call.args[0] for call in sleep.call_args_list], [2, 6])
            self.assertEqual(engine.tasks.list()[0]["status"], "failed")

    def test_access_denial_does_not_retry_or_prompt_for_cookies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            with (
                patch.object(alif.shutil, "which", side_effect=lambda name: "/usr/bin/yt-dlp" if name == "yt-dlp" else None),
                patch.object(alif.Engine, "run_media_pass", return_value=(1, "HTTP Error 403: Forbidden")) as backend,
                patch.object(alif, "ask") as ask,
                patch.object(alif.UI, "message"),
            ):
                result = engine.media("https://example.com/video", "best", "video")

            self.assertEqual(result, 1)
            backend.assert_called_once()
            ask.assert_not_called()

    def test_browser_cookie_retry_requires_positive_consent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            with (
                patch.object(alif.shutil, "which", side_effect=lambda name: "/usr/bin/yt-dlp" if name == "yt-dlp" else None),
                patch.object(alif.Engine, "run_media_pass", side_effect=[
                    (1, "Sign in to confirm your age"),
                    (1, "HTTP Error 403: Forbidden"),
                ]) as backend,
                patch.object(alif, "ask", return_value="yes") as ask,
                patch.object(alif.UI, "message"),
            ):
                result = engine.media("https://www.youtube.com/watch?v=example", "best", "video")

            self.assertEqual(result, 1)
            ask.assert_called_once()
            command = backend.call_args_list[1].args[0]
            self.assertIn("--cookies-from-browser", command)
            self.assertIn("firefox", command)
            self.assertIn("The browser will not be closed", ask.call_args.args[0])

    def test_direct_file_http_error_is_not_reported_as_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            engine.config.data["proxy"] = "http://127.0.0.1:8080"
            engine.config.data["rate"] = "5M"
            with (
                patch.object(alif.shutil, "which", side_effect=lambda name: "/usr/bin/curl" if name == "curl" else None),
                patch.object(alif.subprocess, "run", return_value=CompletedProcess(["curl"], 22)) as run,
                patch.object(alif.UI, "message"),
            ):
                result = engine.direct_file("https://example.com/missing.iso")
            self.assertEqual(result, 22)
            self.assertIn("--fail", run.call_args.args[0])
            self.assertIn("--proxy", run.call_args.args[0])
            self.assertIn("http://127.0.0.1:8080", run.call_args.args[0])
            self.assertIn("--limit-rate", run.call_args.args[0])
            self.assertIn("5M", run.call_args.args[0])
            self.assertEqual(engine.tasks.list()[0]["status"], "failed")

    def test_direct_file_retries_aria2_with_url_filename_then_falls_back_to_curl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            calls: list[list[str]] = []

            def run(command: list[str]) -> CompletedProcess:
                calls.append(command)
                return CompletedProcess(command, 0 if len(calls) == 3 else 1)

            with (
                patch.object(
                    alif.shutil,
                    "which",
                    side_effect=lambda name: f"/usr/bin/{name}" if name in ("aria2c", "curl") else None,
                ),
                patch.object(alif.subprocess, "run", side_effect=run),
                patch.object(alif.UI, "message"),
            ):
                result = engine.direct_file(
                    "https://example.com/files/test%20file.iso?token=abc",
                    filename="custom.iso",
                )

            self.assertEqual(result, 0)
            self.assertIn("-o", calls[0])
            self.assertIn("custom.iso", calls[0])
            self.assertIn("-o", calls[1])
            self.assertIn("test file.iso", calls[1])
            self.assertIn("--continue-at", calls[2])
            self.assertIn("--fail", calls[2])
            self.assertTrue(calls[2][calls[2].index("--output") + 1].endswith("/custom.iso"))
            self.assertEqual(engine.tasks.list()[0]["status"], "completed")

    def test_direct_file_aria2_filename_retry_can_succeed_without_curl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            calls: list[list[str]] = []

            def run(command: list[str]) -> CompletedProcess:
                calls.append(command)
                return CompletedProcess(command, 0 if len(calls) == 2 else 1)

            with (
                patch.object(alif.shutil, "which", side_effect=lambda name: "/usr/bin/aria2c" if name == "aria2c" else None),
                patch.object(alif.subprocess, "run", side_effect=run),
                patch.object(alif.UI, "message"),
            ):
                result = engine.direct_file("https://example.com/files/archive.tar.gz?download=1")

            self.assertEqual(result, 0)
            self.assertEqual(len(calls), 2)
            self.assertIn("archive.tar.gz", calls[1])
            self.assertIn("--content-disposition-default-utf8=true", calls[0])
            self.assertEqual(engine.tasks.list()[0]["status"], "completed")

    def test_linux_media_retry_counts_match_windows_configuration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = self.run_engine(Path(tmp))
            args = engine.extra_args()
            self.assertEqual(args[args.index("--retries") + 1], "10")
            self.assertEqual(args[args.index("--fragment-retries") + 1], "10")

    def test_custom_playlist_format_preserves_playlist_selection_and_clip(self) -> None:
        engine = SimpleNamespace(media=lambda *args: args)
        with (
            patch.object(alif.UI, "clear"),
            patch.object(alif.UI, "title"),
            patch.object(alif.UI, "panel"),
            patch.object(alif, "ask", side_effect=["invalid", "c", "best[height<=720]", "2-4"]),
            patch.object(alif.UI, "message"),
        ):
            result = alif.quality_menu(
                engine,
                "https://example.com/playlist",
                playlist=True,
                clip_args=("--download-sections", "*00:00:02-00:00:04"),
            )
        self.assertEqual(result[:5], (
            "https://example.com/playlist",
            "best[height<=720]",
            "video",
            True,
            "2-4",
        ))
        self.assertEqual(result[5], ("--download-sections", "*00:00:02-00:00:04"))


if __name__ == "__main__":
    unittest.main()
