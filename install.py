#!/usr/bin/env python3
"""
Universal Downloader by Alif - cross-platform installer.

Usage:
  Windows:  python inst.py
  Termux:   python inst.py
  Linux:    python3 inst.py
"""

from __future__ import annotations

import os
import platform
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path


VERSION = "31.7"
REPO = "mubtasimfuadalif-bit/-universal-downloader-by-alif"
RAW = f"https://raw.githubusercontent.com/{REPO}/refs/tags/v31.7"
BAT_URL = f"{RAW}/ALIF.bat"
SH_URL = f"{RAW}/ALIF.sh"
LINUX_URL = f"{RAW}/platform/linux/alif.py"
LINUX_UI_URL = f"{RAW}/platform/linux/ui.py"
ICON_URL = f"{RAW}/ALIF.ico"
LINUX_ICON_URL = f"{RAW}/assets/icons/alif.svg"
UPDATER_URL = f"{RAW}/platform/updater.py"


def run(command: list[str], check: bool = False) -> bool:
    print("[*] Executing:", " ".join(command))
    try:
        result = subprocess.run(command, check=False)
        if check and result.returncode != 0:
            return False
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"[!] Command failed: {exc}")
        return False


def download(url: str, destination: Path) -> bool:
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"[*] Downloading {destination.name}...")
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            destination.write_bytes(response.read())
        print(f"[+] {destination.name} downloaded.")
        return True
    except (OSError, urllib.error.URLError) as exc:
        print(f"[!] Download failed: {exc}")
        return False


def command_available(command: str) -> bool:
    return shutil.which(command) is not None


def quickjs_executable_works(executable: str | Path) -> bool:
    try:
        return subprocess.run(
            [str(executable), "-e", "1+1"],
            capture_output=True,
            timeout=5,
            check=False,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def install_windows_quickjs() -> bool:
    if command_available("qjs"):
        executable = shutil.which("qjs")
        if executable and quickjs_executable_works(executable):
            return True

    architecture = platform.machine().lower()
    asset_name = "qjs-windows-x86.exe" if architecture in ("x86", "i386", "i686") else "qjs-windows-x86_64.exe"
    api_url = "https://api.github.com/repos/quickjs-ng/quickjs/releases/latest"
    request = urllib.request.Request(
        api_url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": f"ALIF-Installer/{VERSION}"},
    )
    destination_dir = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "ALIF_Engine" / "bin"
    executable_path = destination_dir / "qjs.exe"
    temporary_path = destination_dir / "qjs.download.exe"
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            release = json.loads(response.read().decode("utf-8"))
        asset = next((item for item in release.get("assets", []) if item.get("name") == asset_name), None)
        if asset is None:
            print(f"[!] Official QuickJS-NG release has no Windows asset for {architecture}.")
            return False
        expected = str(asset.get("digest", ""))
        asset_url = str(asset.get("browser_download_url", ""))
        if not expected.startswith("sha256:") or not asset_url.startswith(
            "https://github.com/quickjs-ng/quickjs/releases/download/"
        ):
            print("[!] QuickJS-NG release metadata is missing a trusted SHA-256 asset digest.")
            return False

        destination_dir.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(asset_url, timeout=30) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != expected.removeprefix("sha256:").lower():
            print("[!] QuickJS-NG download failed SHA-256 verification.")
            return False
        temporary_path.write_bytes(payload)
        if not quickjs_executable_works(temporary_path):
            temporary_path.unlink(missing_ok=True)
            print("[!] Verified QuickJS-NG binary failed its startup check.")
            return False
        temporary_path.replace(executable_path)
        os.environ["PATH"] = str(destination_dir) + os.pathsep + os.environ.get("PATH", "")
        print(f"[+] QuickJS-NG installed and verified at {executable_path}")
        return True
    except (OSError, urllib.error.URLError, json.JSONDecodeError, StopIteration) as exc:
        temporary_path.unlink(missing_ok=True)
        print(f"[!] QuickJS-NG installation failed: {exc}")
        return False


def quickjs_available() -> bool:
    executable = shutil.which("qjs")
    return bool(executable and quickjs_executable_works(executable))


def detect_platform() -> str:
    if "TERMUX_VERSION" in os.environ or "/com.termux/" in str(Path.home()):
        return "termux"
    if platform.system() == "Windows":
        return "windows"
    if platform.system() == "Linux":
        os_release = Path("/etc/os-release")
        release = os_release.read_text(encoding="utf-8").lower() if os_release.is_file() else ""
        if "linux mint" in release:
            return "linux-mint"
        if "debian" in release or "ubuntu" in release:
            return "debian-linux"
        return "linux"
    return platform.system().lower()


def install_windows() -> int:
    print("\n[+] Windows detected. Starting setup...")

    packages = (
        ("aria2c", "aria2.aria2"),
        ("ffmpeg", "Gyan.FFmpeg"),
    )
    missing = [(command, package) for command, package in packages if not command_available(command)]
    if missing and not command_available("winget"):
        print("[!] winget is required to install missing download tools.")
        return 127
    for _, package in missing:
        if not run([
            "winget",
            "install",
            "-e",
            "--id",
            package,
            "--silent",
            "--accept-source-agreements",
            "--accept-package-agreements",
        ]):
            print(f"[!] Failed to install {package}; setup was not completed.")
            return 1

    if not install_windows_quickjs():
        print("[!] QuickJS is a required runtime; Windows setup cannot continue without it.")
        return 1

    app_dir = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "ALIF_Engine"
    updater = app_dir / "updater.py"
    if not download(UPDATER_URL, updater):
        return 1
    ytdlp_dir = app_dir / "bin"
    if not run([
        sys.executable,
        str(updater),
        "--platform",
        "windows",
        "--app-version",
        VERSION,
        "--skip-app",
        "--yt-dlp-dir",
        str(ytdlp_dir),
    ]):
        print("[!] Could not install a verified current yt-dlp release.")
        return 1

    bat = Path(os.environ.get("USERPROFILE", Path.home())) / "ALIF_CYBER.bat"
    if not download(BAT_URL, bat):
        return 1

    ico = Path.cwd() / "ALIF.ico"
    has_icon = download(ICON_URL, ico)

    desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    if not desktop.is_dir():
        desktop = Path.home() / "Desktop"
    shortcut = desktop / "ALIF CYBER.lnk"

    ps_script = desktop.parent / "create_alif_shortcut.ps1"
    ps = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        f'$Shortcut = $WshShell.CreateShortcut("{shortcut}")',
        f'$Shortcut.TargetPath = "{bat}"',
        f'$Shortcut.WorkingDirectory = "{bat.parent}"',
    ]
    if has_icon:
        ps.append(f'$Shortcut.IconLocation = "{ico}"')
    ps.append("$Shortcut.Save()")

    ps_script.write_text("\n".join(ps) + "\n", encoding="utf-8")
    if not run([
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(ps_script),
    ]):
        ps_script.unlink(missing_ok=True)
        print("[!] Desktop shortcut creation failed.")
        return 1
    ps_script.unlink(missing_ok=True)

    print("\n[+] INSTALLATION COMPLETE")
    print("[+] Check your Desktop for 'ALIF CYBER'.")
    print("[+] Verified application and yt-dlp updates are checked automatically on launch.")
    return 0


