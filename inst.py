#!/usr/bin/env python3
"""
ALIF CYBER ENGINE — Universal Main-Branch Installer
No Git tags or GitHub Releases are used.

Supported: Windows 10/11, Termux, Linux Mint, Debian, Ubuntu.

Run:
    Windows : py install.py
    Termux  : python install.py
    Linux   : python3 install.py

This bootstrap downloads the current platform files from the configured
GitHub branch every time it runs. Push updates to that branch; no release
or tag is required.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Sequence

# ----------------------------- CONFIGURATION -----------------------------
REPO_OWNER = "mubtasimfuadalif-bit"
REPO_NAME = "-universal-downloader-by-alif"
BRANCH = "main"

RAW_BASE = (
    f"https://raw.githubusercontent.com/{REPO_OWNER}/"
    f"{REPO_NAME}/{urllib.parse.quote(BRANCH, safe='')}"
)
HTTP_TIMEOUT = 35
RETRIES = 3
USER_AGENT = "ALIF-CYBER-ENGINE-Installer/30-main"

WINDOWS_FILE = "ALIF.bat"
WINDOWS_ICON = "ALIF.ico"
TERMUX_FILE = "ALIF.sh"
LINUX_APP = "platform/linux/alif.py"
LINUX_ICON = "assets/icons/alif.svg"
MANIFEST_HASHES: dict[str, str] = {}

# ------------------------------------------------------------------------


def say(message: str = "") -> None:
    print(message, flush=True)


def url_for(repo_path: str) -> str:
    safe_path = "/".join(urllib.parse.quote(part, safe="") for part in repo_path.split("/"))
    return f"{RAW_BASE}/{safe_path}"


def available(command: str) -> bool:
    return shutil.which(command) is not None


def run(command: Sequence[str]) -> bool:
    say("[*] " + " ".join(map(str, command)))
    try:
        return subprocess.run(list(command), check=False).returncode == 0
    except (OSError, subprocess.SubprocessError) as exc:
        say(f"[!] Command failed: {exc}")
        return False


def fetch_bytes(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT) as response:
        if getattr(response, "status", 200) != 200:
            raise OSError(f"Unexpected HTTP status: {response.status}")
        return response.read()


def download(repo_path: str, destination: Path, *, executable: bool = False) -> bool:
    """Retry downloads and replace the destination only after a complete file arrives."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = url_for(repo_path)

    for attempt in range(1, RETRIES + 1):
        temp_path: Path | None = None
        try:
            say(f"[*] Downloading {repo_path} ({attempt}/{RETRIES})")
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=f".{destination.name}.",
                suffix=".part",
                dir=destination.parent,
                delete=False,
            ) as output:
                temp_path = Path(output.name)
                request = urllib.request.Request(
                    url,
                    headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"},
                )
                with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT) as response:
                    if getattr(response, "status", 200) != 200:
                        raise OSError(f"HTTP status {response.status}")
                    size = 0
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)
                        size += len(chunk)
                output.flush()
                os.fsync(output.fileno())

            if size == 0:
                raise OSError("The downloaded file is empty.")

            expected_hash = MANIFEST_HASHES.get(repo_path)
            if expected_hash:
                actual_hash = hashlib.sha256(temp_path.read_bytes()).hexdigest()
                if actual_hash != expected_hash:
                    raise OSError(f"SHA-256 verification failed for {repo_path}")

            prefix = temp_path.read_bytes()[:512].lstrip().lower()
            if prefix.startswith((b"<!doctype html", b"<html")):
                raise OSError("GitHub returned an HTML error page, not a source file.")

            os.replace(temp_path, destination)
            if executable and os.name != "nt":
                destination.chmod(destination.stat().st_mode | 0o111)
            say(f"[+] Saved {destination.name} ({size:,} bytes)")
            return True

        except (OSError, urllib.error.URLError, TimeoutError) as exc:
            say(f"[!] Download error: {exc}")
            if attempt < RETRIES:
                time.sleep(attempt * 2)
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    return False


