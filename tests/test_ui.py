from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "platform" / "linux"))

import alif
from ui import TerminalUI


class TerminalUITest(unittest.TestCase):
    def test_dashboard_panels_fit_terminal_width(self) -> None:
        ui = TerminalUI()
        ui.enabled = False
        ui.width = 80
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            ui.panel("DOWNLOAD CENTER", ("one", "two"), "SYSTEM", ("three",))
        lines = output.getvalue().splitlines()
        self.assertTrue(lines)
        self.assertTrue(all(len(line) == 80 for line in lines))

    def test_plain_terminal_disables_ansi(self) -> None:
        ui = TerminalUI()
        ui.enabled = False
        self.assertEqual(ui.red, "")
        self.assertEqual(ui.reset, "")

    def test_dependency_versions_are_compact_wrapped_and_required_runtime_is_clear(self) -> None:
        ui = TerminalUI("31.5")
        ui.enabled = False
        ui.width = 72
        values = {
            "yt-dlp": (True, "2024.04.09"),
            "aria2": (True, "aria2 version 1.37.0"),
            "ffmpeg": (True, "ffmpeg version 6.1.1 Copyright (c) 2000-2023 the FFmpeg developers"),
            "quickjs": (False, "missing"),
            "python": (True, "Python 3.12.3"),
        }
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            ui.status_line(values)
            ui.title()
        lines = output.getvalue().splitlines()
        self.assertTrue(all(len(line) <= 72 for line in lines if line.startswith("  ")))
        self.assertTrue(any("ffmpeg: 6.1.1" in line for line in lines))
        self.assertTrue(any("quickjs: MISSING" in line for line in lines))
        self.assertNotIn("Copyright", output.getvalue())
        self.assertIn("V31.5", output.getvalue())

    def test_dashboard_main_menu_renders_and_exits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = alif.Config(Path(tmp) / "config.json")
            with patch.object(alif, "xdg_config_home", return_value=Path(tmp) / "xdg"):
                engine = alif.Engine(config)
            output = io.StringIO()
            with (
                patch.object(engine, "dependencies", return_value={}),
                patch.object(alif, "ask", return_value="0"),
                contextlib.redirect_stdout(output),
            ):
                self.assertEqual(alif.main_menu(engine), 0)
            rendered = output.getvalue()
            self.assertIn("DOWNLOAD CENTER", rendered)
            self.assertIn("SYSTEM / OPTIONS", rendered)
            self.assertIn("[0] Exit", rendered)

    def test_prompt_propagates_eof_for_clean_cli_exit(self) -> None:
        with patch("builtins.input", side_effect=EOFError):
            with self.assertRaises(EOFError):
                alif.ask("prompt")

    def test_update_check_distinguishes_app_from_download_tools(self) -> None:
        with patch.object(alif, "run_verified_updates", return_value=0):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(alif.check_update(), 0)
        self.assertIn("Verified update check completed.", output.getvalue())

    def test_auto_update_cancellation_is_nonfatal(self) -> None:
        config = SimpleNamespace(data={"auto_update": True})
        output = io.StringIO()
        with (
            patch.object(alif, "run_verified_updates", return_value=130),
            contextlib.redirect_stdout(output),
        ):
            self.assertIsNone(alif.maybe_auto_update(config))
        self.assertIn("continuing to the dashboard", output.getvalue())

    def test_parent_process_handles_ctrl_c_during_update_subprocess(self) -> None:
        output = io.StringIO()
        with (
            patch.object(alif.subprocess, "run", side_effect=KeyboardInterrupt),
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(alif.run_verified_updates(), 130)
        self.assertIn("Update cancelled", output.getvalue())

    def test_repair_installs_quickjs_when_present_binary_fails_startup(self) -> None:
        engine = SimpleNamespace(
            dependencies=lambda refresh=False: {
                "yt-dlp": (True, "ready"),
                "aria2": (True, "ready"),
                "ffmpeg": (True, "ready"),
                "quickjs": (False, "failed startup check"),
            }
        )
        with (
            patch.object(alif, "check_dependencies"),
            patch.object(alif, "ask", side_effect=["w", "y"]),
            patch.object(alif.shutil, "which", side_effect=lambda command: "/usr/bin/apt-get" if command == "apt-get" else None),
            patch.object(alif.os, "geteuid", return_value=0),
            patch.object(alif.subprocess, "run", return_value=subprocess.CompletedProcess(["apt-get"], 0)) as run,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            alif.diagnose(engine)
        self.assertEqual(run.call_args_list[-1].args[0], ["apt-get", "install", "-y", "quickjs"])


if __name__ == "__main__":
    unittest.main()