def install_termux() -> int:
    print("\n[+] Termux detected. Starting setup...")

    if not command_available("pkg"):
        print("[!] Termux package manager 'pkg' is unavailable.")
        return 127
    if not run(["pkg", "update", "-y"]):
        print("[!] Termux package index update failed.")
        return 1
    if not run(["pkg", "install", "-y", "yt-dlp", "aria2", "ffmpeg", "python", "quickjs-ng"]):
        print("[!] Required Termux packages could not be installed.")
        return 1
    if not command_available("qjs") or not run(["qjs", "-e", "1+1"]):
        print("[!] Required QuickJS runtime (qjs) is missing or failed its startup check.")
        return 1
    if not run(["pkg", "install", "-y", "termux-api"]):
        print("[!] Optional package termux-api was not installed.")

    home = Path.home()
    script = home / "alif.sh"
    if not download(SH_URL, script):
        return 1
    prefix = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr"))
    updater_dir = prefix / "share" / "alif"
    if not download(UPDATER_URL, updater_dir / "updater.py"):
        return 1

    script.write_text(script.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n"), encoding="utf-8")
    script.chmod(0o755)

    bin_dir = prefix / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    wrapper = bin_dir / "alif"
    wrapper.write_text(
        "#!/data/data/com.termux/files/usr/bin/bash\n"
        'exec bash "$HOME/alif.sh" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)

    shortcut_dir = home / ".shortcuts"
    shortcut_dir.mkdir(parents=True, exist_ok=True)
    shortcut = shortcut_dir / "alif.sh"
    shutil.copy2(script, shortcut)
    shortcut.chmod(0o755)

    print("\n[+] INSTALLATION COMPLETE")
    print("[+] Open Termux and type: alif")
    return 0


def install_linux(platform_name: str) -> int:
    print(f"\n[+] {platform_name} detected. Starting simple Linux setup...")

    if platform_name not in ("linux-mint", "debian-linux", "linux"):
        print(f"[!] Unsupported Linux platform: {platform_name}")
        return 2

    if not command_available("python3"):
        print("[!] Python 3 is required.")
        return 127

    missing = [
        package
        for package, command in (
            ("aria2", "aria2c"),
            ("ffmpeg", "ffmpeg"),
            ("quickjs", "qjs"),
        )
        if not (quickjs_available() if command == "qjs" else command_available(command))
    ]

    if missing:
        print("\n[*] Missing packages:", ", ".join(missing))
        if not command_available("apt-get"):
            print("[!] apt-get is unavailable; this one-line installer supports Debian-based Linux.")
            return 127
        privilege = [] if hasattr(os, "geteuid") and os.geteuid() == 0 else ["sudo"]
        if privilege and not command_available("sudo"):
            print("[!] sudo is required to install missing packages.")
            return 127
        if not run([*privilege, "apt-get", "update"]):
            print("[!] apt package index update failed.")
            return 1
        if not run([*privilege, "apt-get", "install", "-y", *missing]):
            print("[!] apt package installation failed.")
            return 1
        if any(not command_available(command) for command in ("aria2c", "ffmpeg")) or not quickjs_available():
            print("[!] One or more required download tools are still unavailable after apt install.")
            return 1

    home = Path.home()
    data_dir = home / ".local" / "share" / "alif"
    bin_dir = home / ".local" / "bin"
    applications_dir = home / ".local" / "share" / "applications"
    icon_dir = home / ".local" / "share" / "icons" / "hicolor" / "scalable" / "apps"

    data_dir.mkdir(parents=True, exist_ok=True)
    bin_dir.mkdir(parents=True, exist_ok=True)
    applications_dir.mkdir(parents=True, exist_ok=True)
    icon_dir.mkdir(parents=True, exist_ok=True)

    app = data_dir / "alif.py"
    if not download(LINUX_URL, app):
        return 1
    app.chmod(0o755)
    if not download(UPDATER_URL, data_dir / "updater.py"):
        return 1

    for core_file in (
        "configuration.py",
        "platform.py",
        "runtime.py",
        "utilities.py",
        "history.py",
        "update.py",
        "diagnostics.py",
        "recovery.py",
        "__init__.py",
    ):
        destination = data_dir / "core"
        destination.mkdir(parents=True, exist_ok=True)
        url = f"{RAW}/core/{core_file}"
        if not download(url, destination / core_file):
            return 1
    if not download(LINUX_UI_URL, data_dir / "ui.py"):
        return 1

    ytdlp_dir = home / ".local" / "bin"
    if not run([
        sys.executable,
        str(data_dir / "updater.py"),
        "--platform",
        "linux",
        "--app-version",
        VERSION,
        "--skip-app",
        "--yt-dlp-dir",
        str(ytdlp_dir),
    ]):
        print("[!] Could not install a verified current yt-dlp release.")
        return 1

    icon = icon_dir / "alif.svg"
    download(LINUX_ICON_URL, icon)
    if not icon.is_file():
        icon = Path("/usr/share/pixmaps/python3.xpm")

    wrapper = bin_dir / "alif"
    wrapper.write_text(
        "#!/usr/bin/env bash\n"
        'exec python3 "$HOME/.local/share/alif/alif.py" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)

    desktop_file = applications_dir / "alif-cyber.desktop"
    desktop_file.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=ALIF CYBER Engine\n"
        "Comment=Universal media and file downloader\n"
        f"Exec=python3 \"{app}\" %U\n"
        "Terminal=true\n"
        "Categories=Network;AudioVideo;\n"
        "Keywords=downloader;yt-dlp;aria2;torrent;media;\n"
        "StartupNotify=true\n"
        f"Icon={icon}\n",
        encoding="utf-8",
    )
    desktop_file.chmod(0o755)

    desktop_dir = home / "Desktop"
    if desktop_dir.is_dir():
        desktop_shortcut = desktop_dir / "alif-cyber.desktop"
        shutil.copy2(desktop_file, desktop_shortcut)
        desktop_shortcut.chmod(0o755)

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

    print("\n[+] INSTALLATION COMPLETE")
    print("[+] Open Cinnamon's application menu and launch 'ALIF CYBER Engine'.")
    print("[+] Terminal command in a new terminal: alif")
    print("[+] In this terminal, run: export PATH=\"$HOME/.local/bin:$PATH\" && alif")
    print("[+] Or launch directly with: ~/.local/bin/alif")
    print("[+] Run this installer again to update safely.")
    return 0


def main() -> int:
    os.system("cls" if os.name == "nt" else "clear")
    print("==================================================")
    print("     ALIF CYBER ENGINE - UNIVERSAL INSTALLER")
    print(f"                  QUICKJS EDITION v{VERSION}")
    print("==================================================")

    platform_name = detect_platform()
    print(f"[*] Detected platform: {platform_name}")

    if platform_name == "windows":
        return install_windows()
    if platform_name == "termux":
        return install_termux()
    if platform_name in ("linux-mint", "debian-linux", "linux"):
        return install_linux(platform_name)

    print(f"[!] Unsupported platform: {platform_name}")
    print("Supported platforms: Windows, Linux Mint/Debian/Ubuntu, and Termux.")
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n[!] Installation cancelled.")
        raise SystemExit(130)