def detect_platform() -> str:
    if os.name == "nt" or platform.system().lower() == "windows":
        return "windows"

    home = str(Path.home()).replace("\\", "/").lower()
    prefix = os.environ.get("PREFIX", "").replace("\\", "/").lower()
    if (
        "TERMUX_VERSION" in os.environ
        or "/com.termux/" in home
        or prefix.endswith("/com.termux/files/usr")
    ):
        return "termux"

    if platform.system().lower() == "linux":
        info: dict[str, str] = {}
        release = Path("/etc/os-release")
        if release.is_file():
            try:
                for line in release.read_text(encoding="utf-8").splitlines():
                    if "=" in line and not line.lstrip().startswith("#"):
                        key, value = line.split("=", 1)
                        info[key.strip()] = value.strip().strip('"').strip("'")
            except OSError:
                pass
        distro = info.get("ID", "").lower()
        like = set(info.get("ID_LIKE", "").lower().split())
        pretty = info.get("PRETTY_NAME", "").lower()
        if distro == "linuxmint" or "linux mint" in pretty:
            return "linux-mint"
        if distro in {"debian", "ubuntu", "pop"} or like.intersection({"debian", "ubuntu"}):
            return "debian-linux"
        return "linux"

    return platform.system().lower()


def install_windows() -> int:
    say("\n[+] Windows detected.")
    dependencies = (
        ("yt-dlp", "yt-dlp.yt-dlp"),
        ("aria2c", "aria2.aria2"),
        ("ffmpeg", "Gyan.FFmpeg"),
    )
    missing = [package for command, package in dependencies if not available(command)]

    if missing and not available("winget"):
        say("[!] winget is required to install missing dependencies.")
        say("[!] Install Microsoft's App Installer, then run this installer again.")
        return 127

    for package in missing:
        if not run([
            "winget", "install", "--exact", "--id", package,
            "--silent", "--accept-source-agreements",
            "--accept-package-agreements",
        ]):
            say(f"[!] Could not install dependency: {package}")
            return 1

    local_app_data = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    install_dir = local_app_data / "Programs" / "ALIF-CYBER-ENGINE"
    launcher = install_dir / "ALIF.bat"
    if not download(WINDOWS_FILE, launcher):
        return 1

    icon = install_dir / WINDOWS_ICON
    has_icon = download(WINDOWS_ICON, icon) if WINDOWS_ICON else False

    desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
    if not desktop.is_dir():
        desktop = Path.home() / "OneDrive" / "Desktop"
    if not desktop.is_dir():
        say("[!] Launcher installed, but Desktop folder was not found.")
        say(f"[*] Run manually: {launcher}")
        return 0

    shortcut = desktop / "ALIF CYBER.lnk"

    def ps_quote(value: Path) -> str:
        return "'" + str(value).replace("'", "''") + "'"

    lines = [
        "$ErrorActionPreference = 'Stop'",
        "$shell = New-Object -ComObject WScript.Shell",
        f"$shortcut = $shell.CreateShortcut({ps_quote(shortcut)})",
        f"$shortcut.TargetPath = {ps_quote(launcher)}",
        f"$shortcut.WorkingDirectory = {ps_quote(install_dir)}",
    ]
    if has_icon:
        lines.append(f"$shortcut.IconLocation = {ps_quote(icon)}")
    lines.append("$shortcut.Save()")
    encoded = base64.b64encode("\n".join(lines).encode("utf-16le")).decode("ascii")

    if not run([
        "powershell.exe", "-NoProfile", "-NonInteractive",
        "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded,
    ]):
        say("[!] Shortcut creation failed; the launcher is installed.")
        say(f"[*] Run manually: {launcher}")
        return 1

    say("\n[+] WINDOWS INSTALLATION COMPLETE")
    say("[+] Desktop shortcut: ALIF CYBER")
    say("[*] Run this installer again to fetch the latest main-branch files.")
    return 0


