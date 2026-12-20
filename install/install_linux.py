#!/usr/bin/env python3
"""Idempotent user-level installer for ALIF CYBER ENGINE on Linux."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


APP_NAME = "ALIF CYBER Engine"
COMMAND = "alif"
VERSION = "31.7"


def run(command: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(command, check=check)


def detect_platform() -> str:
    release = Path("/etc/os-release")
    data = release.read_text(encoding="utf-8") if release.is_file() else ""
    if "TERMUX_VERSION" in os.environ or "/com.termux/" in str(Path.home()):
        return "termux"
    if "microsoft" in platform.uname().release.lower():
        return "wsl"
    if "linux mint" in data.lower():
        return "linux-mint"
    if "ubuntu" in data.lower():
        return "ubuntu"
    if "debian" in data.lower():
        return "debian"
    if sys.platform.startswith("linux"):
        return "linux"
    return sys.platform


def command_exists(command: str) -> bool:
    return shutil.which(command) is not None


def quickjs_works() -> bool:
    executable = shutil.which("qjs")
    if not executable:
        return False
    try:
        return subprocess.run(
            [executable, "-e", "1+1"],
            capture_output=True,
            timeout=5,
            check=False,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def install_dependencies() -> bool:
    print("\nChecking dependencies...")
    required = {
        "yt-dlp": "yt-dlp",
        "aria2c": "aria2c",
        "ffmpeg": "ffmpeg",
        "QuickJS": "qjs",
    }
    status = {
        "yt-dlp": command_exists("yt-dlp"),
        "aria2c": command_exists("aria2c"),
        "ffmpeg": command_exists("ffmpeg"),
        "QuickJS (required)": quickjs_works(),
    }
    missing = [
        name
        for name, command in required.items()
        if not (status["QuickJS (required)"] if name == "QuickJS" else command_exists(command))
    ]
    for name, present in status.items():
        print(f"  [{('OK' if present else 'MISSING')}] {name}")

    if not missing:
        print("[ALIF] Required dependencies are already installed.")
        return True

    print("\nMissing required dependencies:")
    for name in missing:
        print(f"  - {name}")
    if not command_exists("apt-get"):
        print("[ALIF] ERROR: apt-get is unavailable. Install the packages manually.")
        return False
    privilege = [] if os.geteuid() == 0 else ["sudo"]
    if privilege and not command_exists("sudo"):
        print("[ALIF] ERROR: sudo is required to install missing packages.")
        return False
    package_map = {
        "yt-dlp": "yt-dlp",
        "aria2c": "aria2",
        "ffmpeg": "ffmpeg",
        "QuickJS": "quickjs",
    }
    packages = [package_map[name] for name in missing]
    if run([*privilege, "apt-get", "update"], check=False).returncode != 0:
        print("[ALIF] ERROR: package index update failed.")
        return False
    if run([*privilege, "apt-get", "install", "-y", *packages], check=False).returncode != 0:
        print("[ALIF] ERROR: package installation failed.")
        return False
    if not all(command_exists(command) for command in ("yt-dlp", "aria2c", "ffmpeg")) or not quickjs_works():
        print("[ALIF] ERROR: required download tools remain unavailable after apt install.")
        return False
    return True


def source_root() -> Path:
    return Path(__file__).resolve().parents[1]


def copy_application() -> tuple[Path, Path]:
    root = source_root()
    source = root / "platform" / "linux" / "alif.py"
    if not source.is_file():
        raise RuntimeError(f"Missing application source: {source}")

    data_dir = Path.home() / ".local" / "share" / "alif"
    bin_dir = Path.home() / ".local" / "bin"
    data_dir.mkdir(parents=True, exist_ok=True)
    bin_dir.mkdir(parents=True, exist_ok=True)

    app = data_dir / "alif.py"
    shutil.copy2(source, app)
    app.chmod(0o755)
    shutil.copy2(root / "platform" / "linux" / "ui.py", data_dir / "ui.py")
    updater = root / "platform" / "updater.py"
    if not updater.is_file():
        raise RuntimeError(f"Missing updater source: {updater}")
    shutil.copy2(updater, data_dir / "updater.py")

    source_core = root / "core"
    target_core = data_dir / "core"
    if target_core.exists():
        shutil.rmtree(target_core)
    shutil.copytree(source_core, target_core)

    wrapper = bin_dir / COMMAND
    wrapper.write_text(
        "#!/usr/bin/env bash\n"
        'exec python3 "$HOME/.local/share/alif/alif.py" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)

    icon_dir = root / "assets" / "icons"
    icon_dir.mkdir(parents=True, exist_ok=True)
    target_icon = icon_dir / "alif.svg"
    if not target_icon.is_file():
        raise RuntimeError(f"Missing application icon: {target_icon}")

    installed_icon_dir = Path.home() / ".local" / "share" / "icons" / "hicolor" / "scalable" / "apps"
    installed_icon_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target_icon, installed_icon_dir / "alif.svg")
    target_icon = installed_icon_dir / "alif.svg"

    return app, target_icon


def create_launcher(app: Path, icon: Path) -> Path:
    applications = Path.home() / ".local" / "share" / "applications"
    applications.mkdir(parents=True, exist_ok=True)
    launcher = applications / "alif-cyber.desktop"
    desktop = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={APP_NAME}\n"
        "Comment=Download media, direct files, playlists, and torrents\n"
        f'Exec=python3 "{app}" %U\n'
        "Terminal=true\n"
        "Categories=Network;AudioVideo;\n"
        "Keywords=downloader;yt-dlp;aria2;torrent;media;\n"
        "StartupNotify=true\n"
        f"Icon={icon if icon.is_file() else 'applications-internet'}\n"
    )
    launcher.write_text(desktop, encoding="utf-8")
    launcher.chmod(0o755)

    desktop_dir = Path.home() / "Desktop"
    if desktop_dir.is_dir():
        desktop_launcher = desktop_dir / launcher.name
        shutil.copy2(launcher, desktop_launcher)
        desktop_launcher.chmod(0o755)

    return launcher


def update_shell_environment() -> None:
    home = Path.home()
    marker = "# Added by ALIF CYBER Engine"
    end_marker = "# End ALIF CYBER Engine"
    path_entry = 'export PATH="$HOME/.local/bin:$PATH"'
    managed_block = (
        f"{marker}\n"
        'case ":$PATH:" in\n'
        '    *":$HOME/.local/bin:"*) ;;\n'
        f'    *) {path_entry} ;;\n'
        "esac\n"
        f"{end_marker}\n"
    )
    startup_files = [home / ".profile", home / ".bashrc", home / ".zshrc"]
    startup_files.extend(
        startup_file
        for startup_file in (home / ".bash_profile", home / ".zprofile")
        if startup_file.is_file()
    )
    for startup_file in startup_files:
        contents = startup_file.read_text(encoding="utf-8") if startup_file.is_file() else ""
        if marker in contents or path_entry in contents.splitlines():
            continue
        with startup_file.open("a", encoding="utf-8") as handle:
            if contents and not contents.endswith("\n"):
                handle.write("\n")
            handle.write("\n" + managed_block)


def main() -> int:
    print(f"ALIF CYBER ENGINE v{VERSION}")
    platform_name = detect_platform()
    print(f"Detected platform: {platform_name}")
    if platform_name not in ("linux-mint", "ubuntu", "debian", "linux"):
        print("[ALIF] This installer is intended for Linux desktops.")
        if platform_name == "termux":
            print("Use the existing Termux installer or ALIF.sh.")
        return 2

    if not install_dependencies():
        return 1
    app, icon = copy_application()
    launcher = create_launcher(app, icon)
    update_shell_environment()
    update_result = run([
        sys.executable,
        str(Path.home() / ".local" / "share" / "alif" / "updater.py"),
        "--platform",
        "linux",
        "--app-version",
        VERSION,
        "--skip-app",
        "--yt-dlp-dir",
        str(Path.home() / ".local" / "bin"),
    ], check=False)
    if update_result.returncode != 0:
        raise RuntimeError("Could not install a verified current yt-dlp release")

    print("\n[ALIF] Installation complete.")
    print(f"  Application : {app}")
    print(f"  Terminal command : alif (in a new terminal)")
    print(f"  Launcher    : {launcher}")
    print("\nIn this terminal, run:")
    print('  export PATH="$HOME/.local/bin:$PATH" && alif')
    print("Or launch directly with:")
    print("  ~/.local/bin/alif")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError) as exc:
        print(f"[ALIF] Installation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
