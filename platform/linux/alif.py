#!/usr/bin/env python3
"""ALIF CYBER ENGINE Linux/Termux-compatible terminal client."""

from __future__ import annotations

import argparse
import curses
import hashlib
import re
import tempfile
import time
import urllib.parse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Iterable


VERSION = "30.0"
OFFICIAL_REPO = "mubtasimfuadalif-bit/-universal-downloader-by-alif"
RAW_VERSION_URL = (
    "https://raw.githubusercontent.com/"
    f"{OFFICIAL_REPO}/main/version.txt"
)


def xdg_config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


def xdg_data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


def safe_filename(value: str, fallback: str = "ALIF_Download") -> str:
    """Return a portable basename, bounded to avoid filesystem name-length errors."""
    value = str(value or "").strip().replace("\\", "/").split("/")[-1]
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    if value in ("", ".", ".."):
        value = fallback
    suffix = Path(value).suffix
    stem = value[:-len(suffix)] if suffix else value
    # Bound UTF-8 bytes (not merely characters) for multibyte names.
    suffix_bytes = suffix.encode("utf-8")[:24]
    while True:
        try:
            suffix = suffix_bytes.decode("utf-8")
            break
        except UnicodeDecodeError:
            suffix_bytes = suffix_bytes[:-1]
    stem_bytes = stem.encode("utf-8")[:160]
    while True:
        try:
            stem = stem_bytes.decode("utf-8").rstrip(" .")
            break
        except UnicodeDecodeError:
            stem_bytes = stem_bytes[:-1]
    stem = stem or fallback
    result = stem + suffix
    if result.upper().split(".")[0] in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
        result = "_" + result
    return result


def unique_output_path(folder: Path, filename: str) -> Path:
    """Choose a non-existing path and preserve the extension when adding a suffix."""
    clean = safe_filename(filename)
    candidate = folder / clean
    if not candidate.exists():
        return candidate
    stem, suffix = candidate.stem, candidate.suffix
    for number in range(1, 10000):
        candidate = folder / f"{stem} ({number}){suffix}"
        if not candidate.exists():
            return candidate
    raise OSError("Could not find an unused output filename.")


class Config:
    def __init__(self) -> None:
        self.path = xdg_config_home() / "alif" / "config.json"
        self.data = self.defaults()
        if self.path.is_file():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
            except (json.JSONDecodeError, OSError) as exc:
                print(f"[ALIF] Warning: could not read config: {exc}")
                print(f"[ALIF] Using defaults; existing file left untouched: {self.path}")

    @staticmethod
    def defaults() -> dict:
        base = Path.home() / "Downloads" / "ALIF"
        return {
            "main_dir": str(base),
            "threads": 16,
            "splits": 16,
            "fragments": 8,
            "proxy": "",
            "cookies": "",
            "impersonate": "chrome",
            "rate": "",
            "force_ipv4": False,
            "sleep": 0,
            "compat": True,
            "subs": False,
            "metadata": True,
            "thumbnail": True,
            "chapters": True,
            "sponsorblock": False,
            "archive": False,
            "auto_open": True,
            "notify": True,
            "auto_update": True,
            "update_channel": "stable",
            "language": "EN",
        }

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def dir(self, name: str) -> Path:
        path = Path(self.data["main_dir"]).expanduser() / name
        path.mkdir(parents=True, exist_ok=True)
        return path