def install_termux() -> int:
    say("\n[+] Termux detected.")
    if not available("pkg"):
        say("[!] Termux package manager 'pkg' was not found.")
        return 127

    if not run(["pkg", "update", "-y"]):
        say("[!] Termux package index update failed.")
        return 1
    if not run(["pkg", "install", "-y", "python", "yt-dlp", "aria2", "ffmpeg"]):
        say("[!] Required Termux dependencies could not be installed.")
        return 1

    # Optional tools must not block the base installation.
    for package in ("quickjs-ng", "termux-api"):
        if not run(["pkg", "install", "-y", package]):
            say(f"[*] Optional package skipped: {package}")

    home = Path.home()
    launcher = home / "alif.sh"
    if not download(TERMUX_FILE, launcher, executable=True):
        return 1

    try:
        content = launcher.read_text(encoding="utf-8")
        launcher.write_text(content.replace("\r\n", "\n").replace("\r", "\n"), encoding="utf-8")
        launcher.chmod(0o755)

        prefix = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr"))
        bindir = prefix / "bin"
        bindir.mkdir(parents=True, exist_ok=True)
        wrapper = bindir / "alif"
        wrapper.write_text(
            "#!/data/data/com.termux/files/usr/bin/bash\n"
            'exec bash "$HOME/alif.sh" "$@"\n',
            encoding="utf-8",
        )
        wrapper.chmod(0o755)

        shortcuts = home / ".shortcuts"
        shortcuts.mkdir(parents=True, exist_ok=True)
        widget = shortcuts / "alif.sh"
        shutil.copy2(launcher, widget)
        widget.chmod(0o755)
    except (OSError, UnicodeError) as exc:
        say(f"[!] Termux launcher setup failed: {exc}")
        return 1

    say("\n[+] TERMUX INSTALLATION COMPLETE")
    say("[+] Run: alif")
    say("[+] Termux:Widget shortcut: ~/.shortcuts/alif.sh")
    return 0


def add_path_entry(path_file: Path) -> None:
    marker = "# ALIF CYBER ENGINE PATH"
    try:
        old = path_file.read_text(encoding="utf-8") if path_file.is_file() else ""
        if marker in old:
            return
        with path_file.open("a", encoding="utf-8") as handle:
            handle.write(
                f"\n{marker}\n"
                'case ":$PATH:" in *":$HOME/.local/bin:"*) ;; '
                '*) export PATH="$HOME/.local/bin:$PATH" ;; esac\n'
            )
    except OSError as exc:
        say(f"[*] Could not update {path_file}: {exc}")


