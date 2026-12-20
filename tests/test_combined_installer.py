from __future__ import annotations

import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import install as combined_installer


class CombinedInstallerTest(unittest.TestCase):
    class Response:
        def __init__(self, value: bytes) -> None:
            self.value = value

        def __enter__(self) -> "CombinedInstallerTest.Response":
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def read(self) -> bytes:
            return self.value

    def test_windows_quickjs_powershell_command_avoids_batch_delayed_expansion(self) -> None:
        batch = (Path(__file__).resolve().parents[1] / "ALIF.bat").read_text(encoding="utf-8")
        command = next(line for line in batch.splitlines() if line.startswith("powershell ") and "QuickJS" in line)
        command = command.replace("!QJS_ASSET!", "").replace("!QJS_DIR!", "")
        self.assertNotIn("!", command)

    def test_windows_quickjs_install_checks_official_digest_and_persists(self) -> None:
        payload = b"quickjs-windows-binary"
        metadata = {
            "assets": [{
                "name": "qjs-windows-x86_64.exe",
                "digest": f"sha256:{hashlib.sha256(payload).hexdigest()}",
                "browser_download_url": "https://github.com/quickjs-ng/quickjs/releases/download/v0.18.0/qjs-windows-x86_64.exe",
            }]
        }
        with tempfile.TemporaryDirectory() as tmp:
            responses = [
                self.Response(json.dumps(metadata).encode()),
                self.Response(payload),
            ]
            with (
                patch.dict(combined_installer.os.environ, {"APPDATA": tmp, "PATH": ""}),
                patch.object(combined_installer, "command_available", return_value=False),
                patch.object(combined_installer.platform, "machine", return_value="AMD64"),
                patch.object(combined_installer.urllib.request, "urlopen", side_effect=responses),
                patch.object(combined_installer.subprocess, "run", return_value=subprocess.CompletedProcess(["qjs"], 0)),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertTrue(combined_installer.install_windows_quickjs())
                self.assertTrue(str(Path(tmp) / "ALIF_Engine/bin") in combined_installer.os.environ["PATH"])
            executable = Path(tmp) / "ALIF_Engine/bin/qjs.exe"
            self.assertEqual(executable.read_bytes(), payload)

    def test_windows_quickjs_rejects_bad_release_digest(self) -> None:
        metadata = {
            "assets": [{
                "name": "qjs-windows-x86_64.exe",
                "digest": "sha256:" + ("0" * 64),
                "browser_download_url": "https://github.com/quickjs-ng/quickjs/releases/download/v0.18.0/qjs-windows-x86_64.exe",
            }]
        }
        with tempfile.TemporaryDirectory() as tmp:
            responses = [
                self.Response(json.dumps(metadata).encode()),
                self.Response(b"tampered-binary"),
            ]
            with (
                patch.dict(combined_installer.os.environ, {"APPDATA": tmp}),
                patch.object(combined_installer, "command_available", return_value=False),
                patch.object(combined_installer.platform, "machine", return_value="AMD64"),
                patch.object(combined_installer.urllib.request, "urlopen", side_effect=responses),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertFalse(combined_installer.install_windows_quickjs())
            self.assertFalse((Path(tmp) / "ALIF_Engine/bin/qjs.exe").exists())

    def test_windows_install_stops_when_winget_package_install_fails(self) -> None:
        with (
            patch.object(combined_installer, "command_available", side_effect=lambda name: name == "winget"),
            patch.object(combined_installer, "run", return_value=False),
            patch.object(combined_installer, "download") as download,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(combined_installer.install_windows(), 1)
        download.assert_not_called()

    def test_windows_installer_saves_batch_file_in_user_profile(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            (profile / "Desktop").mkdir()
            destinations: list[Path] = []

            def download(_url: str, destination: Path) -> bool:
                destinations.append(destination)
                return destination.name in ("ALIF_CYBER.bat", "updater.py")

            with (
                patch.dict(combined_installer.os.environ, {"USERPROFILE": tmp}),
                patch.object(combined_installer, "command_available", return_value=True),
                patch.object(combined_installer, "install_windows_quickjs", return_value=True),
                patch.object(combined_installer, "download", side_effect=download),
                patch.object(combined_installer, "run", return_value=True),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(combined_installer.install_windows(), 0)

            self.assertIn(profile / "ALIF_CYBER.bat", destinations)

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
            installed = {"yt-dlp": False, "aria2c": False, "ffmpeg": False, "qjs": False}

            def available(command: str) -> bool:
                if command in ("python3", "apt-get", "sudo"):
                    return True
                return installed.get(command, False)

            def run(command: list[str], check: bool = False) -> bool:
                if "install" in command:
                    installed.update({"yt-dlp": True, "aria2c": True, "ffmpeg": True, "qjs": True})
                return True

            def download(url: str, destination: Path) -> bool:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text("test asset", encoding="utf-8")
                return True

            with (
                patch.object(Path, "home", return_value=home),
                patch.object(combined_installer, "command_available", side_effect=available),
                patch.object(combined_installer.shutil, "which", side_effect=lambda command: command if available(command) else None),
                patch.object(combined_installer, "run", side_effect=run),
                patch.object(combined_installer, "download", side_effect=download),
                patch.object(combined_installer.subprocess, "run", return_value=subprocess.CompletedProcess(["qjs"], 0)),
                patch.object(combined_installer.os, "geteuid", return_value=1000),
                patch("builtins.input", side_effect=AssertionError("installer must not request a second confirmation")),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                result = combined_installer.install_linux("linux-mint")

            self.assertEqual(result, 0)
            self.assertTrue((home / ".local/share/applications/alif-cyber.desktop").is_file())
            self.assertTrue((home / ".local/bin/alif").is_file())
            for startup_file in (".profile", ".bashrc", ".zshrc"):
                contents = (home / startup_file).read_text(encoding="utf-8")
                self.assertIn("# Added by ALIF CYBER Engine", contents)
                self.assertIn('export PATH="$HOME/.local/bin:$PATH"', contents)


if __name__ == "__main__":
    unittest.main()
