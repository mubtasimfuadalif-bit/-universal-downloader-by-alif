from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "install"))

import uninstall_linux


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


if __name__ == "__main__":
    unittest.main()
