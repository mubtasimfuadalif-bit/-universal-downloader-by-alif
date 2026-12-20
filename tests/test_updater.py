from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "platform"))

import updater


class UpdaterTest(unittest.TestCase):
    def test_release_asset_requires_official_tag_url_and_digest(self) -> None:
        release = {
            "tag_name": "2026.12.12",
            "assets": [{
                "name": "yt-dlp_linux",
                "digest": "sha256:" + "a" * 64,
                "browser_download_url": "https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp_linux",
            }],
        }
        url, digest = updater.official_asset(release, updater.YTDLP_REPO, "yt-dlp_linux")
        self.assertIn("/2026.12.12/", url)
        self.assertEqual(digest, "a" * 64)
        release["assets"][0]["browser_download_url"] = "https://example.com/yt-dlp_linux"
        with self.assertRaisesRegex(ValueError, "official"):
            updater.official_asset(release, updater.YTDLP_REPO, "yt-dlp_linux")

    def test_asset_download_rejects_digest_mismatch(self) -> None:
        with patch.object(updater.urllib.request, "urlopen", return_value=io.BytesIO(b"tampered")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                updater.fetch_verified(
                    "https://github.com/yt-dlp/yt-dlp/releases/download/v1/yt-dlp",
                    "0" * 64,
                )

    def test_asset_download_retries_transient_network_errors(self) -> None:
        payload = b"complete release asset"
        with tempfile.TemporaryDirectory() as tmp:
            with (
                patch.object(
                    updater.urllib.request,
                    "urlopen",
                    side_effect=[
                        updater.urllib.error.URLError("connection reset"),
                        io.BytesIO(payload),
                    ],
                ) as open_url,
                patch.object(updater.time, "sleep"),
            ):
                result = updater.fetch_verified(
                    "https://github.com/yt-dlp/yt-dlp/releases/download/v1/yt-dlp",
                    hashlib.sha256(payload).hexdigest(),
                    Path(tmp),
                )
            self.assertEqual(result, payload)
            self.assertEqual(open_url.call_count, 2)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_asset_download_stops_after_bounded_network_retries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with (
                patch.object(
                    updater.urllib.request,
                    "urlopen",
                    side_effect=updater.urllib.error.URLError("network unavailable"),
                ) as open_url,
                patch.object(updater.time, "sleep"),
            ):
                with self.assertRaises(updater.urllib.error.URLError):
                    updater.fetch_verified(
                        "https://github.com/yt-dlp/yt-dlp/releases/download/v1/yt-dlp",
                        "0" * 64,
                        Path(tmp),
                    )
            self.assertEqual(open_url.call_count, updater.DOWNLOAD_ATTEMPTS)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_interrupted_asset_download_cleans_temporary_file(self) -> None:
        class InterruptedResponse(io.BytesIO):
            def read(self, size: int = -1) -> bytes:
                raise KeyboardInterrupt

        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(
                updater.urllib.request,
                "urlopen",
                return_value=InterruptedResponse(),
            ):
                with self.assertRaises(KeyboardInterrupt):
                    updater.fetch_verified(
                        "https://github.com/yt-dlp/yt-dlp/releases/download/v1/yt-dlp",
                        "0" * 64,
                        Path(tmp),
                    )
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_interrupted_ytdlp_download_preserves_existing_binary(self) -> None:
        release = {
            "tag_name": "2026.12.12",
            "assets": [{
                "name": "yt-dlp_linux",
                "digest": "sha256:" + "a" * 64,
                "browser_download_url": (
                    "https://github.com/yt-dlp/yt-dlp/releases/download/"
                    "2026.12.12/yt-dlp_linux"
                ),
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "yt-dlp"
            target.write_bytes(b"working previous binary")
            with (
                patch.object(updater.platform, "machine", return_value="x86_64"),
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "installed_ytdlp_version", return_value=""),
                patch.object(updater, "fetch_verified", side_effect=KeyboardInterrupt),
            ):
                with self.assertRaises(KeyboardInterrupt):
                    updater.update_ytdlp_binary("linux", Path(tmp))
            self.assertEqual(target.read_bytes(), b"working previous binary")

    def test_interrupted_binary_validation_cleans_stage_and_preserves_binary(self) -> None:
        release = {
            "tag_name": "2026.12.12",
            "assets": [{
                "name": "yt-dlp_linux",
                "digest": "sha256:" + "a" * 64,
                "browser_download_url": (
                    "https://github.com/yt-dlp/yt-dlp/releases/download/"
                    "2026.12.12/yt-dlp_linux"
                ),
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "yt-dlp"
            target.write_bytes(b"working previous binary")
            with (
                patch.object(updater.platform, "machine", return_value="x86_64"),
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "installed_ytdlp_version", return_value=""),
                patch.object(updater, "fetch_verified", return_value=b"new binary"),
                patch.object(updater.subprocess, "run", side_effect=KeyboardInterrupt),
            ):
                with self.assertRaises(KeyboardInterrupt):
                    updater.update_ytdlp_binary("linux", Path(tmp))
            self.assertEqual(target.read_bytes(), b"working previous binary")
            self.assertEqual(list(Path(tmp).glob(".yt-dlp-verify-*")), [])

    def test_interrupted_app_replacement_rolls_back_all_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.py"
            second = Path(tmp) / "second.py"
            first.write_bytes(b"old first")
            second.write_bytes(b"old second")
            original_replace = updater.os.replace
            calls = 0

            def interrupt_second_replace(source: str | Path, destination: str | Path) -> None:
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise KeyboardInterrupt
                original_replace(source, destination)

            with patch.object(updater.os, "replace", side_effect=interrupt_second_replace):
                with self.assertRaises(KeyboardInterrupt):
                    updater.replace_files_transactionally({
                        first: b"new first",
                        second: b"new second",
                    })
            self.assertEqual(first.read_bytes(), b"old first")
            self.assertEqual(second.read_bytes(), b"old second")

    def test_updater_reports_interrupt_without_traceback(self) -> None:
        import contextlib

        output = io.StringIO()
        with (
            patch.object(sys, "argv", [
                "updater.py", "--platform", "linux", "--app-version", "31.7",
                "--yt-dlp-dir", "/tmp/alif-test-bin",
            ]),
            patch.object(updater, "update_application", return_value=False),
            patch.object(updater, "update_ytdlp_binary", side_effect=KeyboardInterrupt),
            contextlib.redirect_stderr(output),
        ):
            self.assertEqual(updater.main(), 130)
        self.assertIn("Update cancelled", output.getvalue())
        self.assertNotIn("Traceback", output.getvalue())

    def test_repository_branch_update_verifies_commit_tree_and_installs_new_app(self) -> None:
        version_file = b"31.7\n"
        app_files = {
            "version.txt": version_file,
            "platform/linux/alif.py": b"VERSION = '31.7'\n",
            "platform/linux/ui.py": b"class TerminalUI: pass\n",
            "platform/updater.py": b"# verified updater\n",
            "core/__init__.py": b"",
            "core/configuration.py": b"READY = True\n",
            "core/diagnostics.py": b"READY = True\n",
            "core/history.py": b"READY = True\n",
            "core/recovery.py": b"READY = True\n",
            "core/runtime.py": b"READY = True\n",
            "core/utilities.py": b"READY = True\n",
        }
        commit_sha = "a" * 40
        tree_sha = "b" * 40
        tree = [
            {
                "path": name,
                "type": "blob",
                "mode": "100644",
                "sha": updater.git_blob_sha(payload),
            }
            for name, payload in app_files.items()
        ]
        repository_responses = {
            f"https://api.github.com/repos/{updater.ALIF_REPO}/releases/latest": {
                "tag_name": "v31.5",
                "assets": [],
            },
            f"https://api.github.com/repos/{updater.ALIF_REPO}/commits/main": {
                "sha": commit_sha,
                "commit": {"tree": {"sha": tree_sha}},
            },
            f"https://api.github.com/repos/{updater.ALIF_REPO}/git/trees/{tree_sha}?recursive=1": {
                "truncated": False,
                "tree": tree,
            },
        }
        archive_buffer = io.BytesIO()
        root = f"-universal-downloader-by-alif-{commit_sha}/"
        with zipfile.ZipFile(archive_buffer, "w") as archive:
            for name, payload in app_files.items():
                archive.writestr(root + name, payload)

        with tempfile.TemporaryDirectory() as tmp:
            app_root = Path(tmp) / "app"

            def read_snapshot_url(url: str, _prefix: str, _max_size: int) -> bytes:
                if url.endswith("/version.txt"):
                    return version_file
                self.assertEqual(
                    url,
                    f"https://codeload.github.com/{updater.ALIF_REPO}/zip/{commit_sha}",
                )
                return archive_buffer.getvalue()

            with (
                patch.object(
                    updater,
                    "request_json",
                    side_effect=lambda url: repository_responses[url],
                ),
                patch.object(
                    updater.urllib.request,
                    "urlopen",
                ) as open_url,
                patch.object(
                    updater,
                    "request_bytes",
                    side_effect=read_snapshot_url,
                ),
            ):
                self.assertTrue(
                    updater.update_application("linux", "31.6", Path(), app_root, None)
                )
            open_url.assert_not_called()
            self.assertIn("31.7", (app_root / "alif.py").read_text(encoding="utf-8"))
            self.assertEqual(
                (app_root / "updater.py").read_text(encoding="utf-8"),
                "# verified updater\n",
            )

        tampered_buffer = io.BytesIO()
        with zipfile.ZipFile(tampered_buffer, "w") as archive:
            for name, payload in app_files.items():
                if name == "platform/linux/alif.py":
                    payload = b"VERSION = '9.9.9'\n"
                archive.writestr(root + name, payload)
        with (
            patch.object(
                updater,
                "request_json",
                return_value={"truncated": False, "tree": tree},
            ),
            patch.object(
                updater,
                "request_bytes",
                return_value=tampered_buffer.getvalue(),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "Git object verification"):
                updater.repository_application_members(commit_sha, tree_sha, "linux")

    def test_repository_branch_updates_windows_and_termux_launchers(self) -> None:
        version_file = b"31.7\n"
        app_files = {
            "version.txt": version_file,
            "ALIF.bat": b"@echo off\r\necho v31.7\r\n",
            "ALIF.sh": b"#!/bin/bash\necho v31.7\n",
            "platform/updater.py": b"# verified updater\n",
        }
        commit_sha = "c" * 40
        tree_sha = "d" * 40
        tree = [
            {
                "path": name,
                "type": "blob",
                "mode": "100644",
                "sha": updater.git_blob_sha(payload),
            }
            for name, payload in app_files.items()
        ]
        archive_buffer = io.BytesIO()
        root = f"-universal-downloader-by-alif-{commit_sha}/"
        with zipfile.ZipFile(archive_buffer, "w") as archive:
            for name, payload in app_files.items():
                archive.writestr(root + name, payload)

        with tempfile.TemporaryDirectory() as tmp:
            temp_root = Path(tmp)
            for platform_name in ("windows", "termux"):
                target = temp_root / f"installed-{platform_name}"
                target.write_bytes(b"old launcher")
                updater_target = temp_root / f"updater-{platform_name}.py"
                updater_target.write_bytes(b"old updater")
                secondary_target = temp_root / f"shortcut-{platform_name}.sh" if platform_name == "termux" else None
                if secondary_target is not None:
                    secondary_target.write_bytes(b"old shortcut")

                def read_snapshot_url(url: str, _prefix: str, _max_size: int) -> bytes:
                    return version_file if url.endswith("/version.txt") else archive_buffer.getvalue()

                responses = {
                    f"https://api.github.com/repos/{updater.ALIF_REPO}/releases/latest": {
                        "tag_name": "v31.5",
                    },
                    f"https://api.github.com/repos/{updater.ALIF_REPO}/commits/main": {
                        "sha": commit_sha,
                        "commit": {"tree": {"sha": tree_sha}},
                    },
                    f"https://api.github.com/repos/{updater.ALIF_REPO}/git/trees/{tree_sha}?recursive=1": {
                        "truncated": False,
                        "tree": tree,
                    },
                }
                with (
                    patch.object(
                        updater,
                        "request_json",
                        side_effect=lambda url: responses[url],
                    ),
                    patch.object(updater, "request_bytes", side_effect=read_snapshot_url),
                ):
                    self.assertTrue(
                        updater.update_application(
                            platform_name,
                            "31.6",
                            target,
                            None,
                            updater_target,
                            secondary_target,
                        )
                    )

                self.assertIn(b"31.7", target.read_bytes())
                self.assertEqual(updater_target.read_bytes(), b"# verified updater\n")
                if secondary_target is not None:
                    self.assertIn(b"31.7", secondary_target.read_bytes())

    def test_application_update_is_checked_before_downloader_failure(self) -> None:
        import contextlib

        errors = io.StringIO()
        with (
            patch.object(sys, "argv", [
                "updater.py", "--platform", "linux", "--app-version", "31.7",
                "--app-root", "/tmp/alif-app", "--yt-dlp-dir", "/tmp/alif-bin",
            ]),
            patch.object(updater, "update_application", return_value=True) as update_app,
            patch.object(updater, "update_ytdlp_binary", side_effect=RuntimeError("network unavailable")) as update_ytdlp,
            contextlib.redirect_stderr(errors),
        ):
            self.assertEqual(updater.main(), 10)

        update_app.assert_called_once()
        update_ytdlp.assert_called_once()
        self.assertIn("downloader update failed", errors.getvalue())
        self.assertIn("application update status is unaffected", errors.getvalue())

    def test_downloader_cancellation_still_restarts_after_app_update(self) -> None:
        import contextlib

        errors = io.StringIO()
        with (
            patch.object(sys, "argv", [
                "updater.py", "--platform", "linux", "--app-version", "31.7",
                "--app-root", "/tmp/alif-app", "--yt-dlp-dir", "/tmp/alif-bin",
            ]),
            patch.object(updater, "update_application", return_value=True),
            patch.object(updater, "update_ytdlp_binary", side_effect=KeyboardInterrupt),
            contextlib.redirect_stderr(errors),
        ):
            self.assertEqual(updater.main(), 10)
        self.assertIn("Update cancelled", errors.getvalue())

    def test_downloader_update_is_checked_after_application_failure(self) -> None:
        import contextlib

        errors = io.StringIO()
        with (
            patch.object(sys, "argv", [
                "updater.py", "--platform", "linux", "--app-version", "31.7",
                "--app-root", "/tmp/alif-app", "--yt-dlp-dir", "/tmp/alif-bin",
            ]),
            patch.object(updater, "update_application", side_effect=RuntimeError("release unavailable")) as update_app,
            patch.object(updater, "update_ytdlp_binary", return_value=False) as update_ytdlp,
            contextlib.redirect_stderr(errors),
        ):
            self.assertEqual(updater.main(), 1)

        update_app.assert_called_once()
        update_ytdlp.assert_called_once()
        self.assertIn("checking remaining components", errors.getvalue())

    def test_ytdlp_binary_update_verifies_digest_and_runtime_before_replace(self) -> None:
        payload = b"official yt-dlp test binary"
        release = {
            "tag_name": "2026.12.12",
            "assets": [{
                "name": "yt-dlp_linux",
                "digest": f"sha256:{hashlib.sha256(payload).hexdigest()}",
                "browser_download_url": "https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp_linux",
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            target_dir = Path(tmp)
            target = target_dir / "yt-dlp"
            with (
                patch.object(updater.platform, "machine", return_value="x86_64"),
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "fetch_verified", return_value=payload),
                patch.object(updater.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "2026.12.12\n", "")),
            ):
                self.assertTrue(updater.update_ytdlp_binary("linux", target_dir))
            self.assertEqual(target.read_bytes(), payload)
            self.assertTrue(target.stat().st_mode & 0o111)

    def test_failed_runtime_check_keeps_existing_ytdlp_binary(self) -> None:
        payload = b"bad executable"
        release = {
            "tag_name": "2026.12.12",
            "assets": [{
                "name": "yt-dlp_linux",
                "digest": f"sha256:{hashlib.sha256(payload).hexdigest()}",
                "browser_download_url": "https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp_linux",
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            target_dir = Path(tmp)
            target = target_dir / "yt-dlp"
            target.write_bytes(b"working old executable")
            with (
                patch.object(updater.platform, "machine", return_value="x86_64"),
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "fetch_verified", return_value=payload),
                patch.object(updater.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "bad executable")),
            ):
                with self.assertRaisesRegex(ValueError, "failed version check"):
                    updater.update_ytdlp_binary("linux", target_dir)
            self.assertEqual(target.read_bytes(), b"working old executable")
            self.assertFalse(list(target_dir.glob(".yt-dlp-verify-*")))

    def test_linux_app_update_preserves_config_and_replaces_app_files(self) -> None:
        payload_buffer = io.BytesIO()
        with zipfile.ZipFile(payload_buffer, "w") as archive:
            archive.writestr("platform/linux/alif.py", "VERSION = '31.4'\n")
            archive.writestr("platform/linux/ui.py", "class TerminalUI: pass\n")
            archive.writestr("platform/updater.py", "# updated updater\n")
            archive.writestr("core/__init__.py", "")
            archive.writestr("core/runtime.py", "READY = True\n")
        payload = payload_buffer.getvalue()
        release = {
            "tag_name": "v31.4",
            "assets": [{
                "name": "Universal-Downloader-by-Alif-v31.4.zip",
                "digest": f"sha256:{hashlib.sha256(payload).hexdigest()}",
                "browser_download_url": (
                    "https://github.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/"
                    "releases/download/v31.4/Universal-Downloader-by-Alif-v31.4.zip"
                ),
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "app"
            (root / "core").mkdir(parents=True)
            (root / "alif.py").write_text("VERSION = '31.3'\n", encoding="utf-8")
            (root / "ui.py").write_text("OLD = True\n", encoding="utf-8")
            (root / "core/runtime.py").write_text("OLD = True\n", encoding="utf-8")
            config = Path(tmp) / "config.json"
            config.write_text('{"keep": true}\n', encoding="utf-8")
            with (
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "fetch_verified", return_value=payload),
            ):
                self.assertTrue(
                    updater.update_application("linux", "31.3", Path(), root, None)
                )
            self.assertIn("31.4", (root / "alif.py").read_text(encoding="utf-8"))
            self.assertIn("READY", (root / "core/runtime.py").read_text(encoding="utf-8"))
            self.assertEqual(config.read_text(encoding="utf-8"), '{"keep": true}\n')

    def test_windows_and_termux_updates_replace_only_app_owned_files(self) -> None:
        archive_buffer = io.BytesIO()
        with zipfile.ZipFile(archive_buffer, "w") as archive:
            archive.writestr("ALIF.bat", "@echo off\r\necho 31.4\r\n")
            archive.writestr("ALIF.sh", "#!/bin/bash\necho 31.4\n")
            archive.writestr("platform/updater.py", "# new updater\n")
        payload = archive_buffer.getvalue()
        release = {
            "tag_name": "v31.4",
            "assets": [{
                "name": "Universal-Downloader-by-Alif-v31.4.zip",
                "digest": f"sha256:{hashlib.sha256(payload).hexdigest()}",
                "browser_download_url": (
                    "https://github.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/"
                    "releases/download/v31.4/Universal-Downloader-by-Alif-v31.4.zip"
                ),
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            windows_app = root / "ALIF_CYBER.bat"
            windows_updater = root / "updater.py"
            windows_app.write_text("old batch", encoding="utf-8")
            windows_updater.write_text("old updater", encoding="utf-8")
            termux_app = root / "alif.sh"
            termux_widget = root / ".shortcuts/alif.sh"
            termux_updater = root / "share/updater.py"
            termux_app.parent.mkdir(parents=True, exist_ok=True)
            termux_widget.parent.mkdir(parents=True)
            termux_updater.parent.mkdir(parents=True)
            termux_app.write_text("old shell", encoding="utf-8")
            termux_widget.write_text("old widget", encoding="utf-8")
            termux_updater.write_text("old updater", encoding="utf-8")
            termux_app.chmod(0o755)
            termux_widget.chmod(0o755)
            with (
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "fetch_verified", return_value=payload),
            ):
                self.assertTrue(updater.update_application(
                    "windows", "31.3", windows_app, None, windows_updater
                ))
                self.assertTrue(updater.update_application(
                    "termux", "31.3", termux_app, None, termux_updater, termux_widget
                ))
            self.assertIn("31.4", windows_app.read_text(encoding="utf-8"))
            self.assertIn("31.4", termux_app.read_text(encoding="utf-8"))
            self.assertIn("31.4", termux_widget.read_text(encoding="utf-8"))
            self.assertTrue(termux_app.stat().st_mode & 0o111)
            self.assertIn("new updater", termux_updater.read_text(encoding="utf-8"))

    def test_archive_rejects_parent_traversal(self) -> None:
        payload_buffer = io.BytesIO()
        with zipfile.ZipFile(payload_buffer, "w") as archive:
            archive.writestr("../outside", "bad")
        with self.assertRaisesRegex(ValueError, "unsafe path"):
            updater.archive_members(payload_buffer.getvalue())

    def test_archive_rejects_excessive_uncompressed_size(self) -> None:
        payload_buffer = io.BytesIO()
        with zipfile.ZipFile(payload_buffer, "w") as archive:
            archive.writestr("payload", "x" * 20)
        with patch.object(updater, "MAX_ARCHIVE_UNCOMPRESSED_SIZE", 10):
            with self.assertRaisesRegex(ValueError, "uncompressed size"):
                updater.archive_members(payload_buffer.getvalue())

    def test_ytdlp_asset_selection_covers_linux_and_windows_arches(self) -> None:
        self.assertEqual(updater.ytdlp_asset_name("linux", "x86_64"), ("yt-dlp_linux", False))
        self.assertEqual(updater.ytdlp_asset_name("linux", "aarch64"), ("yt-dlp_linux_aarch64", False))
        self.assertEqual(updater.ytdlp_asset_name("linux", "armv7l"), ("yt-dlp_linux_armv7l.zip", True))
        self.assertEqual(updater.ytdlp_asset_name("windows", "AMD64"), ("yt-dlp.exe", False))
        with self.assertRaisesRegex(ValueError, "not published"):
            updater.ytdlp_asset_name("linux", "mips")

    def test_current_ytdlp_is_not_downgraded_or_replaced(self) -> None:
        release = {
            "tag_name": "2026.12.12",
            "assets": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "yt-dlp"
            target.write_bytes(b"newer working binary")
            with (
                patch.object(updater.platform, "machine", return_value="x86_64"),
                patch.object(updater, "request_json", return_value=release),
                patch.object(updater, "installed_ytdlp_version", return_value="2027.1.1"),
                patch.object(updater, "fetch_verified") as fetch,
            ):
                self.assertFalse(updater.update_ytdlp_binary("linux", Path(tmp)))
            fetch.assert_not_called()
            self.assertEqual(target.read_bytes(), b"newer working binary")


if __name__ == "__main__":
    unittest.main()
