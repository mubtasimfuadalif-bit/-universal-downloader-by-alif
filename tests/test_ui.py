from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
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


if __name__ == "__main__":
    unittest.main()
