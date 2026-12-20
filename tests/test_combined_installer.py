from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import install as combined_installer


class CombinedInstallerTest(unittest.TestCase):
    def test_windows_install_stops_when_winget_package_install_fails(self) -> None:
        with (
            patch.object(combined_installer, "command_available", side_effect=lambda name: name == "winget"),
            patch.object(combined_installer, "run", return_value=False),
            patch.object(combined_installer, "download") as download,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(combined_installer.install_windows(), 1)
        download.assert_not_called()

    def test_termux_install_stops_when_required_packages_fail(self) -> None:
        with (
            patch.object(combined_installer, "command_available", return_value=True),
            patch.object(combined_installer, "run", side_effect=[True, False]),
            patch.object(combined_installer, "download") as download,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(combined_installer.install_termux(), 1)
        download.assert_not_called()

    def test_linux_installer_installs_missing_packages_without_extra_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            installed = {"yt-dlp": False, "aria2c": False, "ffmpeg": False}

            def available(command: str) -> bool:
                if command in ("python3", "apt-get", "sudo"):
                    return True
                return installed.get(command, False)

            def run(command: list[str], check: bool = False) -> bool:
                if "install" in command:
                    installed.update({"yt-dlp": True, "aria2c": True, "ffmpeg": True})
                return True

            def download(url: str, destination: Path) -> bool:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text("test asset", encoding="utf-8")
                return True

            with (
                patch.object(Path, "home", return_value=home),
                patch.object(combined_installer, "command_available", side_effect=available),
                patch.object(combined_installer, "run", side_effect=run),
                patch.object(combined_installer, "download", side_effect=download),
                patch.object(combined_installer.os, "geteuid", return_value=1000),
                patch("builtins.input", side_effect=AssertionError("installer must not request a second confirmation")),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                result = combined_installer.install_linux("linux-mint")

            self.assertEqual(result, 0)
            self.assertTrue((home / ".local/share/applications/alif-cyber.desktop").is_file())
            self.assertTrue((home / ".local/bin/alif").is_file())


if __name__ == "__main__":
    unittest.main()