class Engine:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.history = xdg_config_home() / "alif" / "history.log"
        self.history.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def command_version(command: str) -> str:
        if not shutil.which(command):
            return "missing"
        try:
            result = subprocess.run(
                [command, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            output = (result.stdout or result.stderr).strip()
            return output.splitlines()[0] if output else "ready"
        except (OSError, subprocess.TimeoutExpired):
            return "ready"

    def dependencies(self) -> dict[str, tuple[bool, str]]:
        mapping = {
            "yt-dlp": "yt-dlp",
            "aria2c": "aria2c",
            "ffmpeg": "ffmpeg",
            "qjs": "qjs",
            "python3": "python3",
        }
        return {
            label: (bool(shutil.which(command)), self.command_version(command))
            for label, command in mapping.items()
        }

    def log(self, kind: str, status: str, url: str) -> None:
        from datetime import datetime

        with self.history.open("a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now().isoformat(timespec='seconds')} [{status}] [{kind}] {url}\n")

    def open_folder(self, path: Path) -> None:
        for command in ("xdg-open", "termux-open"):
            if shutil.which(command):
                subprocess.Popen(
                    [command, str(path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return

    def net_args(self) -> list[str]:
        args: list[str] = []
        if self.config.data["proxy"]:
            args += ["--proxy", str(self.config.data["proxy"])]
        if self.config.data["cookies"]:
            cookie = Path(str(self.config.data["cookies"])).expanduser()
            if cookie.is_file():
                args += ["--cookies", str(cookie)]
        if self.config.data["rate"]:
            args += ["--limit-rate", str(self.config.data["rate"])]
        if self.config.data["force_ipv4"]:
            args.append("--force-ipv4")
        return args

    def extra_args(self) -> list[str]:
        args = [
            "--no-mtime",
            "--retries",
            "10",
            "--fragment-retries",
            "10",
            "--concurrent-fragments",
            str(self.config.data["fragments"]),
            "--buffer-size",
            "16M",
        ]
        if self.config.data["metadata"]:
            args.append("--embed-metadata")
        if self.config.data["thumbnail"]:
            args.append("--embed-thumbnail")
        if self.config.data["chapters"]:
            args.append("--embed-chapters")
        if self.config.data["subs"]:
            args += ["--embed-subs", "--sub-langs", "en.*,bn"]
        if self.config.data["sponsorblock"]:
            args += ["--sponsorblock-remove", "sponsor,selfpromo,interaction"]
        if self.config.data["archive"]:
            args += ["--download-archive", str(Path(self.config.data["main_dir"]) / "archive.txt")]
        if self.config.data["sleep"]:
            args += ["--sleep-requests", str(self.config.data["sleep"])]
        return args

    def media(
        self,
        url: str,
        fmt: str,
        mode: str,
        playlist: bool = False,
        playlist_items: str = "",
        clip_args: Iterable[str] = (),
        output_name: str = "",
    ) -> int:
        if not shutil.which("yt-dlp"):
            print("[ALIF] ERROR: yt-dlp is missing.")
            print("Install it with: sudo apt install yt-dlp")
            return 127

        target = self.config.dir("Audios" if mode in ("mp3", "m4a", "opus") else "Videos")
        tag = {"mp3": "[MP3]", "m4a": "[M4A]", "opus": "[Audio]"}.get(mode, "")
        if playlist:
            template = str(target / "%(playlist_title|Playlist)s" / "%(playlist_index)03d - %(title).120s %(ext)s")
        else:
            if output_name:
                requested = safe_filename(output_name)
                stem = Path(requested).stem
                template = str(target / f"{stem}.%(ext)s")
            else:
                template = str(target / f"%(title).120s {tag}.%(ext)s")

        base = [
            "yt-dlp",
            "--yes-playlist" if playlist else "--no-playlist",
            "-f",
            fmt,
            "--trim-filenames",
            "160",
            "-o",
            template,
        ]
        if playlist_items:
            base += ["--playlist-items", playlist_items]
        base += list(clip_args)
        base += self.extra_args()
        base += self.net_args()

        if mode == "mp3":
            base += ["-x", "--audio-format", "mp3", "--audio-quality", "320K"]
        elif mode == "m4a":
            base += ["-x", "--audio-format", "m4a", "--audio-quality", "0"]
        elif self.config.data["compat"] and shutil.which("ffmpeg"):
            base += ["--merge-output-format", "mp4"]

        passes: list[tuple[str, list[str]]] = [
            ("Standard engine", []),
            ("YouTube TV + mweb clients", ["--extractor-args", "youtube:player_client=tv,mweb"]),
            ("YouTube Android VR client", ["--extractor-args", "youtube:player_client=android_vr"]),
        ]
        if shutil.which("qjs"):
            passes.append(
                (
                    "QuickJS JavaScript challenge solver",
                    [
                        "--no-js-runtimes",
                        "--js-runtimes",
                        "quickjs",
                        "--remote-components",
                        "ejs:github",
                    ],
                )
            )

        last_rc = 1
        for number, (name, extra) in enumerate(passes, start=1):
            print(f"\n[*] PASS {number}: {name}")
            command = base + extra + [url]
            try:
                last_rc = subprocess.run(command).returncode
            except KeyboardInterrupt:
                print("\n[ALIF] Download interrupted.")
                self.log(f"media/{mode}", "INTERRUPTED", url)
                return 130
            if last_rc == 0:
                break

        if last_rc != 0:
            print("\n[ALIF] Automatic client passes failed.")
            print("Check cookies/proxy in settings or run: alif --diagnose")
        else:
            print(f"\n[ALIF] Download completed successfully.\nSaved in: {target}")
            self.log(f"media/{mode}", "OK", url)
            if self.config.data["auto_open"]:
                self.open_folder(target)
        return last_rc

    def direct_file(self, url: str, filename: str = "") -> int:
        target = self.config.dir("Files")
        parsed_name = Path(urllib.parse.urlparse(url).path).name or "ALIF_Download.bin"
        chosen_name = safe_filename(filename or parsed_name, "ALIF_Download.bin")
        chosen_path = unique_output_path(target, chosen_name)
        aria2 = shutil.which("aria2c")
        if aria2:
            args = [
                aria2,
                "-x", str(self.config.data["threads"]),
                "-s", str(self.config.data["splits"]),
                "-k", "1M", "-c",
                "--max-tries=3", "--retry-wait=3",
                "--file-allocation=none",
                "--auto-file-renaming=true",
                "--allow-overwrite=false",
                "-d", str(target),
                "-o", chosen_path.name,
                "-U", "Mozilla/5.0",
            ]
            if self.config.data["proxy"]:
                args.append(f"--all-proxy={self.config.data['proxy']}")
            if self.config.data["rate"]:
                args.append(f"--max-overall-download-limit={self.config.data['rate']}")
            args.append(url)
            rc = subprocess.run(args).returncode
            if rc == 0:
                self.log("file", "OK", url)
                if self.config.data["auto_open"]:
                    self.open_folder(target)
                return 0
            return rc

        curl = shutil.which("curl")
        if not curl:
            print("[ALIF] ERROR: neither aria2c nor curl is available.")
            return 127
        rc = subprocess.run([
            curl, "-fL", "-C", "-", "--retry", "5",
            "--output", str(chosen_path), url,
        ]).returncode
        self.log("file", "OK" if rc == 0 else "FAIL", url)
        if rc == 0 and self.config.data["auto_open"]:
            self.open_folder(target)
        return rc

    def torrent(self, source: str) -> int:
        aria2 = shutil.which("aria2c")
        if not aria2:
            print("[ALIF] ERROR: aria2c is required for torrents.")
            return 127
        target = self.config.dir("Torrents")
        args = [
            aria2,
            "--seed-time=0",
            "--bt-max-peers=100",
            "--enable-dht=true",
            "--enable-peer-exchange=true",
            "--file-allocation=none",
            "-d",
            str(target),
        ]
        if self.config.data["rate"]:
            args.append(f"--max-overall-download-limit={self.config.data['rate']}")
        args.append(source)
        rc = subprocess.run(args).returncode
        self.log("torrent", "OK" if rc == 0 else "FAIL", source)
        return rc

    def batch(self, path: str, media_mode: bool) -> int:
        batch_file = Path(path).expanduser()
        if not batch_file.is_file():
            print(f"[ALIF] ERROR: batch file not found: {batch_file}")
            return 2
        if media_mode:
            fmt = "bv*+ba/b"
            target = self.config.dir("Videos")
            template = str(target / "%(title).120s.%(ext)s")
            args = [
                "yt-dlp",
                "-a",
                str(batch_file),
                "-f",
                fmt,
                "--trim-filenames",
                "160",
                "--merge-output-format",
                "mp4",
                "-o",
                template,
            ] + self.extra_args() + self.net_args()
            rc = subprocess.run(args).returncode
        else:
            aria2 = shutil.which("aria2c")
            if not aria2:
                print("[ALIF] ERROR: aria2c is required for batch file downloads.")
                return 127
            target = self.config.dir("Files")
            args = [
                aria2,
                "-x",
                str(self.config.data["threads"]),
                "-s",
                str(self.config.data["splits"]),
                "-j",
                "3",
                "-i",
                str(batch_file),
                "-d",
                str(target),
            ]
            rc = subprocess.run(args).returncode
        self.log("batch", "OK" if rc == 0 else "FAIL", str(batch_file))
        return rc


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def quality_menu(
    engine: Engine,
    url: str,
    playlist: bool = False,
    clip_args: Iterable[str] = (),
) -> int:
    print("\n  [1] Best  [2] 4K  [3] 2K  [4] 1080p  [5] 720p")
    print("  [6] 480p  [7] 360p  [8] 144p")
    print("  [9] MP3 320kbps  [A] M4A  [O] Opus")
    print("  [L] List formats  [C] Custom  [B] Back")
    choice = ask("\nQuality choice: ").lower()
    presets = {
        "1": ("bv*+ba/b", "video"),
        "2": ("bv*[height<=2160]+ba/b", "video"),
        "3": ("bv*[height<=1440]+ba/b", "video"),
        "4": ("bv*[height<=1080]+ba/b", "video"),
        "5": ("bv*[height<=720]+ba/b", "video"),
        "6": ("bv*[height<=480]+ba/b", "video"),
        "7": ("bv*[height<=360]+ba/b", "video"),
        "8": ("bv*[height<=144]+ba/b", "video"),
        "9": ("ba/b", "mp3"),
        "a": ("ba[ext=m4a]/ba/b", "m4a"),
        "o": ("ba/b", "opus"),
    }
    if choice == "b":
        return 0
    if choice == "l":
        subprocess.run(["yt-dlp", "--no-playlist", "--list-formats", url])
        return quality_menu(engine, url, playlist)
    if choice == "c":
        custom = ask("Raw yt-dlp format string: ")
        if not custom:
            return quality_menu(engine, url, playlist)
        custom_name = ask("Custom filename (blank = automatic): ") if not playlist else ""
        return engine.media(
            url, custom, "video", playlist,
            clip_args=clip_args, output_name=custom_name,
        )
    if choice not in presets:
        print("[ALIF] Invalid quality selection.")
        return quality_menu(engine, url, playlist)

    fmt, mode = presets[choice]
    playlist_items = ""
    output_name = ""
    if playlist:
        playlist_items = ask("Playlist items (blank = all): ")
    else:
        output_name = ask("Custom filename (blank = automatic): ")
    return engine.media(
        url, fmt, mode, playlist, playlist_items,
        clip_args=clip_args, output_name=output_name,
    )


def check_dependencies(engine: Engine) -> None:
    print(f"\nALIF CYBER ENGINE v{VERSION}")
    print("Dependency status:")
    for name, (installed, version) in engine.dependencies().items():
        status = "OK" if installed else "MISSING"
        print(f"  {name:<8} [{status}] {version if installed else ''}")


def check_update() -> int:
    """Safely update the installed Linux app from the GitHub main branch."""
    import json
    import py_compile

    installed_dir = xdg_data_home() / "alif"
    installed_app = installed_dir / "alif.py"
    if not installed_app.is_file():
        print("[ALIF] No installed app found. Run install.py first.")
        return 1
    if Path(__file__).resolve() != installed_app.resolve():
        print("[ALIF] This is the development source, not the installed app.")
        print("[ALIF] Push your project to GitHub main, then run install.py.")
        return 2

    base = f"https://raw.githubusercontent.com/{OFFICIAL_REPO}/main"

    def fetch(path: str, limit: int) -> bytes:
        request = urllib.request.Request(
            f"{base}/{path}",
            headers={
                "User-Agent": "ALIF-CYBER-ENGINE-Updater/2.0",
                "Cache-Control": "no-cache",
            },
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read(limit + 1)
        if not data or len(data) > limit:
            raise ValueError(f"Invalid remote file size: {path}")
        return data

    try:
        manifest_data = fetch("manifest.json", 256 * 1024)
        manifest = json.loads(manifest_data.decode("utf-8"))
        if manifest.get("branch") != "main" or manifest.get("schema_version") != 1:
            raise ValueError("Unsupported or invalid main-branch manifest.")
        files = manifest.get("files")
        if not isinstance(files, dict):
            raise ValueError("Manifest file table is missing.")
        app_record = files.get("platform/linux/alif.py")
        if not isinstance(app_record, dict):
            raise ValueError("Linux application checksum is missing.")
        expected_hash = app_record.get("sha256", "")
        if not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
            raise ValueError("Linux application checksum is malformed.")
        remote_version = str(manifest.get("version", "")).strip()
        if not remote_version or len(remote_version) > 40:
            raise ValueError("Manifest version is invalid.")

        print(f"[ALIF] Current version: {VERSION} | Main branch: {remote_version}")
        app_data = fetch("platform/linux/alif.py", 8 * 1024 * 1024)
        actual_hash = hashlib.sha256(app_data).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError("SHA-256 verification failed; update was not installed.")
        app_text = app_data.decode("utf-8")
        version_match = re.search(r'^VERSION\s*=\s*["\']([^"\']+)["\']', app_text, re.M)
        if not version_match or version_match.group(1) != remote_version:
            raise ValueError("Application version does not match the manifest.")
        compile(app_text, str(installed_app), "exec")

        if hashlib.sha256(installed_app.read_bytes()).hexdigest() == actual_hash:
            print("[ALIF] Already running the latest main-branch build.")
            return 0

        answer = input("[ALIF] Verified update found. Install now? [Y/n]: ").strip().lower()
        if answer not in ("", "y", "yes"):
            print("[ALIF] Update cancelled.")
            return 0

        icon_data = None
        icon_record = files.get("assets/icons/alif.svg")
        icon_path = xdg_data_home() / "icons" / "hicolor" / "scalable" / "apps" / "alif.svg"
        if isinstance(icon_record, dict):
            icon_hash = icon_record.get("sha256", "")
            if re.fullmatch(r"[0-9a-f]{64}", icon_hash):
                try:
                    candidate = fetch("assets/icons/alif.svg", 1024 * 1024)
                    if hashlib.sha256(candidate).hexdigest() == icon_hash and b"<svg" in candidate[:1000]:
                        icon_data = candidate
                    else:
                        print("[ALIF] Icon checksum failed; keeping the current icon.")
                except Exception as icon_exc:
                    print(f"[ALIF] Icon update skipped: {icon_exc}")

        installed_dir.mkdir(parents=True, exist_ok=True)
        icon_path.parent.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup_app = installed_dir / f"alif.py.backup-{stamp}"
        backup_icon = icon_path.with_name(f"alif.svg.backup-{stamp}")
        app_had_backup = False
        icon_had_backup = False

        with tempfile.TemporaryDirectory(prefix=".alif-update-", dir=str(installed_dir)) as temp_name:
            temp_dir = Path(temp_name)
            staged_app = temp_dir / "alif.py"
            staged_app.write_bytes(app_data)
            py_compile.compile(str(staged_app), doraise=True)
            shutil.copy2(installed_app, backup_app)
            app_had_backup = True
            if icon_data is not None and icon_path.is_file():
                shutil.copy2(icon_path, backup_icon)
                icon_had_backup = True

            app_replaced = False
            try:
                os.replace(staged_app, installed_app)
                app_replaced = True
                if icon_data is not None:
                    staged_icon = temp_dir / "alif.svg"
                    staged_icon.write_bytes(icon_data)
                    os.replace(staged_icon, icon_path)
            except Exception:
                if app_replaced and app_had_backup:
                    shutil.copy2(backup_app, installed_app)
                if icon_had_backup:
                    shutil.copy2(backup_icon, icon_path)
                raise

        print(f"[ALIF] Update installed: {remote_version}")
        print(f"[ALIF] Backup retained: {backup_app}")
        print("[ALIF] Close and reopen ALIF to run the updated build.")
        return 0
    except Exception as exc:
        print(f"[ALIF] Update failed safely: {exc}")
        print("[ALIF] Existing application was not intentionally removed.")
        return 1

def settings(config: Config) -> None:
    print("\n[ALIF] Settings")
    print(f"  1 Save directory: {config.data['main_dir']}")
    print(f"  2 aria2 threads: {config.data['threads']}")
    print(f"  3 aria2 splits: {config.data['splits']}")
    print(f"  4 fragments: {config.data['fragments']}")
    print(f"  5 proxy: {config.data['proxy'] or 'none'}")
    print(f"  6 cookies file: {config.data['cookies'] or 'none'}")
    print(f"  7 browser impersonation: {config.data['impersonate']}")
    print(f"  8 rate limit: {config.data['rate'] or 'none'}")
    print("  X Back")
    choice = ask("Select setting: ").lower()
    fields = {
        "1": ("main_dir", "New directory"),
        "2": ("threads", "aria2 threads"),
        "3": ("splits", "aria2 splits"),
        "4": ("fragments", "fragment count"),
        "5": ("proxy", "Proxy URL"),
        "6": ("cookies", "Cookies.txt path"),
        "7": ("impersonate", "Impersonate target"),
        "8": ("rate", "Rate limit"),
    }
    if choice in fields:
        key, prompt = fields[choice]
        value = ask(f"{prompt}: ")
        if choice in ("2", "3", "4"):
            try:
                value = int(value)
            except ValueError:
                print("[ALIF] Invalid number.")
                return
        if key in ("main_dir", "cookies") and value:
            value = str(Path(value).expanduser())
        config.data[key] = value
        config.save()
        print("[ALIF] Setting saved.")



def _alif_dashboard_screen(stdscr, engine: Engine):
    # Full interactive two-column dashboard. Returns the selected action key.
    left = [
        ("1", "MEDIA DOWNLOAD", "Video and audio downloads"),
        ("2", "PLAYLIST / CHANNEL", "Download playlists and channels"),
        ("3", "DIRECT FILE", "Download a direct file URL"),
        ("4", "BATCH DOWNLOAD", "Process a URL list"),
        ("5", "INSPECT FORMATS", "View available media formats"),
        ("K", "CLIP DOWNLOAD", "Download a selected time range"),
        ("T", "TORRENT / MAGNET", "Open a torrent or magnet source"),
        ("E", "EXTRAS", "Info, subtitles, thumbnail, live"),
    ]
    right = [
        ("6", "SAVE DIRECTORY", "Change download destination"),
        ("7", "DIAGNOSE / REPAIR", "Check required components"),
        ("8", "DOWNLOAD HISTORY", "Review recent download records"),
        ("9", "OPEN DOWNLOAD FOLDER", "Open the ALIF download directory"),
        ("S", "SETTINGS", "Configure engine preferences"),
        ("U", "CHECK UPDATE", "Check the main-branch version"),
        ("C", "CONTACT", "Project contact information"),
        ("0", "EXIT", "Close ALIF CYBER ENGINE"),
    ]
    cards = left + right
    selected = 0
    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.timeout(250)
    try:
        curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
    except curses.error:
        pass

    if curses.has_colors():
        curses.start_color()
        try:
            curses.use_default_colors()
        except curses.error:
            pass
        curses.init_pair(1, curses.COLOR_YELLOW, -1)
        curses.init_pair(2, curses.COLOR_CYAN, -1)
        curses.init_pair(3, curses.COLOR_BLACK, curses.COLOR_YELLOW)
        curses.init_pair(4, curses.COLOR_GREEN, -1)
        curses.init_pair(5, curses.COLOR_WHITE, -1)

    while True:
        stdscr.erase()
        height, width = stdscr.getmaxyx()
        if height < 25 or width < 82:
            msg = "Resize terminal to at least 82 columns x 25 rows"
            stdscr.addstr(1, max(0, (width - len(msg)) // 2), msg[:max(1, width - 1)])
            stdscr.addstr(3, 2, "Press Q or ESC to quit")
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 27):
                return None
            continue

        gold = curses.color_pair(1) | curses.A_BOLD if curses.has_colors() else curses.A_BOLD
        cyan = curses.color_pair(2) | curses.A_BOLD if curses.has_colors() else curses.A_BOLD
        green = curses.color_pair(4) | curses.A_BOLD if curses.has_colors() else curses.A_BOLD
        stdscr.addstr(0, 2, "╔" + "═" * (width - 4) + "╗", gold)
        title = " ALIF CYBER ENGINE "
        subtitle = " UNIVERSAL DOWNLOADER  //  LINUX EDITION "
        stdscr.addstr(1, max(2, (width - len(title)) // 2), title, gold)
        stdscr.addstr(2, max(2, (width - len(subtitle)) // 2), subtitle, cyan)
        stdscr.addstr(3, 2, "╚" + "═" * (width - 4) + "╝", gold)

        col_width = (width - 8) // 2
        x_positions = (2, 5 + col_width)
        start_y = 5
        for column, entries in enumerate((left, right)):
            x = x_positions[column]
            heading = "DOWNLOAD CENTER" if column == 0 else "SYSTEM & CONTROL"
            stdscr.addstr(4, x, f" {heading} ".center(col_width), cyan)
            for row, item in enumerate(entries):
                index = column * 8 + row
                key_label, label, description = item
                y = start_y + row * 2
                active = index == selected
                if active and curses.has_colors():
                    attr = curses.color_pair(3) | curses.A_BOLD
                elif active:
                    attr = curses.A_REVERSE | curses.A_BOLD
                else:
                    attr = curses.color_pair(5) if curses.has_colors() else curses.A_NORMAL
                top = f"┌─ [{key_label}] {label} "
                bottom = f"└─ {description} "
                top = top[:col_width - 1].ljust(col_width - 1, "─") + "┐"
                bottom = bottom[:col_width - 1].ljust(col_width - 1, "─") + "┘"
                stdscr.addnstr(y, x, top, col_width, attr)
                stdscr.addnstr(y + 1, x, bottom, col_width, attr)

        config = engine.config.data
        dep_names = ("yt-dlp", "aria2c", "ffmpeg", "qjs")
        dep_ok = sum(bool(shutil.which(name)) for name in dep_names)
        status = f" SYSTEM {dep_ok}/4 TOOLS FOUND  |  SAVE: {str(config['main_dir'])}"
        stdscr.addnstr(height - 3, 2, status, width - 4, green)
        hint = "CLICK: open  |  ARROWS: move  |  ENTER: select  |  HOTKEYS: 1-9 K T E S U C  |  ESC: exit"
        stdscr.addnstr(height - 2, 2, hint, width - 4, cyan)
        stdscr.refresh()

        key = stdscr.getch()
        if key == -1:
            continue
        if key in (27, ord("q"), ord("Q")):
            return None
        if key in (curses.KEY_ENTER, 10, 13):
            return cards[selected][0]
        if key == curses.KEY_UP:
            selected = (selected % 8 - 1) % 8 + (selected // 8) * 8
        elif key == curses.KEY_DOWN:
            selected = (selected % 8 + 1) % 8 + (selected // 8) * 8
        elif key == curses.KEY_LEFT:
            selected = selected % 8
        elif key == curses.KEY_RIGHT:
            selected = 8 + selected % 8
        elif key == curses.KEY_MOUSE:
            try:
                _, mx, my, _, state = curses.getmouse()
                for column in range(2):
                    x = x_positions[column]
                    if x <= mx < x + col_width:
                        row = (my - start_y) // 2
                        if 0 <= row < 8:
                            hovered = column * 8 + row
                            if state & getattr(curses, "REPORT_MOUSE_POSITION", 0):
                                selected = hovered
                            if state & (curses.BUTTON1_CLICKED | curses.BUTTON1_PRESSED | curses.BUTTON1_RELEASED):
                                selected = hovered
                                return cards[selected][0]
                            if state & getattr(curses, "BUTTON4_PRESSED", 0):
                                selected = column * 8 + ((selected % 8 - 1) % 8)
                            elif state & getattr(curses, "BUTTON5_PRESSED", 0):
                                selected = column * 8 + ((selected % 8 + 1) % 8)
            except curses.error:
                pass
        else:
            try:
                char = chr(key).upper()
            except (ValueError, OverflowError):
                char = ""
            for item in cards:
                if char == item[0]:
                    return item[0]
    return None


def _alif_dashboard_action(engine: Engine, choice: str) -> None:
    # Run the existing workflow outside curses, preserving its normal prompts.
    config = engine.config
    if choice in ("1", "2"):
        url = ask("Target URL: ")
        if url:
            quality_menu(engine, url, playlist=(choice == "2"))
    elif choice == "3":
        url = ask("Direct URL: ")
        if url:
            filename = ask("Custom filename (blank = auto): ")
            engine.direct_file(url, filename)
    elif choice == "4":
        path = ask("Path to .txt batch file: ")
        mode = ask("Media [M] or Files [F]: ").upper()
        if mode in ("M", "F"):
            engine.batch(path, mode == "M")
    elif choice == "5":
        url = ask("Target URL: ")
        if url:
            subprocess.run(["yt-dlp", "--no-playlist", "--list-formats", url])
    elif choice == "K":
        url = ask("Target URL: ")
        start = ask("Start time: ")
        end = ask("End time: ")
        if url and start and end:
            quality_menu(engine, url, playlist=False, clip_args=[
                "--download-sections", f"*{start}-{end}", "--force-keyframes-at-cuts"
            ])
    elif choice == "6":
        path = ask("New save directory: ")
        if path:
            config.data["main_dir"] = str(Path(path).expanduser())
            config.save()
    elif choice == "7":
        check_dependencies(engine)
    elif choice == "8":
        try:
            print(engine.history.read_text(encoding="utf-8")[-20000:])
        except OSError:
            print("[ALIF] No download history.")
    elif choice == "9":
        engine.open_folder(Path(config.data["main_dir"]).expanduser())
    elif choice == "T":
        source = ask("Magnet link, torrent URL or local path: ")
        if source:
            engine.torrent(source)
    elif choice == "E":
        print("  [1] Video info  [2] Subtitles  [3] Thumbnail  [4] Live stream")
        extra_choice = ask("Select: ")
        url = ask("Target URL: ")
        if url and extra_choice in ("1", "2", "3", "4"):
            target = engine.config.dir("Videos")
            if extra_choice == "1":
                subprocess.run(["yt-dlp", "--no-warnings", "--print", "%(title)s", url])
            elif extra_choice == "2":
                lang = ask("Subtitle languages (blank = en.*): ") or "en.*"
                subprocess.run(["yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", lang, "--convert-subs", "srt", "-o", str(target / "Subtitles" / "%(title)s.%(ext)s"), url])
            elif extra_choice == "3":
                subprocess.run(["yt-dlp", "--skip-download", "--write-thumbnail", "--convert-thumbnails", "jpg", "-o", str(target / "Thumbnails" / "%(title)s.%(ext)s"), url])
            else:
                subprocess.run(["yt-dlp", "--live-from-start", "--wait-for-video", "30", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "-o", str(target / "Live" / "%(title)s.%(ext)s"), url])
    elif choice == "S":
        settings(config)
    elif choice == "U":
        check_update()
    elif choice == "C":
        print("Telegram: @Mubtasim_Fuad_Alif")
        print("Facebook: https://web.facebook.com/mubtasim.fuad.alif.2027")


def main_menu(engine: Engine) -> int:
    while True:
        try:
            choice = curses.wrapper(_alif_dashboard_screen, engine)
        except curses.error as exc:
            print(f"[ALIF] Interactive dashboard unavailable: {exc}")
            print("[ALIF] Check that this is a real interactive terminal (TTY).")
            return 1
        if choice is None or choice == "0":
            return 0
        _alif_dashboard_action(engine, choice)
        try:
            input("\n[ALIF] Press Enter to return to dashboard...")
        except EOFError:
            return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ALIF CYBER ENGINE v30.0")
    parser.add_argument("--download", metavar="URL", help="Download a media URL")
    parser.add_argument("--file", metavar="URL", help="Download a direct file URL")
    parser.add_argument("--torrent", metavar="SOURCE", help="Download a magnet link or torrent")
    parser.add_argument("--batch", metavar="PATH", help="Process a media or direct-file URL list")
    parser.add_argument("--batch-mode", choices=("media", "files"), default="media")
    parser.add_argument("--quality", default="1", help="Preset: 1-9, a=M4A, o=Opus")
    parser.add_argument("--playlist", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--check-update", action="store_true")
    parser.add_argument("--config", action="store_true", help="Print configuration path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = Config()
    engine = Engine(config)

    if args.config:
        print(config.path)
        return 0
    if args.check_update:
        return check_update()
    if args.diagnose:
        check_dependencies(engine)
        return 0
    if args.download:
        fmt_map = {
            "1": ("bv*+ba/b", "video"),
            "2": ("bv*[height<=2160]+ba/b", "video"),
            "3": ("bv*[height<=1440]+ba/b", "video"),
            "4": ("bv*[height<=1080]+ba/b", "video"),
            "5": ("bv*[height<=720]+ba/b", "video"),
            "6": ("bv*[height<=480]+ba/b", "video"),
            "7": ("bv*[height<=360]+ba/b", "video"),
            "8": ("bv*[height<=144]+ba/b", "video"),
            "9": ("ba/b", "mp3"),
            "a": ("ba[ext=m4a]/ba/b", "m4a"),
            "o": ("ba/b", "opus"),
        }
        fmt, mode = fmt_map.get(args.quality.lower(), fmt_map["1"])
        return engine.media(args.download, fmt, mode, args.playlist)
    if args.file:
        return engine.direct_file(args.file)
    if args.torrent:
        return engine.torrent(args.torrent)
    if args.batch:
        return engine.batch(args.batch, args.batch_mode == "media")
    return main_menu(engine)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n[ALIF] Interrupted.")
        raise SystemExit(130)
