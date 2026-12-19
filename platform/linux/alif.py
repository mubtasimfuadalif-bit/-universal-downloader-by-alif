#!/usr/bin/env python3
"""ALIF CYBER ENGINE Linux/Termux-compatible terminal client."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path
from typing import Iterable

app_root = Path(__file__).resolve().parent
sys.path.insert(0, str(app_root))
sys.path.insert(0, str(app_root.parents[1] if app_root.name == "linux" else app_root))
from core.configuration import Config as SharedConfig
from core.history import TaskStore
from core.runtime import RuntimeProbe
from core.utilities import safe_output_path, safe_filename, validate_url
from core.diagnostics import diagnostic_report
from core.update import check_github_release, version_tuple


VERSION = "31.0"
OFFICIAL_REPO = "mubtasimfuadalif-bit/-universal-downloader-by-alif"
RAW_VERSION_URL = (
    "https://raw.githubusercontent.com/"
    f"{OFFICIAL_REPO}/main/version.txt"
)


def xdg_config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


def xdg_data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


class Config(SharedConfig):
    def dir(self, name: str) -> Path:
        return self.directory(name)


class Engine:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.history = xdg_config_home() / "alif" / "history.log"
        self.history.parent.mkdir(parents=True, exist_ok=True)
        self.tasks = TaskStore(xdg_config_home() / "alif" / "tasks.json")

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
        statuses = RuntimeProbe().dependencies()
        return {
            name: (status.installed, status.version)
            for name, status in statuses.items()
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
    ) -> int:
        try:
            url = validate_url(url)
        except ValueError as exc:
            print(f"[ALIF] ERROR: {exc}")
            return 2
        if not shutil.which("yt-dlp"):
            print("[ALIF] ERROR: yt-dlp is missing.")
            print("Install it with: sudo apt install yt-dlp")
            return 127

        target = self.config.dir("Audios" if mode in ("mp3", "m4a", "opus") else "Videos")
        task = self.tasks.create("media", url, str(target))
        self.tasks.update(task["id"], status="running", attempts=1)
        tag = {"mp3": "[MP3]", "m4a": "[M4A]", "opus": "[Audio]"}.get(mode, "")
        if playlist:
            template = str(target / "%(playlist_title|Playlist)s" / "%(playlist_index)03d - %(title).120s %(ext)s")
        else:
            template = str(target / f"%(title).120s {tag}.%(ext)s")

        base = [
            "yt-dlp",
            "--yes-playlist" if playlist else "--no-playlist",
            "-f",
            fmt,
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
                self.tasks.update(task["id"], status="interrupted", exit_code=130)
                return 130
            if last_rc == 0:
                break

        if last_rc != 0:
            print("\n[ALIF] Automatic client passes failed.")
            print("Check cookies/proxy in settings or run: alif --diagnose")
        else:
            print(f"\n[ALIF] Download completed successfully.\nSaved in: {target}")
            self.log(f"media/{mode}", "OK", url)
            self.tasks.update(task["id"], status="completed", exit_code=0)
            if self.config.data["auto_open"]:
                self.open_folder(target)
        if last_rc != 0:
            self.tasks.update(task["id"], status="failed", exit_code=last_rc)
        return last_rc

    def direct_file(self, url: str, filename: str = "") -> int:
        try:
            url = validate_url(url)
        except ValueError as exc:
            print(f"[ALIF] ERROR: {exc}")
            return 2
        aria2 = shutil.which("aria2c")
        target = self.config.dir("Files")
        task = self.tasks.create("file", url, str(target))
        self.tasks.update(task["id"], status="running", attempts=1)
        if aria2:
            args = [
                aria2,
                "-x",
                str(self.config.data["threads"]),
                "-s",
                str(self.config.data["splits"]),
                "-k",
                "1M",
                "-c",
                "--max-tries=3",
                "--retry-wait=3",
                "--file-allocation=none",
                "-d",
                str(target),
                "-U",
                "Mozilla/5.0",
            ]
            if self.config.data["proxy"]:
                args.append(f"--all-proxy={self.config.data['proxy']}")
            if self.config.data["rate"]:
                args.append(f"--max-overall-download-limit={self.config.data['rate']}")
            if filename:
                args += ["-o", safe_filename(filename)]
            args.append(url)
            rc = subprocess.run(args).returncode
            if rc == 0:
                self.log("file", "OK", url)
                self.tasks.update(task["id"], status="completed", exit_code=0)
                if self.config.data["auto_open"]:
                    self.open_folder(target)
                return 0

        curl = shutil.which("curl")
        if not curl:
            print("[ALIF] ERROR: neither aria2c nor curl is available.")
            self.tasks.update(task["id"], status="failed", exit_code=127)
            return 127
        output = safe_filename(filename or Path(urllib.request.urlparse(url).path).name)
        output_path = safe_output_path(target, output)
        rc = subprocess.run([curl, "-L", "-C", "-", "--retry", "5", "-o", str(output_path), url]).returncode
        status = "OK" if rc == 0 else "FAIL"
        self.log("file", status, url)
        self.tasks.update(task["id"], status="completed" if rc == 0 else "failed", exit_code=rc)
        return rc

    def torrent(self, source: str) -> int:
        if source.startswith("magnet:?") or source.lower().startswith(("http://", "https://")):
            try:
                source = validate_url(source)
            except ValueError as exc:
                print(f"[ALIF] ERROR: {exc}")
                return 2
        else:
            path = Path(source).expanduser()
            if not path.is_file():
                print(f"[ALIF] ERROR: torrent file not found: {path}")
                return 2
            source = str(path.resolve())
        aria2 = shutil.which("aria2c")
        if not aria2:
            print("[ALIF] ERROR: aria2c is required for torrents.")
            return 127
        target = self.config.dir("Torrents")
        task = self.tasks.create("torrent", source, str(target))
        self.tasks.update(task["id"], status="running", attempts=1)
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
        self.tasks.update(task["id"], status="completed" if rc == 0 else "failed", exit_code=rc)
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
        return engine.media(url, custom, "video", playlist, clip_args=clip_args)
    if choice not in presets:
        print("[ALIF] Invalid quality selection.")
        return quality_menu(engine, url, playlist)

    fmt, mode = presets[choice]
    playlist_items = ""
    if playlist:
        playlist_items = ask("Playlist items (blank = all): ")
    return engine.media(url, fmt, mode, playlist, playlist_items, clip_args)


def check_dependencies(engine: Engine) -> None:
    print(f"\nALIF CYBER ENGINE v{VERSION}")
    print("Dependency status:")
    for name, (installed, version) in engine.dependencies().items():
        status = "OK" if installed else "MISSING"
        print(f"  {name:<8} [{status}] {version if installed else ''}")


def check_update() -> int:
    try:
        update = check_github_release(OFFICIAL_REPO, VERSION)
    except (OSError, json.JSONDecodeError, urllib.error.URLError) as exc:
        print(f"[ALIF] Update check failed: {exc}")
        return 1
    if not update.available:
        print(f"[ALIF] ALIF is up to date (v{VERSION}).")
        return 0
    print(f"[ALIF] Update available: v{VERSION} -> v{update.latest}")
    print(f"[ALIF] Official release: {update.url}")
    return 3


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


def main_menu(engine: Engine) -> int:
    config = engine.config
    while True:
        print("\n==============================================================")
        print("             ALIF CYBER ENGINE  //  V31.0")
        print("==============================================================")
        print("  [1] Media Download")
        print("  [2] Playlist / Channel Download")
        print("  [3] Direct File")
        print("  [4] Batch Download")
        print("  [5] Inspect Available Formats")
        print("  [K] Clip Download")
        print("  [6] Change Save Directory")
        print("  [7] Diagnose / Repair")
        print("  [8] View Download History")
        print("  [9] Open Download Directory")
        print("  [T] Torrent / Magnet")
        print("  [E] Extras")
        print("  [S] Settings  [U] Update  [C] Contact  [0] Exit")
        print("  [Q] Queue  [D] Diagnostics")
        choice = ask("\n[ALIF] command: ").strip().upper()

        if choice == "0":
            return 0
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
                quality_menu(
                    engine,
                    url,
                    playlist=False,
                    clip_args=[
                        "--download-sections",
                        f"*{start}-{end}",
                        "--force-keyframes-at-cuts",
                    ],
                )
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
        elif choice == "Q":
            tasks = engine.tasks.list()
            if not tasks:
                print("[ALIF] Download queue is empty.")
            else:
                for task in tasks[-20:]:
                    print(f"{task['status']:<10} {task['kind']:<8} {task['source']} -> {task['destination']}")
        elif choice == "D":
            print(json.dumps(diagnostic_report(VERSION), indent=2))
        elif choice == "C":
            print("Telegram: @Mubtasim_Fuad_Alif")
            print("Facebook: https://web.facebook.com/mubtasim.fuad.alif.2027")
        else:
            print("[ALIF] Invalid command.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ALIF CYBER ENGINE v31.0")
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
    parser.add_argument("--diagnostics", action="store_true", help="Print safe diagnostic information")
    parser.add_argument("--queue", action="store_true", help="Show persisted download queue")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = Config()
    engine = Engine(config)

    if args.config:
        print(config.path)
        return 0
    if args.diagnostics:
        print(json.dumps(diagnostic_report(VERSION), indent=2))
        return 0
    if args.queue:
        tasks = engine.tasks.list()
        if not tasks:
            print("[ALIF] Download queue is empty.")
            return 0
        for task in tasks[-50:]:
            print(json.dumps(task, ensure_ascii=False))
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