def install_linux() -> int:
    say("\n[+] Linux detected.")
    if not available("python3"):
        say("[!] Python 3 is required.")
        return 127

    if not available("apt-get"):
        say("[!] This automatic dependency installer currently supports Debian-based Linux.")
        say("[!] Install yt-dlp, aria2, and ffmpeg manually, then run again.")
        return 127

    missing = [
        package for package, command in (
            ("yt-dlp", "yt-dlp"),
            ("aria2", "aria2c"),
            ("ffmpeg", "ffmpeg"),
        ) if not available(command)
    ]
    if missing:
        privilege = [] if hasattr(os, "geteuid") and os.geteuid() == 0 else ["sudo"]
        if privilege and not available("sudo"):
            say("[!] sudo is required to install missing dependencies.")
            return 127
        if not run([*privilege, "apt-get", "update"]):
            return 1
        if not run([*privilege, "apt-get", "install", "-y", *missing]):
            return 1
        if any(not available(command) for command in ("yt-dlp", "aria2c", "ffmpeg")):
            say("[!] Some dependencies are still unavailable after installation.")
            return 1

    home = Path.home()
    share = home / ".local" / "share"
    install_dir = share / "alif"
    bin_dir = home / ".local" / "bin"
    apps_dir = share / "applications"
    icons_dir = share / "icons" / "hicolor" / "scalable" / "apps"

    for folder in (share, bin_dir, apps_dir, icons_dir):
        folder.mkdir(parents=True, exist_ok=True)

    stage = Path(tempfile.mkdtemp(prefix=".alif-stage-", dir=share))
    backup = share / "alif.previous"
    try:
        staged_app = stage / "alif.py"
        if not download(LINUX_APP, staged_app):
            say("[!] Linux application download failed; previous installation is unchanged.")
            return 1

        # Validate syntax before replacing the installed app.
        import py_compile
        try:
            py_compile.compile(str(staged_app), doraise=True)
        except py_compile.PyCompileError as exc:
            say(f"[!] Downloaded Linux application failed syntax validation: {exc}")
            return 1
        shutil.rmtree(stage / "__pycache__", ignore_errors=True)

        if backup.exists():
            shutil.rmtree(backup)
        if install_dir.exists():
            os.replace(install_dir, backup)
        try:
            os.replace(stage, install_dir)
        except OSError:
            if backup.exists() and not install_dir.exists():
                os.replace(backup, install_dir)
            raise
        if backup.exists():
            shutil.rmtree(backup)
    except OSError as exc:
        say(f"[!] Linux installation failed: {exc}")
        return 1
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)

    icon = icons_dir / "alif.svg"
    icon_ok = download(LINUX_ICON, icon)
    wrapper = bin_dir / "alif"
    wrapper.write_text(
        "#!/usr/bin/env bash\n"
        'exec python3 "$HOME/.local/share/alif/alif.py" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)

    desktop_lines = [
        "[Desktop Entry]",
        "Version=1.0",
        "Type=Application",
        "Name=ALIF CYBER Engine",
        "Comment=Universal media and file downloader",
        f'Exec=python3 "{(install_dir / "alif.py").as_posix()}" %U',
        "Terminal=true",
        "Categories=Network;AudioVideo;",
        "Keywords=downloader;yt-dlp;aria2;torrent;media;",
        "StartupNotify=true",
        f"Icon={icon}" if icon_ok else "Icon=applications-internet",
    ]
    desktop_file = apps_dir / "alif-cyber.desktop"
    desktop_file.write_text("\n".join(desktop_lines) + "\n", encoding="utf-8")
    desktop_file.chmod(0o755)

    desktop = home / "Desktop"
    if desktop.is_dir():
        shortcut = desktop / "alif-cyber.desktop"
        shutil.copy2(desktop_file, shortcut)
        shortcut.chmod(0o755)

    add_path_entry(home / ".profile")
    shell = Path(os.environ.get("SHELL", "")).name
    if shell == "zsh":
        add_path_entry(home / ".zshrc")
    elif shell == "bash":
        add_path_entry(home / ".bashrc")

    say("\n[+] LINUX INSTALLATION COMPLETE")
    say("[+] Application menu: ALIF CYBER Engine")
    say("[+] Terminal command: alif")
    say("[*] Open a new terminal, or run: export PATH=\"$HOME/.local/bin:$PATH\"")
    say("[*] Re-run this installer to fetch the latest main-branch application.")
    return 0


def main() -> int:
    os.system("cls" if os.name == "nt" else "clear")
    say("======================================================")
    say("       ALIF CYBER ENGINE — UNIVERSAL INSTALLER")
    say("              GITHUB MAIN-BRANCH EDITION")
    say("                NO TAG / NO RELEASE")
    say("======================================================")
    say(f"[*] Repository: {REPO_OWNER}/{REPO_NAME}")
    say(f"[*] Branch: {BRANCH}")

    # Load the main-branch manifest before downloading platform binaries/scripts.
    global MANIFEST_HASHES
    try:
        manifest_raw = fetch_bytes(url_for("manifest.json"))
        manifest = json.loads(manifest_raw.decode("utf-8"))
        if manifest.get("schema_version") != 1 or manifest.get("branch") != "main":
            raise ValueError("Unsupported manifest schema or branch.")
        records = manifest.get("files")
        if not isinstance(records, dict):
            raise ValueError("Manifest has no file table.")
        verified: dict[str, str] = {}
        for path, record in records.items():
            digest = record.get("sha256", "") if isinstance(record, dict) else ""
            if not isinstance(path, str) or not isinstance(digest, str) or not __import__("re").fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"Invalid manifest entry: {path!r}")
            verified[path] = digest
        required = (WINDOWS_FILE, WINDOWS_ICON, TERMUX_FILE, LINUX_APP, LINUX_ICON)
        missing = [path for path in required if path not in verified]
        if missing:
            raise ValueError("Manifest is missing required files: " + ", ".join(missing))
        MANIFEST_HASHES = verified
        say(f"[+] Main branch manifest verified (v{manifest.get('version', 'unknown')}).")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            say("[!] manifest.json not found. Upload the complete main-branch package first.")
        elif exc.code == 403:
            say("[!] GitHub denied the request or rate-limited this IP.")
        else:
            say(f"[!] GitHub returned HTTP {exc.code}.")
        return 1
    except (OSError, ValueError, UnicodeError, urllib.error.URLError, TimeoutError) as exc:
        say(f"[!] Could not verify GitHub main branch: {exc}")
        return 1

    system = detect_platform()
    say(f"[+] Detected platform: {system}")

    if system == "windows":
        return install_windows()
    if system == "termux":
        return install_termux()
    if system in {"linux-mint", "debian-linux", "linux"}:
        return install_linux()

    say(f"[!] Unsupported platform: {system}")
    say("[*] Supported: Windows, Termux, Linux Mint, Debian, Ubuntu.")
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        say("\n[!] Installation cancelled.")
        raise SystemExit(130)
