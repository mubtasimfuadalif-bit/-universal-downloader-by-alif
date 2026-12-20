#!/usr/bin/env python3
"""Remove ALIF-owned Linux files without deleting user downloads or configuration."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def remove(path: Path) -> None:
    if path.is_file() or path.is_symlink():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def remove_shell_path_entries(home: Path) -> None:
    alif_marker = "# Added by ALIF CYBER Engine"
    end_marker = "# End ALIF CYBER Engine"
    path_entry = 'export PATH="$HOME/.local/bin:$PATH"'
    for startup_file in (
        home / ".profile",
        home / ".bashrc",
        home / ".zshrc",
        home / ".bash_profile",
        home / ".zprofile",
    ):
        if not startup_file.is_file():
            continue
        lines = startup_file.read_text(encoding="utf-8").splitlines()
        if alif_marker not in lines:
            continue
        filtered: list[str] = []
        index = 0
        while index < len(lines):
            if lines[index] != alif_marker:
                filtered.append(lines[index])
                index += 1
                continue
            if index + 1 < len(lines) and lines[index + 1] == path_entry:
                index += 2
                continue
            index += 1
            while index < len(lines) and lines[index] != end_marker:
                index += 1
            if index < len(lines):
                index += 1
        startup_file.write_text(
            "\n".join(filtered).rstrip("\n") + ("\n" if filtered else ""),
            encoding="utf-8",
        )


def main() -> int:
    home = Path.home()
    owned = [
        home / ".local" / "bin" / "alif",
        home / ".local" / "share" / "alif",
        home / ".local" / "share" / "applications" / "alif-cyber.desktop",
        home / ".local" / "share" / "icons" / "hicolor" / "scalable" / "apps" / "alif.svg",
        home / ".local" / "share" / "icons" / "hicolor" / "256x256" / "apps" / "alif.png",
        home / "Desktop" / "alif-cyber.desktop",
    ]
    answer = input("Remove ALIF application files and launcher? [y/N]: ").strip().lower()
    if answer not in ("y", "yes"):
        print("[ALIF] Uninstall cancelled.")
        return 0

    keep_config = input("Keep configuration and download history? [Y/n]: ").strip().lower()
    keep_config = keep_config not in ("n", "no")
    for path in owned:
        remove(path)
    remove_shell_path_entries(home)
    if not keep_config:
        remove(home / ".config" / "alif")

    print("[ALIF] Application files and launchers removed.")
    if keep_config:
        print("Configuration was kept.")
    print("Download directories were not removed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, PermissionError) as exc:
        print(f"[ALIF] Uninstall failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
