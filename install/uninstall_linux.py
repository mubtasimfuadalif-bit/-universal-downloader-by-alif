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


def remove_profile_path(profile: Path) -> None:
    if not profile.is_file():
        return
    lines = profile.read_text(encoding="utf-8").splitlines()
    filtered: list[str] = []
    alif_marker = "# Added by ALIF CYBER Engine"
    path_entry = 'export PATH="$HOME/.local/bin:$PATH"'
    skip_path_entry = False
    for line in lines:
        if line == alif_marker:
            skip_path_entry = True
            continue
        if skip_path_entry and line == path_entry:
            skip_path_entry = False
            continue
        skip_path_entry = False
        filtered.append(line)
    profile.write_text("\n".join(filtered).rstrip("\n") + ("\n" if filtered else ""), encoding="utf-8")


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
    remove_profile_path(home / ".profile")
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
