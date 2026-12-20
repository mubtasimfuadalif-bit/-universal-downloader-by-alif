from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "install"))

import install_linux
import uninstall_linux


class LinuxInstallerTest(unittest.TestCase):
    def test_command_path_is_added_to_login_and_interactive_shells_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".profile").write_text("# login\n", encoding="utf-8")
            (home / ".bashrc").write_text("# interactive bash", encoding="utf-8")
            (home / ".bash_profile").write_text("# existing bash login config\n", encoding="utf-8")
            (home / ".zprofile").write_text("# existing zsh login config\n", encoding="utf-8")
            with patch.object(Path, "home", return_value=home):
                install_linux.update_shell_environment()
                install_linux.update_shell_environment()

            marker = "# Added by ALIF CYBER Engine"
            for name in (".profile", ".bashrc", ".zshrc", ".bash_profile", ".zprofile"):
                contents = (home / name).read_text(encoding="utf-8")
                self.assertEqual(contents.count(marker), 1)
                self.assertIn('export PATH="$HOME/.local/bin:$PATH"', contents)
                self.assertIn("# End ALIF CYBER Engine", contents)

            bashrc = home / ".bashrc"
            self.assertTrue(
                subprocess.run(["bash", "-n", str(bashrc)], check=False).returncode == 0
            )

    def test_interactive_bash_resolves_alif_after_install_path_setup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            bindir = home / ".local/bin"
            bindir.mkdir(parents=True)
            launcher = bindir / "alif"
            launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            launcher.chmod(0o755)
            with patch.object(Path, "home", return_value=home):
                install_linux.update_shell_environment()

            result = subprocess.run(
                [
                    "bash",
                    "--noprofile",
                    "--rcfile",
                    str(home / ".bashrc"),
                    "-ic",
                    "command -v alif",
                ],
                env={"HOME": str(home), "PATH": os.defpath},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Path(result.stdout.strip()), launcher)

    def test_installed_alif_command_runs_from_interactive_bash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "user"
            with patch.object(Path, "home", return_value=home):
                install_linux.copy_application()
                install_linux.update_shell_environment()

            result = subprocess.run(
                [
                    "bash",
                    "--noprofile",
                    "--rcfile",
                    str(home / ".bashrc"),
                    "-ic",
                    "alif --version",
                ],
                cwd=Path(tmp),
                env={"HOME": str(home), "PATH": os.defpath},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("31.7", result.stdout)

    def test_installed_terminal_command_runs_outside_project_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "user"
            workdir = Path(tmp) / "outside-project"
            workdir.mkdir()
            with patch.object(Path, "home", return_value=home):
                app, _icon = install_linux.copy_application()
            env = dict(os.environ, HOME=str(home))
            result = subprocess.run(
                [str(home / ".local/bin/alif"), "--version"],
                cwd=workdir,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("31.7", result.stdout)
            self.assertTrue(app.is_file())

    def test_detects_aria2c_by_its_executable_name(self) -> None:
        available = {"yt-dlp", "aria2c", "ffmpeg", "qjs"}
        with (
            patch.object(install_linux, "command_exists", side_effect=lambda command: command in available),
            patch.object(install_linux, "quickjs_works", return_value=True),
            patch.object(install_linux, "run") as run,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(install_linux.install_dependencies())
        run.assert_not_called()

    def test_quickjs_is_a_required_linux_dependency(self) -> None:
        available = {"yt-dlp", "aria2c", "ffmpeg"}
        commands: list[list[str]] = []

        def command_exists(command: str) -> bool:
            return command in available or command in {"apt-get", "sudo"}

        def run(command: list[str], check: bool = True) -> CompletedProcess:
            commands.append(command)
            available.add("qjs")
            return CompletedProcess(command, 0)

        with (
            patch.object(install_linux, "command_exists", side_effect=command_exists),
            patch.object(install_linux, "quickjs_works", side_effect=[False, True]),
            patch.object(install_linux, "run", side_effect=run),
            patch.object(install_linux.os, "geteuid", return_value=1000),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(install_linux.install_dependencies())

        self.assertIn("quickjs", commands[-1])

    def test_installs_quickjs_when_existing_binary_fails_its_self_test(self) -> None:
        available = {"yt-dlp", "aria2c", "ffmpeg", "qjs"}
        commands: list[list[str]] = []

        def run(command: list[str], check: bool = True) -> CompletedProcess:
            commands.append(command)
            return CompletedProcess(command, 0)

        with (
            patch.object(install_linux, "command_exists", side_effect=lambda command: command in available or command in {"apt-get", "sudo"}),
            patch.object(install_linux, "quickjs_works", side_effect=[False, True]),
            patch.object(install_linux, "run", side_effect=run),
            patch.object(install_linux.os, "geteuid", return_value=1000),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(install_linux.install_dependencies())

        self.assertIn("quickjs", commands[-1])

    def test_installs_missing_core_tools_without_extra_confirmation(self) -> None:
        installed = {"yt-dlp": False, "aria2c": False, "ffmpeg": False, "qjs": False}
        commands: list[list[str]] = []

        def command_exists(command: str) -> bool:
            if command in ("apt-get", "sudo"):
                return True
            return installed.get(command, False)

        def run(command: list[str], check: bool = True) -> CompletedProcess:
            commands.append(command)
            if "install" in command:
                installed.update({"yt-dlp": True, "aria2c": True, "ffmpeg": True, "qjs": True})
            return CompletedProcess(command, 0)

        with (
            patch.object(install_linux, "command_exists", side_effect=command_exists),
            patch.object(install_linux, "quickjs_works", side_effect=[False, True]),
            patch.object(install_linux, "run", side_effect=run),
            patch.object(install_linux.os, "geteuid", return_value=1000),
            patch("builtins.input", side_effect=AssertionError("installer must not request extra confirmation")),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(install_linux.install_dependencies())

        self.assertIn(["sudo", "apt-get", "update"], commands)
        self.assertIn(["sudo", "apt-get", "install", "-y", "yt-dlp", "aria2", "ffmpeg", "quickjs"], commands)


class LinuxUninstallerTest(unittest.TestCase):
    def test_removes_owned_files_but_keeps_user_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            owned_files = (
                home / ".local/bin/alif",
                home / ".local/share/alif/alif.py",
                home / ".local/share/applications/alif-cyber.desktop",
                home / ".local/share/icons/hicolor/scalable/apps/alif.svg",
                home / ".local/share/icons/hicolor/256x256/apps/alif.png",
                home / "Desktop/alif-cyber.desktop",
            )
            for path in owned_files:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("owned", encoding="utf-8")

            config = home / ".config/alif/config.json"
            config.parent.mkdir(parents=True)
            config.write_text("{}", encoding="utf-8")
            downloads = home / "Downloads/keep.txt"
            downloads.parent.mkdir(parents=True)
            downloads.write_text("keep", encoding="utf-8")
            profile = home / ".profile"
            profile.write_text(
                '# User configuration\nexport PATH="$HOME/bin:$PATH"\n\n'
                '# Added by ALIF CYBER Engine\n'
                'export PATH="$HOME/.local/bin:$PATH"\n',
                encoding="utf-8",
            )
            bashrc = home / ".bashrc"
            bashrc.write_text(
                '# bash user config\n'
                '# Added by ALIF CYBER Engine\n'
                'case ":$PATH:" in\n'
                '    *":$HOME/.local/bin:"*) ;;\n'
                '    *) export PATH="$HOME/.local/bin:$PATH" ;;\n'
                'esac\n'
                '# End ALIF CYBER Engine\n',
                encoding="utf-8",
            )
            zshrc = home / ".zshrc"
            zshrc.write_text(
                '# Added by ALIF CYBER Engine\n'
                'export PATH="$HOME/.local/bin:$PATH"\n',
                encoding="utf-8",
            )
            zprofile = home / ".zprofile"
            zprofile.write_text(
                '# Added by ALIF CYBER Engine\n'
                'case ":$PATH:" in\n'
                '    *":$HOME/.local/bin:"*) ;;\n'
                '    *) export PATH="$HOME/.local/bin:$PATH" ;;\n'
                'esac\n'
                '# End ALIF CYBER Engine\n',
                encoding="utf-8",
            )

            with (
                patch.object(Path, "home", return_value=home),
                patch("builtins.input", side_effect=["y", ""]),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(uninstall_linux.main(), 0)

            self.assertTrue(all(not path.exists() for path in owned_files))
            self.assertTrue(config.is_file())
            self.assertTrue(downloads.is_file())
            self.assertIn('export PATH="$HOME/bin:$PATH"', profile.read_text(encoding="utf-8"))
            self.assertNotIn("# Added by ALIF CYBER Engine", profile.read_text(encoding="utf-8"))
            self.assertNotIn("# Added by ALIF CYBER Engine", bashrc.read_text(encoding="utf-8"))
            self.assertNotIn("# Added by ALIF CYBER Engine", zshrc.read_text(encoding="utf-8"))
            self.assertNotIn("# Added by ALIF CYBER Engine", zprofile.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
